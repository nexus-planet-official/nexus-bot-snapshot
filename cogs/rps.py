import discord
from discord.ext import commands
import random
import asyncio
from discord import app_commands

# --- فئة View للعبة حجر-ورقة-مقص ---
class RockPaperScissorsView(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=60)
        self.author = author
        self.choices = {"rock": "✊", "paper": "✋", "scissors": "✌️"}
        self.player_choice = None
        self.bot_choice = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # التأكد أن التفاعل جاء من المستخدم الذي بدأ اللعبة فقط
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("هذه اللعبة مخصصة لمن بدأها.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="حجر", style=discord.ButtonStyle.secondary, emoji="✊", custom_id="rock")
    async def rock_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.player_choice = "rock"
        self.bot_choice = random.choice(list(self.choices.keys()))
        await self.end_game(interaction)

    @discord.ui.button(label="ورقة", style=discord.ButtonStyle.secondary, emoji="✋", custom_id="paper")
    async def paper_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.player_choice = "paper"
        self.bot_choice = random.choice(list(self.choices.keys()))
        await self.end_game(interaction)
        
    @discord.ui.button(label="مقص", style=discord.ButtonStyle.secondary, emoji="✌️", custom_id="scissors")
    async def scissors_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.player_choice = "scissors"
        self.bot_choice = random.choice(list(self.choices.keys()))
        await self.end_game(interaction)

    async def end_game(self, interaction: discord.Interaction):
        if self.player_choice == self.bot_choice:
            result = "النتيجة: **تعادل!**"
        elif (self.player_choice == "rock" and self.bot_choice == "scissors") or \
             (self.player_choice == "paper" and self.bot_choice == "rock") or \
             (self.player_choice == "scissors" and self.bot_choice == "paper"):
            result = "النتيجة: **لقد فزت!**"
        else:
            result = "النتيجة: **لقد فاز البوت!**"

        embed = discord.Embed(
            title="حجر - ورقة - مقص",
            description=f"**اختيارك:** {self.choices[self.player_choice]}\n**اختيار البوت:** {self.choices[self.bot_choice]}\n\n{result}",
            color=discord.Color.blue()
        )
        
        await interaction.response.edit_message(embed=embed, view=None)
        self.stop()
        
    async def on_timeout(self):
        # رسالة عند انتهاء المدة
        if self.player_choice is None:
            embed = discord.Embed(
                title="حجر - ورقة - مقص",
                description="انتهت مدة اللعب. لم تقم باختيار أي شيء.",
                color=discord.Color.dark_grey()
            )
            try:
                await self.message.edit(embed=embed, view=None)
            except discord.NotFound:
                pass
        self.stop()

class RPS(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rps", description="العب حجر-ورقة-مقص ضد البوت")
    async def rps_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="حجر - ورقة - مقص",
            description="اضغط على الزر أدناه لاختيارك!",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, view=RockPaperScissorsView(interaction.user))

async def setup(bot):
    await bot.add_cog(RPS(bot))