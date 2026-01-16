"""Recommendation model for stock picks."""

from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, Numeric, ForeignKey, Index
from sqlalchemy.orm import relationship

from ..database import Base


class Recommendation(Base):
    """A stock recommendation extracted from a Reddit post."""
    
    __tablename__ = "recommendations"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    post_id = Column(BigInteger, ForeignKey("posts.id"), nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False, index=True)
    ticker = Column(String(10), nullable=False, index=True)
    recommended_at = Column(DateTime, nullable=False, index=True)
    
    # Price data
    price_at_recommendation = Column(Numeric(12, 4))
    price_1mo = Column(Numeric(12, 4))
    price_1yr = Column(Numeric(12, 4))
    price_current = Column(Numeric(12, 4))
    
    # Pre-computed returns (percentage)
    return_1mo = Column(Numeric(8, 2))
    return_1yr = Column(Numeric(8, 2))
    return_current = Column(Numeric(8, 2))
    
    prices_updated_at = Column(DateTime)
    
    # Relationships
    post = relationship("Post", back_populates="recommendations")
    user = relationship("User", back_populates="recommendations")
    
    __table_args__ = (
        # For deduplication check: find user's last recommendation for a ticker
        Index("ix_recommendations_user_ticker_date", "user_id", "ticker", "recommended_at"),
        # For leaderboard queries
        Index("ix_recommendations_return_1mo", "return_1mo"),
        Index("ix_recommendations_return_1yr", "return_1yr"),
        Index("ix_recommendations_return_current", "return_current"),
        # For ticker page
        Index("ix_recommendations_ticker_date", "ticker", "recommended_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Recommendation(id={self.id}, ticker={self.ticker}, user_id={self.user_id})>"
