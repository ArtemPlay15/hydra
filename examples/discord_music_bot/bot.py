from __future__ import annotations

import asyncio
import logging
import os
from collections import deque
from dataclasses import dataclass
from typing import Deque

import discord
from discord.ext import commands
from dotenv import load_dotenv
import yt_dlp


load_dotenv()
logging.basicConfig(level=logging.INFO)


@dataclass
class Track:
    title: str
    stream_url: str
    webpage_url: str
    requested_by: str


class GuildMusicState:
    def __init__(self) -> None:
        self.queue: Deque[Track] = deque()
        self.now_playing: Track | None = None


intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
states: dict[int, GuildMusicState] = {}


YTDLP_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "default_search": "ytsearch",
}

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn",
}


async def extract_track(query: str, requested_by: str) -> Track:
    def _extract() -> Track:
        with yt_dlp.YoutubeDL(YTDLP_OPTIONS) as ydl:
            info = ydl.extract_info(query, download=False)
            if "entries" in info:
                info = info["entries"][0]
            return Track(
                title=info.get("title", "Unknown title"),
                stream_url=info["url"],
                webpage_url=info.get("webpage_url", query),
                requested_by=requested_by,
            )

    return await asyncio.to_thread(_extract)


def get_state(guild_id: int) -> GuildMusicState:
    if guild_id not in states:
        states[guild_id] = GuildMusicState()
    return states[guild_id]


async def play_next(ctx: commands.Context[commands.Bot]) -> None:
    state = get_state(ctx.guild.id)
    if not state.queue:
        state.now_playing = None
        await ctx.send("Очередь закончилась.")
        return

    track = state.queue.popleft()
    state.now_playing = track

    source = discord.FFmpegPCMAudio(track.stream_url, **FFMPEG_OPTIONS)

    def after_playing(error: Exception | None) -> None:
        if error:
            logging.exception("Ошибка воспроизведения", exc_info=error)
        bot.loop.create_task(play_next(ctx))

    ctx.voice_client.play(source, after=after_playing)
    await ctx.send(
        f"▶️ Сейчас играет: **{track.title}**\n"
        f"Запросил: {track.requested_by}\n"
        f"Ссылка: {track.webpage_url}"
    )


@bot.event
async def on_ready() -> None:
    print(f"Бот запущен как {bot.user}")


@bot.command(name="join")
async def join(ctx: commands.Context[commands.Bot]) -> None:
    if not ctx.author.voice:
        await ctx.send("Зайди в голосовой канал.")
        return

    channel = ctx.author.voice.channel
    if ctx.voice_client:
        await ctx.voice_client.move_to(channel)
    else:
        await channel.connect()

    await ctx.send(f"Подключился к {channel.name}")


@bot.command(name="play")
async def play(ctx: commands.Context[commands.Bot], *, query: str) -> None:
    if not ctx.author.voice:
        await ctx.send("Сначала зайди в голосовой канал.")
        return

    if not ctx.voice_client:
        await ctx.author.voice.channel.connect()

    await ctx.trigger_typing()
    try:
        track = await extract_track(query, str(ctx.author))
    except Exception:
        await ctx.send("Не удалось получить аудио по запросу.")
        return

    state = get_state(ctx.guild.id)
    state.queue.append(track)
    await ctx.send(f"➕ Добавлено в очередь: **{track.title}**")

    if not ctx.voice_client.is_playing() and not ctx.voice_client.is_paused():
        await play_next(ctx)


@bot.command(name="skip")
async def skip(ctx: commands.Context[commands.Bot]) -> None:
    if not ctx.voice_client or not ctx.voice_client.is_playing():
        await ctx.send("Сейчас ничего не играет.")
        return
    ctx.voice_client.stop()
    await ctx.send("⏭️ Трек пропущен.")


@bot.command(name="queue")
async def queue_(ctx: commands.Context[commands.Bot]) -> None:
    state = get_state(ctx.guild.id)
    if not state.queue:
        await ctx.send("Очередь пустая.")
        return

    lines = [f"{index + 1}. {track.title}" for index, track in enumerate(state.queue)]
    await ctx.send("**Очередь:**\n" + "\n".join(lines[:10]))


@bot.command(name="stop")
async def stop(ctx: commands.Context[commands.Bot]) -> None:
    state = get_state(ctx.guild.id)
    state.queue.clear()

    if ctx.voice_client:
        await ctx.voice_client.disconnect()
    await ctx.send("⏹️ Остановлено и отключено.")


if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("Укажите DISCORD_TOKEN в .env")

    bot.run(token)
