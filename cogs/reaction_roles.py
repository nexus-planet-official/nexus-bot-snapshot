import discord
from discord.ext import commands
import os
from discord import app_commands
from .security import is_admin_or_has_role

class ReactionRoles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reaction_roles_data = {
            '🎮': 'اسم رتبة الألعاب', # استبدل "اسم رتبة الألعاب" بالاسم الدقيق للرتبة
            '📰': 'اسم رتبة الأخبار', # استبدل "اسم رتبة الأخبار" بالاسم الدقيق للرتبة
            # أضف المزيد من الإيموجيات وأسماء الرتب هنا
        }

    @app_commands.command(name="setup_reactions", description="يقوم بإنشاء رسالة الرتب التفاعلية.")
    @app_commands.guild_only() # هذا الأمر يعمل فقط داخل السيرفر
    @app_commands.check(is_admin_or_has_role)
    async def setup_reactions(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="اختر رتبك التفاعلية!",
            description="اضغط على التفاعل (الريأكشن) المناسب للحصول على الرتبة التي تريدها أو إزالتها.",
            color=discord.Color.blue()
        )
        
        roles_description = ""
        for emoji, role_name in self.reaction_roles_data.items():
            roles_description += f"{emoji} - للحصول على رتبة **{role_name}**\n"
        
        embed.add_field(name="الرتب المتاحة", value=roles_description, inline=False)
        
        await interaction.response.send_message(embed=embed)
        # تأكيد أننا نرسل نفس الرسالة التي تم إرسالها للتو
        msg = await interaction.original_response()
        
        for emoji in self.reaction_roles_data.keys():
            await msg.add_reaction(emoji)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return

        message_id = int(os.getenv("REACTION_ROLE_MESSAGE_ID", 0))
        
        # نتأكد من أن التفاعل على الرسالة الصحيحة
        if payload.message_id == message_id:
            emoji = str(payload.emoji)
            if emoji in self.reaction_roles_data:
                role_name = self.reaction_roles_data[emoji]
                guild = self.bot.get_guild(payload.guild_id)
                role = discord.utils.get(guild.roles, name=role_name)
                member = guild.get_member(payload.user_id)
                
                if role and member:
                    await member.add_roles(role, reason="Reaction Role")

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return

        message_id = int(os.getenv("REACTION_ROLE_MESSAGE_ID", 0))
        
        if payload.message_id == message_id:
            emoji = str(payload.emoji)
            if emoji in self.reaction_roles_data:
                role_name = self.reaction_roles_data[emoji]
                guild = self.bot.get_guild(payload.guild_id)
                role = discord.utils.get(guild.roles, name=role_name)
                member = guild.get_member(payload.user_id)
                
                if role and member:
                    await member.remove_roles(role, reason="Reaction Role")
                    
async def setup(bot):
    await bot.add_cog(ReactionRoles(bot))