# Kenku Voice

Text-to-audio stitching application for D&D Kenku characters. Type what you want to say, and Kenku Voice will construct the speech from a database of recorded audio clips, mimicking the Kenku's ability to speak only through sounds they've heard.

## Features

- **Text to Stitched Audio**: Convert text input into audio by matching words to recorded clips
- **Phrase Matching**: Tries to match longer phrases first for more natural speech, falls back to word-by-word
- **Discord Integration**: Play generated audio directly in Discord voice channels
- **Speaker Preferences**: Prefer clips from specific speakers/characters
- **Expandable Vocabulary**: Add your own audio clips to grow the vocabulary

## Installation

### Prerequisites

- Python 3.11+
- FFmpeg (required for audio processing and Discord playback)

```bash
# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt install ffmpeg

# Linux (Fedora)
sudo dnf install ffmpeg
```

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd kenku_voice
```

2. Create and activate a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install the package:
```bash
pip install -e .
```

4. Initialize the database:
```bash
kenku db init
```

5. (Optional) Set up Discord bot:
```bash
cp .env.example .env
# Edit .env and add your DISCORD_TOKEN
```

## Quick Start

### 1. Record Some Test Clips

Generate a word list for recording:
```bash
python scripts/create_test_vocab.py > wordlist.txt
```

Record audio clips for each word and save them as WAV files:
- Option A: Flat structure - `clips/hello.wav`, `clips/goodbye.wav`
- Option B: Organized - `clips/hello/hello_001_myvoice.wav`

### 2. Import Clips

```bash
kenku db import clips/ --speaker "my_character"
```

### 3. Generate Speech

```bash
kenku speak "hello friend"
```

This will create a WAV file in the `output/` directory.

### 4. (Optional) Play via Discord

Start the bot:
```bash
kenku-bot
```

In Discord, use `!kenku join` to have the bot join your voice channel.

Then send audio to Discord:
```bash
kenku speak "hello friend" --send
```

## CLI Reference

### Main Commands

```bash
# Convert text to audio
kenku speak "hello world" [OPTIONS]
  -o, --output PATH     # Output file path
  -s, --speaker NAME    # Prefer clips from specific speaker
  --send                # Send to Discord bot for playback
  --crossfade MS        # Crossfade duration (default: 50)
  --normalize           # Normalize audio volume (default: on)
  -v, --verbose         # Show matching details

# Database management
kenku db init           # Initialize database
kenku db stats          # Show statistics
kenku db import PATH    # Import clips from directory

# Clip management
kenku clips list [WORD] # List clips, optionally filter by word
kenku clips add PATH    # Add a single clip

# Bot interaction
kenku bot status        # Check bot status
kenku bot play PATH     # Send audio file to bot
```

### Discord Bot Commands

```
!kenku join      # Join your voice channel
!kenku leave     # Leave voice channel
!kenku stop      # Stop current playback
!kenku volume N  # Set volume (0-100)
!kenku status    # Show bot status
```

## Project Structure

```
kenku_voice/
├── kenku_voice/
│   ├── audio/
│   │   ├── matcher.py    # Text-to-clip matching
│   │   └── stitcher.py   # Audio concatenation
│   ├── bot/
│   │   └── main.py       # Discord bot + HTTP API
│   ├── cli/
│   │   └── main.py       # CLI commands
│   ├── db/
│   │   ├── models.py     # Database models
│   │   └── repository.py # Database operations
│   └── config.py         # Configuration
├── clips/                # Audio clip storage
├── output/               # Generated audio
├── data/                 # Database
└── scripts/              # Utility scripts
```

## Configuration

Environment variables (set in `.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DISCORD_TOKEN` | - | Discord bot token (required for bot) |
| `BOT_API_HOST` | `127.0.0.1` | Bot API host |
| `BOT_API_PORT` | `8420` | Bot API port |
| `DATABASE_PATH` | `data/kenku.db` | Database file path |
| `CLIPS_DIR` | `clips` | Audio clips directory |
| `OUTPUT_DIR` | `output` | Generated audio directory |
| `DEFAULT_CROSSFADE_MS` | `50` | Default crossfade duration |

## How It Works

1. **Text Normalization**: Input text is lowercased, punctuation removed (apostrophes kept)
2. **Phrase Matching**: Attempts to find matching phrases (up to 5 words) first
3. **Word Fallback**: Unmatched portions fall back to individual word matching
4. **Silence Insertion**: Unknown words are replaced with short silence
5. **Audio Stitching**: Matched clips are concatenated with crossfades
6. **Playback**: Output can be played locally or sent to Discord

## Development

Run tests:
```bash
pytest tests/ -v
```

## Future Plans

- [ ] Speech-to-text input (speak instead of type)
- [ ] Session recording integration (Craig Bot)
- [ ] Automatic clip extraction from recordings
- [ ] In-character vs out-of-character detection
- [ ] Real-time voice processing
- [ ] Web interface for clip management

## License

MIT
