import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from typing import List

# --- فئة View للعبة X-O ---
class TicTacToeView(discord.ui.View):
    def __init__(self, player1: discord.Member, player2: discord.Member):
        super().__init__(timeout=180)
        self.board = [None] * 9  # لوحة اللعبة (9 خانات)
        self.current_player = player1
        self.players = {player1: "X", player2: "O"}
        self.opponent = player2
        self.winner = None
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # التأكد أن اللاعب الصحيح هو من يضغط على الزر
        if interaction.user != self.current_player:
            await interaction.response.send_message("انتظر دورك!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=0)
    async def button0(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 0)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=0)
    async def button1(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 1)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=0)
    async def button2(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 2)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=1)
    async def button3(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 3)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=1)
    async def button4(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 4)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=1)
    async def button5(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 5)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=2)
    async def button6(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 6)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=2)
    async def button7(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 7)
    @discord.ui.button(label="-", style=discord.ButtonStyle.secondary, row=2)
    async def button8(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_turn(interaction, button, 8)
        
    def check_winner(self):
        # مجموعات الفوز الممكنة
        win_conditions = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),  # صفوف
            (0, 3, 6), (1, 4, 7), (2, 5, 8),  # أعمدة
            (0, 4, 8), (2, 4, 6)             # أقطار
        ]
        
        for condition in win_conditions:
            if self.board[condition[0]] == self.board[condition[1]] == self.board[condition[2]] and self.board[condition[0]] is not None:
                self.winner = self.current_player
                return True
        return False
        
    def check_draw(self):
        return None not in self.board
        
    async def handle_turn(self, interaction: discord.Interaction, button: discord.ui.Button, index: int):
        if self.board[index] is not None:
            return await interaction.response.send_message("هذا المربع مشغول!", ephemeral=True)
            
        player_mark = self.players[self.current_player]
        self.board[index] = player_mark
        button.label = player_mark
        button.style = discord.ButtonStyle.green if player_mark == "X" else discord.ButtonStyle.blurple
        button.disabled = True
        
        if self.check_winner():
            result_text = f"مبروك! **{self.winner.mention}** فاز!"
            self.disable_all_buttons()
            color = discord.Color.green()
            self.stop()
        elif self.check_draw():
            result_text = "انتهت اللعبة بالتعادل!"
            self.disable_all_buttons()
            color = discord.Color.gold()
            self.stop()
        else:
            self.current_player, self.opponent = self.opponent, self.current_player
            result_text = f"الدور الآن على **{self.current_player.mention}**!"
            color = discord.Color.blue()

        embed = discord.Embed(
            title="🎮 لعبة X-O",
            description=result_text,
            color=color
        )
        await interaction.response.edit_message(embed=embed, view=self)

    def disable_all_buttons(self):
        for item in self.children:
            item.disabled = True
            
    async def on_timeout(self):
        # رسالة عند انتهاء المدة
        result_text = "انتهت مدة اللعبة. لم يقم أحد باللعب."
        for item in self.children:
            item.disabled = True
            
        embed = discord.Embed(
            title="🎮 لعبة X-O",
            description=result_text,
            color=discord.Color.dark_grey()
        )
        
        if self.message:
            await self.message.edit(embed=embed, view=self)
        self.stop()

# --- فئة Cog للعبة X-O ---
class TicTacToe(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tictactoe", description="ابدأ لعبة X-O ضد عضو آخر.")
    @app_commands.describe(member="العضو الذي تريد اللعب ضده.")
    async def tictactoe_command(self, interaction: discord.Interaction, member: discord.Member):
        if member.bot or member == interaction.user:
            return await interaction.response.send_message("لا يمكنك اللعب ضد بوت أو ضد نفسك!", ephemeral=True)
        
        embed = discord.Embed(
            title="🎮 لعبة X-O",
            description=f"**{interaction.user.mention}** دعا **{member.mention}** للعب!\n\n**{interaction.user.mention}** هو `X`، و**{member.mention}** هو `O`.\n\n الدور الآن على **{interaction.user.mention}**!",
            color=discord.Color.blue()
        )
        view = TicTacToeView(interaction.user, member)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()

async def setup(bot):
    await bot.add_cog(TicTacToe(bot))