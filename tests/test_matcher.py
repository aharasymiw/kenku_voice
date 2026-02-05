"""Tests for the ClipMatcher."""

import pytest
from unittest.mock import MagicMock, patch
from kenku_voice.audio.matcher import ClipMatcher, MatchResult


class TestClipMatcherNormalization:
    """Tests for text normalization."""

    def test_normalize_lowercase(self):
        """Test that text is converted to lowercase."""
        assert ClipMatcher.normalize_text("Hello World") == "hello world"

    def test_normalize_removes_punctuation(self):
        """Test that punctuation is removed."""
        assert ClipMatcher.normalize_text("Hello, world!") == "hello world"

    def test_normalize_preserves_apostrophes(self):
        """Test that apostrophes are preserved for contractions."""
        assert ClipMatcher.normalize_text("don't") == "don't"
        assert ClipMatcher.normalize_text("can't") == "can't"
        assert ClipMatcher.normalize_text("I'm") == "i'm"

    def test_normalize_collapses_whitespace(self):
        """Test that multiple spaces are collapsed."""
        assert ClipMatcher.normalize_text("hello    world") == "hello world"

    def test_normalize_strips_whitespace(self):
        """Test that leading/trailing whitespace is removed."""
        assert ClipMatcher.normalize_text("  hello world  ") == "hello world"

    def test_normalize_mixed(self):
        """Test normalization with mixed input."""
        assert ClipMatcher.normalize_text("Hello,  WORLD! How's it going?") == "hello world how's it going"


class TestClipMatcherMatching:
    """Tests for clip matching logic."""

    @pytest.fixture
    def mock_repo(self):
        """Create a mock repository."""
        repo = MagicMock()
        repo.normalize_text = ClipMatcher.normalize_text
        return repo

    @pytest.fixture
    def matcher(self, mock_repo):
        """Create a matcher with mock repository."""
        return ClipMatcher(mock_repo)

    def test_match_empty_text(self, matcher):
        """Test matching empty text returns empty list."""
        result = matcher.match("")
        assert result == []

    def test_match_single_word_found(self, matcher, mock_repo):
        """Test matching a single word that exists."""
        mock_clip = MagicMock()
        mock_clip.file_path = "clips/hello/hello_001.wav"
        mock_clip.duration_ms = 500
        mock_clip.speaker_id = 1

        mock_repo.find_phrase.return_value = mock_clip

        # Set up context manager for get_session
        mock_session = MagicMock()
        mock_repo.get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
        mock_repo.get_session.return_value.__exit__ = MagicMock(return_value=None)

        # Mock the speaker lookup
        mock_speaker = MagicMock()
        mock_speaker.name = "test_speaker"
        mock_session.query.return_value.filter.return_value.first.return_value = mock_speaker

        result = matcher.match("hello")

        assert len(result) == 1
        assert result[0].word == "hello"
        assert result[0].clip_path == "clips/hello/hello_001.wav"
        assert result[0].match_type == "exact_word"

    def test_match_single_word_not_found(self, matcher, mock_repo):
        """Test matching a word that doesn't exist returns silence."""
        mock_repo.find_phrase.return_value = None

        result = matcher.match("nonexistent")

        assert len(result) == 1
        assert result[0].word == "nonexistent"
        assert result[0].clip_path is None
        assert result[0].match_type == "silence"
        assert result[0].duration_ms == 200

    def test_match_multiple_words(self, matcher, mock_repo):
        """Test matching multiple words."""
        # First word found, second not found
        def find_phrase_side_effect(phrase, speaker=None):
            if phrase == "hello":
                mock_clip = MagicMock()
                mock_clip.file_path = "clips/hello/hello_001.wav"
                mock_clip.duration_ms = 500
                mock_clip.speaker_id = 1
                return mock_clip
            return None

        mock_repo.find_phrase.side_effect = find_phrase_side_effect

        mock_session = MagicMock()
        mock_repo.get_session.return_value.__enter__.return_value = mock_session
        mock_speaker = MagicMock()
        mock_speaker.name = "test"
        mock_session.query.return_value.filter.return_value.first.return_value = mock_speaker

        result = matcher.match("hello world")

        assert len(result) == 2
        assert result[0].word == "hello"
        assert result[0].match_type == "exact_word"
        assert result[1].word == "world"
        assert result[1].match_type == "silence"


class TestMatchResult:
    """Tests for MatchResult dataclass."""

    def test_is_silence_true(self):
        """Test is_silence returns True for silence match type."""
        result = MatchResult(
            word="test",
            clip_path=None,
            speaker=None,
            duration_ms=200,
            match_type="silence",
        )
        assert result.is_silence is True

    def test_is_silence_false_exact_word(self):
        """Test is_silence returns False for exact_word match type."""
        result = MatchResult(
            word="test",
            clip_path="test.wav",
            speaker="speaker",
            duration_ms=500,
            match_type="exact_word",
        )
        assert result.is_silence is False

    def test_is_silence_false_exact_phrase(self):
        """Test is_silence returns False for exact_phrase match type."""
        result = MatchResult(
            word="hello world",
            clip_path="test.wav",
            speaker="speaker",
            duration_ms=1000,
            match_type="exact_phrase",
        )
        assert result.is_silence is False
