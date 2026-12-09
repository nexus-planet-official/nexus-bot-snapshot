# cogs/logging.py
import discord
from discord.ext import commands
import os
import datetime

class Logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # تأكد من إضافة معرفات القنوات في ملف .env
        self.member_log_id = int(os.getenv("MEMBER_LOG_CHANNEL_ID", 0))
        self.channel_log_id = int(os.getenv("CHANNEL_LOG_CHANNEL_ID", 0))
        self.role_log_id = int(os.getenv("ROLE_LOG_CHANNEL_ID", 0))
        self.message_log_id = int(os.getenv("MESSAGE_LOG_CHANNEL_ID", 0))

    async def _send_log(self, channel_id, embed):
        """دالة مساعدة لإرسال الرسائل إلى قناة السجلات المحددة."""
        if not channel_id:
            return
        channel = self.bot.get_channel(channel_id)
        if channel:
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                print(f"[PERM ERROR] Cannot send to log channel {channel_id}")

    # --- تسجيل أحداث الأعضاء ---
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        embed = discord.Embed(
            title="🎉 عضو جديد",
            description=f"**{member.mention}** انضم إلى السيرفر.",
            color=discord.Color.green(),
            timestamp=datetime.datetime.now()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"ID: {member.id}")
        await self._send_log(self.member_log_id, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        embed = discord.Embed(
            title="👋 عضو غادر",
            description=f"**{member.name}** غادر السيرفر.",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"ID: {member.id}")
        await self._send_log(self.member_log_id, embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        # تتبع تغيير الاسم المستعار (النيكنيم)
        if before.nick != after.nick:
            embed = discord.Embed(
                title="📝 تم تغيير الاسم المستعار",
                description=f"**العضو:** {after.mention}\n**الاسم القديم:** `{before.nick or before.name}`\n**الاسم الجديد:** `{after.nick or after.name}`",
                color=discord.Color.blue(),
                timestamp=datetime.datetime.now()
            )
            await self._send_log(self.member_log_id, embed)

        # تتبع تغيير الرتب
        if before.roles != after.roles:
            added_roles = [role for role in after.roles if role not in before.roles]
            removed_roles = [role for role in before.roles if role not in after.roles]

            if added_roles:
                role_mentions = [role.mention for role in added_roles]
                embed = discord.Embed(
                    title="➕ رتبة جديدة",
                    description=f"**العضو:** {after.mention}\n**الرتب المضافة:** {', '.join(role_mentions)}",
                    color=discord.Color.green(),
                    timestamp=datetime.datetime.now()
                )
                await self._send_log(self.member_log_id, embed)

            if removed_roles:
                role_mentions = [role.mention for role in removed_roles]
                embed = discord.Embed(
                    title="➖ تم إزالة رتبة",
                    description=f"**العضو:** {after.mention}\n**الرتب المزالة:** {', '.join(role_mentions)}",
                    color=discord.Color.red(),
                    timestamp=datetime.datetime.now()
                )
                await self._send_log(self.member_log_id, embed)

        # تتبع حالة التوقيت (Timeout)
        if before.timed_out_until != after.timed_out_until:
            if after.timed_out_until:
                embed = discord.Embed(
                    title="🔇 تم إسكات العضو",
                    description=f"**العضو:** {after.mention}\n**المدة:** <t:{int(after.timed_out_until.timestamp())}:R>",
                    color=discord.Color.dark_orange(),
                    timestamp=datetime.datetime.now()
                )
                await self._send_log(self.member_log_id, embed)
            else:
                embed = discord.Embed(
                    title="🔊 تم فك إسكات العضو",
                    description=f"**العضو:** {after.mention}",
                    color=discord.Color.green(),
                    timestamp=datetime.datetime.now()
                )
                await self._send_log(self.member_log_id, embed)

    # --- تسجيل أحداث القنوات ---
    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        embed = discord.Embed(
            title="🆕 تم إنشاء قناة",
            description=f"**القناة:** {channel.mention}\n**النوع:** {channel.type.name}",
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(self.channel_log_id, embed)
    
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        embed = discord.Embed(
            title="🗑️ تم حذف قناة",
            description=f"**القناة:** `{channel.name}`\n**النوع:** {channel.type.name}",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(self.channel_log_id, embed)

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        # يمكن إضافة المزيد من التفاصيل هنا إذا لزم الأمر
        if before.name != after.name:
            embed = discord.Embed(
                title="📝 تم تعديل قناة",
                description=f"**القناة:** {after.mention}\n**الاسم القديم:** `{before.name}`\n**الاسم الجديد:** `{after.name}`",
                color=discord.Color.orange(),
                timestamp=datetime.datetime.now()
            )
            await self._send_log(self.channel_log_id, embed)

    # --- تسجيل أحداث الرتب ---
    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        embed = discord.Embed(
            title="🆕 تم إنشاء رتبة",
            description=f"**الرتبة:** {role.mention}",
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(self.role_log_id, embed)
    
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        embed = discord.Embed(
            title="🗑️ تم حذف رتبة",
            description=f"**الرتبة:** `{role.name}`",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(self.role_log_id, embed)

    @commands.Cog.listener()
    async def on_guild_role_update(self, before, after):
        # يمكن إضافة المزيد من التفاصيل هنا
        if before.name != after.name:
            embed = discord.Embed(
                title="📝 تم تعديل رتبة",
                description=f"**الرتبة:** {after.mention}\n**الاسم القديم:** `{before.name}`\n**الاسم الجديد:** `{after.name}`",
                color=discord.Color.orange(),
                timestamp=datetime.datetime.now()
            )
            await self._send_log(self.role_log_id, embed)

    # --- تسجيل أحداث الرسائل ---
    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot:
            return

        embed = discord.Embed(
            title="🗑️ تم حذف رسالة",
            description=f"**المؤلف:** {message.author.mention}\n**القناة:** {message.channel.mention}\n\n**المحتوى:**\n{message.content}",
            color=discord.Color.dark_grey(),
            timestamp=datetime.datetime.now()
        )
        await self._send_log(self.message_log_id, embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot or before.content == after.content:
            return
            
        embed = discord.Embed(
            title="📝 تم تعديل رسالة",
            description=f"**المؤلف:** {after.author.mention}\n**القناة:** {after.channel.mention}",
            color=discord.Color.light_grey(),
            timestamp=datetime.datetime.now()
        )
        embed.add_field(name="المحتوى القديم", value=before.content, inline=False)
        embed.add_field(name="المحتوى الجديد", value=after.content, inline=False)
        
        await self._send_log(self.message_log_id, embed)
        
async def setup(bot):
    await bot.add_cog(Logging(bot))