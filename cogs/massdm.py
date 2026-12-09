import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import datetime
import json
import os
from .security import is_admin_or_has_role

class MassDmModal(discord.ui.Modal, title="كتابة الرسالة الجماعية"):
    def __init__(self, cog_instance, targets: list, initiator: discord.Member):
        super().__init__()
        self.cog_instance = cog_instance
        self.targets = targets
        self.initiator = initiator
        self.add_item(discord.ui.TextInput(label="عنوان الرسالة", required=True))
        self.add_item(discord.ui.TextInput(label="محتوى الرسالة", style=discord.TextStyle.long, required=True))

    async def callback(self, interaction: discord.Interaction):
        title = self.children[0].value
        message = self.children[1].value
        embed_to_send = discord.Embed(title=title, description=message, color=discord.Color.blue(), timestamp=datetime.datetime.now())
        embed_to_send.set_author(name=f"رسالة من إدارة سيرفر {interaction.guild.name}", icon_url=interaction.guild.icon.url)
        await interaction.response.send_message(f"🚀 **تم البدء!** سيتم إرسال **{len(self.targets)}** رسالة خاصة.", ephemeral=True)
        await self.cog_instance.send_mass_dms(interaction, self.targets, embed_to_send)

class DynamicDmView(discord.ui.View):
    def __init__(self, cog_instance, targets: list, initiator: discord.Member):
        super().__init__(timeout=180)
        self.cog_instance = cog_instance
        self.targets = targets
        self.initiator = initiator
        self.add_item(discord.ui.Button(label=f"إرسال لـ {len(self.targets)} عضو", style=discord.ButtonStyle.green, emoji="✅"))
        self.children[0].callback = self.start_dm_modal

    async def start_dm_modal(self, interaction: discord.Interaction):
        if interaction.user.id != self.initiator.id:
            return await interaction.response.send_message("❌ هذا الأمر خاص بـ `interaction.user.name`.", ephemeral=True)
        await interaction.response.send_modal(MassDmModal(self.cog_instance, self.targets, self.initiator))

class MassDM(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.current_tasks = {}

    @app_commands.command(name="massdm", description="بدء حملة رسائل خاصة تفاعلية")
    @app_commands.describe(target="الهدف: 'all' لجميع الأعضاء أو 'role' لرتبة معينة", role="الرتبة إذا كان الهدف 'role'")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def massdm(self, interaction: discord.Interaction, target: str, role: discord.Role = None):
        target_str = target.lower()
        targets = []
        
        if target_str == "all":
            targets = [m for m in interaction.guild.members if not m.bot]
        elif target_str == "role":
            if not role:
                return await interaction.response.send_message("❌ خطأ: مع الهدف `role`، يجب عليك عمل منشن للرتبة.", ephemeral=True)
            targets = [m for m in role.members if not m.bot]
        else:
            return await interaction.response.send_message(f"❌ هدف غير معروف: `{target}`.", ephemeral=True)
        
        if not targets:
            return await interaction.response.send_message("لم يتم العثور على أي أعضاء للاستهداف.", ephemeral=True)

        embed = discord.Embed(
            title="🤔 هل أنت متأكد؟",
            description=f"سيتم إرسال رسالة خاصة لـ **{len(targets)}** عضو.\nملاحظة: هذه العملية قد تستغرق بعض الوقت وقد تتسبب في حظر البوت مؤقتًا من قِبل ديسكورد إذا تجاوزت الحدود.",
            color=discord.Color.red()
        )
        
        view = DynamicDmView(self, targets, interaction.user)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def send_mass_dms(self, interaction: discord.Interaction, targets: list, embed_to_send: discord.Embed):
        successful_dms = 0
        failed_dms = 0
        
        for i, member in enumerate(targets):
            try:
                await member.send(embed=embed_to_send)
                successful_dms += 1
                await asyncio.sleep(2)
            except discord.Forbidden:
                failed_dms += 1
            except Exception as e:
                print(f"Failed to send DM to {member.name}: {e}")
                failed_dms += 1
            
        final_embed = discord.Embed(
            title="✅ انتهى إرسال الرسائل الجماعية",
            description=f"**النتائج:**\n✅ تم الإرسال بنجاح: **{successful_dms}**\n❌ فشل الإرسال: **{failed_dms}**",
            color=discord.Color.green()
        )
        
        try:
            await interaction.followup.send(embed=final_embed, ephemeral=True)
        except:
            await interaction.channel.send(embed=final_embed)

async def setup(bot):
    await bot.add_cog(MassDM(bot))