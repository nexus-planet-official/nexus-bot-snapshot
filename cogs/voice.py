import discord
from discord.ext import commands
from discord import app_commands
from .security import is_admin_or_has_role
import asyncio

class Voice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # متغير لتخزين معرف القناة الصوتية الدائمة
        self.permanent_channel_id = None
        print("Voice cog is ready.")

    def cog_unload(self):
        # يضمن مغادرة البوت لجميع القنوات الصوتية عند إعادة تحميل الكوج
        for vc in self.bot.voice_clients:
            asyncio.run_coroutine_threadsafe(vc.disconnect(), self.bot.loop)

    # --- مستمع الأحداث لتتبع حالة البوت ---
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        # التحقق مما إذا كان التحديث يخص البوت نفسه
        if member.id != self.bot.user.id:
            return

        # التحقق مما إذا كان البوت قد غادر القناة
        if before.channel and not after.channel:
            # التحقق مما إذا كانت القناة الدائمة محددة
            if self.permanent_channel_id:
                # محاولة الانضمام مرة أخرى
                print("Bot disconnected from voice. Attempting to rejoin permanent channel...")
                
                # تأخير بسيط قبل المحاولة لتجنب الأخطاء
                await asyncio.sleep(5)
                
                channel = self.bot.get_channel(self.permanent_channel_id)
                if channel:
                    try:
                        await channel.connect()
                        print(f"Successfully rejoined permanent channel: {channel.name}")
                    except Exception as e:
                        print(f"Failed to rejoin permanent channel: {e}")

    # --- مجموعة أوامر جديدة باسم /voice ---
    voice_group = app_commands.Group(name="voice", description="أوامر للتحكم بالاتصال الصوتي.")

    @voice_group.command(name="join", description="يجعل البوت ينضم إلى قناة صوتية محددة أو قناتك الحالية.")
    @app_commands.describe(channel="القناة الصوتية التي تريد الانضمام إليها (اختياري).")
    async def join_command(self, interaction: discord.Interaction, channel: discord.VoiceChannel = None):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        # إذا لم يتم تحديد قناة، انضم إلى قناة المستخدم
        if channel is None:
            if not interaction.user.voice or not interaction.user.voice.channel:
                await interaction.followup.send("❌ يرجى تحديد قناة صوتية أو الانضمام إلى واحدة لأستطيع الانضمام.", ephemeral=True)
                return
            channel = interaction.user.voice.channel

        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)

        try:
            if voice_client and voice_client.is_connected():
                await voice_client.move_to(channel)
                await interaction.followup.send(f"✅ انتقلت إلى القناة الصوتية: **{channel.name}**", ephemeral=True)
            else:
                await channel.connect()
                await interaction.followup.send(f"✅ انضممت إلى القناة الصوتية: **{channel.name}**", ephemeral=True)
        except discord.errors.ClientException as e:
            await interaction.followup.send(f"❌ حدث خطأ: أنا متصل بالفعل بقناة أخرى في هذا السيرفر.", ephemeral=True)
        except discord.errors.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحية الانضمام إلى هذه القناة الصوتية.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ غير متوقع: {e}", ephemeral=True)

    @voice_group.command(name="leave", description="يجعل البوت يغادر القناة الصوتية.")
    async def leave_command(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)
        
        if voice_client and voice_client.is_connected():
            # إزالة القناة الدائمة إذا غادر البوت
            if self.permanent_channel_id == voice_client.channel.id:
                self.permanent_channel_id = None
                await interaction.followup.send("⚠️ تم إزالة القناة الدائمة بسبب مغادرة البوت.", ephemeral=True)
            
            await voice_client.disconnect()
            await interaction.followup.send("👋 غادرت القناة الصوتية.", ephemeral=True)
        else:
            await interaction.followup.send("❌ أنا لست متصلاً بأي قناة صوتية.", ephemeral=True)

    # --- أمر جديد لتحديد القناة الدائمة ---
    @voice_group.command(name="set_permanent", description="يجعل البوت يبقى في قناة صوتية محددة بشكل دائم.")
    @app_commands.describe(channel="القناة التي تريد أن يجعلها البوت قناته الدائمة.")
    async def set_permanent_command(self, interaction: discord.Interaction, channel: discord.VoiceChannel):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        # حفظ معرف القناة الدائمة
        self.permanent_channel_id = channel.id
        
        # محاولة الانضمام فوراً إلى القناة
        voice_client = discord.utils.get(self.bot.voice_clients, guild__id=interaction.guild_id)
        try:
            if voice_client and voice_client.is_connected():
                await voice_client.move_to(channel)
            else:
                await channel.connect()
            
            await interaction.followup.send(f"✅ تم تعيين القناة **{channel.name}** كقناة دائمة. سأعود إليها تلقائياً إذا غادرت.", ephemeral=True)
        except discord.errors.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحية الانضمام إلى هذه القناة. لم يتم تعيينها كقناة دائمة.", ephemeral=True)
            self.permanent_channel_id = None # فشل، لذلك لا يتم تعيينها
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)
            self.permanent_channel_id = None

async def setup(bot):
    await bot.add_cog(Voice(bot))