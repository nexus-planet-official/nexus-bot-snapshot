import discord
from discord.ext import commands
from discord import app_commands
import os
import re
import datetime
import json
import asyncio
from typing import Union
from project_paths import DATA_DIR

# --- دالة مساعدة للحصول على معرفات الرتب من ملف .env ---
def get_trusted_roles_ids():
    trusted_ids_str = os.getenv("ADMIN_ROLE_ID", "")
    if not trusted_ids_str:
        return set()
    try:
        return {int(rid.strip()) for rid in trusted_ids_str.split(',')}
    except (ValueError, TypeError):
        print("Invalid ADMIN_ROLE_ID in .env file.")
        return set()

# --- دالة للتحقق من صلاحيات المسؤول أو رتبة معينة ---
def is_admin_or_has_role(obj: Union[discord.Interaction, commands.Context]):
    user = obj.user if isinstance(obj, discord.Interaction) else obj.author
    
    if isinstance(user, discord.Member):
        if user.guild_permissions.administrator:
            return True
        trusted_role_ids = get_trusted_roles_ids()
        return any(role.id in trusted_role_ids for role in user.roles)
    
    return False

class Security(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.warnings_file = DATA_DIR / "warnings.json"
        self.warnings = self.load_warnings()
        self.load_bad_words()
        self.spam_control = commands.CooldownMapping.from_cooldown(5, 5.0, commands.BucketType.user)
        self.spam_limit = 5

        try:
            self.security_log_channel_id = int(os.getenv("SECURITY_LOG_CHANNEL_ID"))
            self.welcome_channel_id = int(os.getenv("WELCOME_CHANNEL_ID"))
            self.farewell_channel_id = int(os.getenv("FAREWELL_CHANNEL_ID"))
            self.default_member_role_id = int(os.getenv("DEFAULT_MEMBER_ROLE_ID", 0))
        except (ValueError, TypeError):
            self.security_log_channel_id = None
            self.welcome_channel_id = None
            self.farewell_channel_id = None
            self.default_member_role_id = None
            print("Warning: One or more security channel/role IDs are not set or are invalid in .env")

    def load_warnings(self):
        if os.path.exists(self.warnings_file):
            with open(self.warnings_file, 'r') as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    return {}
        return {}

    def save_warnings(self):
        with open(self.warnings_file, 'w') as f:
            json.dump(self.warnings, f, indent=4)

    def load_bad_words(self):
        bad_words_list = []
        bad_words_path = DATA_DIR / "badwords.txt"
        if os.path.exists(bad_words_path):
            with bad_words_path.open("r", encoding="utf-8") as file:
                for line in file:
                    words_in_line = [word.strip() for word in line.split(',') if word.strip()]
                    bad_words_list.extend(words_in_line)
        else:
            print("Warning: badwords.txt file not found. Anti-profanity system will not work.")
        
        self.bad_words = set(bad_words_list)

    def clean_text(self, text):
        text = re.sub(r'[^a-zA-Z0-9\sأ-ي]', '', text)
        return text.lower().strip()

    async def _handle_profanity(self, message: discord.Message, word: str):
        """دالة مساعدة لمعالجة رسالة السب."""
        try:
            await message.delete()
        except discord.NotFound:
            pass
        except discord.Forbidden:
            print(f"Failed to delete message from {message.author.name} due to missing permissions.")
            return

        user_id = str(message.author.id)
        if user_id not in self.warnings:
            self.warnings[user_id] = []

        warning_data = {
            "moderator_id": self.bot.user.id,
            "reason": f"استخدام كلمة غير لائقة: '{word}'",
            "timestamp": datetime.datetime.now().isoformat()
        }
        self.warnings[user_id].append(warning_data)
        self.save_warnings()

        num_warnings = len(self.warnings[user_id])
        timeout_duration = 0
        reason_text = ""

        if num_warnings == 1:
            reason_text = "استخدام كلمة مسيئة للمرة الأولى."
        elif num_warnings == 2:
            reason_text = f"استخدام كلمة مسيئة للمرة الثانية. تحذير تلقائي."
        elif num_warnings >= 3:
            reason_text = f"استخدام كلمة مسيئة للمرة {num_warnings}. تايم آوت تلقائي."
            timeout_duration = 5

        await message.channel.send(f"⚠️ {message.author.mention}، تم حذف رسالتك لاحتوائها على كلمة غير لائقة.", delete_after=5)

        try:
            await message.author.send(
                f"⚠️ **{message.author.name}**، لقد تم حذف رسالتك في سيرفر **{message.guild.name}** لاحتوائها على كلمة غير لائقة.\n"
                f"هذا هو تحذيرك رقم **{num_warnings}**.\n"
                f"الرجاء عدم تكرار ذلك لتجنب العقوبات الصارمة مثل التايم آوت أو الطرد."
            )
        except discord.Forbidden:
            pass

        if timeout_duration > 0:
            try:
                await message.author.timeout(
                    datetime.timedelta(minutes=timeout_duration),
                    reason=reason_text
                )
            except discord.Forbidden:
                print(f"Failed to timeout user {message.author.name} due to missing permissions.")
            except Exception as e:
                print(f"An error occurred while trying to timeout {message.author.name}: {e}")

        log_channel = self.bot.get_channel(self.security_log_channel_id)
        if log_channel:
            embed = discord.Embed(
                title="🚨 سجل مخالفة تلقائية (سب/سبام)",
                description=f"**العضو:** {message.author.mention}\n**الرسالة:** `{message.content}`\n**الكلمة المخالفة:** `{word}`\n**عدد التحذيرات:** {num_warnings}\n**الإجراء:** {reason_text}",
                color=discord.Color.red() if timeout_duration > 0 else discord.Color.orange()
            )
            embed.set_footer(text=f"في القناة: {message.channel.name}")
            await log_channel.send(embed=embed)

    # --- المستمعون (Listeners) ---
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        # فحص الرسالة بحثاً عن سبام
        bucket = self.spam_control.get_bucket(message)
        retry_after = bucket.update_rate_limit()
        if retry_after:
            try:
                await message.channel.purge(limit=self.spam_limit, check=lambda m: m.author == message.author)
                
                timeout_duration = 5
                await message.author.timeout(
                    datetime.timedelta(minutes=timeout_duration),
                    reason="رسائل سبام تلقائية."
                )

                await message.channel.send(f"🚫 {message.author.mention}، تم إعطاؤك تايم آوت لمدة 5 دقائق بسبب إرسال سبام.", delete_after=10)

                log_channel = self.bot.get_channel(self.security_log_channel_id)
                if log_channel:
                    embed = discord.Embed(
                        title="🚨 سجل مخالفة تلقائية (سبام)",
                        description=f"**العضو:** {message.author.mention}\n**الإجراء:** تايم آوت لمدة {timeout_duration} دقائق.",
                        color=discord.Color.dark_red()
                    )
                    await log_channel.send(embed=embed)

                return
            
            except discord.Forbidden:
                print("Failed to timeout user or delete spam messages. Missing permissions.")
                
            except Exception as e:
                print(f"An error occurred while handling a spam message: {e}")
                
        # فحص الرسالة بحثاً عن كلمات مسيئة
        if self.bad_words:
            cleaned_message = self.clean_text(message.content)
            
            for word in self.bad_words:
                if word in cleaned_message:
                    await self._handle_profanity(message, word)
                    return

        # فحص الرسالة بحثاً عن روابط
        link_pattern = r"(https?://\S+)"
        if re.search(link_pattern, message.content):
            try:
                await message.delete()
                log_channel = self.bot.get_channel(self.security_log_channel_id)
                if log_channel:
                    embed = discord.Embed(
                        title="🚨 رسالة رابط تم حذفها",
                        description=f"**العضو:** {message.author.mention}\n**الرسالة:** `{message.content}`\n**القناة:** {message.channel.mention}",
                        color=discord.Color.blue()
                    )
                    await log_channel.send(embed=embed)
                
                await message.channel.send(f"⚠️ {message.author.mention}، لا يُسمح بإرسال الروابط في هذه القناة.", delete_after=5)
                return
            except discord.Forbidden:
                print(f"Failed to delete link message from {message.author.name} due to missing permissions.")
            except discord.NotFound:
                print(f"Link message from {message.author.name} was already deleted.")
            except Exception as e:
                print(f"An error occurred while handling a link message: {e}")
                            
        await self.bot.process_commands(message)
    
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if self.welcome_channel_id:
            welcome_channel = member.guild.get_channel(self.welcome_channel_id)
            if welcome_channel:
                await welcome_channel.send(f"أهلاً وسهلاً بك يا {member.mention} في سيرفرنا! نتمنى لك وقتاً ممتعاً.")
        
        if self.default_member_role_id:
            role = member.guild.get_role(self.default_member_role_id)
            if role:
                try:
                    await member.add_roles(role)
                    print(f"Gave {member.name} the role {role.name}")
                except discord.Forbidden:
                    print(f"Failed to give role {role.name} to {member.name}. Missing permissions.")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if self.farewell_channel_id:
            farewell_channel = member.guild.get_channel(self.farewell_channel_id)
            if farewell_channel:
                await farewell_channel.send(f"لقد غادرنا {member.name} للأسف. نتمنى له التوفيق.")

    # --- دالة قابلة للاستدعاء من API ---
    async def ban_member_from_api(self, member: discord.Member, reason: str = "لا يوجد سبب."):
        """يقوم بحظر عضو من خلال استدعاء من API."""
        try:
            # يجب التأكد من أن البوت لديه الصلاحيات اللازمة قبل الحظر
            guild = member.guild
            if not guild or not guild.me.guild_permissions.ban_members:
                return False

            await member.ban(reason=reason)
            
            log_channel = self.bot.get_channel(self.security_log_channel_id)
            if log_channel:
                embed = discord.Embed(
                    title="🚨 سجل حظر من API",
                    description=f"**العضو:** {member.mention}\n**السبب:** {reason}",
                    color=discord.Color.red()
                )
                await log_channel.send(embed=embed)
            return True
        except discord.Forbidden:
            print(f"Failed to ban member {member.name} from API due to missing permissions.")
            return False
        except Exception as e:
            print(f"An error occurred while banning from API: {e}")
            return False

    # --- أوامر الإدارة (Moderation Commands) ---
    mod_group = app_commands.Group(name="mod", description="أوامر الإدارة.")

    @mod_group.command(name="scan_profanity", description="مسح السيرفر للبحث عن رسائل مسيئة وحذفها.")
    @app_commands.describe(limit="عدد الرسائل المراد فحصها في كل قناة (بحد أقصى 5000). اتركها فارغة لفحص كل الرسائل.")
    @app_commands.check(is_admin_or_has_role)
    async def scan_profanity(self, interaction: discord.Interaction, limit: int = None):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        if limit is not None and limit > 5000:
            await interaction.followup.send("❌ الحد الأقصى للفحص هو 5000 رسالة لكل قناة لتجنب مشاكل الأداء.", ephemeral=True)
            return
        
        if not self.bad_words:
            await interaction.followup.send("⚠️ لا توجد كلمات مسيئة محددة في badwords.txt.", ephemeral=True)
            return

        found_count = 0
        for channel in interaction.guild.text_channels:
            try:
                async for message in channel.history(limit=limit):
                    if message.author.bot:
                        continue
                    
                    cleaned_content = self.clean_text(message.content)
                    for word in self.bad_words:
                        if word in cleaned_content:
                            await self._handle_profanity(message, word)
                            found_count += 1
                            break
            except discord.Forbidden:
                continue
            except Exception as e:
                print(f"Error scanning channel {channel.name}: {e}")
                continue
        
        await interaction.followup.send(f"✅ انتهى الفحص. تم العثور على {found_count} رسالة مخالفة ومعالجتها.", ephemeral=True)


    @mod_group.command(name="kick", description="لطرد عضو من السيرفر.")
    @app_commands.describe(member="العضو المراد طرده", reason="سبب الطرد")
    @app_commands.check(is_admin_or_has_role)
    async def kick_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "لا يوجد سبب."):
        await interaction.response.defer(thinking=True, ephemeral=True)
        try:
            await member.kick(reason=reason)
            await interaction.followup.send(f"✅ تم طرد {member.mention} بنجاح. السبب: {reason}", ephemeral=True)
            log_channel = self.bot.get_channel(self.security_log_channel_id)
            if log_channel:
                embed = discord.Embed(
                    title="🚨 سجل طرد عضو",
                    description=f"**العضو:** {member.mention}\n**المشرف:** {interaction.user.mention}\n**السبب:** {reason}",
                    color=discord.Color.orange()
                )
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحيات لطرد هذا العضو.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)

    @mod_group.command(name="ban", description="لحظر عضو من السيرفر.")
    @app_commands.describe(member="العضو المراد حظره", reason="سبب الحظر")
    @app_commands.check(is_admin_or_has_role)
    async def ban_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "لا يوجد سبب."):
        await interaction.response.defer(thinking=True, ephemeral=True)
        try:
            await member.ban(reason=reason)
            await interaction.followup.send(f"✅ تم حظر {member.mention} بنجاح. السبب: {reason}", ephemeral=True)
            log_channel = self.bot.get_channel(self.security_log_channel_id)
            if log_channel:
                embed = discord.Embed(
                    title="🚨 سجل حظر عضو",
                    description=f"**العضو:** {member.mention}\n**المشرف:** {interaction.user.mention}\n**السبب:** {reason}",
                    color=discord.Color.red()
                )
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحيات لحظر هذا العضو.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)

    @mod_group.command(name="unban", description="لفك الحظر عن عضو.")
    @app_commands.describe(user_id="معرف (ID) العضو", reason="سبب فك الحظر")
    @app_commands.check(is_admin_or_has_role)
    async def unban_member(self, interaction: discord.Interaction, user_id: str, reason: str = "لا يوجد سبب."):
        await interaction.response.defer(thinking=True, ephemeral=True)
        try:
            user = discord.Object(id=int(user_id))
            await interaction.guild.unban(user, reason=reason)
            await interaction.followup.send(f"✅ تم فك الحظر عن العضو الذي يملك ID: `{user_id}`. السبب: {reason}", ephemeral=True)
            log_channel = self.bot.get_channel(self.security_log_channel_id)
            if log_channel:
                embed = discord.Embed(
                    title="🚨 سجل فك حظر عضو",
                    description=f"**العضو:** <@{user_id}>\n**المشرف:** {interaction.user.mention}\n**السبب:** {reason}",
                    color=discord.Color.green()
                )
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحيات لفك الحظر.", ephemeral=True)
        except discord.NotFound:
            await interaction.followup.send("❌ لم يتم العثور على هذا العضو في قائمة المحظورين.", ephemeral=True)
        except ValueError:
            await interaction.followup.send("❌ معرف العضو (ID) غير صالح.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)

    @mod_group.command(name="warn", description="لتحذير عضو.")
    @app_commands.describe(member="العضو المراد تحذيره", reason="سبب التحذير")
    @app_commands.check(is_admin_or_has_role)
    async def warn_member(self, interaction: discord.Interaction, member: discord.Member, reason: str = "لا يوجد سبب."):
        await interaction.response.defer(thinking=True, ephemeral=True)
        user_id = str(member.id)
        if user_id not in self.warnings:
            self.warnings[user_id] = []
        
        warning_data = {
            "moderator_id": interaction.user.id,
            "reason": reason,
            "timestamp": datetime.datetime.now().isoformat()
        }
        self.warnings[user_id].append(warning_data)
        self.save_warnings()

        try:
            await member.send(f"⚠️ لقد تم تحذيرك في سيرفر **{interaction.guild.name}**. السبب: {reason}")
        except discord.Forbidden:
            pass
        
        await interaction.followup.send(f"✅ تم تحذير {member.mention}. لديه الآن {len(self.warnings[user_id])} تحذيرات.", ephemeral=True)
        
        log_channel = self.bot.get_channel(self.security_log_channel_id)
        if log_channel:
            embed = discord.Embed(
                title="⚠️ سجل تحذير عضو",
                description=f"**العضو:** {member.mention}\n**المشرف:** {interaction.user.mention}\n**السبب:** {reason}\n**عدد التحذيرات:** {len(self.warnings[user_id])}",
                color=discord.Color.yellow()
            )
            await log_channel.send(embed=embed)

    @mod_group.command(name="warnings", description="لعرض تحذيرات عضو معين.")
    @app_commands.describe(member="العضو المراد عرض تحذيراته")
    @app_commands.check(is_admin_or_has_role)
    async def view_warnings(self, interaction: discord.Interaction, member: discord.Member):
        user_id = str(member.id)
        if user_id not in self.warnings or not self.warnings[user_id]:
            return await interaction.response.send_message(f"✅ {member.mention} ليس لديه أي تحذيرات.", ephemeral=True)
        
        embed = discord.Embed(
            title=f"⚠️ تحذيرات {member.name}",
            description=f"لدى {member.mention} عدد {len(self.warnings[user_id])} تحذيرات.",
            color=discord.Color.yellow()
        )
        for i, warning in enumerate(self.warnings[user_id]):
            moderator = await self.bot.fetch_user(warning['moderator_id'])
            embed.add_field(
                name=f"تحذير #{i+1}",
                value=f"**السبب:** {warning['reason']}\n**بواسطة:** {moderator.mention}\n**التاريخ:** {warning['timestamp'][:10]}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @mod_group.command(name="clear", description="لمسح عدد معين من الرسائل.")
    @app_commands.describe(amount="عدد الرسائل المراد مسحها (بحد أقصى 100)")
    @app_commands.check(is_admin_or_has_role)
    async def clear_messages(self, interaction: discord.Interaction, amount: int):
        if amount > 100:
            return await interaction.response.send_message("❌ لا يمكن مسح أكثر من 100 رسالة في المرة الواحدة.", ephemeral=True)
        
        await interaction.response.defer(thinking=True, ephemeral=True)
        deleted_count = 0
        try:
            deleted_messages = await interaction.channel.purge(limit=amount + 1)
            deleted_count = len(deleted_messages) - 1
            await interaction.followup.send(f"✅ تم مسح {deleted_count} رسالة بنجاح.", ephemeral=False, delete_after=5)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحيات لمسح الرسائل.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)
        
        log_channel = self.bot.get_channel(self.security_log_channel_id)
        if log_channel:
            embed = discord.Embed(
                title="🚨 سجل مسح رسائل",
                description=f"**المشرف:** {interaction.user.mention}\n**القناة:** {interaction.channel.mention}\n**عدد الرسائل:** {deleted_count}",
                color=discord.Color.light_grey()
            )
            await log_channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Security(bot))