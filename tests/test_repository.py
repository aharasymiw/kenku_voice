"""Tests for the ClipRepository."""

import pytest
from pathlib import Path

from kenku_voice.db.repository import ClipRepository


@pytest.fixture
def temp_db(tmp_path) -> Path:
    """Create a temporary database path."""
    return tmp_path / "test.db"


@pytest.fixture
def repo(temp_db) -> ClipRepository:
    """Create a repository with initialized database."""
    repo = ClipRepository(temp_db)
    repo.init_db()
    return repo


class TestClipRepositoryInit:
    """Tests for repository initialization."""

    def test_init_creates_database(self, temp_db):
        """Test that init_db creates the database file."""
        repo = ClipRepository(temp_db)
        repo.init_db()
        assert temp_db.exists()

    def test_init_creates_parent_dirs(self, tmp_path):
        """Test that init_db creates parent directories."""
        db_path = tmp_path / "subdir" / "nested" / "test.db"
        repo = ClipRepository(db_path)
        repo.init_db()
        assert db_path.parent.exists()


class TestClipRepositoryNormalization:
    """Tests for text normalization."""

    def test_normalize_lowercase(self):
        """Test lowercase conversion."""
        assert ClipRepository.normalize_text("HELLO") == "hello"

    def test_normalize_removes_punctuation(self):
        """Test punctuation removal."""
        assert ClipRepository.normalize_text("hello, world!") == "hello world"

    def test_normalize_preserves_apostrophes(self):
        """Test apostrophe preservation."""
        assert ClipRepository.normalize_text("don't") == "don't"


class TestClipRepositorySpeakers:
    """Tests for speaker operations."""

    def test_create_speaker(self, repo):
        """Test creating a speaker."""
        speaker = repo.create_speaker("test_speaker", description="A test speaker")
        assert speaker.name == "test_speaker"
        assert speaker.description == "A test speaker"

    def test_get_speaker(self, repo):
        """Test retrieving a speaker."""
        repo.create_speaker("test_speaker")
        speaker = repo.get_speaker("test_speaker")
        assert speaker is not None
        assert speaker.name == "test_speaker"

    def test_get_speaker_not_found(self, repo):
        """Test retrieving non-existent speaker returns None."""
        speaker = repo.get_speaker("nonexistent")
        assert speaker is None

    def test_get_or_create_speaker_creates(self, repo):
        """Test get_or_create creates new speaker."""
        speaker = repo.get_or_create_speaker("new_speaker")
        assert speaker.name == "new_speaker"

    def test_get_or_create_speaker_gets_existing(self, repo):
        """Test get_or_create returns existing speaker."""
        repo.create_speaker("existing_speaker")
        speaker = repo.get_or_create_speaker("existing_speaker")
        assert speaker.name == "existing_speaker"

    def test_list_speakers(self, repo):
        """Test listing speakers."""
        repo.create_speaker("speaker1")
        repo.create_speaker("speaker2")
        speakers = repo.list_speakers()
        assert len(speakers) == 2


class TestClipRepositoryClips:
    """Tests for clip operations."""

    def test_add_clip(self, repo):
        """Test adding a clip."""
        clip = repo.add_clip(
            word="hello",
            file_path="clips/hello/hello_001.wav",
            speaker_name="test_speaker",
            duration_ms=500,
        )
        assert clip.word == "hello"
        assert clip.word_normalized == "hello"
        assert clip.file_path == "clips/hello/hello_001.wav"

    def test_add_clip_creates_speaker(self, repo):
        """Test that add_clip creates speaker if needed."""
        repo.add_clip(
            word="hello",
            file_path="test.wav",
            speaker_name="auto_created_speaker",
        )
        speaker = repo.get_speaker("auto_created_speaker")
        assert speaker is not None

    def test_find_clip(self, repo):
        """Test finding a clip."""
        repo.add_clip(
            word="hello",
            file_path="test.wav",
            speaker_name="test",
        )
        clip = repo.find_clip("hello")
        assert clip is not None
        assert clip.word == "hello"

    def test_find_clip_normalized(self, repo):
        """Test finding clip with different case."""
        repo.add_clip(
            word="Hello",
            file_path="test.wav",
            speaker_name="test",
        )
        clip = repo.find_clip("HELLO")
        assert clip is not None

    def test_find_clip_preferred_speaker(self, repo):
        """Test finding clip with speaker preference."""
        repo.add_clip(word="hello", file_path="test1.wav", speaker_name="speaker1")
        repo.add_clip(word="hello", file_path="test2.wav", speaker_name="speaker2")

        clip = repo.find_clip("hello", preferred_speaker="speaker2")
        assert clip is not None
        assert clip.file_path == "test2.wav"

    def test_find_clip_not_found(self, repo):
        """Test finding non-existent clip."""
        clip = repo.find_clip("nonexistent")
        assert clip is None

    def test_list_clips(self, repo):
        """Test listing all clips."""
        repo.add_clip(word="hello", file_path="test1.wav", speaker_name="test")
        repo.add_clip(word="world", file_path="test2.wav", speaker_name="test")
        clips = repo.list_clips()
        assert len(clips) == 2

    def test_list_clips_filtered(self, repo):
        """Test listing clips filtered by word."""
        repo.add_clip(word="hello", file_path="test1.wav", speaker_name="test")
        repo.add_clip(word="world", file_path="test2.wav", speaker_name="test")
        clips = repo.list_clips(word="hello")
        assert len(clips) == 1
        assert clips[0].word == "hello"

    def test_get_clip_count(self, repo):
        """Test getting clip count."""
        assert repo.get_clip_count() == 0
        repo.add_clip(word="hello", file_path="test.wav", speaker_name="test")
        assert repo.get_clip_count() == 1

    def test_get_unique_words(self, repo):
        """Test getting unique words."""
        repo.add_clip(word="hello", file_path="test1.wav", speaker_name="test")
        repo.add_clip(word="hello", file_path="test2.wav", speaker_name="test")
        repo.add_clip(word="world", file_path="test3.wav", speaker_name="test")
        words = repo.get_unique_words()
        assert len(words) == 2
        assert "hello" in words
        assert "world" in words


class TestClipRepositoryPhrases:
    """Tests for phrase operations."""

    def test_add_phrase(self, repo):
        """Test adding a phrase."""
        clip = repo.add_clip(
            word="hello world",
            file_path="test.wav",
            speaker_name="test",
        )
        phrase = repo.add_phrase("hello world", clip.id)
        assert phrase.phrase == "hello world"
        assert phrase.phrase_normalized == "hello world"

    def test_find_phrase(self, repo):
        """Test finding a phrase."""
        clip = repo.add_clip(
            word="hello world",
            file_path="test.wav",
            speaker_name="test",
        )
        repo.add_phrase("hello world", clip.id)

        found = repo.find_phrase("hello world")
        assert found is not None
        assert found.file_path == "test.wav"


class TestClipRepositoryStats:
    """Tests for statistics."""

    def test_get_stats_empty(self, repo):
        """Test stats on empty database."""
        stats = repo.get_stats()
        assert stats["speakers"] == 0
        assert stats["clips"] == 0
        assert stats["phrases"] == 0
        assert stats["unique_words"] == 0

    def test_get_stats_with_data(self, repo):
        """Test stats with data."""
        clip = repo.add_clip(word="hello", file_path="test.wav", speaker_name="test")
        repo.add_phrase("hello there", clip.id)

        stats = repo.get_stats()
        assert stats["speakers"] == 1
        assert stats["clips"] == 1
        assert stats["phrases"] == 1
        assert stats["unique_words"] == 1
