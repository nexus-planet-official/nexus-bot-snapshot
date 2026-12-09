import discord
from discord.ext import commands
from discord import app_commands
import speech_recognition as sr
import asyncio
from io import BytesIO

# --- قائمة الكلمات المحظورة ---
SWEAR_WORDS = [
    "كلمة محظورة1", "كلمة محظورة2", "فاحشة", "فاسق", "بذيء",
    "fuck", "shit", "bitch", "asshole", "damn", "كس اختك", "ابن كلب", "متخلف", "منحرف"
]

class VoiceSecurity(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.r = sr.Recognizer()
        self.monitored_channels = {}  # لتخزين القنوات التي تتم مراقبتها
        print("VoiceSecurity cog is ready.")

    def cog_unload(self):
        # يوقف المراقبة عند إيقاف الكوج
        for task in self.monitored_channels.values():
            if not task.done():
                task.cancel()
        self.monitored_channels.clear()

    async def _handle_voice_data(self, user: discord.Member, audio_bytes: bytes):
        """
        دالة لمعالجة بيانات الصوت من عضو معين.
        """
        # إذا كان العضو هو البوت نفسه، تجاهل الصوت
        if user.id == self.bot.user.id:
            return

        try:
            # تحويل البيانات إلى تنسيق مناسب للمكتبة
            audio_data = sr.AudioData(audio_bytes, 48000, 2)
            
            # محاولة التعرف على الكلام (يمكنك إضافة لغات أخرى)
            text = self.r.recognize_google(audio_data, language="ar-SA")
            if not text:
                text = self.r.recognize_google(audio_data, language="en-US")
            
            print(f"Recognized from {user.display_name}: {text}")

            # التحقق من الكلمات المحظورة
            for word in SWEAR_WORDS:
                if word.lower() in text.lower():
                    print(f"Foul language detected! User: {user.display_name}")
                    
                    # اتخاذ الإجراء (الطرد)
                    await user.move_to(None)
                    
                    # إرسال رسالة تحذير عامة
                    channel_id = self.monitored_channels[user.guild.id].channel_id
                    channel = user.guild.get_channel(channel_id)
                    if channel:
                        await channel.send(f"⚠️ **{user.display_name}** تم طردك من القناة الصوتية بسبب استخدام لغة غير لائقة.")
                    return
        
        except sr.UnknownValueError:
            pass  # تجاهل إذا لم يتم التعرف على الكلام
        except sr.RequestError as e:
            print(f"Could not request results from Google Speech Recognition service; {e}")
        except Exception as e:
            print(f"An unexpected error occurred during speech processing: {e}")

    # --- مجموعة الأوامر الخاصة بالأمان الصوتي ---
    voice_security_group = app_commands.Group(name="voice_security", description="أوامر لإدارة أمان القنوات الصوتية.")

    @voice_security_group.command(name="monitor", description="يبدأ بمراقبة قناة صوتية محددة.")
    @app_commands.describe(channel="القناة الصوتية التي تريد مراقبتها.")
    async def monitor(self, interaction: discord.Interaction, channel: discord.VoiceChannel):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        # إذا كان البوت يراقب قناة أخرى بالفعل، أوقف المراقبة أولاً
        if interaction.guild_id in self.monitored_channels:
            if not self.monitored_channels[interaction.guild_id].done():
                self.monitored_channels[interaction.guild_id].cancel()
            del self.monitored_channels[interaction.guild_id]

        # الانضمام إلى القناة أولاً
        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)
        if voice_client and voice_client.is_connected():
            await voice_client.move_to(channel)
        else:
            await channel.connect()

        # الحصول على VoiceClient بعد الانضمام
        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)
        if not voice_client:
            await interaction.followup.send("❌ فشل في الاتصال بالقناة الصوتية.", ephemeral=True)
            return

        # بدء الاستماع إلى الأصوات في الخلفية
        task = voice_client.listen_in_background(self._handle_voice_data)
        self.monitored_channels[interaction.guild_id] = task
        self.monitored_channels[interaction.guild_id].channel_id = channel.id

        await interaction.followup.send(f"✅ بدأت مراقبة القناة الصوتية **{channel.name}**.", ephemeral=True)

    @voice_security_group.command(name="stop", description="يوقف مراقبة قناة صوتية.")
    async def stop(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        if interaction.guild_id not in self.monitored_channels:
            await interaction.followup.send("⚠️ لا توجد قناة يتم مراقبتها في هذا السيرفر.", ephemeral=True)
            return

        if not self.monitored_channels[interaction.guild_id].done():
            self.monitored_channels[interaction.guild_id].cancel()
        del self.monitored_channels[interaction.guild_id]

        # مغادرة القناة الصوتية
        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)
        if voice_client and voice_client.is_connected():
            await voice_client.disconnect()
        
        await interaction.followup.send("✅ تم إيقاف المراقبة.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(VoiceSecurity(bot))