import discord
from discord.ext import commands
import yt_dlp
import asyncio
import os
from keep_alive import keep_alive

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

YDL_OPTIONS = {
    'format': 'bestaudio[acodec=opus][protocol=https]/bestaudio[protocol=https]/bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
    'source_address': '0.0.0.0',
}

FFMPEG_BEFORE_OPTS = '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -loglevel panic'


def extract_audio(url):
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(url, download=False)
        if 'entries' in info:
            info = info['entries'][0]
        formats = info.get('formats', [info])
        audio_url = None
        acodec = 'unknown'
        for f in reversed(formats):
            if f.get('acodec') != 'none' and f.get('vcodec') == 'none':
                audio_url = f.get('url')
                acodec = f.get('acodec', 'unknown')
                break
        if not audio_url:
            audio_url = info.get('url') or formats[-1]['url']
            acodec = info.get('acodec', 'unknown')
        print(f'[play] title={info["title"]} | codec={acodec} | url_ok={bool(audio_url)}')
        return info['title'], audio_url, acodec


@bot.event
async def on_ready():
    print(f'البوت شغال وصامل في القناة باسم: {bot.user}')


@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    content = message.content.strip()

    if content == "مين عمك":
        await message.channel.send("أبو رامي عمي وعمك!")
    if content == "هلا":
        await message.channel.send(f"يا هلا والله بـ {message.author.display_name}، نورت السيرفر!")
    if content == "السلام عليكم":
        await message.channel.send("وعليكم السلام ورحمة الله وبركاته")
    if content == "السلام عليكم ورحمة الله وربكاته":
        await message.channel.send("وعليكم السلام ورحمة الله وبركاته")
    if content == "السلام عليكم ورحمه الله وبركاته":
        await message.channel.send("وعليكم السلام ورحمة الله وبركاته")

    await bot.process_commands(message)


@bot.command()
async def join(ctx):
    if ctx.author.voice:
        channel = ctx.author.voice.channel
        if ctx.voice_client is not None:
            await ctx.voice_client.move_to(channel)
        else:
            await channel.connect(reconnect=True, timeout=None)
        await ctx.send("دخلت القناة وماني بخارج إلا بكلمة منك!")
    else:
        await ctx.send("ادخل فويس أول عشان ألحقك.")


@bot.command()
async def play(ctx, *, url):
    if not ctx.author.voice:
        await ctx.send("ادخل فويس أول عشان أشغل لك الأغنية.")
        return

    voice_channel = ctx.author.voice.channel

    if ctx.voice_client is None:
        vc = await voice_channel.connect()
    else:
        vc = ctx.voice_client
        if vc.channel != voice_channel:
            await vc.move_to(voice_channel)

    if vc.is_playing():
        vc.stop()

    async with ctx.typing():
        try:
            loop = asyncio.get_event_loop()
            title, audio_url, acodec = await loop.run_in_executor(None, extract_audio, url)

            # opus stream → codec='copy' means ffmpeg just passes bytes through
            # no transcoding = no CPU/memory spike = no gateway drops
            codec = 'copy' if 'opus' in acodec else 'auto'

            source = discord.FFmpegOpusAudio(
                audio_url,
                codec=codec,
                before_options=FFMPEG_BEFORE_OPTS,
                options='-vn'
            )
            vc.play(source)
            await ctx.send(f"جاري تشغيل: **{title}**")

        except Exception as e:
            print(f'[play error] {e}')
            await ctx.send(f"صار خطأ: {str(e)}")


@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.send("خرجت بناءً على طلبك، أشوفك على خير!")


token = os.environ.get('DISCORD_BOT_TOKEN')
if not token:
    raise RuntimeError('DISCORD_BOT_TOKEN environment variable is not set.')

keep_alive()
bot.run(token)
