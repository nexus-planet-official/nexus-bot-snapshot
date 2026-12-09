# cogs/ai.py
import discord
from discord.ext import commands
from discord import app_commands
import os
import google.generativeai as genai

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # --- إعداد واجهة برمجة تطبيقات Gemini ---
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            print("[FATAL ERROR] Gemini API Key not found in .env file. AI Cog will not work.")
            self.model = None
            return
        
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            print("[AI] Gemini AI model loaded successfully.")
        except Exception as e:
            print(f"[AI ERROR] Failed to configure Gemini: {e}")
            self.model = None

        self.user_chats = {}

    @app_commands.command(name="ask", description="اطرح سؤالاً على الذكاء الاصطناعي (Gemini)")
    @app_commands.describe(prompt="السؤال الذي تريد طرحه على الذكاء الاصطناعي.")
    async def ask(self, interaction: discord.Interaction, prompt: str):
        if not self.model:
            return await interaction.response.send_message("عذرًا، خدمة الذكاء الاصطناعي غير مكونة بشكل صحيح.")

        if interaction.user.id in self.user_chats and self.user_chats[interaction.user.id].get('processing', False):
            return await interaction.response.send_message("لديك طلب آخر قيد المعالجة، يرجى الانتظار.", ephemeral=True)

        await interaction.response.defer()

        if interaction.user.id not in self.user_chats:
            self.user_chats[interaction.user.id] = {
                'chat': self.model.start_chat(history=[]),
                'processing': False
            }
        
        try:
            self.user_chats[interaction.user.id]['processing'] = True
            chat_session = self.user_chats[interaction.user.id]['chat']
            response = await chat_session.send_message_async(prompt)
            
            # إرسال الرد للمستخدم عبر followup
            if len(response.text) > 2000:
                for chunk in [response.text[i:i+2000] for i in range(0, len(response.text), 2000)]:
                    await interaction.followup.send(chunk)
            else:
                await interaction.followup.send(response.text)

        except Exception as e:
            await interaction.followup.send(f"حدث خطأ أثناء التواصل مع الذكاء الاصطناعي: `{e}`")
        finally:
            if interaction.user.id in self.user_chats:
                self.user_chats[interaction.user.id]['processing'] = False

    @app_commands.command(name="reset_chat", description="إعادة تعيين ذاكرة محادثتك مع الذكاء الاصطناعي")
    async def reset_chat(self, interaction: discord.Interaction):
        if interaction.user.id in self.user_chats:
            self.user_chats.pop(interaction.user.id)
            await interaction.response.send_message("✅ تم مسح ذاكرة محادثتك. يمكنك الآن بدء محادثة جديدة.", ephemeral=True)
        else:
            await interaction.response.send_message("ليس لديك سجل محادثة لكي يتم مسحه.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AI(bot))