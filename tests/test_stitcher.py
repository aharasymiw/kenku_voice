"""Tests for the AudioStitcher."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from kenku_voice.audio.stitcher import AudioStitcher
from kenku_voice.audio.matcher import MatchResult


class TestAudioStitcherInit:
    """Tests for AudioStitcher initialization."""

    def test_default_values(self):
        """Test default initialization values."""
        stitcher = AudioStitcher()
        assert stitcher.crossfade_ms == 50
        assert stitcher.normalize is True
        assert stitcher.silence_duration_ms == 200

    def test_custom_values(self):
        """Test custom initialization values."""
        stitcher = AudioStitcher(
            crossfade_ms=100,
            normalize=False,
            silence_duration_ms=300,
        )
        assert stitcher.crossfade_ms == 100
        assert stitcher.normalize is False
        assert stitcher.silence_duration_ms == 300


class TestAudioStitcherStitch:
    """Tests for audio stitching."""

    def test_stitch_empty_raises(self):
        """Test that stitching empty list raises ValueError."""
        stitcher = AudioStitcher()
        with pytest.raises(ValueError, match="No clips to stitch"):
            stitcher.stitch([], Path("output.wav"))

    @patch("kenku_voice.audio.stitcher.AudioSegment")
    @patch("kenku_voice.audio.stitcher.pydub_normalize")
    def test_stitch_single_clip(self, mock_normalize, mock_audio_segment, tmp_path):
        """Test stitching a single clip."""
        # Setup mocks
        mock_segment = MagicMock()
        mock_segment.__len__ = MagicMock(return_value=500)
        mock_audio_segment.from_wav.return_value = mock_segment
        mock_audio_segment.empty.return_value = MagicMock(__len__=MagicMock(return_value=0))
        mock_normalize.return_value = mock_segment

        stitcher = AudioStitcher()
        clips = [
            MatchResult(
                word="hello",
                clip_path="clips/hello/hello_001.wav",
                speaker="test",
                duration_ms=500,
                match_type="exact_word",
            )
        ]

        output_path = tmp_path / "output.wav"

        # Create a fake clip file
        clip_path = tmp_path / "clips" / "hello" / "hello_001.wav"
        clip_path.parent.mkdir(parents=True, exist_ok=True)
        clip_path.touch()

        with patch.object(Path, "is_absolute", return_value=False):
            result = stitcher.stitch(clips, output_path, base_path=tmp_path)

        assert result == output_path
        mock_segment.export.assert_called_once()

    @patch("kenku_voice.audio.stitcher.AudioSegment")
    def test_stitch_silence_clip(self, mock_audio_segment, tmp_path):
        """Test stitching handles silence clips."""
        mock_silence = MagicMock()
        mock_silence.__len__ = MagicMock(return_value=200)
        mock_audio_segment.silent.return_value = mock_silence
        mock_audio_segment.empty.return_value = MagicMock(__len__=MagicMock(return_value=0))

        stitcher = AudioStitcher(normalize=False)
        clips = [
            MatchResult(
                word="unknown",
                clip_path=None,
                speaker=None,
                duration_ms=200,
                match_type="silence",
            )
        ]

        output_path = tmp_path / "output.wav"
        stitcher.stitch(clips, output_path)

        mock_audio_segment.silent.assert_called_once_with(duration=200)


class TestAudioStitcherStitchFiles:
    """Tests for direct file stitching."""

    def test_stitch_files_empty_raises(self):
        """Test that stitching empty file list raises ValueError."""
        stitcher = AudioStitcher()
        with pytest.raises(ValueError, match="No files to stitch"):
            stitcher.stitch_files([], Path("output.wav"))


class TestAudioStitcherDuration:
    """Tests for duration calculation."""

    def test_get_duration_empty(self):
        """Test duration of empty clip list."""
        stitcher = AudioStitcher()
        assert stitcher.get_duration_ms([]) == 0

    def test_get_duration_single_clip(self):
        """Test duration of single clip."""
        stitcher = AudioStitcher(crossfade_ms=50)
        clips = [
            MatchResult(
                word="hello",
                clip_path="test.wav",
                speaker="test",
                duration_ms=500,
                match_type="exact_word",
            )
        ]
        assert stitcher.get_duration_ms(clips) == 500

    def test_get_duration_multiple_clips_with_crossfade(self):
        """Test duration accounts for crossfade between clips."""
        stitcher = AudioStitcher(crossfade_ms=50)
        clips = [
            MatchResult(
                word="hello",
                clip_path="test1.wav",
                speaker="test",
                duration_ms=500,
                match_type="exact_word",
            ),
            MatchResult(
                word="world",
                clip_path="test2.wav",
                speaker="test",
                duration_ms=500,
                match_type="exact_word",
            ),
        ]
        # 500 + 500 - 50 (one crossfade) = 950
        assert stitcher.get_duration_ms(clips) == 950

    def test_get_duration_with_silence(self):
        """Test duration includes silence clips."""
        stitcher = AudioStitcher(crossfade_ms=50, silence_duration_ms=200)
        clips = [
            MatchResult(
                word="hello",
                clip_path="test.wav",
                speaker="test",
                duration_ms=500,
                match_type="exact_word",
            ),
            MatchResult(
                word="unknown",
                clip_path=None,
                speaker=None,
                duration_ms=200,
                match_type="silence",
            ),
        ]
        # 500 + 200 - 50 = 650
        assert stitcher.get_duration_ms(clips) == 650
