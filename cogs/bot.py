import discord
from discord.ext import commands, tasks
from discord import app_commands
import datetime
from typing import Literal

class Status(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = datetime.datetime.now()
        
        # قائمة بالحالات التي سيتنقل بينها البوت تلقائياً
        self.bot_statuses = [
            {"type": discord.ActivityType.playing, "name": "Minecraft"},
            {"type": discord.ActivityType.watching, "name": "أعضاء السيرفر"},
            {"type": discord.ActivityType.listening, "name": "القرآن الكريم"},
            {"type": discord.ActivityType.watching, "name": "لجميع التذاكر"},
        ]
        self.current_status_index = 0
        self.status_changer.start()

    def cog_unload(self):
        self.status_changer.cancel()

    @tasks.loop(seconds=60)
    async def status_changer(self):
        try:
            status = self.bot_statuses[self.current_status_index]
            activity = discord.Activity(type=status["type"], name=status["name"])
            await self.bot.change_presence(activity=activity)
            
            self.current_status_index = (self.current_status_index + 1) % len(self.bot_statuses)
        except Exception as e:
            print(f"An error occurred in status_changer: {e}")

    # إنشاء مجموعة أوامر باسم /status
    status_group = app_commands.Group(name="status", description="أوامر التحكم في حالة البوت.")

    @status_group.command(name="set", description="يغير حالة البوت يدوياً.")
    @app_commands.describe(
        name="النص الذي تريده للحالة.",
        activity_type="نوع النشاط."
    )
    @app_commands.default_permissions(administrator=True)
    async def set_status(
        self, 
        interaction: discord.Interaction, 
        name: str, 
        activity_type: Literal['playing', 'streaming', 'watching', 'listening']
    ):
        activity_map = {
            'playing': discord.ActivityType.playing,
            'streaming': discord.ActivityType.streaming,
            'watching': discord.ActivityType.watching,
            'listening': discord.ActivityType.listening
        }

        # إيقاف التغيير التلقائي للحالة
        if self.status_changer.is_running():
            self.status_changer.cancel()
            
        activity = discord.Activity(type=activity_map[activity_type], name=name)
        await self.bot.change_presence(activity=activity)
        await interaction.response.send_message(f"✅ تم تغيير الحالة بنجاح إلى `{activity_type.capitalize()}: {name}`.", ephemeral=True)

    @status_group.command(name="automatic", description="يعيد تشغيل نظام تغيير الحالة التلقائي.")
    @app_commands.default_permissions(administrator=True)
    async def automatic_status(self, interaction: discord.Interaction):
        if not self.status_changer.is_running():
            self.status_changer.start()
            await interaction.response.send_message("✅ تم إعادة تشغيل نظام تغيير الحالة التلقائي.", ephemeral=True)
        else:
            await interaction.response.send_message("⚠️ نظام تغيير الحالة التلقائي يعمل بالفعل.", ephemeral=True)

    @status_group.command(name="uptime", description="يعرض وقت تشغيل البوت.")
    async def uptime_slash(self, interaction: discord.Interaction):
        current_time = datetime.datetime.now()
        uptime_delta = current_time - self.start_time
        
        days = uptime_delta.days
        hours, remainder = divmod(uptime_delta.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        uptime_string = []
        if days:
            uptime_string.append(f"{days} يوم")
        if hours:
            uptime_string.append(f"{hours} ساعة")
        if minutes:
            uptime_string.append(f"{minutes} دقيقة")
        if seconds:
            uptime_string.append(f"{seconds} ثانية")

        if not uptime_string:
            response = "البوت بدأ للتو."
        else:
            response = "البوت يعمل منذ: " + ", ".join(uptime_string) + "."
        
        await interaction.response.send_message(response)


async def setup(bot):
    await bot.add_cog(Status(bot))