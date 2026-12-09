# cogs/interactive_embed.py
import discord
from discord.ext import commands
from discord import app_commands

# فئة Modal لإنشاء الـ Embed
class EmbedModal(discord.ui.Modal, title="إنشاء رسالة Embed"):
    def __init__(self, bot, selected_channel, selected_color):
        super().__init__()
        self.bot = bot
        self.selected_channel = selected_channel
        self.selected_color = selected_color
        
    embed_title = discord.ui.TextInput(
        label="عنوان الرسالة",
        placeholder="اكتب عنوان رسالة الـ Embed هنا...",
        max_length=256,
        required=True
    )
    
    embed_content = discord.ui.TextInput(
        label="محتوى الرسالة",
        placeholder="اكتب محتوى رسالة الـ Embed هنا...",
        style=discord.TextStyle.long,
        required=True
    )
    
    image_url = discord.ui.TextInput(
        label="رابط الصورة (اختياري)",
        placeholder="الصق رابط صورة الـ Embed هنا...",
        required=False
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        
        try:
            target_channel = self.selected_channel
            embed_color = self.selected_color
            
            embed = discord.Embed(
                title=str(self.embed_title),
                description=str(self.embed_content),
                color=embed_color
            )
            
            if self.image_url.value:
                embed.set_image(url=str(self.image_url))
            
            await target_channel.send(embed=embed)
            await interaction.followup.send("✅ تم إرسال رسالة الـ Embed بنجاح!", ephemeral=True)
            
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ: {e}", ephemeral=True)

# فئة View لإنشاء قوائم منسدلة
class EmbedCreatorView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot
        self.selected_channel = None
        self.selected_color = discord.Color.blue()

    @discord.ui.select(
        custom_id="channel_select_unique_id",
        cls=discord.ui.ChannelSelect,
        channel_types=[discord.ChannelType.text],
        placeholder="اختر قناة لإرسال الرسالة..."
    )
    async def on_channel_select(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        self.selected_channel = interaction.guild.get_channel(int(interaction.data['values'][0]))
        await interaction.response.send_message(f"تم اختيار القناة: {self.selected_channel.mention}", ephemeral=True)

    @discord.ui.select(
        custom_id="color_select_unique_id",
        cls=discord.ui.Select,
        placeholder="اختر لون الـ Embed...",
        options=[
            discord.SelectOption(label="أزرق (افتراضي)", value=str(discord.Color.blue().value), emoji="🔵"),
            discord.SelectOption(label="أحمر", value=str(discord.Color.red().value), emoji="🔴"),
            discord.SelectOption(label="أخضر", value=str(discord.Color.green().value), emoji="🟢"),
            discord.SelectOption(label="أصفر", value=str(discord.Color.yellow().value), emoji="🟡")
        ]
    )
    async def on_color_select(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.selected_color = discord.Color(int(interaction.data['values'][0]))
        await interaction.response.send_message("تم اختيار اللون!", ephemeral=True)

    @discord.ui.button(custom_id="create_embed_button_unique_id", label="إنشاء Embed", style=discord.ButtonStyle.primary)
    async def create_embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.selected_channel:
            await interaction.response.send_message("يجب عليك اختيار قناة أولاً.", ephemeral=True)
            return
        
        await interaction.response.send_modal(EmbedModal(self.bot, self.selected_channel, self.selected_color))

# فئة Cog الرئيسية
class EmbedCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="embed_pro", description="يبدأ عملية إنشاء رسالة Embed تفاعلية.")
    @app_commands.default_permissions(manage_messages=True)
    async def start_embed_creation(self, interaction: discord.Interaction):
        view = EmbedCreatorView(self.bot)
        await interaction.response.send_message("قم باختيار القناة واللون، ثم اضغط على زر 'إنشاء Embed'.", view=view, ephemeral=True)

async def setup(bot):
    await bot.add_cog(EmbedCog(bot))