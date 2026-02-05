"""Discord bot with FastAPI for Kenku Voice."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import discord
from discord.ext import commands
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

from kenku_voice.config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kenku_bot")


# ============================================================================
# Shared State
# ============================================================================


class BotState:
    """Shared state between Discord bot and FastAPI."""

    def __init__(self):
        self.voice_client: discord.VoiceClient | None = None
        self.current_audio: str | None = None
        self.volume: float = 1.0
        self.bot: commands.Bot | None = None


state = BotState()


# ============================================================================
# API Models
# ============================================================================


class PlayRequest(BaseModel):
    """Request to play an audio file."""

    audio_path: str


class StatusResponse(BaseModel):
    """Bot status response."""

    connected: bool
    channel: str | None
    playing: bool
    volume: int


# ============================================================================
# Discord Bot Setup
# ============================================================================


intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!kenku ", intents=intents)
state.bot = bot


@bot.event
async def on_ready():
    """Called when the bot is ready."""
    logger.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
    logger.info("------")


@bot.command(name="join")
async def join_voice(ctx: commands.Context):
    """Join the user's voice channel."""
    if not ctx.author.voice:
        await ctx.send("You're not in a voice channel!")
        return

    channel = ctx.author.voice.channel

    if state.voice_client and state.voice_client.is_connected():
        if state.voice_client.channel == channel:
            await ctx.send(f"Already in {channel.name}")
            return
        await state.voice_client.move_to(channel)
    else:
        state.voice_client = await channel.connect()

    await ctx.send(f"Joined {channel.name}")
    logger.info(f"Joined voice channel: {channel.name}")


@bot.command(name="leave")
async def leave_voice(ctx: commands.Context):
    """Leave the current voice channel."""
    if state.voice_client and state.voice_client.is_connected():
        channel_name = state.voice_client.channel.name
        await state.voice_client.disconnect()
        state.voice_client = None
        await ctx.send(f"Left {channel_name}")
        logger.info(f"Left voice channel: {channel_name}")
    else:
        await ctx.send("Not connected to a voice channel")


@bot.command(name="stop")
async def stop_playback(ctx: commands.Context):
    """Stop the current playback."""
    if state.voice_client and state.voice_client.is_playing():
        state.voice_client.stop()
        await ctx.send("Stopped playback")
        logger.info("Stopped playback")
    else:
        await ctx.send("Nothing is playing")


@bot.command(name="volume")
async def set_volume(ctx: commands.Context, volume: int):
    """Set the playback volume (0-100)."""
    if volume < 0 or volume > 100:
        await ctx.send("Volume must be between 0 and 100")
        return

    state.volume = volume / 100.0
    await ctx.send(f"Volume set to {volume}%")
    logger.info(f"Volume set to {volume}%")


@bot.command(name="status")
async def bot_status_cmd(ctx: commands.Context):
    """Show bot status."""
    connected = state.voice_client is not None and state.voice_client.is_connected()
    channel = state.voice_client.channel.name if connected else "None"
    playing = state.voice_client.is_playing() if connected else False

    await ctx.send(
        f"**Status**\n"
        f"Connected: {connected}\n"
        f"Channel: {channel}\n"
        f"Playing: {playing}\n"
        f"Volume: {int(state.volume * 100)}%"
    )


# ============================================================================
# FastAPI Setup
# ============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage Discord bot lifecycle alongside FastAPI."""
    config = Config()

    if not config.discord_token:
        logger.error("DISCORD_TOKEN not set! Bot will not start.")
        yield
        return

    # Start Discord bot in background
    bot_task = asyncio.create_task(bot.start(config.discord_token))
    logger.info("Starting Discord bot...")

    yield

    # Shutdown
    logger.info("Shutting down Discord bot...")
    if state.voice_client:
        await state.voice_client.disconnect()
    await bot.close()
    bot_task.cancel()
    try:
        await bot_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Kenku Voice Bot API",
    description="HTTP API for controlling the Kenku Voice Discord bot",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Get the bot's current status."""
    connected = state.voice_client is not None and state.voice_client.is_connected()

    return StatusResponse(
        connected=connected,
        channel=state.voice_client.channel.name if connected else None,
        playing=state.voice_client.is_playing() if connected else False,
        volume=int(state.volume * 100),
    )


@app.post("/play")
async def play_audio(request: PlayRequest):
    """Play an audio file in the connected voice channel."""
    if not state.voice_client or not state.voice_client.is_connected():
        raise HTTPException(status_code=400, detail="Not connected to a voice channel")

    audio_path = Path(request.audio_path)
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail=f"Audio file not found: {audio_path}")

    # Stop current playback if any
    if state.voice_client.is_playing():
        state.voice_client.stop()

    # Create audio source with volume control
    try:
        audio_source = discord.FFmpegPCMAudio(str(audio_path))
        audio_source = discord.PCMVolumeTransformer(audio_source, volume=state.volume)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading audio: {e}")

    # Play the audio
    state.voice_client.play(
        audio_source,
        after=lambda e: logger.error(f"Playback error: {e}") if e else None,
    )
    state.current_audio = str(audio_path)

    logger.info(f"Playing: {audio_path}")

    return {"status": "playing", "audio_path": str(audio_path)}


@app.post("/stop")
async def stop_audio():
    """Stop the current playback."""
    if state.voice_client and state.voice_client.is_playing():
        state.voice_client.stop()
        logger.info("Stopped playback via API")
        return {"status": "stopped"}

    return {"status": "nothing_playing"}


@app.post("/volume/{level}")
async def set_volume_api(level: int):
    """Set the playback volume (0-100)."""
    if level < 0 or level > 100:
        raise HTTPException(status_code=400, detail="Volume must be between 0 and 100")

    state.volume = level / 100.0
    logger.info(f"Volume set to {level}% via API")

    return {"status": "ok", "volume": level}


# ============================================================================
# Entry Point
# ============================================================================


def main():
    """Run the bot and API server."""
    config = Config()

    logger.info(f"Starting Kenku Voice Bot on {config.bot_api_host}:{config.bot_api_port}")

    uvicorn.run(
        app,
        host=config.bot_api_host,
        port=config.bot_api_port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
