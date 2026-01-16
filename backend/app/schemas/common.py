"""Common schemas used across multiple endpoints."""

from typing import Optional
from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Parameters for paginated list endpoints."""
    
    limit: int = Field(default=50, ge=1, le=100, description="Number of results per page")
    offset: int = Field(default=0, ge=0, description="Number of results to skip")


class GlobalStats(BaseModel):
    """Global platform statistics."""
    
    total_users: int = Field(description="Total number of tracked users")
    total_recommendations: int = Field(description="Total number of recommendations")
    unique_tickers: int = Field(description="Number of unique tickers mentioned")
    avg_return_1mo: Optional[float] = Field(description="Average 1-month return across all recommendations")
    avg_return_1yr: Optional[float] = Field(description="Average 1-year return across all recommendations")
    avg_return_current: Optional[float] = Field(description="Average current return across all recommendations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_users": 125000,
                "total_recommendations": 500000,
                "unique_tickers": 3500,
                "avg_return_1mo": 2.5,
                "avg_return_1yr": 15.3,
                "avg_return_current": 8.7
            }
        }
