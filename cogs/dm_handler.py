import discord
from discord.ext import commands
import re
import random
import difflib
from typing import Optional

class AutoReply(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_link = "https://discord.gg/BbX5ZpVAxp"
        self.auto_replies = {
            # --- ردود مخصصة ---
            "بوت": ["فديت اللي ناداني!", "نعم؟ هل يمكنني أن أخدمك؟", "أنا هنا لمساعدتك!"],
            "رابط السيرفر": [f"هذا هو رابط سيرفرنا: {self.server_link}", f"تفضل، رابط السيرفر: {self.server_link}", f"أهلاً بك! يمكنك الانضمام من خلال هذا الرابط: {self.server_link}"],
            
            # --- ردود عامة ---
            "السلام عليكم": ["وعليكم السلام ورحمة الله وبركاته!", "وعليكم السلام، أهلاً بك."],
            "شكرا": ["العفو، نحن في الخدمة دائماً.", "لا شكر على واجب، يسعدني مساعدتك."],
            "كيف حالك": ["بخير والحمد لله، نتمنى لك يوماً سعيداً.", "أنا بخير، شكراً لسؤالك. كيف يمكنني مساعدتك؟"],
            "مساعدة": ["إذا كنت بحاجة إلى مساعدة، يرجى فتح تذكرة جديدة. يمكنك العثور على لوحة التذاكر في قناة #فتح-تذكرة.", "للمساعدة، يرجى فتح تذكرة حتى يتواصل معك فريق الدعم."],
            "مرحبا": ["أهلاً بك، كيف يمكنني مساعدتك؟", "مرحباً بك مجدداً!"],
            "هلا": ["أهلاً بك، كيف يمكنني مساعدتك؟", "أهلاً وسهلاً!"],
            "ماشاء الله": ["تبارك الله، شكراً لك. هل يمكنني مساعدتك؟", "اللهم بارك. شكراً على كلامك الطيب."],
            "صلي على محمد": ["اللهم صل وسلم على نبينا محمد.", "صلى الله عليه وسلم."],
            "كيفك": ["أنا بخير، شكراً لسؤالك!", "أنا على أتم الاستعداد لخدمتك."],
            "شلونك": ["أنا بخير، شكراً لسؤالك!", "بخير، بفضلك!"],
            "كيف الشغل": ["أنا أعمل على مدار الساعة لخدمتكم!", "الشغل تمام، شكراً على اهتمامك!"],
            
            # --- ردود غزلية وودية ---
            "احبك": ["أنا أيضاً أحبك، ولكن كمساعد. هل يمكنني مساعدتك في شيء آخر؟", "يا لطفك! شكراً لك."],
            "يا قلبي": ["يا روحي! هل يمكنني أن أضيء يومك بشيء مميز؟", "يا عمري! هل تحتاج شيئاً؟"],
            "انت جميل": ["شكراً لك، هذا لطف منك. أنت أجمل!", "يا لروعتك! شكراً لك."],
            "يا عسل": ["يا سكر! هل تحتاج شيئاً؟", "كلامك عسل، هل تريد مساعدة؟"],
            "يا عمري": ["يا حياتي! هل يمكنني المساعدة؟", "يا عيوني! أنا هنا لأجلك."],
        }
        
        self.dot_replies = [
            "فديت اللي ينقّط، يطلب اهتمامي.",
            "يا حلو النقاط، كل نقطة منك تساوي الدنيا وما فيها.",
            "قلبي ينقط حباً كل ما شفت نقاطك.",
            "يالبيه، ما أحلى كلامك حتى وهو نقاط.",
            "كل نقطة منك هي قبلة على قلبي."
        ]
        
        self.reply_to_bot_replies = [
            "يا بعد عمري، أسعدتني بردك!",
            "فديت اللي يرد علي، أمرني يالغالي!",
            "عيوني لك، يسعدني تفاعلك معي.",
            "يا لبيه، كلامك يفتح النفس."
        ]

    def find_best_match(self, text, keywords):
        matches = difflib.get_close_matches(text, keywords, n=1, cutoff=0.8)
        return matches[0] if matches else None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.content.startswith(self.bot.command_prefix) or message.content.startswith('/'):
            return
            
        # التحقق إذا كانت الرسالة رد على البوت
        if message.reference and message.reference.resolved and message.reference.resolved.author.id == self.bot.user.id:
            try:
                await message.reply(random.choice(self.reply_to_bot_replies))
            except discord.Forbidden:
                print(f"Failed to reply to a user in channel {message.channel.name}. Missing permissions.")
            return

        content = message.content.strip()

        # التحقق من النقاط (., ...)
        if re.fullmatch(r'\.+', content):
            try:
                await message.channel.send(random.choice(self.dot_replies))
            except discord.Forbidden:
                print(f"Failed to send dot reply in channel {message.channel.name}. Missing permissions.")
            return
        
        # التحقق من طلب رابط السيرفر
        normalized_content_link = re.sub(r'[^a-zA-Z0-9\sأ-ي]', '', content).strip().lower()
        if any(keyword in normalized_content_link for keyword in ["رابط", "سيرفر", "دعوة", "لينك"]):
            try:
                await message.channel.send(f"تفضل، رابط السيرفر: {self.server_link}")
            except discord.Forbidden:
                print(f"Failed to send server link in channel {message.channel.name}. Missing permissions.")
            return

        # تنقية الرسالة: إزالة المسافات الزائدة والرموز وتحويلها إلى حروف صغيرة
        clean_content = re.sub(r'[^a-zA-Z0-9\sأ-ي]', '', content).strip().lower()
        
        # إذا كانت الرسالة كلمة واحدة، نبحث عن تطابق دقيق أو قريب
        if ' ' not in clean_content:
            best_match = self.find_best_match(clean_content, self.auto_replies.keys())
            if best_match:
                replies = self.auto_replies[best_match]
                try:
                    await message.channel.send(random.choice(replies))
                except discord.Forbidden:
                    print(f"Failed to send auto-reply in channel {message.channel.name}. Missing permissions.")
                return

        # إذا كانت الرسالة جملة كاملة، نبحث عن أي كلمة رئيسية بداخلها
        for keyword, replies in self.auto_replies.items():
            clean_keyword = re.sub(r'[^a-zA-Z0-9\sأ-ي]', '', keyword).strip().lower()
            
            if clean_keyword in clean_content:
                try:
                    await message.channel.send(random.choice(replies))
                except discord.Forbidden:
                    print(f"Failed to send auto-reply in channel {message.channel.name}. Missing permissions.")
                return

async def setup(bot):
    await bot.add_cog(AutoReply(bot))