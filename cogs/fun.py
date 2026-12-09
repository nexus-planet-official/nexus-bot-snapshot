# cogs/fun.py
import discord
from discord.ext import commands
from discord import app_commands
import random
import aiohttp
from .security import is_admin_or_has_role

class Fun(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="avatar", description="يعرض الصورة الرمزية لعضو.")
    @app_commands.describe(member="العضو الذي تريد عرض صورته الرمزية.")
    async def avatar(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        embed = discord.Embed(title=f"صورة {member.name}", color=member.color)
        embed.set_image(url=member.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="cfun", description="يقوم برمي عملة معدنية (للمرح فقط).")
    async def cfun(self, interaction: discord.Interaction):
        result = random.choice(["👑 وجه", "✍️ كتابة"])
        await interaction.response.send_message(f"النتيجة: **{result}**!")

    @app_commands.command(name="say", description="يجعل البوت يردد رسالتك.")
    @app_commands.describe(message="الرسالة التي تريد أن يرددها البوت.")
    @app_commands.check(is_admin_or_has_role)
    async def say(self, interaction: discord.Interaction, message: str):
        if "@everyone" in message or "@here" in message:
            return await interaction.response.send_message("لا يمكنك استخدام المنشن العام!", ephemeral=True)
        
        await interaction.response.send_message(message)
    
    @app_commands.command(name="meme", description="يعرض ميم عشوائي.")
    async def meme(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        async with aiohttp.ClientSession() as session:
            async with session.get("https://meme-api.com/gimme") as response:
                if response.status == 200:
                    data = await response.json()
                    embed = discord.Embed(title=data['title'], url=data['postLink'], color=0xFF5733)
                    embed.set_image(url=data['url'])
                    embed.set_footer(text=f"من r/{data['subreddit']}")
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send("عذرًا، لم أتمكن من جلب ميم في الوقت الحالي. حاول مرة أخرى لاحقًا.")

async def setup(bot):
    await bot.add_cog(Fun(bot))