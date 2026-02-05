"""CLI entry point for Kenku Voice."""

import time
from pathlib import Path

import click
import httpx

from kenku_voice.config import Config
from kenku_voice.db.repository import ClipRepository
from kenku_voice.audio.matcher import ClipMatcher
from kenku_voice.audio.stitcher import AudioStitcher


@click.group()
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Kenku Voice - Text to audio stitching for D&D Kenku characters."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = Config()


# ============================================================================
# Speak Command
# ============================================================================


@cli.command()
@click.argument("text")
@click.option("-o", "--output", type=click.Path(), help="Output file path")
@click.option("-s", "--speaker", help="Preferred speaker name")
@click.option("--send", is_flag=True, help="Send to Discord bot for playback")
@click.option("--crossfade", default=50, help="Crossfade duration in ms (default: 50)")
@click.option("--normalize/--no-normalize", default=True, help="Normalize audio volume")
@click.option("-v", "--verbose", is_flag=True, help="Show matching details")
@click.pass_context
def speak(
    ctx: click.Context,
    text: str,
    output: str | None,
    speaker: str | None,
    send: bool,
    crossfade: int,
    normalize: bool,
    verbose: bool,
) -> None:
    """Convert text to stitched audio from clip database."""
    config: Config = ctx.obj["config"]
    config.ensure_directories()

    # Check database exists
    if not config.database_path.exists():
        click.echo(
            "Database not found. Run 'kenku db init' first.",
            err=True,
        )
        raise SystemExit(1)

    # Initialize components
    repo = ClipRepository(config.database_path)
    matcher = ClipMatcher(repo)
    stitcher = AudioStitcher(crossfade_ms=crossfade, normalize=normalize)

    # Match text to clips
    if verbose:
        matched_clips, report = matcher.match_with_report(text, preferred_speaker=speaker)
        click.echo(f"Input: {text}")
        click.echo(f"Matched: {report['matched_words']}/{report['total_words']} words")
        if report["words_not_found"]:
            click.echo(f"Missing: {', '.join(report['words_not_found'])}")
        click.echo()
        for match in matched_clips:
            status = "FOUND" if not match.is_silence else "MISSING"
            click.echo(f"  [{status}] '{match.word}' -> {match.clip_path or '(silence)'}")
    else:
        matched_clips = matcher.match(text, preferred_speaker=speaker)

    # Check if we have any actual clips
    actual_clips = [m for m in matched_clips if not m.is_silence]
    if not actual_clips:
        click.echo("No matching clips found for any words.", err=True)
        raise SystemExit(1)

    # Generate output path
    if not output:
        timestamp = int(time.time())
        output = str(config.output_dir / f"kenku_{timestamp}.wav")

    output_path = Path(output)

    # Stitch audio
    try:
        result_path = stitcher.stitch(
            matched_clips,
            output_path,
            base_path=config.clips_dir,
        )
        click.echo(f"Generated: {result_path}")
    except Exception as e:
        click.echo(f"Error stitching audio: {e}", err=True)
        raise SystemExit(1)

    # Optionally send to bot
    if send:
        try:
            response = httpx.post(
                f"{config.bot_api_url}/play",
                json={"audio_path": str(result_path.absolute())},
                timeout=10.0,
            )
            if response.status_code == 200:
                click.echo("Sent to Discord bot for playback")
            else:
                click.echo(f"Bot error: {response.text}", err=True)
        except httpx.ConnectError:
            click.echo("Could not connect to Discord bot. Is it running?", err=True)
        except Exception as e:
            click.echo(f"Error sending to bot: {e}", err=True)


# ============================================================================
# Database Commands
# ============================================================================


@cli.group()
def db() -> None:
    """Database management commands."""
    pass


@db.command("init")
@click.pass_context
def db_init(ctx: click.Context) -> None:
    """Initialize the database."""
    config: Config = ctx.obj["config"]
    config.ensure_directories()

    repo = ClipRepository(config.database_path)
    repo.init_db()

    click.echo(f"Database initialized at: {config.database_path}")


@db.command("stats")
@click.pass_context
def db_stats(ctx: click.Context) -> None:
    """Show database statistics."""
    config: Config = ctx.obj["config"]

    if not config.database_path.exists():
        click.echo("Database not found. Run 'kenku db init' first.", err=True)
        raise SystemExit(1)

    repo = ClipRepository(config.database_path)
    stats = repo.get_stats()

    click.echo("Database Statistics:")
    click.echo(f"  Speakers: {stats['speakers']}")
    click.echo(f"  Clips: {stats['clips']}")
    click.echo(f"  Phrases: {stats['phrases']}")
    click.echo(f"  Unique words: {stats['unique_words']}")


@db.command("import")
@click.argument("path", type=click.Path(exists=True))
@click.option("-s", "--speaker", default="default", help="Speaker name for imported clips")
@click.pass_context
def db_import(ctx: click.Context, path: str, speaker: str) -> None:
    """Import clips from a directory.

    Expected structure: path/<word>/<word>_*.wav
    Or flat structure: path/<word>.wav
    """
    config: Config = ctx.obj["config"]

    if not config.database_path.exists():
        click.echo("Database not found. Run 'kenku db init' first.", err=True)
        raise SystemExit(1)

    repo = ClipRepository(config.database_path)
    import_path = Path(path)
    imported = 0

    # Try to import from nested structure first
    for word_dir in import_path.iterdir():
        if word_dir.is_dir():
            word = word_dir.name
            for wav_file in word_dir.glob("*.wav"):
                # Calculate relative path from clips_dir
                try:
                    rel_path = wav_file.relative_to(config.clips_dir)
                except ValueError:
                    # File is outside clips_dir, use absolute path
                    rel_path = wav_file

                repo.add_clip(
                    word=word,
                    file_path=str(rel_path),
                    speaker_name=speaker,
                )
                imported += 1
                click.echo(f"  Imported: {word} <- {wav_file.name}")

    # Also check for flat structure (word.wav files directly in path)
    for wav_file in import_path.glob("*.wav"):
        word = wav_file.stem  # filename without extension
        try:
            rel_path = wav_file.relative_to(config.clips_dir)
        except ValueError:
            rel_path = wav_file

        repo.add_clip(
            word=word,
            file_path=str(rel_path),
            speaker_name=speaker,
        )
        imported += 1
        click.echo(f"  Imported: {word} <- {wav_file.name}")

    click.echo(f"\nImported {imported} clips as speaker '{speaker}'")


# ============================================================================
# Clips Commands
# ============================================================================


@cli.group()
def clips() -> None:
    """Clip management commands."""
    pass


@clips.command("list")
@click.argument("word", required=False)
@click.pass_context
def clips_list(ctx: click.Context, word: str | None) -> None:
    """List available clips, optionally filtered by word."""
    config: Config = ctx.obj["config"]

    if not config.database_path.exists():
        click.echo("Database not found. Run 'kenku db init' first.", err=True)
        raise SystemExit(1)

    repo = ClipRepository(config.database_path)
    clip_list = repo.list_clips(word)

    if not clip_list:
        if word:
            click.echo(f"No clips found for word: {word}")
        else:
            click.echo("No clips in database. Import some with 'kenku db import'.")
        return

    click.echo(f"Found {len(clip_list)} clips:")
    for clip in clip_list:
        click.echo(f"  '{clip.word}' -> {clip.file_path}")


@clips.command("add")
@click.argument("path", type=click.Path(exists=True))
@click.option("-w", "--word", required=True, help="Word this clip represents")
@click.option("-s", "--speaker", default="default", help="Speaker name")
@click.pass_context
def clips_add(ctx: click.Context, path: str, word: str, speaker: str) -> None:
    """Add a single clip to the database."""
    config: Config = ctx.obj["config"]

    if not config.database_path.exists():
        click.echo("Database not found. Run 'kenku db init' first.", err=True)
        raise SystemExit(1)

    repo = ClipRepository(config.database_path)
    clip_path = Path(path)

    # Try to make path relative to clips_dir
    try:
        rel_path = clip_path.relative_to(config.clips_dir)
    except ValueError:
        rel_path = clip_path

    repo.add_clip(
        word=word,
        file_path=str(rel_path),
        speaker_name=speaker,
    )

    click.echo(f"Added clip: '{word}' -> {rel_path} (speaker: {speaker})")


# ============================================================================
# Bot Commands
# ============================================================================


@cli.group()
def bot() -> None:
    """Discord bot interaction commands."""
    pass


@bot.command("status")
@click.pass_context
def bot_status(ctx: click.Context) -> None:
    """Check Discord bot status."""
    config: Config = ctx.obj["config"]

    try:
        response = httpx.get(f"{config.bot_api_url}/status", timeout=5.0)
        if response.status_code == 200:
            status = response.json()
            click.echo("Bot Status:")
            click.echo(f"  Connected: {status.get('connected', False)}")
            click.echo(f"  Channel: {status.get('channel', 'None')}")
            click.echo(f"  Playing: {status.get('playing', False)}")
            click.echo(f"  Volume: {status.get('volume', 100)}%")
        else:
            click.echo(f"Bot returned error: {response.text}", err=True)
    except httpx.ConnectError:
        click.echo("Could not connect to Discord bot. Is it running?", err=True)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@bot.command("play")
@click.argument("path", type=click.Path(exists=True))
@click.pass_context
def bot_play(ctx: click.Context, path: str) -> None:
    """Send an audio file to the bot for playback."""
    config: Config = ctx.obj["config"]
    audio_path = Path(path).absolute()

    try:
        response = httpx.post(
            f"{config.bot_api_url}/play",
            json={"audio_path": str(audio_path)},
            timeout=10.0,
        )
        if response.status_code == 200:
            click.echo(f"Playing: {audio_path}")
        else:
            click.echo(f"Bot error: {response.text}", err=True)
    except httpx.ConnectError:
        click.echo("Could not connect to Discord bot. Is it running?", err=True)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


# ============================================================================
# Entry Point
# ============================================================================


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
