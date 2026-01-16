"""User-related schemas."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class UserStats(BaseModel):
    """User aggregate statistics."""
    
    total_recommendations: int = Field(description="Total number of recommendations made")
    avg_return_1mo: Optional[float] = Field(description="Average 1-month return")
    avg_return_1yr: Optional[float] = Field(description="Average 1-year return")
    avg_return_current: Optional[float] = Field(description="Average current return")
    winning_1mo: int = Field(description="Number of profitable recommendations at 1 month")
    winning_1yr: int = Field(description="Number of profitable recommendations at 1 year")
    winning_current: int = Field(description="Number of currently profitable recommendations")
    win_rate_1mo: Optional[float] = Field(description="Percentage of profitable picks at 1 month")
    win_rate_1yr: Optional[float] = Field(description="Percentage of profitable picks at 1 year")
    win_rate_current: Optional[float] = Field(description="Percentage of currently profitable picks")
    first_recommendation: Optional[datetime] = Field(description="Date of first recommendation")
    last_recommendation: Optional[datetime] = Field(description="Date of most recent recommendation")


class UserResponse(BaseModel):
    """Basic user information returned in lists."""
    
    id: int
    reddit_username: str
    first_seen: Optional[datetime]
    last_seen: Optional[datetime]
    total_recommendations: Optional[int] = None
    avg_return_current: Optional[float] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "reddit_username": "DeepFValue",
                "first_seen": "2020-01-15T12:00:00",
                "last_seen": "2024-06-20T18:30:00",
                "total_recommendations": 42,
                "avg_return_current": 156.7
            }
        }


class UserDetailResponse(BaseModel):
    """Detailed user profile with stats."""
    
    id: int
    reddit_username: str
    first_seen: Optional[datetime]
    last_seen: Optional[datetime]
    stats: Optional[UserStats]
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """Paginated list of users."""
    
    users: List[UserResponse]
    total: int
    limit: int
    offset: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "users": [
                    {
                        "id": 1,
                        "reddit_username": "DeepFValue",
                        "first_seen": "2020-01-15T12:00:00",
                        "last_seen": "2024-06-20T18:30:00",
                        "total_recommendations": 42,
                        "avg_return_current": 156.7
                    }
                ],
                "total": 125000,
                "limit": 50,
                "offset": 0
            }
        }
