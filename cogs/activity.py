import discord
from discord.ext import commands, tasks
from discord import app_commands
import sqlite3
from project_paths import DATA_DIR
import os
import datetime
import time

# نستورد دالة التحقق من صلاحيات المدير
from .security import is_admin_or_has_role

class ActivityTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = sqlite3.connect(DATA_DIR / "users.db")
        self.cursor = self.db.cursor()
        self.setup_database()
        self.voice_sessions = {}
        self._load_config()
        self.check_activity_loop.start()

    def _load_config(self):
        self.reward_role_id = int(os.getenv("ACTIVITY_REWARD_ROLE_ID", 0))
        self.req_messages = int(os.getenv("REQUIRED_MESSAGES_PER_WEEK", 150))
        self.req_voice_minutes = int(os.getenv("REQUIRED_VOICE_MINUTES_PER_WEEK", 300))
        self.inactivity_hours = int(os.getenv("INACTIVITY_PERIOD_HOURS", 48))
        self.guild_id = int(os.getenv("GUILD_ID", 0))

    def setup_database(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS weekly_activity (
                user_id INTEGER,
                guild_id INTEGER,
                messages_this_week INTEGER DEFAULT 0,
                voice_seconds_this_week INTEGER DEFAULT 0,
                activity_start_timestamp INTEGER DEFAULT 0,
                last_activity_timestamp INTEGER DEFAULT 0,
                has_reward_role INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, guild_id)
            )""")
        self.db.commit()

    def cog_unload(self):
        self.check_activity_loop.cancel()
        self.db.close()

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild: return
        user_id, guild_id = message.author.id, message.guild.id
        current_time = int(time.time())
        self.cursor.execute("INSERT OR IGNORE INTO weekly_activity (user_id, guild_id, activity_start_timestamp, last_activity_timestamp) VALUES (?, ?, ?, ?)", (user_id, guild_id, current_time, current_time))
        self.cursor.execute("UPDATE weekly_activity SET messages_this_week = messages_this_week + 1, last_activity_timestamp = ? WHERE user_id = ? AND guild_id = ?", (current_time, user_id, guild_id))
        self.db.commit()

    # --- هذا هو الكود المفقود الذي تم إضافته ---
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot: return
        user_id, guild_id = member.id, member.guild.id
        current_time = int(time.time())

        # العضو دخل قناة صوتية
        if not before.channel and after.channel:
            self.voice_sessions[user_id] = current_time
        
        # العضو خرج من قناة صوتية
        elif before.channel and not after.channel:
            if user_id in self.voice_sessions:
                duration_seconds = current_time - self.voice_sessions.pop(user_id)
                self.cursor.execute("INSERT OR IGNORE INTO weekly_activity (user_id, guild_id, activity_start_timestamp, last_activity_timestamp) VALUES (?, ?, ?, ?)", (user_id, guild_id, current_time, current_time))
                self.cursor.execute("UPDATE weekly_activity SET voice_seconds_this_week = voice_seconds_this_week + ?, last_activity_timestamp = ? WHERE user_id = ? AND guild_id = ?", (duration_seconds, current_time, user_id, guild_id))
                self.db.commit()
    
    @tasks.loop(hours=1)
    async def check_activity_loop(self):
        guild = self.bot.get_guild(self.guild_id)
        if not guild: return
        reward_role = guild.get_role(self.reward_role_id)
        if not reward_role: return

        current_time = int(time.time())
        one_week_seconds = 7 * 24 * 3600
        inactivity_seconds = self.inactivity_hours * 3600
        
        self.cursor.execute("SELECT * FROM weekly_activity WHERE guild_id = ?", (guild.id,))
        all_users_activity = self.cursor.fetchall()

        for user_data in all_users_activity:
            user_id, _, messages, voice_seconds, start_ts, last_ts, has_role = user_data
            
            member = guild.get_member(user_id)
            if not member: continue

            if not has_role:
                if current_time - start_ts >= one_week_seconds:
                    if messages >= self.req_messages and (voice_seconds / 60) >= self.req_voice_minutes:
                        try:
                            await member.add_roles(reward_role, reason="مكافأة النشاط الأسبوعي")
                            self.cursor.execute("UPDATE weekly_activity SET has_reward_role = 1, last_activity_timestamp = ? WHERE user_id = ? AND guild_id = ?", (current_time, user_id, guild.id))
                        except discord.Forbidden:
                            print(f"لا يمكن منح الرتبة لـ {member.name}")
                    
                    self.cursor.execute("UPDATE weekly_activity SET messages_this_week = 0, voice_seconds_this_week = 0, activity_start_timestamp = ? WHERE user_id = ? AND guild_id = ?", (current_time, user_id, guild.id))

            else:
                if current_time - last_ts > inactivity_seconds:
                    try:
                        await member.remove_roles(reward_role, reason="خمول بعد الحصول على رتبة النشاط")
                        self.cursor.execute("UPDATE weekly_activity SET messages_this_week = 0, voice_seconds_this_week = 0, activity_start_timestamp = ?, last_activity_timestamp = ?, has_reward_role = 0 WHERE user_id = ? AND guild_id = ?", (current_time, current_time, user_id, guild.id))
                        await member.send(f"مرحباً {member.name}، تم سحب رتبة النشاط منك بسبب انخفاض تفاعلك في سيرفر **{member.guild.name}**.")
                    except discord.Forbidden:
                        print(f"لا يمكن سحب الرتبة من {member.name}")

        self.db.commit()

    @check_activity_loop.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="activity", description="عرض حالة نشاطك الأسبوعي.")
    @app_commands.describe(member="العضو الذي تريد التحقق من نشاطه (اختياري).")
    async def activity(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        
        self.cursor.execute("SELECT messages_this_week, voice_seconds_this_week, activity_start_timestamp, has_reward_role FROM weekly_activity WHERE user_id = ? AND guild_id = ?", (member.id, interaction.guild.id))
        data = self.cursor.fetchone()

        if not data:
            return await interaction.response.send_message(embed=discord.Embed(description=f"لا يوجد سجل نشاط للعضو {member.mention}.", color=discord.Color.red()))
        
        messages, voice_seconds, start_ts, has_role = data
        voice_minutes = int(voice_seconds / 60)
        
        msg_progress = min(100, (messages / self.req_messages) * 100) if self.req_messages > 0 else 0
        voice_progress = min(100, (voice_minutes / self.req_voice_minutes) * 100) if self.req_voice_minutes > 0 else 0
        
        def create_progress_bar(progress):
            filled_blocks = int(round(progress / 10))
            empty_blocks = 10 - filled_blocks
            return "🟩" * filled_blocks + "🟥" * empty_blocks

        embed = discord.Embed(title=f"📊 سجل نشاط {member.display_name}", color=member.color)
        embed.set_thumbnail(url=member.display_avatar.url)

        embed.add_field(name="الرسائل هذا الأسبوع", value=f"💬 {messages} / {self.req_messages}\n{create_progress_bar(msg_progress)}", inline=False)
        embed.add_field(name="الدقائق الصوتية هذا الأسبوع", value=f"🎙️ {voice_minutes} / {self.req_voice_minutes}\n{create_progress_bar(voice_progress)}", inline=False)
        
        if has_role:
            embed.description = "🎉 **حالة الرتبة:** أنت تمتلك رتبة النشاط حاليًا! استمر في التفاعل للحفاظ عليها."
        else:
            time_left_seconds = (start_ts + (7 * 24 * 3600)) - int(time.time())
            if time_left_seconds > 0:
                days, rem = divmod(time_left_seconds, 86400)
                hours, rem = divmod(rem, 3600)
                minutes, _ = divmod(rem, 60)
                time_left_str = f"{int(days)} يوم, {int(hours)} ساعة, و {int(minutes)} دقيقة"
                embed.set_footer(text=f"⏳ الوقت المتبقي للتقييم: {time_left_str}")
            else:
                embed.set_footer(text="⏳ انتهى وقت التقييم، سيتم تحديث حالتك قريبًا.")
            
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(ActivityTracker(bot))