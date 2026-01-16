"""Recommendation-related schemas."""

from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field


class RecommendationBase(BaseModel):
    """Base recommendation fields."""
    
    ticker: str = Field(description="Stock ticker symbol")
    recommended_at: datetime = Field(description="When the recommendation was made")


class RecommendationCreate(RecommendationBase):
    """Schema for creating a new recommendation."""
    
    post_id: int = Field(description="ID of the source post")
    user_id: int = Field(description="ID of the user who made the recommendation")


class RecommendationResponse(BaseModel):
    """Full recommendation details for API responses."""
    
    id: int
    ticker: str
    recommended_at: datetime
    
    # User info (denormalized for convenience)
    user_id: int
    reddit_username: Optional[str] = None
    
    # Post info
    post_id: int
    post_type: Optional[str] = None
    post_title: Optional[str] = None
    permalink: Optional[str] = None
    
    # Price data
    price_at_recommendation: Optional[float] = None
    price_1mo: Optional[float] = None
    price_1yr: Optional[float] = None
    price_current: Optional[float] = None
    
    # Returns (percentages)
    return_1mo: Optional[float] = None
    return_1yr: Optional[float] = None
    return_current: Optional[float] = None
    
    prices_updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "ticker": "GME",
                "recommended_at": "2020-08-12T15:30:00",
                "user_id": 1,
                "reddit_username": "DeepFValue",
                "post_id": 100,
                "post_type": "submission",
                "post_title": "GME YOLO Update",
                "permalink": "/r/wallstreetbets/comments/abc123",
                "price_at_recommendation": 4.50,
                "price_1mo": 5.20,
                "price_1yr": 325.00,
                "price_current": 28.50,
                "return_1mo": 15.56,
                "return_1yr": 7122.22,
                "return_current": 533.33,
                "prices_updated_at": "2024-06-20T10:00:00"
            }
        }


class RecommendationListResponse(BaseModel):
    """Paginated list of recommendations."""
    
    recommendations: List[RecommendationResponse]
    total: int
    limit: int
    offset: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "recommendations": [
                    {
                        "id": 1,
                        "ticker": "GME",
                        "recommended_at": "2020-08-12T15:30:00",
                        "user_id": 1,
                        "reddit_username": "DeepFValue",
                        "post_id": 100,
                        "return_current": 533.33
                    }
                ],
                "total": 500000,
                "limit": 50,
                "offset": 0
            }
        }


class TickerStatsResponse(BaseModel):
    """Statistics for a specific ticker."""
    
    ticker: str
    total_mentions: int
    unique_users: int
    avg_return_1mo: Optional[float] = None
    avg_return_1yr: Optional[float] = None
    avg_return_current: Optional[float] = None
    first_mention: Optional[datetime] = None
    last_mention: Optional[datetime] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "ticker": "GME",
                "total_mentions": 15000,
                "unique_users": 8500,
                "avg_return_1mo": 45.2,
                "avg_return_1yr": 180.5,
                "avg_return_current": 95.3,
                "first_mention": "2019-03-15T10:00:00",
                "last_mention": "2024-06-20T18:30:00"
            }
        }


class TickerDetailResponse(BaseModel):
    """Full ticker details with stats and recent recommendations."""
    
    stats: TickerStatsResponse
    recent_recommendations: List[RecommendationResponse]
