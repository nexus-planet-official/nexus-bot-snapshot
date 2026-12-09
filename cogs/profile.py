import discord
from discord.ext import commands
from discord import app_commands
import sqlite3
from PIL import Image, ImageDraw, ImageFont
import io
import aiohttp
from project_paths import ASSETS_DIR, DATA_DIR

class Profile(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = sqlite3.connect(DATA_DIR / "users.db")
        self.cursor = self.db.cursor()

    async def create_profile_card(self, member: discord.Member):
        self.cursor.execute("SELECT level, xp, wallet, bank FROM users WHERE user_id = ? AND guild_id = ?", (member.id, member.guild.id))
        data = self.cursor.fetchone()
        level, xp, wallet, bank = data if data else (0, 0, 0, 0)

        self.cursor.execute("SELECT user_id FROM users WHERE guild_id = ? ORDER BY level DESC, xp DESC", (member.guild.id,))
        rankings = self.cursor.fetchall()
        try:
            rank = rankings.index((member.id,)) + 1
        except ValueError:
            rank = "N/A"

        next_level_xp = int(5 * (level ** 2) + 50 * level + 100)
        progress_percentage = (xp / next_level_xp) * 100 if next_level_xp > 0 else 0

        try:
            bg = Image.open(ASSETS_DIR / "profile_background.png").convert("RGBA").resize((900, 300))
        except FileNotFoundError:
            bg = Image.new('RGBA', (900, 300), '#222222')

        try:
            font_path = "Tajawal-Bold.ttf"
            font_large = ImageFont.truetype(font_path, 40)
            font_medium = ImageFont.truetype(font_path, 25)
            font_small = ImageFont.truetype(font_path, 18)
        except IOError:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()

        draw = ImageDraw.Draw(bg)

        name_text = member.display_name
        tag_text = f"#{member.discriminator}" if member.discriminator != 0 else f"@{member.name}"
        draw.text((280, 50), name_text, font=font_large, fill="#FFFFFF")
        draw.text((280, 95), tag_text, font=font_medium, fill="#AAAAAA")

        draw.text((280, 150), f"اللفل: {level}", font=font_medium, fill="#DDDDDD")
        draw.text((450, 150), f"الرتبة: #{rank}", font=font_medium, fill="#DDDDDD")

        bar_x, bar_y = 280, 190
        bar_width, bar_height = 550, 20
        draw.rectangle([bar_x, bar_y, bar_x + bar_width, bar_y + bar_height], fill="#333333")
        draw.rectangle([bar_x, bar_y, bar_x + (bar_width * progress_percentage / 100), bar_y + bar_height], fill="#5865F2")

        xp_text = f"{xp:,} / {next_level_xp:,} XP"
        try:
            xp_text_w = draw.textlength(xp_text, font=font_small)
        except AttributeError:
            xp_text_w, _ = draw.textsize(xp_text, font=font_small)

        draw.text((bar_x + bar_width / 2 - xp_text_w / 2, bar_y + 2), xp_text, font=font_small, fill="#111111")
        draw.text((280, 220), f"💰 المحفظة: {wallet:,}", font=font_medium, fill="#DDDDDD")
        draw.text((550, 220), f"🏦 البنك: {bank:,}", font=font_medium, fill="#DDDDDD")

        avatar_size = 200
        avatar_pos = (50, 50)
        mask = Image.new('L', (avatar_size, avatar_size), 0)
        draw_mask = ImageDraw.Draw(mask)
        draw_mask.ellipse((0, 0, avatar_size, avatar_size), fill=255)

        async with aiohttp.ClientSession() as session:
            async with session.get(str(member.display_avatar.url)) as resp:
                avatar_data = io.BytesIO(await resp.read())
                avatar = Image.open(avatar_data).convert('RGBA').resize((avatar_size, avatar_size))
                bg.paste(avatar, avatar_pos, mask)

        final_buffer = io.BytesIO()
        bg.save(final_buffer, "PNG")
        final_buffer.seek(0)
        return discord.File(final_buffer, filename="profile.png")

    @app_commands.command(name="profile", description="عرض بطاقة بروفايلك أو بروفايل عضو آخر")
    @app_commands.describe(member="العضو الذي تريد رؤية بروفايله (اختياري)")
    async def profile(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        
        await interaction.response.send_message(f"⏳ جاري إنشاء بروفايل {member.name}...", ephemeral=True)
        
        try:
            profile_file = await self.create_profile_card(member)
            # تم إصلاح الخطأ هنا
            await interaction.edit_original_response(content=None, files=[profile_file])
        except Exception as e:
            await interaction.edit_original_response(content=f"❌ حدث خطأ أثناء إنشاء البطاقة: `{e}`")

async def setup(bot):
    await bot.add_cog(Profile(bot))