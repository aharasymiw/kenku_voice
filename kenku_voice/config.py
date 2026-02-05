"""Configuration management for Kenku Voice."""

import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _get_base_dir() -> Path:
    """Get the project base directory."""
    return Path(__file__).parent.parent


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    # Paths
    base_dir: Path = field(default_factory=_get_base_dir)
    clips_dir: Path = field(
        default_factory=lambda: _get_base_dir() / os.getenv("CLIPS_DIR", "clips")
    )
    output_dir: Path = field(
        default_factory=lambda: _get_base_dir() / os.getenv("OUTPUT_DIR", "output")
    )
    database_path: Path = field(
        default_factory=lambda: _get_base_dir()
        / os.getenv("DATABASE_PATH", "data/kenku.db")
    )

    # Discord
    discord_token: str = field(
        default_factory=lambda: os.getenv("DISCORD_TOKEN", "")
    )
    discord_guild_id: int | None = field(
        default_factory=lambda: (
            int(os.getenv("DISCORD_GUILD_ID"))
            if os.getenv("DISCORD_GUILD_ID")
            else None
        )
    )

    # Bot API
    bot_api_host: str = field(
        default_factory=lambda: os.getenv("BOT_API_HOST", "127.0.0.1")
    )
    bot_api_port: int = field(
        default_factory=lambda: int(os.getenv("BOT_API_PORT", "8420"))
    )

    # Audio defaults
    default_crossfade_ms: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_CROSSFADE_MS", "50"))
    )
    default_sample_rate: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_SAMPLE_RATE", "44100"))
    )

    # Logging
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )

    @property
    def bot_api_url(self) -> str:
        """Get the full bot API URL."""
        return f"http://{self.bot_api_host}:{self.bot_api_port}"

    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
