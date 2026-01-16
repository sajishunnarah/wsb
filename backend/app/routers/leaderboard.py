"""Leaderboard API router."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Recommendation
from ..schemas.leaderboard import LeaderboardEntry, LeaderboardResponse
from ..schemas.common import GlobalStats
from ..services.stats_calculator import StatsCalculator

router = APIRouter(prefix="/api", tags=["leaderboard"])


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(
    sort_by: str = Query(
        default="avg_return_current",
        description="Metric to rank users by",
        enum=["avg_return_1mo", "avg_return_1yr", "avg_return_current", "win_rate", "total_recommendations"]
    ),
    order: str = Query(default="desc", enum=["asc", "desc"]),
    period: str = Query(
        default="all",
        description="Time period for recommendations to consider",
        enum=["1mo", "1yr", "all"]
    ),
    min_recommendations: int = Query(
        default=5,
        ge=1,
        description="Minimum recommendations required to be ranked"
    ),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    Get the user leaderboard ranked by performance.
    
    Users must have at least `min_recommendations` to appear on the leaderboard.
    """
    calculator = StatsCalculator(db)
    
    # Map sort_by to actual column name
    sort_mapping = {
        "avg_return_1mo": "avg_return_1mo",
        "avg_return_1yr": "avg_return_1yr",
        "avg_return_current": "avg_return_current",
        "win_rate": "avg_return_current",  # Use avg_return as proxy for now
        "total_recommendations": "total_recommendations",
    }
    actual_sort = sort_mapping.get(sort_by, "avg_return_current")
    
    # Get leaderboard data
    entries_data = calculator.get_leaderboard_stats(
        sort_by=actual_sort,
        order=order,
        limit=limit,
        min_recommendations=min_recommendations,
    )
    
    # Convert to LeaderboardEntry objects with ranks
    entries = []
    for idx, data in enumerate(entries_data, start=1):
        entries.append(LeaderboardEntry(
            rank=idx,
            user_id=data['id'],
            reddit_username=data['reddit_username'],
            total_recommendations=data['total_recommendations'],
            avg_return_1mo=data.get('avg_return_1mo'),
            avg_return_1yr=data.get('avg_return_1yr'),
            avg_return_current=data.get('avg_return_current'),
            winning_current=data.get('winning_current', 0),
            win_rate=data.get('win_rate'),
            first_seen=data.get('first_seen'),
            last_seen=data.get('last_seen'),
        ))
    
    # Get total qualified users count
    total_qualified = db.query(
        func.count(func.distinct(Recommendation.user_id))
    ).filter(
        Recommendation.price_at_recommendation.isnot(None)
    ).group_by(
        Recommendation.user_id
    ).having(
        func.count(Recommendation.id) >= min_recommendations
    ).count()
    
    return LeaderboardResponse(
        entries=entries,
        sort_by=sort_by,
        order=order,
        min_recommendations=min_recommendations,
        total_qualified_users=total_qualified or 0,
    )


@router.get("/stats", response_model=GlobalStats)
async def get_global_stats(db: Session = Depends(get_db)):
    """
    Get global platform statistics.
    """
    calculator = StatsCalculator(db)
    stats = calculator.get_global_stats()
    
    return GlobalStats(
        total_users=stats['total_users'],
        total_recommendations=stats['total_recommendations'],
        unique_tickers=stats['unique_tickers'],
        avg_return_1mo=stats.get('avg_return_1mo'),
        avg_return_1yr=stats.get('avg_return_1yr'),
        avg_return_current=stats.get('avg_return_current'),
    )
