import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
import re

# --- فئة View الرئيسية لإنشاء التذكرة ---
class MainTicketView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        
    @discord.ui.select(
        cls=discord.ui.Select,
        placeholder="اختر نوع التذكرة...",
        custom_id="ticket_type_select",
        options=[
            discord.SelectOption(label="💡 استفسار", value="استفسار", emoji="💡"),
            discord.SelectOption(label="⚙️ دعم فني", value="دعم فني", emoji="⚙️"),
            discord.SelectOption(label="🤝 شراكة", value="شراكة", emoji="🤝"),
            discord.SelectOption(label="💰 شراء منتج", value="شراء منتج", emoji="💰"),
            discord.SelectOption(label="⚠️ بلاغ", value="بلاغ", emoji="⚠️"),
        ]
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        guild = interaction.guild
        member = interaction.user
        
        try:
            category_id = int(os.getenv("TICKET_CATEGORY_ID"))
            category = guild.get_channel(category_id)
        except (ValueError, TypeError):
            return await interaction.response.send_message("لم يتم تحديد فئة التذاكر بشكل صحيح في ملف .env.", ephemeral=True)

        if not category:
            return await interaction.response.send_message("فئة التذاكر غير موجودة. تأكد من صحة الـ ID.", ephemeral=True)

        existing_ticket = discord.utils.get(category.channels, name=f"ticket-{member.id}")
        if existing_ticket:
            return await interaction.response.send_message(f"لديك تذكرة مفتوحة بالفعل في {existing_ticket.mention}.", ephemeral=True)

        ticket_channel = await guild.create_text_channel(
            name=f"ticket-{member.id}",
            category=category,
            topic=f"تذكرة {select.values[0]} من {member.name}"
        )

        # الحل البديل: مزامنة الصلاحيات يدوياً بعد إنشاء القناة
        await ticket_channel.set_permissions(guild.default_role, overwrite=None)
        await ticket_channel.set_permissions(member, read_messages=True, send_messages=True)

        embed = discord.Embed(
            title=f"📬 تذكرة جديدة: {select.values[0]}",
            description=f"مرحبًا {member.mention}، تم فتح تذكرتك بنجاح.\nالرجاء وصف مشكلتك بالتفصيل هنا. سيقوم فريق الدعم بالرد عليك قريبًا.",
            color=discord.Color.blue()
        )
        embed.set_footer(text=f"نوع التذكرة: {select.values[0]}")
        
        support_role_id = int(os.getenv("TICKET_SUPPORT_ROLE_ID", 0))
        if support_role_id:
            support_role = guild.get_role(support_role_id)
            if support_role:
                await ticket_channel.send(f"{support_role.mention}")

        await ticket_channel.send(embed=embed, view=TicketControlsView())
        await interaction.response.send_message(f"تم إنشاء تذكرتك في {ticket_channel.mention}. يمكنك إغلاقها باستخدام زر `إغلاق` في القناة.", ephemeral=True)

# --- فئة View لأزرار التحكم في التذكرة ---
class TicketControlsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="إغلاق", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="close_ticket_button")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("هل أنت متأكد أنك تريد إغلاق التذكرة؟", view=ConfirmCloseView(), ephemeral=True)

    @discord.ui.button(label="إضافة عضو", style=discord.ButtonStyle.secondary, emoji="➕", custom_id="add_member_button")
    async def add_member_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AddMemberModal())

    @discord.ui.button(label="سحب عضو", style=discord.ButtonStyle.secondary, emoji="➖", custom_id="remove_member_button")
    async def remove_member_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RemoveMemberModal())

# --- فئة Modal لإضافة عضو ---
class AddMemberModal(discord.ui.Modal, title="إضافة عضو إلى التذكرة"):
    user_id_input = discord.ui.TextInput(
        label="أدخل مُعرِّف (ID) العضو",
        placeholder="مثال: 123456789012345678",
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        user_id = self.user_id_input.value
        try:
            member = interaction.guild.get_member(int(user_id))
            if not member:
                return await interaction.response.send_message("لم يتم العثور على عضو بهذا المعرّف في السيرفر.", ephemeral=True)
            
            await interaction.channel.set_permissions(member, read_messages=True, send_messages=True)
            await interaction.response.send_message(f"✅ تم إضافة {member.mention} إلى التذكرة.", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("مُعرِّف العضو غير صالح. الرجاء إدخال أرقام فقط.", ephemeral=True)

# --- فئة Modal لسحب عضو ---
class RemoveMemberModal(discord.ui.Modal, title="سحب عضو من التذكرة"):
    user_id_input = discord.ui.TextInput(
        label="أدخل مُعرِّف (ID) العضو",
        placeholder="مثال: 123456789012345678",
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        user_id = self.user_id_input.value
        try:
            member = interaction.guild.get_member(int(user_id))
            if not member:
                return await interaction.response.send_message("لم يتم العثور على عضو بهذا المعرّف في السيرفر.", ephemeral=True)
            
            await interaction.channel.set_permissions(member, overwrite=None)
            await interaction.response.send_message(f"✅ تم سحب {member.mention} من التذكرة.", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("مُعرِّف العضو غير صالح. الرجاء إدخال أرقام فقط.", ephemeral=True)

# --- فئة View لتأكيد إغلاق التذكرة ---
class ConfirmCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=30)
    
    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message:
            await self.message.edit(view=self)

    @discord.ui.button(label="تأكيد الإغلاق", style=discord.ButtonStyle.danger)
    async def confirm_close(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("جاري إغلاق التذكرة...", ephemeral=True)
        await interaction.channel.delete(reason=f"تم إغلاق التذكرة بواسطة {interaction.user.name}.")
        self.stop()

# --- فئة Cog الرئيسية للتذاكر ---
class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(MainTicketView(bot))
        self.bot.add_view(TicketControlsView())

    @app_commands.command(name="ticket_panel", description="يُرسل لوحة التحكم الخاصة بإنشاء التذاكر.")
    @app_commands.default_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="نظام التذاكر",
            description="الرجاء اختيار نوع التذكرة التي ترغب في فتحها.",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, view=MainTicketView(self.bot))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return

        channel = message.channel
        
        match = re.search(r"ticket-(\d+)", channel.name)
        if match:
            member_id = int(match.group(1))
            
            support_role_id = os.getenv("TICKET_SUPPORT_ROLE_ID")
            is_support_member = False
            try:
                if support_role_id and isinstance(message.author, discord.Member):
                    is_support_member = any(role.id == int(support_role_id) for role in message.author.roles)
            except (ValueError, TypeError):
                is_support_member = False

            if is_support_member:
                member = await self.bot.fetch_user(member_id)
                if member:
                    embed = discord.Embed(
                        title="📬 رد جديد من فريق الدعم",
                        description=f"قام **{message.author.name}** بالرد على تذكرتك في {message.channel.mention}",
                        color=discord.Color.green()
                    )
                    try:
                        await member.send(embed=embed)
                    except discord.Forbidden:
                        print(f"Failed to send DM to {member.name}. User has DMs disabled.")
            elif message.author.id == member_id:
                try:
                    support_role_id = int(os.getenv("TICKET_SUPPORT_ROLE_ID", 0))
                    support_role = message.guild.get_role(support_role_id)
                    
                    if support_role:
                        embed = discord.Embed(
                            title="🆕 رد جديد من العضو",
                            description=f"**العضو:** {message.author.mention}\n**التذكرة:** {message.channel.mention}",
                            color=discord.Color.blue()
                        )
                        
                        for member in support_role.members:
                            if not member.bot:
                                try:
                                    await member.send(embed=embed)
                                except discord.Forbidden:
                                    print(f"Failed to send DM to {member.name}. DMs are disabled.")
                    else:
                        print(f"WARNING: Support role with ID {support_role_id} not found.")

                except (ValueError, TypeError):
                    print("TICKET_SUPPORT_ROLE_ID is not a valid ID. Please check your .env file.")

async def setup(bot):
    await bot.add_cog(Tickets(bot))