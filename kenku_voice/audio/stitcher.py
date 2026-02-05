"""Audio stitching and concatenation for Kenku Voice."""

from pathlib import Path
from typing import Optional

from pydub import AudioSegment
from pydub.effects import normalize as pydub_normalize

from kenku_voice.audio.matcher import MatchResult


class AudioStitcher:
    """Stitches matched audio clips into a single output file."""

    def __init__(
        self,
        crossfade_ms: int = 50,
        normalize: bool = True,
        silence_duration_ms: int = 200,
    ):
        """
        Initialize the audio stitcher.

        Args:
            crossfade_ms: Duration of crossfade between clips in milliseconds
            normalize: Whether to normalize audio levels
            silence_duration_ms: Duration of silence for missing words
        """
        self.crossfade_ms = crossfade_ms
        self.normalize = normalize
        self.silence_duration_ms = silence_duration_ms

    def stitch(
        self,
        clips: list[MatchResult],
        output_path: Path | str,
        base_path: Optional[Path] = None,
    ) -> Path:
        """
        Stitch matched clips into a single audio file.

        Args:
            clips: List of MatchResult objects from ClipMatcher
            output_path: Path for the output WAV file
            base_path: Base directory for resolving clip paths (optional)

        Returns:
            Path to the generated audio file

        Raises:
            ValueError: If no clips are provided
        """
        if not clips:
            raise ValueError("No clips to stitch")

        output_path = Path(output_path)

        # Start with empty audio
        combined = AudioSegment.empty()

        for match in clips:
            if match.is_silence or match.clip_path is None:
                # Insert silence for missing words
                segment = AudioSegment.silent(duration=self.silence_duration_ms)
            else:
                # Resolve the clip path
                clip_path = Path(match.clip_path)
                if base_path and not clip_path.is_absolute():
                    clip_path = base_path / clip_path

                # Load the audio clip
                segment = AudioSegment.from_wav(str(clip_path))

                # Optionally normalize individual clip
                if self.normalize:
                    segment = pydub_normalize(segment)

            # Append with crossfade (skip crossfade for first clip or very short clips)
            if len(combined) == 0:
                combined = segment
            elif self.crossfade_ms > 0 and len(segment) > self.crossfade_ms * 2:
                # Only crossfade if segment is long enough
                combined = combined.append(segment, crossfade=self.crossfade_ms)
            else:
                combined = combined + segment

        # Final normalization pass
        if self.normalize and len(combined) > 0:
            combined = pydub_normalize(combined)

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Export as WAV
        combined.export(str(output_path), format="wav")

        return output_path

    def stitch_files(
        self,
        file_paths: list[Path | str],
        output_path: Path | str,
    ) -> Path:
        """
        Stitch audio files directly without MatchResult objects.

        Useful for simple concatenation of known files.

        Args:
            file_paths: List of paths to WAV files
            output_path: Path for the output WAV file

        Returns:
            Path to the generated audio file
        """
        if not file_paths:
            raise ValueError("No files to stitch")

        output_path = Path(output_path)
        combined = AudioSegment.empty()

        for file_path in file_paths:
            segment = AudioSegment.from_wav(str(file_path))

            if self.normalize:
                segment = pydub_normalize(segment)

            if len(combined) == 0:
                combined = segment
            elif self.crossfade_ms > 0 and len(segment) > self.crossfade_ms * 2:
                combined = combined.append(segment, crossfade=self.crossfade_ms)
            else:
                combined = combined + segment

        if self.normalize and len(combined) > 0:
            combined = pydub_normalize(combined)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        combined.export(str(output_path), format="wav")

        return output_path

    def get_duration_ms(self, clips: list[MatchResult], base_path: Optional[Path] = None) -> int:
        """
        Calculate the total duration of stitched audio without actually stitching.

        This is an estimate that accounts for crossfades.

        Args:
            clips: List of MatchResult objects
            base_path: Base directory for resolving clip paths

        Returns:
            Estimated duration in milliseconds
        """
        if not clips:
            return 0

        total_duration = 0
        clip_count = 0

        for match in clips:
            if match.is_silence or match.clip_path is None:
                total_duration += self.silence_duration_ms
            elif match.duration_ms:
                total_duration += match.duration_ms
            else:
                # If duration not cached, we'd need to read the file
                # For estimation, use a default
                total_duration += 500  # Assume 500ms average
            clip_count += 1

        # Subtract crossfade overlaps (one less than clip count)
        if clip_count > 1 and self.crossfade_ms > 0:
            total_duration -= self.crossfade_ms * (clip_count - 1)

        return max(0, total_duration)
