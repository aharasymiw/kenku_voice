"""Database repository for clip and speaker operations."""

import re
from pathlib import Path
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from .models import Base, Speaker, Clip, Phrase


class ClipRepository:
    """Repository for managing audio clips and speakers in the database."""

    def __init__(self, database_path: str | Path):
        """Initialize the repository with a database path."""
        self.database_path = Path(database_path)
        self.engine = create_engine(f"sqlite:///{self.database_path}")
        self.SessionLocal = sessionmaker(bind=self.engine)

    def init_db(self) -> None:
        """Initialize the database schema."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for matching (lowercase, strip punctuation except apostrophes)."""
        text = text.lower()
        text = re.sub(r"[^\w\s']", " ", text)  # Keep apostrophes for contractions
        return " ".join(text.split())

    # Speaker operations

    def create_speaker(
        self,
        name: str,
        description: Optional[str] = None,
        source: Optional[str] = None,
    ) -> Speaker:
        """Create a new speaker."""
        with self.get_session() as session:
            speaker = Speaker(name=name, description=description, source=source)
            session.add(speaker)
            session.commit()
            session.refresh(speaker)
            return speaker

    def get_speaker(self, name: str) -> Optional[Speaker]:
        """Get a speaker by name."""
        with self.get_session() as session:
            return session.query(Speaker).filter(Speaker.name == name).first()

    def get_or_create_speaker(
        self,
        name: str,
        description: Optional[str] = None,
        source: Optional[str] = None,
    ) -> Speaker:
        """Get an existing speaker or create a new one."""
        speaker = self.get_speaker(name)
        if speaker:
            return speaker
        return self.create_speaker(name, description, source)

    def list_speakers(self) -> list[Speaker]:
        """List all speakers."""
        with self.get_session() as session:
            return session.query(Speaker).all()

    # Clip operations

    def add_clip(
        self,
        word: str,
        file_path: str | Path,
        speaker_name: str,
        duration_ms: Optional[int] = None,
        sample_rate: int = 44100,
        channels: int = 1,
    ) -> Clip:
        """Add a new clip to the database."""
        with self.get_session() as session:
            # Get or create the speaker
            speaker = session.query(Speaker).filter(Speaker.name == speaker_name).first()
            if not speaker:
                speaker = Speaker(name=speaker_name, source="manual")
                session.add(speaker)
                session.flush()

            clip = Clip(
                word=word,
                word_normalized=self.normalize_text(word),
                file_path=str(file_path),
                speaker_id=speaker.id,
                duration_ms=duration_ms,
                sample_rate=sample_rate,
                channels=channels,
            )
            session.add(clip)
            session.commit()
            session.refresh(clip)
            return clip

    def find_clip(
        self,
        word: str,
        preferred_speaker: Optional[str] = None,
    ) -> Optional[Clip]:
        """Find a clip for a given word, optionally preferring a specific speaker."""
        normalized = self.normalize_text(word)

        with self.get_session() as session:
            query = session.query(Clip).filter(Clip.word_normalized == normalized)

            if preferred_speaker:
                # Try preferred speaker first
                preferred = (
                    query.join(Speaker)
                    .filter(Speaker.name == preferred_speaker)
                    .first()
                )
                if preferred:
                    return preferred

            # Return any matching clip
            return query.first()

    def find_phrase(
        self,
        phrase: str,
        preferred_speaker: Optional[str] = None,
    ) -> Optional[Clip]:
        """Find a clip for a multi-word phrase."""
        normalized = self.normalize_text(phrase)

        with self.get_session() as session:
            # First check the phrases table
            phrase_match = (
                session.query(Phrase)
                .filter(Phrase.phrase_normalized == normalized)
                .first()
            )

            if phrase_match:
                clip = session.query(Clip).filter(Clip.id == phrase_match.clip_id).first()
                if clip:
                    # Check speaker preference
                    if preferred_speaker:
                        speaker = (
                            session.query(Speaker)
                            .filter(Speaker.id == clip.speaker_id)
                            .first()
                        )
                        if speaker and speaker.name == preferred_speaker:
                            return clip
                        # Try to find another phrase clip with preferred speaker
                        alt_phrases = (
                            session.query(Phrase)
                            .filter(Phrase.phrase_normalized == normalized)
                            .all()
                        )
                        for alt in alt_phrases:
                            alt_clip = (
                                session.query(Clip)
                                .filter(Clip.id == alt.clip_id)
                                .first()
                            )
                            if alt_clip:
                                alt_speaker = (
                                    session.query(Speaker)
                                    .filter(Speaker.id == alt_clip.speaker_id)
                                    .first()
                                )
                                if alt_speaker and alt_speaker.name == preferred_speaker:
                                    return alt_clip
                    return clip

            # Fall back to single-word clip lookup
            return self.find_clip(phrase, preferred_speaker)

    def list_clips(self, word: Optional[str] = None) -> list[Clip]:
        """List all clips, optionally filtered by word."""
        with self.get_session() as session:
            query = session.query(Clip)
            if word:
                normalized = self.normalize_text(word)
                query = query.filter(Clip.word_normalized == normalized)
            return query.all()

    def get_clip_count(self) -> int:
        """Get the total number of clips in the database."""
        with self.get_session() as session:
            return session.query(Clip).count()

    def get_unique_words(self) -> list[str]:
        """Get a list of unique words in the database."""
        with self.get_session() as session:
            results = session.query(Clip.word_normalized).distinct().all()
            return [r[0] for r in results]

    # Phrase operations

    def add_phrase(self, phrase: str, clip_id: int) -> Phrase:
        """Add a phrase mapping to an existing clip."""
        with self.get_session() as session:
            phrase_obj = Phrase(
                phrase=phrase,
                phrase_normalized=self.normalize_text(phrase),
                clip_id=clip_id,
            )
            session.add(phrase_obj)
            session.commit()
            session.refresh(phrase_obj)
            return phrase_obj

    # Statistics

    def get_stats(self) -> dict:
        """Get database statistics."""
        with self.get_session() as session:
            return {
                "speakers": session.query(Speaker).count(),
                "clips": session.query(Clip).count(),
                "phrases": session.query(Phrase).count(),
                "unique_words": len(self.get_unique_words()),
            }
