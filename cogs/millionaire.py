# cogs/millionaire.py
import discord
from discord.ext import commands
from discord import app_commands
import random
import json
import asyncio
from project_paths import DATA_DIR

# --- فئة View للعبة ---
class MillionaireView(discord.ui.View):
    def __init__(self, author: discord.Member, question_data: dict):
        super().__init__(timeout=60)
        self.author = author
        self.question_data = question_data
        self.correct_answer = self.question_data['answer']
        self.winner = None
        self.answered = False
        self.message = None
        
        self.options = self.question_data['options']
        random.shuffle(self.options)

        for option in self.options:
            button = discord.ui.Button(label=option, style=discord.ButtonStyle.secondary)
            button.callback = self.button_callback
            self.add_item(button)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("هذه اللعبة مخصصة لمن بدأها!", ephemeral=True)
            return False
        return True

    async def button_callback(self, interaction: discord.Interaction):
        if self.answered:
            await interaction.response.send_message("لقد أجبت بالفعل على هذا السؤال.", ephemeral=True)
            return

        self.answered = True
        user_answer = interaction.data['custom_id']
        
        if user_answer == self.correct_answer:
            self.winner = interaction.user
            await interaction.response.edit_message(content="🎉 إجابة صحيحة! لقد فزت!", view=None, embed=None)
            self.stop()
        else:
            await interaction.response.edit_message(content=f"❌ إجابة خاطئة. الإجابة الصحيحة كانت: **{self.correct_answer}**.", view=None, embed=None)
            self.stop()

    async def on_timeout(self):
        embed = discord.Embed(
            title="انتهت اللعبة!",
            description=f"انتهت مدة اللعبة. الإجابة الصحيحة كانت: **{self.correct_answer}**.",
            color=discord.Color.dark_grey()
        )
        for item in self.children:
            item.disabled = True
        if self.message:
            await self.message.edit(embed=embed, view=self)

# --- فئة Cog للعبة ---\
class MillionaireGame(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.questions = self.load_questions()

    def load_questions(self):
        try:
            with (DATA_DIR / "questions.json").open("r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            print("لم يتم العثور على ملف questions.json.")
            return []

    @app_commands.command(name="millionaire", description="ابدأ لعبة من سيربح المليون.")
    async def start_game(self, interaction: discord.Interaction):
        if not self.questions:
            return await interaction.response.send_message("لا توجد أسئلة متاحة للعب. يرجى إضافة أسئلة إلى ملف questions.json.")

        question_data = random.choice(self.questions)
        
        embed = discord.Embed(
            title="من سيربح المليون",
            description=f"**السؤال:** {question_data['question']}",
            color=discord.Color.gold()
        )
        embed.set_footer(text="أمامك 60 ثانية للإجابة!")
        
        view = MillionaireView(interaction.user, question_data)
        
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()

async def setup(bot):
    await bot.add_cog(MillionaireGame(bot))