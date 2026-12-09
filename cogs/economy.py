# cogs/economy.py
import discord
from discord.ext import commands
from discord import app_commands
import sqlite3
import os
import random
import datetime
import json
import asyncio

from .security import is_admin_or_has_role
from project_paths import DATA_DIR

# Cooldown to prevent chat earning spam
chat_cooldowns = {}

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db_path = DATA_DIR / "users.db"
        self.shop_path = DATA_DIR / "shop.json"
        self.db = sqlite3.connect(self.db_path)
        self.cursor = self.db.cursor()
        self.create_table()
        self.shop_items = self.load_shop()
        self.slots_emojis = ["🍒", "🍊", "🍇", "💎", "🔔", "👑"]
        self.slots_payouts = {
            "👑👑👑": 30, "💎💎💎": 20, "🔔🔔🔔": 15, 
            "🍇🍇🍇": 10, "🍊🍊🍊": 7, "🍒🍒🍒": 5
        }

    def create_table(self):
        try: self.cursor.execute("ALTER TABLE users ADD COLUMN wallet INTEGER DEFAULT 0")
        except: pass
        try: self.cursor.execute("ALTER TABLE users ADD COLUMN bank INTEGER DEFAULT 0")
        except: pass
        try: self.cursor.execute("ALTER TABLE users ADD COLUMN last_daily_claimed TEXT DEFAULT NULL")
        except: pass
        self.db.commit()

    def get_user_data(self, user_id, guild_id):
        self.cursor.execute("SELECT * FROM users WHERE user_id = ? AND guild_id = ?", (user_id, guild_id))
        return self.cursor.fetchone()

    def update_user_data(self, user_id, guild_id, wallet=None, bank=None):
        if wallet is not None:
            self.cursor.execute("UPDATE users SET wallet = ? WHERE user_id = ? AND guild_id = ?", (wallet, user_id, guild_id))
        if bank is not None:
            self.cursor.execute("UPDATE users SET bank = ? WHERE user_id = ? AND guild_id = ?", (bank, user_id, guild_id))
        self.db.commit()

    def load_shop(self):
        try:
            with open(self.shop_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_shop(self):
        with open(self.shop_path, 'w', encoding='utf-8') as f:
            json.dump(self.shop_items, f, indent=4, ensure_ascii=False)

    @app_commands.command(name="balance", description="يعرض رصيدك من العملات.")
    async def balance(self, interaction: discord.Interaction):
        user_data = self.get_user_data(interaction.user.id, interaction.guild_id)
        if not user_data:
            return await interaction.response.send_message("❌ لم يتم العثور على بياناتك.", ephemeral=True)
        
        wallet_balance = user_data[2] if len(user_data) > 2 else 0
        bank_balance = user_data[3] if len(user_data) > 3 else 0
        total_balance = wallet_balance + bank_balance
        
        embed = discord.Embed(
            title=f"💳 رصيد {interaction.user.display_name}",
            description=f"**المحفظة:** {wallet_balance:,} 💰\n**البنك:** {bank_balance:,} 💰\n**المجموع:** {total_balance:,} 💰",
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="daily", description="احصل على مكافأتك اليومية.")
    async def daily(self, interaction: discord.Interaction):
        user_id = interaction.user.id
        guild_id = interaction.guild_id
        
        # التأكد من أن المستخدم لديه بيانات في قاعدة البيانات
        self.cursor.execute("INSERT OR IGNORE INTO users (user_id, guild_id) VALUES (?, ?)", (user_id, guild_id))
        self.db.commit()

        self.cursor.execute("SELECT last_daily_claimed FROM users WHERE user_id = ? AND guild_id = ?", (user_id, guild_id))
        last_daily_claimed_str = self.cursor.fetchone()[0]
        
        last_daily_claimed = None
        if last_daily_claimed_str:
            last_daily_claimed = datetime.datetime.fromisoformat(last_daily_claimed_str)

        if last_daily_claimed and (datetime.datetime.now() - last_daily_claimed).total_seconds() < 86400:
            time_left = datetime.timedelta(seconds=86400 - (datetime.datetime.now() - last_daily_claimed).total_seconds())
            hours, remainder = divmod(time_left.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return await interaction.response.send_message(f"❌ لقد حصلت على مكافأتك اليومية بالفعل. انتظر `{hours}h {minutes}m {seconds}s` لتستلمها مرة أخرى.", ephemeral=True)

        daily_amount = random.randint(100, 500)
        self.cursor.execute("UPDATE users SET wallet = wallet + ?, last_daily_claimed = ? WHERE user_id = ? AND guild_id = ?",
                            (daily_amount, datetime.datetime.now().isoformat(), user_id, guild_id))
        self.db.commit()
        
        await interaction.response.send_message(f"🎉 تهانينا! لقد حصلت على **{daily_amount:,}** 💰 كمكافأتك اليومية.", ephemeral=True)

    @app_commands.command(name="slots", description="العب ماكينة القمار. اربح أو اخسر عملات.")
    @app_commands.describe(bet="المبلغ الذي تريد المراهنة به.")
    async def slots(self, interaction: discord.Interaction, bet: int):
        user_data = self.get_user_data(interaction.user.id, interaction.guild_id)
        current_wallet = user_data[2] if user_data and len(user_data) > 2 else 0

        if bet < 1: return await interaction.response.send_message("❌ يجب أن يكون رهانك على الأقل 1.", ephemeral=True)
        if bet > current_wallet: return await interaction.response.send_message("❌ ليس لديك ما يكفي من العملات في محفظتك.", ephemeral=True)

        results = [random.choice(self.slots_emojis) for _ in range(3)]
        result_str = "".join(results)
        
        payout = self.slots_payouts.get(result_str, 0)
        winnings = bet * payout if payout else 0
        new_balance = current_wallet - bet + winnings
        self.update_user_data(interaction.user.id, interaction.guild_id, wallet=new_balance)
        
        if winnings > 0:
            embed = discord.Embed(title="🎰 ماكينة القمار", description=f"**{result_str}**\n🎉 لقد ربحت! **{winnings:,}** 💰", color=discord.Color.green())
        else:
            embed = discord.Embed(title="🎰 ماكينة القمار", description=f"**{result_str}**\n💔 لقد خسرت **{bet:,}** 💰", color=discord.Color.red())
            
        embed.set_footer(text=f"رصيدك الجديد: {new_balance:,} 💰")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="shop", description="يعرض العناصر المتاحة في المتجر.")
    async def shop(self, interaction: discord.Interaction):
        if not self.shop_items:
            return await interaction.response.send_message("❌ المتجر فارغ حاليًا.", ephemeral=True)
        
        embed = discord.Embed(title="🛍️ متجر السيرفر", description="اشترِ رتبًا مميزة بعملاتك!", color=discord.Color.purple())
        for item_name, item_info in self.shop_items.items():
            role = interaction.guild.get_role(item_info["role_id"])
            if role:
                embed.add_field(name=f"**{item_name}**", value=f"**السعر:** {item_info['price']:,} 💰\n**الرتبة:** {role.mention}", inline=False)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="buy", description="اشترِ عنصرًا من المتجر.")
    @app_commands.describe(item_name="اسم العنصر الذي تريد شراءه.")
    async def buy(self, interaction: discord.Interaction, item_name: str):
        item_key = next((name for name in self.shop_items if name.lower() == item_name.lower()), None)
        if not item_key:
            return await interaction.response.send_message("❌ هذا العنصر غير موجود في المتجر.", ephemeral=True)
        
        item_info = self.shop_items[item_key]
        user_data = self.get_user_data(interaction.user.id, interaction.guild_id)
        current_wallet = user_data[2] if user_data and len(user_data) > 2 else 0

        if current_wallet < item_info['price']:
            return await interaction.response.send_message("❌ ليس لديك ما يكفي من العملات لشراء هذا العنصر.", ephemeral=True)
        
        role = interaction.guild.get_role(item_info['role_id'])
        if not role:
            return await interaction.response.send_message("❌ الرتبة المرتبطة بهذا العنصر غير موجودة.", ephemeral=True)
            
        if role in interaction.user.roles:
            return await interaction.response.send_message("❌ أنت تمتلك هذه الرتبة بالفعل.", ephemeral=True)

        new_balance = current_wallet - item_info['price']
        self.update_user_data(interaction.user.id, interaction.guild_id, wallet=new_balance)
        
        try:
            await interaction.user.add_roles(role)
        except discord.Forbidden:
            return await interaction.response.send_message("❌ ليس لدي صلاحية لإعطاء هذه الرتبة.", ephemeral=True)
        
        await interaction.response.send_message(f"🎉 تهانينا! لقد اشتريت بنجاح رتبة **{role.name}**.", ephemeral=True)

    @app_commands.command(name="additem", description="يضيف عنصرًا جديدًا إلى المتجر (للمشرفين).")
    @app_commands.describe(role="الرتبة التي سيتم شراؤها.", price="سعر العنصر.", item_name="اسم العنصر في المتجر.")
    @app_commands.check(is_admin_or_has_role)
    async def add_item(self, interaction: discord.Interaction, role: discord.Role, price: int, item_name: str):
        if price < 0:
            return await interaction.response.send_message("❌ لا يمكن أن يكون السعر سالبًا.", ephemeral=True)
        
        self.shop_items[item_name] = {"role_id": role.id, "price": price}
        self.save_shop()
        await interaction.response.send_message(f"✅ تمت إضافة **{item_name}** ({role.mention}) إلى المتجر بسعر **{price:,}** 💰.", ephemeral=True)

    @app_commands.command(name="removeitem", description="يزيل عنصرًا من المتجر (للمشرفين).")
    @app_commands.describe(item_name="اسم العنصر الذي تريد إزالته.")
    @app_commands.check(is_admin_or_has_role)
    async def remove_item(self, interaction: discord.Interaction, item_name: str):
        item_key = next((name for name in self.shop_items if name.lower() == item_name.lower()), None)
        if not item_key:
            return await interaction.response.send_message("❌ هذا العنصر غير موجود في المتجر.", ephemeral=True)
        
        self.shop_items.pop(item_key)
        self.save_shop()
        await interaction.response.send_message(f"✅ تمت إزالة **{item_key}** من المتجر.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Economy(bot))