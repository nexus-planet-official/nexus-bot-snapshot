# cogs/send.py
import discord
from discord.ext import commands
from discord import app_commands
import asyncio

# فئة Modal لإنشاء رسائل Embed
class EmbedDMModal(discord.ui.Modal, title="إنشاء رسالة Embed للرسائل الخاصة"):
    def __init__(self, bot, members_to_dm, author_id):
        super().__init__()
        self.bot = bot
        self.members_to_dm = members_to_dm
        self.author_id = author_id

    embed_title = discord.ui.TextInput(
        label="عنوان الرسالة",
        placeholder="اكتب عنوان الرسالة هنا...",
        max_length=256,
        required=True
    )

    embed_content = discord.ui.TextInput(
        label="محتوى الرسالة",
        placeholder="اكتب محتوى الرسالة هنا...",
        style=discord.TextStyle.long,
        required=True
    )

    embed_color = discord.ui.TextInput(
        label="لون الرسالة (اختياري)",
        placeholder="أدخل لون كود hex (#FF5733) أو اسم لون (blue)",
        max_length=7,
        required=False
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        
        try:
            embed_color = discord.Color.blue()
            if self.embed_color.value:
                try:
                    embed_color = discord.Color.from_str(self.embed_color.value)
                except ValueError:
                    await interaction.followup.send("كود اللون غير صالح، سيتم استخدام اللون الأزرق افتراضيًا.", ephemeral=True)
        except Exception:
            embed_color = discord.Color.blue()

        embed = discord.Embed(
            title=self.embed_title.value,
            description=self.embed_content.value,
            color=embed_color
        )
        embed.set_footer(text=f"الرسالة مرسلة من {interaction.guild.name}")
        
        success_count = 0
        failed_count = 0
        for member in self.members_to_dm:
            if not member.bot:
                try:
                    await member.send(embed=embed)
                    success_count += 1
                except discord.Forbidden:
                    failed_count += 1
                except Exception as e:
                    print(f"Failed to send DM to {member.name}: {e}")
                    failed_count += 1
                    
        await interaction.followup.send(f"✅ تم إرسال الرسالة إلى {success_count} عضو. فشل الإرسال إلى {failed_count} عضو (غالبًا بسبب إعدادات الخصوصية).", ephemeral=True)


# فئة Modal لإنشاء رسائل نصية
class TextDMModal(discord.ui.Modal, title="إنشاء رسالة نصية للرسائل الخاصة"):
    def __init__(self, bot, members_to_dm, author_id):
        super().__init__()
        self.bot = bot
        self.members_to_dm = members_to_dm
        self.author_id = author_id

    text_content = discord.ui.TextInput(
        label="محتوى الرسالة",
        placeholder="اكتب محتوى الرسالة هنا...",
        style=discord.TextStyle.long,
        required=True
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        
        success_count = 0
        failed_count = 0
        for member in self.members_to_dm:
            if not member.bot:
                try:
                    await member.send(self.text_content.value)
                    success_count += 1
                except discord.Forbidden:
                    failed_count += 1
                except Exception as e:
                    print(f"Failed to send DM to {member.name}: {e}")
                    failed_count += 1
                    
        await interaction.followup.send(f"✅ تم إرسال الرسالة إلى {success_count} عضو. فشل الإرسال إلى {failed_count} عضو (غالبًا بسبب إعدادات الخصوصية).", ephemeral=True)


# فئة View لاختيار نوع الرسالة
class MessageTypeView(discord.ui.View):
    def __init__(self, bot, members_to_dm):
        super().__init__(timeout=120)
        self.bot = bot
        self.members_to_dm = members_to_dm
        self.chosen_type = None

    @discord.ui.button(label="نص عادي", style=discord.ButtonStyle.secondary, emoji="📝")
    async def plain_text_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.chosen_type = "text"
        await interaction.response.send_modal(TextDMModal(self.bot, self.members_to_dm, interaction.user.id))
        self.stop()

    @discord.ui.button(label="رسالة Embed", style=discord.ButtonStyle.secondary, emoji="🎨")
    async def embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.chosen_type = "embed"
        await interaction.response.send_modal(EmbedDMModal(self.bot, self.members_to_dm, interaction.user.id))
        self.stop()
        
    async def on_timeout(self):
        self.chosen_type = None
        
        
# فئة View لاختيار فئة الأعضاء
class MemberCategoryView(discord.ui.View):
    def __init__(self, bot, author_id):
        super().__init__(timeout=120)
        self.bot = bot
        self.selection = None
        self.author_id = author_id

    @discord.ui.button(label="جميع الأعضاء", style=discord.ButtonStyle.primary, emoji="👥")
    async def all_members_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.selection = "all"
        await interaction.response.edit_message(content="✅ تم اختيار جميع الأعضاء. الآن، اختر نوع الرسالة.", view=None)
        self.stop()

    @discord.ui.button(label="الأعضاء المتصلون", style=discord.ButtonStyle.success, emoji="🟢")
    async def online_members_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.selection = "online"
        await interaction.response.edit_message(content="✅ تم اختيار الأعضاء المتصلين. الآن، اختر نوع الرسالة.", view=None)
        self.stop()

    @discord.ui.button(label="الأعضاء غير المتصلين", style=discord.ButtonStyle.danger, emoji="🔴")
    async def offline_members_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.selection = "offline"
        await interaction.response.edit_message(content="✅ تم اختيار الأعضاء غير المتصلين. الآن، اختر نوع الرسالة.", view=None)
        self.stop()

    async def on_timeout(self):
        self.selection = None

class Send(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="send_dm", description="يبدأ عملية إرسال رسالة خاصة جماعية.")
    @app_commands.default_permissions(administrator=True)
    async def start_dm_sender(self, interaction: discord.Interaction):
        # المرحلة 1: اختيار فئة الأعضاء
        category_view = MemberCategoryView(self.bot, interaction.user.id)
        
        await interaction.response.send_message(
            "اختر فئة الأعضاء التي تود إرسال رسالة خاصة لها.",
            view=category_view,
            ephemeral=True
        )
        
        await category_view.wait()

        # التحقق من اختيار المستخدم
        if category_view.selection is None:
            return

        # تحديد الأعضاء بناءً على الاختيار
        selected_members = []
        if category_view.selection == "all":
            selected_members = interaction.guild.members
        elif category_view.selection == "online":
            selected_members = [m for m in interaction.guild.members if m.status != discord.Status.offline]
        elif category_view.selection == "offline":
            selected_members = [m for m in interaction.guild.members if m.status == discord.Status.offline]
        
        # المرحلة 2: اختيار نوع الرسالة
        message_type_view = MessageTypeView(self.bot, selected_members)
        await interaction.followup.send(
            "تم الاختيار. الآن، اختر نوع الرسالة.",
            view=message_type_view,
            ephemeral=True
        )

# هذا هو الجزء الذي كان مفقودًا
async def setup(bot):
    await bot.add_cog(Send(bot))