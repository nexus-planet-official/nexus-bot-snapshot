import discord
from discord.ext import commands
import os

class RoleNotifier(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # تحميل الإعدادات عند بدء التشغيل
        self._load_config()

    def _load_config(self):
        self.log_channel_id = int(os.getenv("ROLE_LOG_CHANNEL_ID", 0))
        ignored_ids_str = os.getenv("IGNORED_ROLE_IDS", "")
        # تحويل قائمة الآيديهات من نص إلى مجموعة (set) لسهولة البحث
        self.ignored_role_ids = {int(rid.strip()) for rid in ignored_ids_str.split(',')} if ignored_ids_str else set()

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        # إذا لم تتغير الرتب، نتوقف هنا
        if before.roles == after.roles:
            return

        # استخدام المجموعات (sets) للعثور على الرتب المضافة والمزالة بكفاءة
        before_roles_set = set(before.roles)
        after_roles_set = set(after.roles)

        # الرتب التي تم إضافتها
        added_roles = after_roles_set - before_roles_set
        # الرتب التي تم إزالتها
        removed_roles = before_roles_set - after_roles_set

        log_channel = self.bot.get_channel(self.log_channel_id)

        # التعامل مع الرتب المضافة
        for role in added_roles:
            if role.id in self.ignored_role_ids:
                continue # تجاهل هذه الرتبة

            # 1. إرسال رسالة خاصة للتهنئة
            try:
                dm_embed = discord.Embed(
                    title="🎉 تهانينا!",
                    description=f"لقد حصلت على رتبة **{role.name}** في سيرفر **{after.guild.name}**.",
                    color=discord.Color.green()
                )
                if after.guild.icon:
                    dm_embed.set_thumbnail(url=after.guild.icon.url)
                await after.send(embed=dm_embed)
            except discord.Forbidden:
                pass # المستخدم أغلق رسائله الخاصة

            # 2. إرسال إشعار في القناة العامة
            if log_channel:
                public_embed = discord.Embed(
                    description=f"✅ **{after.mention} حصل على رتبة {role.mention}**",
                    color=discord.Color.green()
                )
                public_embed.set_author(name=f"{after.display_name}", icon_url=after.display_avatar.url)
                await log_channel.send(embed=public_embed)

        # التعامل مع الرتب المزالة
        for role in removed_roles:
            if role.id in self.ignored_role_ids:
                continue # تجاهل هذه الرتبة

            # 1. إرسال رسالة خاصة للإعلام
            try:
                dm_embed = discord.Embed(
                    title="📝 إشعار تغيير رتبة",
                    description=f"تمت إزالة رتبة **{role.name}** منك في سيرفر **{after.guild.name}**.",
                    color=discord.Color.orange()
                )
                if after.guild.icon:
                    dm_embed.set_thumbnail(url=after.guild.icon.url)
                await after.send(embed=dm_embed)
            except discord.Forbidden:
                pass

            # 2. إرسال إشعار في القناة العامة
            if log_channel:
                public_embed = discord.Embed(
                    description=f"❌ **تمت إزالة رتبة {role.mention} من {after.mention}**",
                    color=discord.Color.orange()
                )
                public_embed.set_author(name=f"{after.display_name}", icon_url=after.display_avatar.url)
                await log_channel.send(embed=public_embed)

async def setup(bot):
    await bot.add_cog(RoleNotifier(bot))