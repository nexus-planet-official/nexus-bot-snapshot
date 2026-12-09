# cogs/leveling.py
import discord
from discord.ext import commands
from discord import app_commands
import sqlite3
from project_paths import DATA_DIR
import os
import random
import datetime

class Leveling(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = sqlite3.connect(DATA_DIR / "users.db")
        self.cursor = self.db.cursor()
        self.setup_database()
        self.level_up_channel_id = int(os.getenv("LEVEL_UP_CHANNEL_ID", 0))
        self.user_cooldowns = {}

    def setup_database(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER, guild_id INTEGER, xp INTEGER DEFAULT 0, level INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, guild_id)
            )''')
        self.db.commit()

    def cog_unload(self):
        self.db.close()

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        user_id, guild_id = message.author.id, message.guild.id
        current_time = datetime.datetime.now().timestamp()
        
        last_message_time = self.user_cooldowns.get((guild_id, user_id), 0)
        if current_time - last_message_time < 60:
            return
        
        self.user_cooldowns[(guild_id, user_id)] = current_time
        
        self.cursor.execute("INSERT OR IGNORE INTO users (user_id, guild_id) VALUES (?, ?)", (user_id, guild_id))
        xp_to_add = random.randint(15, 25)
        self.cursor.execute("UPDATE users SET xp = xp + ? WHERE user_id = ? AND guild_id = ?", (xp_to_add, user_id, guild_id))
        
        self.cursor.execute("SELECT xp, level FROM users WHERE user_id = ? AND guild_id = ?", (user_id, guild_id))
        xp, level = self.cursor.fetchone()
        next_level_xp = int(5 * (level ** 2) + 50 * level + 100)
        
        self.db.commit()
        
        if xp >= next_level_xp:
            new_level = level + 1
            xp_over = xp - next_level_xp
            self.cursor.execute("UPDATE users SET level = ?, xp = ? WHERE user_id = ? AND guild_id = ?", (new_level, xp_over, user_id, guild_id))
            self.db.commit()

            channel = self.bot.get_channel(self.level_up_channel_id)
            if channel:
                await channel.send(f"🎉 تهانينا {message.author.mention}! لقد وصلت إلى المستوى **{new_level}**!")
    
    @app_commands.command(name="level", description="يعرض مستواك أو مستوى عضو آخر.")
    @app_commands.describe(member="العضو الذي تريد عرض مستواه.")
    async def level(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        user_data = self.cursor.execute("SELECT xp, level FROM users WHERE user_id = ? AND guild_id = ?", (member.id, interaction.guild.id)).fetchone()
        
        if not user_data:
            return await interaction.response.send_message("❌ لم يتم العثور على بيانات لهذا العضو.", ephemeral=True)
            
        xp, level = user_data
        next_level_xp = int(5 * (level ** 2) + 50 * level + 100)
        
        progress = (xp / next_level_xp) * 10
        progress_bar = "█" * int(progress) + "░" * (10 - int(progress))
        
        embed = discord.Embed(
            title=f"🏆 مستوى {member.display_name}",
            color=member.color
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="المستوى الحالي", value=f"**{level}**", inline=True)
        embed.add_field(name="النقاط (XP)", value=f"**{xp} / {next_level_xp}**", inline=True)
        embed.add_field(name="التقدم", value=f"```[{progress_bar}]```", inline=False)
        
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="leaderboard", description="يعرض قائمة بأعلى 10 مستخدمين حسب المستوى.")
    async def leaderboard(self, interaction: discord.Interaction):
        self.cursor.execute("SELECT user_id, xp, level FROM users WHERE guild_id = ? ORDER BY level DESC, xp DESC LIMIT 10", (interaction.guild.id,))
        top_users = self.cursor.fetchall()
        
        if not top_users:
            return await interaction.response.send_message("❌ لا توجد بيانات في قائمة المتصدرين حتى الآن.", ephemeral=True)
            
        leaderboard_str = ""
        for i, user_data in enumerate(top_users):
            user_id, xp, level = user_data
            member = interaction.guild.get_member(user_id)
            if member:
                leaderboard_str += f"**{i+1}.** {member.mention} - المستوى **{level}**\n"
            
        embed = discord.Embed(
            title="👑 قائمة المتصدرين",
            description=leaderboard_str,
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Leveling(bot))