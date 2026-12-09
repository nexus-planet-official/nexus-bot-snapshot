import discord
from discord.ext import commands
from discord import app_commands
import os
import datetime
import sqlite3
from project_paths import DATA_DIR
from collections import defaultdict, deque
import asyncio
import re
from urllib.parse import urlparse
import aiohttp

# --- دالة مساعدة للتحقق من الرتب الموثوقة فقط ---
def get_trusted_roles_ids():
    """يحصل على قائمة IDs الرتب الموثوقة من ملف .env."""
    trusted_ids_str = os.getenv("ADMIN_ROLE_ID", "")
    if not trusted_ids_str:
        return set()
    try:
        return {int(rid.strip()) for rid in trusted_ids_str.split(',')}
    except (ValueError, TypeError):
        return set()

async def is_trusted(user_or_interaction):
    """
    تتحقق مما إذا كان المستخدم يمتلك الرتبة الموثوقة.
    """
    if isinstance(user_or_interaction, discord.Interaction):
        user = user_or_interaction.user
    elif isinstance(user_or_interaction, (discord.Member, discord.User)):
        user = user_or_interaction
    else:
        return False
    
    # تجاهل البوت نفسه
    if user.bot and user.id != user.guild.me.id:
        return False
    
    if isinstance(user, discord.Member):
        trusted_role_ids = get_trusted_roles_ids()
        return any(role.id in trusted_role_ids for role in user.roles)
    
    return False

class AdvancedSecurity(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.security_log_id = int(os.getenv("SECURITY_LOG_CHANNEL_ID", 0))
        self.db = sqlite3.connect(DATA_DIR / "security_logs.db")
        self._create_db_table()
        self.violations_cache = defaultdict(lambda: deque(maxlen=5))

    def _create_db_table(self):
        cursor = self.db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                moderator_id INTEGER,
                moderator_name TEXT,
                violation_type TEXT NOT NULL,
                reason TEXT,
                timestamp TEXT NOT NULL
            )
        """)
        self.db.commit()

    async def _log_violation(self, user: discord.Member, moderator: discord.User, violation_type: str, reason: str):
        """تسجيل المخالفة في قاعدة البيانات وإرسال رسالة."""
        if user.id == self.bot.user.id:
            return

        timestamp = datetime.datetime.now().isoformat()
        cursor = self.db.cursor()
        cursor.execute("INSERT INTO violations (user_id, user_name, moderator_id, moderator_name, violation_type, reason, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (user.id, user.name, moderator.id if moderator else None, moderator.name if moderator else "النظام التلقائي", violation_type, reason, timestamp))
        self.db.commit()
        
        self.violations_cache[user.id].append(datetime.datetime.now())

        embed = discord.Embed(
            title="⚠️ مخالفة أمنية مسجلة",
            description=f"**العضو:** {user.mention}\n**النوع:** `{violation_type}`\n**السبب:** `{reason}`\n**بواسطة:** {moderator.mention if moderator else 'النظام التلقائي'}",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(embed)

        recent_violations = [v for v in self.violations_cache[user.id] if (datetime.datetime.now() - v).total_seconds() < 3600]
        if len(recent_violations) >= 3:
            try:
                await user.timeout(datetime.timedelta(hours=1), reason="إسكات تلقائي لتكرار المخالفات الأمنية.")
                
                embed_timeout = discord.Embed(
                    title="🔇 عقوبة تلقائية (إسكات)",
                    description=f"تم إسكات {user.mention} لمدة ساعة بسبب ارتكاب 3 مخالفات أمنية خلال ساعة واحدة.",
                    color=discord.Color.dark_orange(),
                    timestamp=datetime.datetime.now()
                )
                await self._send_log(embed_timeout)
                self.violations_cache[user.id].clear()
            except discord.Forbidden:
                print(f"[PERM ERROR] Cannot timeout user {user.name}")

    async def _handle_unauthorized_admin(self, member: discord.Member, reason: str):
        """
        يتحقق مما إذا كان العضو لديه رتبة 'مدير' غير موثوق بها ويقوم بإزالتها.
        """
        if member.id == self.bot.user.id:
            return

        trusted_role_ids = get_trusted_roles_ids()
        roles_to_remove = [
            role for role in member.roles 
            if role.permissions.administrator and role.id not in trusted_role_ids
        ]

        if roles_to_remove:
            try:
                await member.remove_roles(*roles_to_remove, reason=reason)
                embed = discord.Embed(
                    title="🛡️ تم سحب صلاحية المدير",
                    description=f"تم سحب رتبة @everyone Administrator من **{member.mention}** بسبب محاولته التعديل على السيرفر بدون رتبة موثوقة.",
                    color=discord.Color.dark_red()
                )
                await self._send_log(embed)
            except discord.Forbidden:
                print(f"[PERM ERROR] Cannot remove administrator role from {member.name}")
        

    async def _send_log(self, embed):
        if not self.security_log_id: return
        log_channel = self.bot.get_channel(self.security_log_id)
        if log_channel:
            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden:
                print(f"[PERM ERROR] Cannot send to security log channel {self.security_log_id}")

    # --- أوامر إدارية (Slash Commands) ---
    @app_commands.command(name="warn", description="إعطاء تحذير يدوي للعضو")
    @app_commands.describe(member="العضو", reason="سبب التحذير")
    @app_commands.check(is_trusted)
    async def warn_member(self, interaction: discord.Interaction, member: discord.Member, reason: str):
        await interaction.response.defer(ephemeral=True)
        await self._log_violation(member, interaction.user, "تحذير يدوي", reason)
        await interaction.followup.send(f"✅ تم تسجيل تحذير للعضو {member.mention}.")

    @app_commands.command(name="view_violations", description="عرض سجل المخالفات لعضو معين")
    @app_commands.describe(member="العضو")
    @app_commands.check(is_trusted)
    async def view_violations(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer(ephemeral=True)
        cursor = self.db.cursor()
        cursor.execute("SELECT violation_type, reason, timestamp FROM violations WHERE user_id = ? ORDER BY timestamp DESC", (member.id,))
        logs = cursor.fetchall()
        
        if not logs:
            return await interaction.followup.send(f"لا توجد مخالفات مسجلة للعضو {member.mention}.")
        
        description = ""
        for violation_type, reason, timestamp_str in logs:
            time_obj = datetime.datetime.fromisoformat(timestamp_str)
            description += f"**- النوع:** `{violation_type}`\n**- السبب:** `{reason}`\n**- التاريخ:** <t:{int(time_obj.timestamp())}:F>\n\n"
        
        embed = discord.Embed(
            title=f"سجل مخالفات {member.name}",
            description=description,
            color=discord.Color.blue()
        )
        await interaction.followup.send(embed=embed)

    # --- الأحداث التلقائية (Listeners) ---
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """يتم تنفيذ هذا الكود عند دخول عضو جديد إلى السيرفر."""
        if not member.bot:
            return
        
        await asyncio.sleep(1) # إعطاء السيرفر وقت لتحديث سجل المراجعة
        
        async for entry in member.guild.audit_logs(limit=1, action=discord.AuditLogAction.bot_add):
            if not await is_trusted(entry.user):
                try:
                    await member.kick(reason=f"تم طرد البوت {member.name} لأنه تمت إضافته من قبل مستخدم غير موثوق به: {entry.user.name}")
                    await self._log_violation(
                        user=entry.user,
                        moderator=self.bot.user,
                        violation_type="إضافة بوت غير مصرح به",
                        reason=f"حاول إضافة البوت {member.mention}."
                    )
                    
                    embed = discord.Embed(
                        title="❌ تم طرد بوت غير مصرح به",
                        description=f"تم طرد البوت **{member.mention}** الذي تمت إضافته من قبل **{entry.user.mention}**.",
                        color=discord.Color.dark_red()
                    )
                    await self._send_log(embed)
                except discord.Forbidden:
                    print(f"Failed to kick bot {member.name} or log violation against {entry.user.name} due to insufficient permissions.")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not isinstance(message.author, discord.Member):
            return
        
        if not await is_trusted(message.author):
            invite_regex = r"(?:discord\.gg/|discord\.com/invite/)([a-zA-Z0-9]+)"
            if re.search(invite_regex, message.content):
                await self._handle_unauthorized_admin(message.author, "محاولة نشر رابط دعوة كمسؤول غير موثوق.")
                await message.delete()
                await self._log_violation(message.author, self.bot.user, "نشر دعوة", "تم حذف الرسالة لاحتوائها على رابط دعوة خارجي.")

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        await asyncio.sleep(1)
        async for entry in channel.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_create):
            if entry.user.id == self.bot.user.id:
                return # تجاهل إذا كان البوت هو من قام بالفعل
            
            if not await is_trusted(entry.user):
                await self._handle_unauthorized_admin(entry.user, "محاولة إنشاء قناة كمسؤول غير موثوق.")
                try:
                    await channel.delete(reason="تم حذف القناة تلقائياً: ليست من قبل شخص موثوق به")
                except (discord.Forbidden, aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError) as e:
                    print(f"Failed to delete channel due to a permission or network error: {e}")
                await self._log_violation(entry.user, self.bot.user, "إنشاء قناة", f"حاول إنشاء قناة: {channel.name}")

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await asyncio.sleep(1)
        async for entry in channel.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
            if entry.user.id == self.bot.user.id:
                return # تجاهل إذا كان البوت هو من قام بالفعل
                
            if not await is_trusted(entry.user):
                await self._handle_unauthorized_admin(entry.user, "محاولة حذف قناة كمسؤول غير موثوق.")
                try:
                    new_channel = await channel.clone()
                    await new_channel.edit(position=channel.position)
                except (discord.Forbidden, aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError) as e:
                    print(f"Failed to recreate/edit channel due to a permission or network error: {e}")
                await self._log_violation(entry.user, self.bot.user, "حذف قناة", f"حاول حذف القناة: {channel.name}")

    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        await asyncio.sleep(1)
        async for entry in role.guild.audit_logs(limit=1, action=discord.AuditLogAction.role_create):
            if entry.user.id == self.bot.user.id:
                return # تجاهل إذا كان البوت هو من قام بالفعل
            
            if not await is_trusted(entry.user):
                await self._handle_unauthorized_admin(entry.user, "محاولة إنشاء رتبة كمسؤول غير موثوق.")
                try:
                    await role.delete(reason="تم حذف الرتبة تلقائياً: ليست من قبل شخص موثوق به")
                except (discord.Forbidden, aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError) as e:
                    print(f"Failed to delete role due to a permission or network error: {e}")
                await self._log_violation(entry.user, self.bot.user, "إنشاء رتبة", f"حاول إنشاء رتبة: {role.name}")
    
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await asyncio.sleep(1)
        async for entry in role.guild.audit_logs(limit=1, action=discord.AuditLogAction.role_delete):
            if entry.user.id == self.bot.user.id:
                return # تجاهل إذا كان البوت هو من قام بالفعل
            
            if not await is_trusted(entry.user):
                await self._handle_unauthorized_admin(entry.user, "محاولة حذف رتبة كمسؤول غير موثوق.")
                try:
                    new_role = await role.guild.create_role(
                        name=role.name,
                        permissions=role.permissions,
                        color=role.color,
                        hoist=role.hoist,
                        mentionable=role.mentionable,
                        reason="إعادة إنشاء رتبة تم حذفها"
                    )
                except (discord.Forbidden, aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError) as e:
                    print(f"Failed to recreate role due to a permission or network error: {e}")
                await self._log_violation(entry.user, self.bot.user, "حذف رتبة", f"حاول حذف رتبة: {role.name}")

async def setup(bot):
    await bot.add_cog(AdvancedSecurity(bot))