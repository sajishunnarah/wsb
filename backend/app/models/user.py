"""User model for Reddit users."""

from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from ..database import Base


class User(Base):
    """Reddit user who has made stock recommendations."""
    
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    reddit_username = Column(String(255), unique=True, nullable=False, index=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    cached_stats = Column(JSONB, default=dict)
    stats_updated_at = Column(DateTime)
    
    # Relationships
    posts = relationship("Post", back_populates="user", lazy="dynamic")
    recommendations = relationship("Recommendation", back_populates="user", lazy="dynamic")
    
    __table_args__ = (
        Index("ix_users_stats_updated_at", "stats_updated_at"),
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.reddit_username})>"
