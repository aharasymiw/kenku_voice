"""SQLAlchemy models for Kenku Voice."""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    Index,
    create_engine,
)
from sqlalchemy.orm import relationship, declarative_base, Session

Base = declarative_base()


class Speaker(Base):
    """A voice source (person or character) that clips can be attributed to."""

    __tablename__ = "speakers"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text)
    source = Column(String(255))  # e.g., "LibriSpeech", "manual", "session_recording"
    created_at = Column(DateTime, default=datetime.utcnow)

    clips = relationship("Clip", back_populates="speaker", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Speaker(id={self.id}, name='{self.name}')>"


class Clip(Base):
    """An individual audio clip representing a word or short phrase."""

    __tablename__ = "clips"

    id = Column(Integer, primary_key=True)
    word = Column(String(255), nullable=False)  # Original word/phrase
    word_normalized = Column(
        String(255), nullable=False, index=True
    )  # Lowercase, stripped
    file_path = Column(String(512), unique=True, nullable=False)  # Relative path
    speaker_id = Column(Integer, ForeignKey("speakers.id"), nullable=False)
    duration_ms = Column(Integer)  # Duration in milliseconds
    sample_rate = Column(Integer, default=44100)
    channels = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    speaker = relationship("Speaker", back_populates="clips")

    def __repr__(self) -> str:
        return f"<Clip(id={self.id}, word='{self.word}', speaker='{self.speaker.name if self.speaker else None}')>"


# Index for fast word lookups
Index("idx_clips_word_normalized", Clip.word_normalized)


class Phrase(Base):
    """A multi-word phrase that maps to a single audio clip."""

    __tablename__ = "phrases"

    id = Column(Integer, primary_key=True)
    phrase = Column(Text, nullable=False)  # Original phrase
    phrase_normalized = Column(Text, nullable=False, index=True)  # Lowercase for matching
    clip_id = Column(Integer, ForeignKey("clips.id"), nullable=False)

    clip = relationship("Clip")

    def __repr__(self) -> str:
        return f"<Phrase(id={self.id}, phrase='{self.phrase}')>"


# Index for fast phrase lookups
Index("idx_phrases_normalized", Phrase.phrase_normalized)


def init_db(database_path: str) -> None:
    """Initialize the database and create all tables."""
    engine = create_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine)


def get_engine(database_path: str):
    """Get a SQLAlchemy engine for the given database path."""
    return create_engine(f"sqlite:///{database_path}")


def get_session(database_path: str) -> Session:
    """Get a new database session."""
    from sqlalchemy.orm import sessionmaker

    engine = get_engine(database_path)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()
