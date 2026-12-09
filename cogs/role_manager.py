import discord
from discord.ext import commands
import asyncio
from discord import app_commands

# نستورد دالة التحقق من صلاحيات المدير من ملف الحماية
from .security import is_admin_or_has_role

class RoleManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="roleall", description="إعطاء رتبة معينة لجميع أعضاء السيرفر.")
    @app_commands.guild_only()
    @app_commands.describe(role="الرتبة التي تريد إعطائها لجميع الأعضاء")
    @app_commands.check(is_admin_or_has_role)
    async def role_all(self, interaction: discord.Interaction, role: discord.Role):
        """
        يمنح رتبة محددة لجميع الأعضاء في السيرفر (باستثناء البوتات).
        """
        # التأكد من أن الرتبة قابلة للإدارة (رتبة البوت أعلى منها)
        if role >= interaction.guild.me.top_role:
            embed = discord.Embed(
                title="❌ خطأ في الصلاحيات",
                description=f"لا يمكنني إدارة رتبة **{role.name}** لأنها أعلى من رتبتي أو مساوية لها. الرجاء وضع رتبة البوت فوق هذه الرتبة.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        # رسالة التأكيد
        confirm_embed = discord.Embed(
            title="⚠️ تأكيد العملية",
            description=f"أنت على وشك إعطاء رتبة {role.mention} لجميع أعضاء السيرفر. هل أنت متأكد؟",
            color=discord.Color.yellow()
        )
        
        # defer لضمان أن البوت يرد على التفاعل
        await interaction.response.defer()
        
        # رسالة جاري العمل
        status_embed = discord.Embed(
            title="⏳ جاري توزيع الرتب...",
            description="التقدم: 0%",
            color=discord.Color.blue()
        )
        status_msg = await interaction.followup.send(embed=status_embed)

        success_count = 0
        fail_count = 0
        members_to_role = [member for member in interaction.guild.members if not member.bot]
        total_members = len(members_to_role)

        for i, member in enumerate(members_to_role):
            # تخطي الأعضاء الذين يمتلكون الرتبة بالفعل
            if role in member.roles:
                continue

            try:
                await member.add_roles(role, reason=f"تمت الإضافة بواسطة {interaction.user.name} باستخدام أمر roleall")
                success_count += 1
            except discord.Forbidden:
                fail_count += 1
            except Exception as e:
                fail_count += 1
                print(f"فشل في إعطاء الرتبة للعضو {member.id}: {e}")

            # تحديث الحالة كل 20 عضوًا لتجنب إغراق واجهة ديسكورد
            if (i + 1) % 20 == 0:
                progress_percentage = ((i + 1) / total_members) * 100
                status_embed.description = f"التقدم: {progress_percentage:.1f}%\n✅ نجح: {success_count} | ❌ فشل: {fail_count}"
                await status_msg.edit(embed=status_embed)
                await asyncio.sleep(1) # إعطاء واجهة ديسكورد فرصة للتنفس

        # التقرير النهائي
        final_embed = discord.Embed(
            title="✅ اكتملت عملية التوزيع",
            description=f"تم الانتهاء من توزيع رتبة {role.mention}.\n\n**النتائج:**\n- **نجح:** {success_count}\n- **فشل:** {fail_count}",
            color=discord.Color.green()
        )
        await status_msg.edit(embed=final_embed)

async def setup(bot):
    await bot.add_cog(RoleManager(bot))