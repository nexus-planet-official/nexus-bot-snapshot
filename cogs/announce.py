import discord
from discord.ext import commands
from discord import app_commands
from .security import is_admin_or_has_role
import asyncio

# --- كلاس النموذج (Modal) لإنشاء الإعلان ---
class AnnouncementModal(discord.ui.Modal, title="إنشاء إعلان احترافي"):
    def __init__(self, channel: discord.TextChannel):
        super().__init__()
        self.channel = channel
        
    title_input = discord.ui.TextInput(
        label="عنوان الإعلان",
        placeholder="مثال: إعلان هام بشأن الصيانة",
        max_length=256,
        required=True,
    )

    message_input = discord.ui.TextInput(
        label="محتوى الإعلان",
        placeholder="اكتب هنا تفاصيل الإعلان...",
        style=discord.TextStyle.long,
        max_length=4000,
        required=True,
    )

    color_input = discord.ui.TextInput(
        label="لون الإعلان (كود Hex)",
        placeholder="مثال: #FF5733 (إذا تركته فارغًا، سيكون أزرق)",
        max_length=7,
        required=False,
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        # تحويل كود اللون
        color = discord.Color.blue()
        if self.color_input.value:
            try:
                color = discord.Color.from_str(self.color_input.value)
            except ValueError:
                await interaction.followup.send("❌ كود اللون غير صالح. تم استخدام اللون الافتراضي.", ephemeral=True)
        
        # بناء الـ Embed
        embed = discord.Embed(
            title=self.title_input.value,
            description=self.message_input.value,
            color=color
        )
        embed.set_footer(text=f"بواسطة: {interaction.user.name}")
        embed.set_author(name=interaction.guild.name, icon_url=interaction.guild.icon)

        # إرسال الإعلان
        try:
            await self.channel.send(embed=embed)
            await interaction.followup.send(f"✅ تم إرسال إعلانك بنجاح إلى القناة {self.channel.mention}!", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحية لإرسال رسائل في تلك القناة.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)

class Announcements(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- مجموعة الأوامر الخاصة بالإعلانات ---
    announcement_group = app_commands.Group(name="announce", description="أوامر لإدارة الإعلانات المتقدمة.")
    
    # --- الأمر القديم: إعلان بجميع الخيارات في سطر واحد ---
    @announcement_group.command(name="create", description="إنشاء إعلان جديد مع خيارات متقدمة.")
    @app_commands.describe(
        title="عنوان الإعلان",
        message="محتوى الإعلان",
        type="نوع الإعلان (دعم فني, شراكة جديدة, فعالية, عام)",
        duration_hours="مدة بقاء الإعلان بالساعات (0 لإعلان دائم)",
        is_important="هل هذا الإعلان مهم؟ (سيظهر بلون مختلف)",
        channel="القناة التي سيتم إرسال الإعلان فيها"
    )
    @app_commands.check(is_admin_or_has_role)
    async def create_announcement_legacy(
        self,
        interaction: discord.Interaction,
        title: str,
        message: str,
        type: str,
        channel: discord.TextChannel,
        duration_hours: float = 0.0,
        is_important: bool = False
    ):
        await interaction.response.defer(thinking=True, ephemeral=True)

        color = discord.Color.blue()
        lower_type = type.lower()
        if is_important:
            color = discord.Color.red()
        elif "دعم" in lower_type:
            color = discord.Color.green()
        elif "شراكة" in lower_type:
            color = discord.Color.gold()
        elif "فعالية" in lower_type:
            color = discord.Color.purple()
        else:
            color = discord.Color.blue()

        embed = discord.Embed(title=f"📢 {title}", description=message, color=color)
        embed.set_author(name=f"إعلان من نوع: {type}")
        embed.set_footer(text=f"بواسطة: {interaction.user.name} | {interaction.user.id}")

        if duration_hours > 0:
            embed.add_field(name="المدة", value=f"{duration_hours} ساعة", inline=False)
        else:
            embed.add_field(name="المدة", value="دائم", inline=False)
        
        try:
            announcement_message = await channel.send(embed=embed)
            await interaction.followup.send(f"✅ تم إرسال الإعلان بنجاح إلى القناة {channel.mention}.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("❌ ليس لدي صلاحية لإرسال رسائل في تلك القناة.", ephemeral=True)
            return

        if duration_hours > 0:
            await asyncio.sleep(duration_hours * 3600)
            try:
                await announcement_message.delete()
            except discord.NotFound:
                pass

    # --- الأمر الجديد: إعلان باستخدام نافذة منبثقة (Modal) ---
    @announcement_group.command(name="build", description="قم بإنشاء إعلان بشكل تفاعلي باستخدام نافذة منبثقة.")
    @app_commands.describe(channel="القناة التي سيتم إرسال الإعلان فيها")
    @app_commands.check(is_admin_or_has_role)
    async def build_announcement(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await interaction.response.send_modal(AnnouncementModal(channel=channel))

async def setup(bot):
    await bot.add_cog(Announcements(bot))