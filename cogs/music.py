# cogs/music.py (النسخة النهائية مع إصلاح كل الأخطاء)
import discord
from discord.ext import commands
from discord import app_commands
import yt_dlp
import asyncio
from collections import deque
import datetime
import math
import lyrics_extractor
import os
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from .security import is_admin_or_has_role

# --- الإعدادات ---
guild_queues = {}
guild_now_playing = {}
guild_controller_messages = {}
loop_states = {}

try:
    sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=os.getenv("SPOTIPY_CLIENT_ID"), client_secret=os.getenv("SPOTIPY_CLIENT_SECRET")))
except Exception as e:
    print(f"[SPOTIFY ERROR] {e}"); sp = None
YTDL_OPTIONS = {'format': 'bestaudio/best', 'noplaylist': False, 'quiet': True, 'default_search': 'auto', 'source_address': '0.0.0.0'}
FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

def format_duration(seconds):
    if seconds is None: return "N/A"
    minutes, seconds = divmod(int(seconds), 60); return f"{minutes:02d}:{seconds:02d}"

async def play_next_song(guild):
    """تشغيل الأغنية التالية في قائمة الانتظار"""
    if guild.id in guild_queues and guild_queues[guild.id]:
        next_song = guild_queues[guild.id].popleft()
        guild_now_playing[guild.id] = next_song
        try:
            guild.voice_client.play(discord.FFmpegPCMAudio(source=next_song['url'], **FFMPEG_OPTIONS), after=lambda e: asyncio.run_coroutine_threadsafe(play_next_song(guild), guild.voice_client.client.loop))
        except Exception as e:
            print(f"[PLAYBACK ERROR] {e}")
            await play_next_song(guild)
    else:
        guild_now_playing[guild.id] = None

class MusicController(discord.ui.View):
    def __init__(self, music_cog):
        super().__init__(timeout=None)
        self.music_cog = music_cog
    
    @discord.ui.button(label="⏸️ / ⏯️", style=discord.ButtonStyle.blurple, custom_id="pause_resume")
    async def pause_resume_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("لا يوجد شيء قيد التشغيل حاليًا.", ephemeral=True)
        
        if vc.is_paused():
            vc.resume()
            await interaction.response.send_message("▶️ تم استئناف التشغيل.", ephemeral=True)
        else:
            vc.pause()
            await interaction.response.send_message("⏸️ تم إيقاف التشغيل مؤقتًا.", ephemeral=True)

    @discord.ui.button(label="⏭️", style=discord.ButtonStyle.secondary, custom_id="skip")
    async def skip_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("لا يوجد شيء لتخطيه.", ephemeral=True)

        vc.stop()
        await interaction.response.send_message("⏭️ تم تخطي الأغنية.", ephemeral=True)
    
    @discord.ui.button(label="⏹️", style=discord.ButtonStyle.red, custom_id="stop")
    async def stop_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("لا يوجد شيء لإيقافه.", ephemeral=True)

        vc.stop()
        guild_queues[interaction.guild.id].clear()
        await vc.disconnect()
        await interaction.response.send_message("⏹️ تم إيقاف التشغيل ومغادرة القناة الصوتية.", ephemeral=True)


class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        pass

    @app_commands.command(name="join", description="يجعل البوت ينضم إلى قناتك الصوتية.")
    async def join(self, interaction: discord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message("يجب أن تكون في قناة صوتية أولاً!", ephemeral=True)
        
        voice_channel = interaction.user.voice.channel
        
        if interaction.guild.voice_client is not None:
            await interaction.guild.voice_client.move_to(voice_channel)
            await interaction.response.send_message(f"تم الانتقال إلى قناة 🎙️ **{voice_channel.name}**")
        else:
            await voice_channel.connect()
            await interaction.response.send_message(f"تم الانضمام إلى قناة 🎙️ **{voice_channel.name}**")

    @app_commands.command(name="leave", description="يجعل البوت يغادر القناة الصوتية.")
    @app_commands.check(is_admin_or_has_role)
    async def leave(self, interaction: discord.Interaction):
        if interaction.guild.voice_client is None:
            return await interaction.response.send_message("أنا لست في قناة صوتية حاليًا.", ephemeral=True)

        guild_queues[interaction.guild.id].clear()
        await interaction.guild.voice_client.disconnect()
        await interaction.response.send_message("تمت مغادرة القناة الصوتية. إلى اللقاء!")

    @app_commands.command(name="play", description="تشغيل أغنية من يوتيوب أو سبوتيفاي.")
    @app_commands.describe(query="اسم الأغنية أو رابطها")
    async def play(self, interaction: discord.Interaction, query: str):
        if not interaction.user.voice:
            return await interaction.response.send_message("يجب أن تكون في قناة صوتية أولاً!", ephemeral=True)

        if interaction.guild.voice_client is None:
            await interaction.user.voice.channel.connect()
        elif interaction.guild.voice_client.channel != interaction.user.voice.channel:
            await interaction.guild.voice_client.move_to(interaction.user.voice.channel)

        if interaction.guild.voice_client is None:
            return await interaction.response.send_message("حدث خطأ أثناء الاتصال بالقناة الصوتية.")

        await interaction.response.defer()

        is_spotify = "spotify" in query
        search_query = query
        
        if is_spotify and sp:
            try:
                if "track" in query:
                    track_id = query.split('/')[-1].split('?')[0]
                    track_info = sp.track(track_id)
                    search_query = f"{track_info['name']} {track_info['artists'][0]['name']}"
                elif "playlist" in query:
                    playlist_id = query.split('/')[-1].split('?')[0]
                    playlist_info = sp.playlist_tracks(playlist_id)
                    songs_to_add = []
                    for item in playlist_info['items']:
                        track = item['track']
                        songs_to_add.append({'query': f"{track['name']} {track['artists'][0]['name']}"})
                    
                    if interaction.guild.id not in guild_queues:
                        guild_queues[interaction.guild.id] = deque()
                    
                    for song in songs_to_add:
                        with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:
                            info = await asyncio.to_thread(ydl.extract_info, song['query'], download=False)
                            song_info = info['entries'][0]
                            guild_queues[interaction.guild.id].append(song_info)
                    
                    if not interaction.guild.voice_client.is_playing() and not interaction.guild.voice_client.is_paused():
                        await play_next_song(interaction.guild)

                    return await interaction.followup.send(f"✅ تم إضافة قائمة التشغيل `{len(songs_to_add)}` أغنية إلى قائمة الانتظار.")
                
            except Exception as e:
                return await interaction.followup.send(f"❌ حدث خطأ في معالجة رابط سبوتيفاي: {e}")
        
        try:
            with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:
                info = await asyncio.to_thread(ydl.extract_info, search_query, download=False)
            
            # تحقق من وجود مفتاح 'entries'
            if 'entries' in info:
                song_info = info['entries'][0]
            else:
                song_info = info
            
            if interaction.guild.id not in guild_queues:
                guild_queues[interaction.guild.id] = deque()
            
            guild_queues[interaction.guild.id].append(song_info)
            
            if not interaction.guild.voice_client.is_playing() and not interaction.guild.voice_client.is_paused():
                await play_next_song(interaction.guild)
                embed = discord.Embed(
                    title="🎶 الآن قيد التشغيل",
                    description=f"**[{song_info['title']}]({song_info['webpage_url']})**",
                    color=discord.Color.green()
                )
                embed.set_thumbnail(url=song_info['thumbnail'])
                embed.add_field(name="المدة", value=format_duration(song_info['duration']), inline=True)
                embed.add_field(name="المصدر", value="YouTube", inline=True)
                await interaction.followup.send(embed=embed, view=MusicController(self))
            else:
                embed = discord.Embed(
                    title="✅ تمت الإضافة إلى قائمة الانتظار",
                    description=f"**[{song_info['title']}]({song_info['webpage_url']})**",
                    color=discord.Color.blue()
                )
                embed.set_thumbnail(url=song_info['thumbnail'])
                await interaction.followup.send(embed=embed)
        
        except Exception as e:
            await interaction.followup.send(f"❌ لم أتمكن من العثور على الأغنية: {e}")

    @app_commands.command(name="stop", description="يوقف الأغنية الحالية ويغادر القناة الصوتية.")
    @app_commands.check(is_admin_or_has_role)
    async def stop(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("لا يوجد شيء لإيقافه.", ephemeral=True)

        vc.stop()
        guild_queues[interaction.guild.id].clear()
        await vc.disconnect()
        await interaction.response.send_message("⏹️ تم إيقاف التشغيل ومغادرة القناة الصوتية.")

    @app_commands.command(name="skip", description="تخطي الأغنية الحالية.")
    @app_commands.check(is_admin_or_has_role)
    async def skip(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("لا يوجد شيء لتخطيه.", ephemeral=True)

        vc.stop()
        await interaction.response.send_message("⏭️ تم تخطي الأغنية.")

    @app_commands.command(name="queue", description="يعرض قائمة انتظار الأغاني.")
    async def queue_cmd(self, interaction: discord.Interaction):
        if not interaction.guild.id in guild_queues or not guild_queues[interaction.guild.id]:
            return await interaction.response.send_message("قائمة الانتظار فارغة.", ephemeral=True)

        queue_list = "\n".join([f"**{i+1}**. [{song['title']}]({song['webpage_url']})" for i, song in enumerate(list(guild_queues[interaction.guild.id]))])
        
        embed = discord.Embed(
            title="📋 قائمة الانتظار",
            description=queue_list,
            color=discord.Color.purple()
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="nowplaying", description="يعرض معلومات الأغنية الحالية.")
    async def nowplaying(self, interaction: discord.Interaction):
        if not interaction.guild.voice_client or not interaction.guild.voice_client.is_playing():
            return await interaction.response.send_message("لا يوجد شيء قيد التشغيل حاليًا.", ephemeral=True)

        current_song = guild_now_playing[interaction.guild.id]
        if not current_song:
            return await interaction.response.send_message("لا يوجد شيء قيد التشغيل حاليًا.", ephemeral=True)
        
        embed = discord.Embed(
            title="🎶 الآن قيد التشغيل",
            description=f"**[{current_song['title']}]({current_song['webpage_url']})**",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=current_song['thumbnail'])
        embed.add_field(name="المدة", value=format_duration(current_song['duration']), inline=True)
        embed.add_field(name="المصدر", value="YouTube", inline=True)
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="lyrics", description="يعرض كلمات الأغنية الحالية أو المحددة.")
    @app_commands.describe(query="اسم الأغنية (اختياري)")
    async def lyrics(self, interaction: discord.Interaction, query: str = None):
        await interaction.response.defer()
        
        if not query:
            if not interaction.guild.voice_client or not guild_now_playing.get(interaction.guild.id):
                return await interaction.followup.send("لا يوجد أغنية قيد التشغيل للحصول على كلماتها. يمكنك تحديد أغنية بالاسم.")
            query = guild_now_playing[interaction.guild.id]['title']
        
        try:
            lyrics = await asyncio.to_thread(lyrics_extractor.fetch_lyrics, query)
            if not lyrics:
                return await interaction.followup.send(f"❌ لم أتمكن من العثور على كلمات للأغنية: **{query}**")
            
            embed = discord.Embed(
                title=f"📜 كلمات الأغنية: {query}",
                description=lyrics,
                color=discord.Color.blue()
            )
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ حدث خطأ أثناء البحث عن الكلمات: {e}")

async def setup(bot):
    await bot.add_cog(Music(bot))