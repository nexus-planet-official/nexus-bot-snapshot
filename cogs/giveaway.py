# cogs/giveaway.py
import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import os
import random
import datetime
import asyncio
import argparse

from .security import is_admin_or_has_role
from project_paths import DATA_DIR

# --- Helper function to parse time strings (e.g., "1d", "12h", "30m") ---
def parse_duration(duration_str: str) -> int:
    unit_map = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
    unit = duration_str.lower()[-1]
    if unit in unit_map:
        try: return int(duration_str[:-1]) * unit_map[unit]
        except ValueError: return 0
    return 0

class Giveaway(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.giveaways_file = DATA_DIR / "giveaways.json"
        self.active_giveaways = self.load_giveaways()
        self.leveling_cog = None
        self.check_giveaways.start()

    def cog_unload(self):
        self.check_giveaways.cancel()
    
    def load_giveaways(self):
        try:
            with open(self.giveaways_file, 'r', encoding='utf-8') as f:
                return {int(k): v for k, v in json.load(f).items()}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_giveaways(self):
        with open(self.giveaways_file, 'w', encoding='utf-8') as f:
            json.dump(self.active_giveaways, f, indent=4, ensure_ascii=False)

    async def get_eligible_users(self, giveaway_data: dict, giveaway_message: discord.Message):
        users = [user for user in await discord.utils.get(giveaway_message.reactions, emoji="🎉").users().flatten() if not user.bot]
        
        eligible_users = []
        for user in users:
            member = giveaway_message.guild.get_member(user.id)
            if not member:
                continue

            # Check required roles
            if giveaway_data.get('req_roles'):
                if not any(role.id in giveaway_data['req_roles'] for role in member.roles):
                    continue
            
            # Check account age
            if giveaway_data.get('req_age'):
                if (datetime.datetime.now(datetime.timezone.utc) - member.created_at).total_seconds() < giveaway_data['req_age']:
                    continue
            
            eligible_users.append(member)
        return eligible_users
    
    @tasks.loop(minutes=1)
    async def check_giveaways(self):
        for msg_id, data in list(self.active_giveaways.items()):
            if datetime.datetime.now().timestamp() >= data['end_time']:
                try:
                    channel = self.bot.get_channel(data['channel_id'])
                    if not channel: continue
                    msg = await channel.fetch_message(msg_id)
                    eligible_users = await self.get_eligible_users(data, msg)
                    
                    winner = random.choice(eligible_users) if eligible_users else None
                    if winner:
                        await msg.channel.send(f"🎉 تهانينا، **{winner.mention}**! لقد فزت بـ **{data['prize']}**!")
                        new_embed = msg.embeds[0]
                        new_embed.description = f"الفائز: {winner.mention}\n[**انتقل إلى السحب**]({msg.jump_url})"
                        new_embed.set_footer(text="انتهى السحب!")
                        await msg.edit(embed=new_embed, view=None)
                    else:
                        await msg.channel.send("💔 لم يكن هناك أي فائز مؤهل في هذا السحب.")
                        new_embed = msg.embeds[0]
                        new_embed.description = "الفائز: لا يوجد فائزون مؤهلون."
                        new_embed.set_footer(text="انتهى السحب!")
                        await msg.edit(embed=new_embed, view=None)

                    self.active_giveaways.pop(msg_id)
                    self.save_giveaways()
                except Exception as e:
                    print(f"Error handling giveaway {msg_id}: {e}")
                    self.active_giveaways.pop(msg_id)
                    self.save_giveaways()
    
    @app_commands.command(name="gstart", description="ابدأ سحبًا جديدًا. (للمشرفين فقط)")
    @app_commands.describe(
        duration="مدة السحب (مثال: 1h, 30m, 1d)",
        winners="عدد الفائزين",
        prize="الجائزة",
        channel="القناة التي سيتم فيها السحب",
        role_requirement="الرتب المطلوبة للمشاركة (اختياري)",
    )
    @app_commands.check(is_admin_or_has_role)
    async def gstart(self, interaction: discord.Interaction, duration: str, winners: int, prize: str, channel: discord.TextChannel, role_requirement: str = None):
        if winners < 1 or winners > 10:
            return await interaction.response.send_message("يجب أن يكون عدد الفائزين بين 1 و 10.", ephemeral=True)
        
        duration_seconds = parse_duration(duration)
        if duration_seconds == 0:
            return await interaction.response.send_message("صيغة المدة غير صحيحة. استخدم `1h`, `30m`, `1d`.", ephemeral=True)
        
        req_roles_ids = []
        if role_requirement:
            for role_mention in role_requirement.split():
                role_id = int(role_mention.replace('<@&', '').replace('>', ''))
                req_roles_ids.append(role_id)
        
        end_time = datetime.datetime.now().timestamp() + duration_seconds
        end_time_string = f"<t:{int(end_time)}:R>"
        
        embed = discord.Embed(
            title=f"🎉 {prize} 🎉",
            description=f"اضغط على 🎉 للمشاركة!\n**ينتهي في:** {end_time_string}",
            color=discord.Color.gold()
        )
        embed.set_footer(text="حظًا سعيدًا للجميع!")
        
        msg = await channel.send(embed=embed)
        await msg.add_reaction("🎉")
        
        self.active_giveaways[msg.id] = {
            "channel_id": channel.id, "end_time": end_time, "winners": winners,
            "prize": prize, "message_id": msg.id, "req_roles": req_roles_ids
        }
        self.save_giveaways()
        
        await interaction.response.send_message(f"✅ تم بدء السحب في {channel.mention}.", ephemeral=True)

    @app_commands.command(name="greroll", description="إعادة سحب فائز آخر. (للمشرفين فقط)")
    @app_commands.describe(message_id="آيدي رسالة السحب الأصلية.")
    @app_commands.check(is_admin_or_has_role)
    async def greroll(self, interaction: discord.Interaction, message_id: str):
        try:
            giveaway_message = await interaction.channel.fetch_message(message_id)
        except discord.NotFound:
            return await interaction.response.send_message("لم أجد رسالة سحب بهذا المعرف.", ephemeral=True)
        
        if not giveaway_message.embeds or "انتهى السحب" not in giveaway_message.embeds[0].footer.text:
            return await interaction.response.send_message("هذا السحب لم ينته بعد.", ephemeral=True)
        
        reaction = discord.utils.get(giveaway_message.reactions, emoji="🎉")
        if not reaction:
            return await interaction.response.send_message("لا توجد تفاعلات.", ephemeral=True)
        
        eligible_users = await self.get_eligible_users(self.active_giveaways.get(int(message_id), {}), giveaway_message)
        
        if not eligible_users:
            return await interaction.response.send_message("لا يوجد أعضاء مؤهلون آخرون.", ephemeral=True)
        
        winner = random.choice(eligible_users)
        
        await interaction.response.send_message(f"🎉 الفائز الجديد هو **{winner.mention}**!", ephemeral=False)

async def setup(bot):
    await bot.add_cog(Giveaway(bot))