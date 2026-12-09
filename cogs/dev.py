import discord
from discord.ext import commands
from discord import app_commands
import os

# نستورد دالة التحقق من صلاحيات المدير
from .security import is_admin_or_has_role

class DevTools(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    # يمكن إزالة هذا الأمر بعد أن تقوم بالمزامنة الأولى
    @app_commands.command(name="sync", description="يزامن أوامر السلاش مع ديسكورد.")
    @app_commands.check(is_admin_or_has_role)
    async def sync_commands(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ تم مزامنة {len(synced)} أمرًا بنجاح!")
            print(f"Synced {len(synced)} slash commands.")
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ أثناء المزامنة: {e}")
            print(f"Sync failed: {e}")

async def setup(bot):
    await bot.add_cog(DevTools(bot))