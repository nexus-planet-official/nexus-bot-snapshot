# cogs/auto_responses.py
import discord
from discord.ext import commands
from discord import app_commands
import json
import os

# نستورد دالة التحقق من الصلاحيات
from .security import is_admin_or_has_role
from project_paths import DATA_DIR

class AutoResponses(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.responses = self._load_responses()
        print(f"[AutoResponses] Loaded {len(self.responses)} auto responses.")

    def _load_responses(self):
        """تحميل الردود من ملف JSON"""
        try:
            with (DATA_DIR / "auto_responses.json").open("r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("[WARNING] auto_responses.json not found or is invalid. Auto responder will be disabled.")
            return {}

    def _save_responses(self):
        """حفظ الردود إلى ملف JSON"""
        with (DATA_DIR / "auto_responses.json").open("w", encoding="utf-8") as f:
            json.dump(self.responses, f, indent=4, ensure_ascii=False)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # 1. نتجاهل البوتات والرسائل الخاصة
        if message.author.bot or not message.guild:
            return

        # 2. نتجاهل المشرفين
        ctx = await self.bot.get_context(message)
        if is_admin_or_has_role(ctx):
            return
            
        # 3. نتجاهل الرسائل التي تبدأ ببادئة الأوامر أو أوامر السلاش
        if message.content.startswith(self.bot.command_prefix) or message.content.startswith("/"):
            return

        # 4. البحث عن كلمة مفتاحية وإرسال الرد
        message_content_lower = message.content.lower()
        for trigger, response in self.responses.items():
            if trigger.lower() in message_content_lower:
                if f" {trigger.lower()} " in f" {message_content_lower} " or message_content_lower == trigger.lower():
                    await message.channel.send(response)
                    break

    @app_commands.command(name="add_response", description="يضيف ردًا تلقائيًا جديدًا.")
    @app_commands.describe(trigger="الكلمة المفتاحية", response="الرد التلقائي.")
    @app_commands.check(is_admin_or_has_role)
    async def add_response(self, interaction: discord.Interaction, trigger: str, response: str):
        self.responses[trigger] = response
        self._save_responses()
        await interaction.response.send_message(f"✅ تم إضافة رد تلقائي: `{trigger}` -> `{response}`", ephemeral=True)

    @app_commands.command(name="remove_response", description="يزيل ردًا تلقائيًا.")
    @app_commands.describe(trigger="الكلمة المفتاحية للرد الذي تريد إزالته.")
    @app_commands.check(is_admin_or_has_role)
    async def remove_response(self, interaction: discord.Interaction, trigger: str):
        if trigger in self.responses:
            self.responses.pop(trigger)
            self._save_responses()
            await interaction.response.send_message(f"✅ تم إزالة الرد التلقائي للكلمة `{trigger}`.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ لم يتم العثور على رد تلقائي لهذه الكلمة.", ephemeral=True)

    @app_commands.command(name="list_responses", description="يعرض جميع الردود التلقائية.")
    @app_commands.check(is_admin_or_has_role)
    async def list_responses(self, interaction: discord.Interaction):
        if not self.responses:
            return await interaction.response.send_message("لا توجد ردود تلقائية حاليًا.", ephemeral=True)

        response_list = "\n".join([f"`{trigger}` -> `{response}`" for trigger, response in self.responses.items()])
        embed = discord.Embed(title="📋 قائمة الردود التلقائية", description=response_list, color=discord.Color.blue())
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(AutoResponses(bot))