"""Leaderboard-related schemas."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class LeaderboardEntry(BaseModel):
    """A single entry in the leaderboard."""
    
    rank: int = Field(description="Position in the leaderboard")
    user_id: int
    reddit_username: str
    total_recommendations: int = Field(description="Total number of recommendations")
    avg_return_1mo: Optional[float] = Field(description="Average 1-month return percentage")
    avg_return_1yr: Optional[float] = Field(description="Average 1-year return percentage")
    avg_return_current: Optional[float] = Field(description="Average current return percentage")
    winning_current: int = Field(description="Number of currently profitable picks")
    win_rate: Optional[float] = Field(description="Percentage of profitable picks")
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "rank": 1,
                "user_id": 1,
                "reddit_username": "DeepFValue",
                "total_recommendations": 42,
                "avg_return_1mo": 25.5,
                "avg_return_1yr": 450.2,
                "avg_return_current": 156.7,
                "winning_current": 38,
                "win_rate": 90.48,
                "first_seen": "2020-01-15T12:00:00",
                "last_seen": "2024-06-20T18:30:00"
            }
        }


class LeaderboardResponse(BaseModel):
    """Leaderboard response with ranked users."""
    
    entries: List[LeaderboardEntry]
    sort_by: str = Field(description="Field used for ranking")
    order: str = Field(description="Sort order (asc or desc)")
    min_recommendations: int = Field(description="Minimum recommendations required to be ranked")
    total_qualified_users: int = Field(description="Total users meeting the minimum requirement")
    
    class Config:
        json_schema_extra = {
            "example": {
                "entries": [
                    {
                        "rank": 1,
                        "user_id": 1,
                        "reddit_username": "DeepFValue",
                        "total_recommendations": 42,
                        "avg_return_current": 156.7,
                        "winning_current": 38,
                        "win_rate": 90.48
                    }
                ],
                "sort_by": "avg_return_current",
                "order": "desc",
                "min_recommendations": 5,
                "total_qualified_users": 15000
            }
        }
