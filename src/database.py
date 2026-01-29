"""Database models and setup for DC-Intel."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    JSON,
    create_engine,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import get_settings

Base = declarative_base()


class LeadStatus(str, Enum):
    """Lead classification status."""
    HOT = "HOT"
    WARM = "WARM"
    IGNORE = "IGNORE"
    NEW = "NEW"


class DiscordServer(Base):
    """Discord server tracking model."""

    __tablename__ = "discord_servers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    server_id = Column(String(50), unique=True, nullable=True)
    name = Column(String(255), nullable=False)
    members = Column(Integer, default=0)
    niche = Column(String(100))
    source = Column(String(50), nullable=False)
    invite_link = Column(String(255), nullable=False, unique=True)
    
    # Discovery metadata
    discovered_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Pre-qualification scores
    keyword_score = Column(Float, default=0.0)
    activity_score = Column(Float, default=0.0)
    structure_score = Column(Float, default=0.0)
    
    # AI Analysis results
    pain_points = Column(JSON, default=list)
    suggested_bots = Column(JSON, default=list)
    automation_need_score = Column(Float, default=0.0)
    payment_likelihood = Column(Float, default=0.0)
    
    # Final scoring
    lead_score = Column(Float, default=0.0)
    lead_status = Column(String(20), default=LeadStatus.NEW.value)
    
    # Outreach tracking
    outreach_sent = Column(DateTime, nullable=True)
    outreach_response = Column(Text, nullable=True)
    
    # Raw data storage
    raw_metadata = Column(JSON, default=dict)
    analysis_raw = Column(JSON, default=dict)

    def __repr__(self):
        return f"<DiscordServer(name='{self.name}', members={self.members}, score={self.lead_score})>"


class AnalysisLog(Base):
    """Log of AI analysis runs."""

    __tablename__ = "analysis_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    server_id = Column(Integer, nullable=False)
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    model_used = Column(String(50), default="gemini-1.5-pro")
    tokens_used = Column(Integer, default=0)
    analysis_result = Column(JSON, default=dict)
    error = Column(Text, nullable=True)


class NotificationLog(Base):
    """Log of sent notifications."""

    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    notification_type = Column(String(50), nullable=False)  # 'hot_lead', 'daily_digest'
    channel = Column(String(50), nullable=False)  # 'slack', 'email'
    sent_at = Column(DateTime, default=datetime.utcnow)
    payload = Column(JSON, default=dict)
    success = Column(Integer, default=1)
    error = Column(Text, nullable=True)


# Async engine and session
settings = get_settings()
async_engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    """Initialize database tables."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncSession:
    """Get database session."""
    async with AsyncSessionLocal() as session:
        yield session
