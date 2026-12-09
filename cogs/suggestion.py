import discord
from discord.ext import commands
from discord import app_commands # استيراد مكتبة السلاش كوماند
import os
import json
import datetime

# نستخدم نفس دالة التحقق من الصلاحيات
from cogs.security import is_admin_or_has_role
from project_paths import DATA_DIR

class Suggestion(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.suggestions_file = DATA_DIR / "suggestions.json"
        self.suggestions_channel_id = int(os.getenv("SUGGESTIONS_CHANNEL_ID", 0))
        self.suggestions = self.load_suggestions()

    def load_suggestions(self):
        if os.path.exists(self.suggestions_file):
            with open(self.suggestions_file, 'r') as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    return {}
        return {}

    def save_suggestions(self):
        with open(self.suggestions_file, 'w') as f:
            json.dump(self.suggestions, f, indent=4)

    # تحويل الأمر 'suggest' إلى سلاش كوماند
    @app_commands.command(name="suggest", description="تقديم اقتراح جديد للسيرفر")
    @app_commands.describe(suggestion_text="اكتب اقتراحك هنا...")
    async def suggest(self, interaction: discord.Interaction, suggestion_text: str):
        if self.suggestions_channel_id == 0:
            return await interaction.response.send_message("لم يتم تعيين قناة الاقتراحات.", ephemeral=True)
        
        suggestions_channel = self.bot.get_channel(self.suggestions_channel_id)
        if not suggestions_channel:
            return await interaction.response.send_message("قناة الاقتراحات غير موجودة. الرجاء التحقق من المعرف.", ephemeral=True)
        
        embed = discord.Embed(
            title="💡 اقتراح جديد",
            description=suggestion_text,
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text=f"الاقتراح من: {interaction.user.id} | الحالة: 🔵 قيد المراجعة")
        
        message = await suggestions_channel.send(embed=embed)
        await message.add_reaction("✅")
        await message.add_reaction("❌")
        
        await interaction.response.send_message("✅ تم إرسال اقتراحك بنجاح! شكراً لك.", ephemeral=True)
        
    # تحويل الأمر 'approve' إلى سلاش كوماند
    @app_commands.command(name="approve", description="الموافقة على اقتراح مقدم من عضو")
    @app_commands.describe(message_id="معرف رسالة الاقتراح", note="ملاحظة للإدارة (اختياري)")
    # يمكنك استخدام هذه الطريقة لتقييد الأمر على المشرفين
    @app_commands.default_permissions(administrator=True)
    async def approve(self, interaction: discord.Interaction, message_id: str, note: str = "لا توجد ملاحظات."):
        suggestions_channel = self.bot.get_channel(self.suggestions_channel_id)
        if not suggestions_channel:
            return await interaction.response.send_message("قناة الاقتراحات غير محددة.", ephemeral=True)

        try:
            # نحتاج لتحويل معرف الرسالة إلى عدد صحيح
            suggestion_message = await suggestions_channel.fetch_message(int(message_id))
            if not suggestion_message.embeds:
                return await interaction.response.send_message("هذه الرسالة لا تحتوي على اقتراح صالح.", ephemeral=True)
        except (discord.NotFound, ValueError):
            return await interaction.response.send_message("لم أجد رسالة بهذا المعرف في قناة الاقتراحات.", ephemeral=True)

        original_embed = suggestion_message.embeds[0]
        
        new_embed = discord.Embed(
            title=original_embed.title,
            description=original_embed.description,
            color=discord.Color.green()
        )
        new_embed.set_author(name=original_embed.author.name, icon_url=original_embed.author.icon_url)
        new_embed.add_field(name="✅ تم الموافقة بواسطة", value=interaction.user.mention, inline=False)
        new_embed.add_field(name="📝 ملاحظات الإدارة", value=note, inline=False)
        new_embed.set_footer(text="الحالة: 🟢 تمت الموافقة")

        await suggestion_message.edit(embed=new_embed)
        await interaction.response.send_message("✅ تم الموافقة على الاقتراح بنجاح.", ephemeral=True)

    # تحويل الأمر 'deny' إلى سلاش كوماند
    @app_commands.command(name="deny", description="رفض اقتراح مقدم من عضو")
    @app_commands.describe(message_id="معرف رسالة الاقتراح", note="ملاحظة الرفض")
    # يمكنك استخدام هذه الطريقة لتقييد الأمر على المشرفين
    @app_commands.default_permissions(administrator=True)
    async def deny(self, interaction: discord.Interaction, message_id: str, note: str = "لا توجد ملاحظات."):
        suggestions_channel = self.bot.get_channel(self.suggestions_channel_id)
        if not suggestions_channel:
            return await interaction.response.send_message("قناة الاقتراحات غير محددة.", ephemeral=True)

        try:
            suggestion_message = await suggestions_channel.fetch_message(int(message_id))
            if not suggestion_message.embeds:
                return await interaction.response.send_message("هذه الرسالة لا تحتوي على اقتراح صالح.", ephemeral=True)
        except (discord.NotFound, ValueError):
            return await interaction.response.send_message("لم أجد رسالة بهذا المعرف في قناة الاقتراحات.", ephemeral=True)

        original_embed = suggestion_message.embeds[0]
        
        new_embed = discord.Embed(
            title=original_embed.title,
            description=original_embed.description,
            color=discord.Color.red()
        )
        new_embed.set_author(name=original_embed.author.name, icon_url=original_embed.author.icon_url)
        new_embed.add_field(name="❌ تم الرفض بواسطة", value=interaction.user.mention, inline=False)
        new_embed.add_field(name="📝 ملاحظات الإدارة", value=note, inline=False)
        new_embed.set_footer(text="الحالة: 🔴 مرفوض")

        await suggestion_message.edit(embed=new_embed)
        await interaction.response.send_message("❌ تم رفض الاقتراح بنجاح.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Suggestion(bot))