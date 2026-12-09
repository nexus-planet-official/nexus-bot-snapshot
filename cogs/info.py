# cogs/info.py
import discord
from discord.ext import commands
from discord import app_commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="serverinfo", description="يعرض معلومات مفصلة عن السيرفر الحالي.")
    async def server_info(self, interaction: discord.Interaction):
        server = interaction.guild
        
        bots_count = sum(1 for member in server.members if member.bot)
        humans_count = server.member_count - bots_count

        embed = discord.Embed(title=f"معلومات سيرفر 📜 {server.name}", color=server.owner.color)
        embed.set_thumbnail(url=server.icon.url)

        embed.add_field(name="👑 المالك", value=server.owner.mention, inline=True)
        embed.add_field(name="🆔 آيدي السيرفر", value=f"`{server.id}`", inline=True)
        embed.add_field(name="🗓️ تاريخ الإنشاء", value=f"<t:{int(server.created_at.timestamp())}:F>", inline=False)
        embed.add_field(name=f"👥 الأعضاء [{server.member_count}]", value=f"🧑 **{humans_count}** | 🤖 **{bots_count}**", inline=True)
        embed.add_field(name=f"ቻ القنوات [{len(server.channels)}]", value=f"**#️⃣ {len(server.text_channels)}** | **🔊 {len(server.voice_channels)}**", inline=True)
        embed.add_field(name=f"🎭 الرتب [{len(server.roles)}]", value="مفصلة أسفل القنوات", inline=False)
        
        embed.set_footer(text=f"تم طلب المعلومات بواسطة {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="يعرض معلومات عن مستخدم معين أو عنك.")
    @app_commands.describe(member="العضو الذي تريد عرض معلوماته.")
    async def user_info(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        
        roles = [role.mention for role in member.roles[1:]]
        roles.reverse()
        roles_str = " ".join(roles) if roles else "لا توجد رتب"

        embed = discord.Embed(title=f"معلومات المستخدم 👤 {member.name}", color=member.color)
        embed.set_thumbnail(url=member.display_avatar.url)

        embed.add_field(name="🆔 الآيدي", value=f"`{member.id}`", inline=True)
        embed.add_field(name="لقبه في السيرفر", value=member.nick or "لا يوجد", inline=True)
        embed.add_field(name="أعلى رتبة", value=member.top_role.mention, inline=True)
        embed.add_field(name="🗓️ انضم لديسكورد في", value=f"<t:{int(member.created_at.timestamp())}:D>", inline=True)
        embed.add_field(name="📥 انضم للسيرفر في", value=f"<t:{int(member.joined_at.timestamp())}:D>", inline=True)
        embed.add_field(name="الرتب", value=roles_str, inline=False)
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))