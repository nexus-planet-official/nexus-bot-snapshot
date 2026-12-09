import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional

class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="يعرض قائمة بجميع أوامر البوت أو معلومات عن أمر محدد.")
    @app_commands.describe(command_name="اسم الأمر الذي تريد معرفة المزيد عنه (اختياري).")
    async def help_command(self, interaction: discord.Interaction, command_name: Optional[str] = None):
        if command_name is None:
            embed = discord.Embed(
                title="📜 قائمة أوامر البوت",
                description="استخدم `/help <command>` للحصول على المزيد من المعلومات حول أمر محدد.",
                color=0x5865F2
            )
            if self.bot.user.avatar:
                embed.set_thumbnail(url=self.bot.user.avatar.url)
            
            cog_emojis = {
                "Security": "🛡️", "Voice": "🔊", "Music": "🎵",
                "Announce": "📢", "ActivityTracker": "📊", "AI": "🧠",
                "AutoResponses": "📝", "DevTools": "⚙️", "Help": "📜"
            }
            
            commands_by_cog = {}
            for command in self.bot.tree.get_commands():
                cog_name = command.cog.qualified_name if hasattr(command, 'cog') and command.cog else "بدون تصنيف"
                
                if cog_name not in commands_by_cog:
                    commands_by_cog[cog_name] = []
                commands_by_cog[cog_name].append(f" `/{command.name}`")
            
            for cog_name, commands_list in commands_by_cog.items():
                emoji = cog_emojis.get(cog_name, "🔹")
                embed.add_field(
                    name=f"{emoji} **{cog_name}**",
                    value=" ".join(commands_list),
                    inline=False
                )
        
            await interaction.response.send_message(embed=embed)
        
        else:
            command = discord.utils.get(self.bot.tree.get_commands(), name=command_name.lower())
            if not command:
                await interaction.response.send_message(f"❌ الأمر `/{command_name}` غير موجود.", ephemeral=True)
                return

            embed = discord.Embed(
                title=f"🔍 مساعدة: `/{command.name}`",
                description=command.description or "لا يوجد وصف متوفر لهذا الأمر.",
                color=0x5865F2
            )
            
            usage_parts = [f"/{command.name}"]
            for param in command.parameters:
                param_str = f"`<{param.display_name}>`"
                if not param.required:
                    param_str = f"`[{param.display_name}]`"
                usage_parts.append(param_str)
            
            embed.add_field(name="❓ الاستخدام", value=" ".join(usage_parts), inline=False)

            await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Help(bot))