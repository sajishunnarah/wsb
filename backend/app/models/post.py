"""Post model for Reddit submissions and comments."""

from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from ..database import Base


class Post(Base):
    """Reddit submission or comment containing stock discussions."""
    
    __tablename__ = "posts"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    reddit_id = Column(String(50), unique=True, nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String(20), nullable=False)  # "submission" or "comment"
    created_utc = Column(DateTime, nullable=False, index=True)
    title = Column(Text)  # Only for submissions
    body = Column(Text)
    permalink = Column(String(500))
    raw_data = Column(JSONB)  # Full JSON from Reddit for future re-processing
    
    # Relationships
    user = relationship("User", back_populates="posts")
    recommendations = relationship("Recommendation", back_populates="post", lazy="dynamic")
    
    __table_args__ = (
        Index("ix_posts_user_created", "user_id", "created_utc"),
        Index("ix_posts_type_created", "type", "created_utc"),
    )
    
    def __repr__(self) -> str:
        return f"<Post(id={self.id}, reddit_id={self.reddit_id}, type={self.type})>"
