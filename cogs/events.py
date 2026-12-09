import discord
from discord.ext import commands
import os
from PIL import Image, ImageDraw, ImageFont
import io
import aiohttp
import datetime
import random
from project_paths import ASSETS_DIR

class Events(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # قائمة بعناوين ورسائل ترحيب عشوائية
        self.welcome_titles = ["💥 ضيف جديد قد وصل!", "✨ نجم جديد يلمع في سمانا!", "🚀 انضم إلينا مغامر جديد!"]
        self.welcome_tips = ["لا تنسَ قراءة القوانين!", "عرّف عن نفسك في الشات العام!", "احصل على رتب من قناة اختيار الرتب."]

    async def _create_welcome_image(self, member: discord.Member) -> io.BytesIO:
        # اختيار خلفية عشوائية من مجلد backgrounds
        try:
            background_path = ASSETS_DIR / "backgrounds"
            if not os.path.exists(background_path) or not os.listdir(background_path):
                 # في حال عدم وجود المجلد أو الصور، استخدم الخلفية الافتراضية
                bg = Image.open(ASSETS_DIR / "background.png").convert("RGBA").resize((1024, 500), Image.Resampling.LANCZOS)
            else:
                random_bg_name = random.choice(os.listdir(background_path))
                bg = Image.open(os.path.join(background_path, random_bg_name)).convert("RGBA").resize((1024, 500), Image.Resampling.LANCZOS)
        except FileNotFoundError:
            print("[ERROR] لم يتم العثور على background.png أو مجلد backgrounds!")
            return None

        # جلب لون بانر المستخدم لإضفاء لمسة شخصية
        try:
            user_profile = await self.bot.fetch_user(member.id)
            accent_color = user_profile.accent_color or discord.Color.greyple()
        except:
            accent_color = discord.Color.greyple()

        # تحميل صورة العضو
        try:
            if not hasattr(self.bot, 'session'): self.bot.session = aiohttp.ClientSession()
            async with self.bot.session.get(member.display_avatar.url) as resp:
                if resp.status != 200: return None
                pfp = Image.open(io.BytesIO(await resp.read())).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS)
        except Exception: return None

        # إنشاء إطار ملون حول صورة العضو
        border_size = 12
        final_pfp_size = (pfp.size[0] + border_size * 2, pfp.size[1] + border_size * 2)
        border = Image.new("RGBA", final_pfp_size, (0,0,0,0))
        border_draw = ImageDraw.Draw(border)
        border_draw.ellipse((0, 0) + final_pfp_size, fill=accent_color.to_rgb())
        
        mask = Image.new("L", pfp.size, 0)
        draw_mask = ImageDraw.Draw(mask)
        draw_mask.ellipse((0, 0) + pfp.size, fill=255)
        border.paste(pfp, (border_size, border_size), mask)
        bg.paste(border, (376, 20), border)
        
        # كتابة النصوص على الصورة
        draw = ImageDraw.Draw(bg)
        try:
            font_large = ImageFont.truetype("font.ttf", 70); font_small = ImageFont.truetype("font.ttf", 45)
        except IOError: font_large, font_small = ImageFont.load_default(), ImageFont.load_default()
        
        draw.text((512, 340), "أهلاً وسهلاً بك", font=font_small, anchor="ms", fill="#FFFFFF", stroke_width=2, stroke_fill="#000000")
        draw.text((512, 410), member.display_name, font=font_large, anchor="ms", fill="#FFFFFF", stroke_width=3, stroke_fill="#000000")
        draw.text((512, 470), f"أنت العضو رقم #{member.guild.member_count}", font=font_small, anchor="ms", fill="#CCCCCC", stroke_width=2, stroke_fill="#000000")
        
        final_buffer = io.BytesIO(); bg.save(final_buffer, "PNG"); final_buffer.seek(0)
        return final_buffer

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.bot: return

        welcome_channel_id = int(os.getenv("WELCOME_CHANNEL_ID", 0))
        rules_channel_id = int(os.getenv("RULES_CHANNEL_ID", 0))
        autorole_ids_str = os.getenv("AUTOROLE_IDS", "")
        welcome_channel = self.bot.get_channel(welcome_channel_id)

        # 1. إرسال رسالة خاصة للعضو الجديد
        try:
            dm_embed = discord.Embed(title=f"أهلاً بك في {member.guild.name}!", description=f"مرحباً {member.name}، يسعدنا انضمامك! إليك بعض الروابط السريعة لمساعدتك:", color=discord.Color.blurple())
            if member.guild.icon: dm_embed.set_thumbnail(url=member.guild.icon.url)
            if rules_channel_id: dm_embed.add_field(name="📜 القوانين", value=f"تأكد من قراءة القوانين [من هنا](https://discord.com/channels/{member.guild.id}/{rules_channel_id})", inline=False)
            await member.send(embed=dm_embed)
        except discord.Forbidden:
            print(f"لا يمكن إرسال رسالة خاصة إلى {member.name}.")

        # 2. إرسال رسالة الترحيب العامة
        if welcome_channel:
            welcome_image = await self._create_welcome_image(member)
            if welcome_image:
                file = discord.File(welcome_image, filename="welcome.png")
                embed = discord.Embed(title=random.choice(self.welcome_titles), description=f"انضم **{member.mention}** إلى المعركة!\n> **💡 نصيحة:** {random.choice(self.welcome_tips)}", color=member.accent_color or discord.Color.blurple())
                embed.set_image(url="attachment://welcome.png")
                embed.set_footer(text=f"أصبحنا الآن {member.guild.member_count} عضواً!")
                await welcome_channel.send(content=f"||{member.mention}||", embed=embed, file=file)

        # 3. منح الرتب التلقائية المتعددة
        if autorole_ids_str:
            role_ids = [int(rid.strip()) for rid in autorole_ids_str.split(',')]
            roles_to_add = [member.guild.get_role(rid) for rid in role_ids if member.guild.get_role(rid) is not None]
            if roles_to_add:
                try: await member.add_roles(*roles_to_add, reason="Autoroles on join")
                except discord.Forbidden: print(f"خطأ في الصلاحيات: لا يمكن إعطاء الرتب التلقائية للعضو {member.name}")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.bot: return
        
        goodbye_channel_id = int(os.getenv("GOODBYE_CHANNEL_ID", 0))
        backup_server_link = os.getenv("BACKUP_SERVER_LINK")
        goodbye_channel = self.bot.get_channel(goodbye_channel_id)

        if goodbye_channel:
            embed = discord.Embed(
                description=f"لقد غادرنا **{member.mention}** (`{member.name}`)... نتمنى له كل التوفيق.",
                color=0x992d22,
                timestamp=datetime.datetime.now()
            )
            embed.set_author(name="عضو غادر", icon_url=member.display_avatar.url)
            embed.set_footer(text=f"أصبح عددنا الآن {member.guild.member_count} عضوًا.")
            await goodbye_channel.send(embed=embed)
            
        if backup_server_link:
            try:
                dm_embed = discord.Embed(title=f"مع السلامة من سيرفر {member.guild.name}", description=f"مرحباً {member.name}، حزنا لمغادرتك.\nإذا غيرت رأيك، يسعدنا دائماً عودتك.", color=discord.Color.dark_grey())
                dm_embed.add_field(name="🔗 رابط العودة", value=backup_server_link)
                await member.send(embed=dm_embed)
            except discord.Forbidden:
                pass

async def setup(bot):
    await bot.add_cog(Events(bot))