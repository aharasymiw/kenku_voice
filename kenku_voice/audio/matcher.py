"""Text-to-clip matching logic for Kenku Voice."""

import re
from dataclasses import dataclass
from typing import Optional

from kenku_voice.db.repository import ClipRepository


@dataclass
class MatchResult:
    """Result of matching a word or phrase to an audio clip."""

    word: str  # The original word/phrase being matched
    clip_path: Optional[str]  # Path to the audio file, None if not found
    speaker: Optional[str]  # Speaker name, None if not found
    duration_ms: int  # Duration in ms (200ms default for silence)
    match_type: str  # "exact_phrase", "exact_word", "silence"

    @property
    def is_silence(self) -> bool:
        """Check if this match represents silence (no clip found)."""
        return self.match_type == "silence"


class ClipMatcher:
    """Matches input text to audio clips using phrase-first, word-fallback strategy."""

    # Maximum number of words to try matching as a phrase
    MAX_PHRASE_LENGTH = 5

    # Duration of silence for missing words (in milliseconds)
    SILENCE_DURATION_MS = 200

    def __init__(self, repository: ClipRepository):
        """Initialize the matcher with a clip repository."""
        self.repo = repository

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for matching."""
        text = text.lower()
        # Keep apostrophes for contractions (don't, can't, etc.)
        text = re.sub(r"[^\w\s']", " ", text)
        return " ".join(text.split())

    def match(
        self,
        text: str,
        preferred_speaker: Optional[str] = None,
    ) -> list[MatchResult]:
        """
        Match text to audio clips.

        Strategy:
        1. Normalize the input text
        2. Try to match longest phrases first (up to MAX_PHRASE_LENGTH words)
        3. Fall back to individual word matching
        4. Return silence placeholder for unmatched words

        Args:
            text: The text to match to audio clips
            preferred_speaker: Optional speaker name to prefer

        Returns:
            Ordered list of MatchResult objects
        """
        normalized = self.normalize_text(text)
        words = normalized.split()

        if not words:
            return []

        results = []
        i = 0

        while i < len(words):
            matched = False

            # Try longest phrase match first, working down to single word
            for phrase_len in range(
                min(self.MAX_PHRASE_LENGTH, len(words) - i), 0, -1
            ):
                phrase = " ".join(words[i : i + phrase_len])

                # Try to find a clip for this phrase
                clip = self.repo.find_phrase(phrase, preferred_speaker)

                if clip:
                    # Get speaker name
                    speaker_name = None
                    if clip.speaker_id:
                        with self.repo.get_session() as session:
                            from kenku_voice.db.models import Speaker

                            speaker = (
                                session.query(Speaker)
                                .filter(Speaker.id == clip.speaker_id)
                                .first()
                            )
                            if speaker:
                                speaker_name = speaker.name

                    results.append(
                        MatchResult(
                            word=phrase,
                            clip_path=clip.file_path,
                            speaker=speaker_name,
                            duration_ms=clip.duration_ms or 0,
                            match_type=(
                                "exact_phrase" if phrase_len > 1 else "exact_word"
                            ),
                        )
                    )
                    i += phrase_len
                    matched = True
                    break

            # No match found - add silence placeholder
            if not matched:
                results.append(
                    MatchResult(
                        word=words[i],
                        clip_path=None,
                        speaker=None,
                        duration_ms=self.SILENCE_DURATION_MS,
                        match_type="silence",
                    )
                )
                i += 1

        return results

    def match_with_report(
        self,
        text: str,
        preferred_speaker: Optional[str] = None,
    ) -> tuple[list[MatchResult], dict]:
        """
        Match text and return a detailed report.

        Returns:
            Tuple of (results, report_dict)
        """
        results = self.match(text, preferred_speaker)

        # Generate report
        total = len(results)
        matched = sum(1 for r in results if not r.is_silence)
        missing = total - matched

        words_missing = [r.word for r in results if r.is_silence]

        report = {
            "input_text": text,
            "total_words": total,
            "matched_words": matched,
            "missing_words": missing,
            "match_rate": matched / total if total > 0 else 0,
            "words_not_found": words_missing,
            "speakers_used": list(
                set(r.speaker for r in results if r.speaker is not None)
            ),
        }

        return results, report
