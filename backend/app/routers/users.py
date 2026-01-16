"""Users API router."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Recommendation, Post
from ..schemas.user import UserResponse, UserDetailResponse, UserListResponse, UserStats
from ..services.stats_calculator import StatsCalculator

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=UserListResponse)
async def list_users(
    sort_by: str = Query(
        default="total_recommendations",
        description="Field to sort by",
        enum=["total_recommendations", "avg_return_current", "avg_return_1mo", "avg_return_1yr", "first_seen", "last_seen"]
    ),
    order: str = Query(default="desc", enum=["asc", "desc"]),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """
    List users with their stats.
    
    Supports sorting by various performance metrics.
    """
    # Get total count
    total = db.query(func.count(User.id)).scalar() or 0
    
    # Build query with stats from cached_stats
    query = db.query(User)
    
    # Sort by cached stats or timestamps
    if sort_by == "first_seen":
        query = query.order_by(User.first_seen.desc() if order == "desc" else User.first_seen.asc())
    elif sort_by == "last_seen":
        query = query.order_by(User.last_seen.desc() if order == "desc" else User.last_seen.asc())
    else:
        # For stats-based sorting, we need to join with recommendations
        # or use the cached_stats JSON field
        query = query.order_by(User.id.desc())  # Fallback for MVP
    
    users = query.offset(offset).limit(limit).all()
    
    # Convert to response format
    user_responses = []
    for user in users:
        stats = user.cached_stats or {}
        user_responses.append(UserResponse(
            id=user.id,
            reddit_username=user.reddit_username,
            first_seen=user.first_seen,
            last_seen=user.last_seen,
            total_recommendations=stats.get('total_recommendations'),
            avg_return_current=stats.get('avg_return_current'),
        ))
    
    return UserListResponse(
        users=user_responses,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{username}", response_model=UserDetailResponse)
async def get_user(
    username: str,
    db: Session = Depends(get_db)
):
    """
    Get a user's profile with detailed stats.
    """
    user = db.query(User).filter(User.reddit_username == username).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Calculate fresh stats or use cached
    calculator = StatsCalculator(db)
    stats_dict = user.cached_stats
    
    if not stats_dict:
        stats_dict = calculator.calculate_user_stats(user.id)
    
    # Convert to UserStats schema
    stats = UserStats(
        total_recommendations=stats_dict.get('total_recommendations', 0),
        avg_return_1mo=stats_dict.get('avg_return_1mo'),
        avg_return_1yr=stats_dict.get('avg_return_1yr'),
        avg_return_current=stats_dict.get('avg_return_current'),
        winning_1mo=stats_dict.get('winning_1mo', 0),
        winning_1yr=stats_dict.get('winning_1yr', 0),
        winning_current=stats_dict.get('winning_current', 0),
        win_rate_1mo=stats_dict.get('win_rate_1mo'),
        win_rate_1yr=stats_dict.get('win_rate_1yr'),
        win_rate_current=stats_dict.get('win_rate_current'),
        first_recommendation=stats_dict.get('first_recommendation'),
        last_recommendation=stats_dict.get('last_recommendation'),
    )
    
    return UserDetailResponse(
        id=user.id,
        reddit_username=user.reddit_username,
        first_seen=user.first_seen,
        last_seen=user.last_seen,
        stats=stats,
    )


@router.get("/{username}/recommendations")
async def get_user_recommendations(
    username: str,
    sort_by: str = Query(
        default="recommended_at",
        enum=["recommended_at", "return_current", "return_1mo", "return_1yr", "ticker"]
    ),
    order: str = Query(default="desc", enum=["asc", "desc"]),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get all recommendations made by a user.
    """
    user = db.query(User).filter(User.reddit_username == username).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Build query
    query = db.query(Recommendation).filter(Recommendation.user_id == user.id)
    
    # Apply sorting
    sort_column = getattr(Recommendation, sort_by, Recommendation.recommended_at)
    if order == "desc":
        query = query.order_by(sort_column.desc().nulls_last())
    else:
        query = query.order_by(sort_column.asc().nulls_last())
    
    # Get total
    total = query.count()
    
    # Get paginated results
    recommendations = query.offset(offset).limit(limit).all()
    
    # Format response
    rec_list = []
    for rec in recommendations:
        post = db.query(Post).filter(Post.id == rec.post_id).first()
        rec_list.append({
            "id": rec.id,
            "ticker": rec.ticker,
            "recommended_at": rec.recommended_at.isoformat() if rec.recommended_at else None,
            "user_id": rec.user_id,
            "reddit_username": user.reddit_username,
            "post_id": rec.post_id,
            "post_type": post.type if post else None,
            "post_title": post.title if post else None,
            "permalink": post.permalink if post else None,
            "price_at_recommendation": float(rec.price_at_recommendation) if rec.price_at_recommendation else None,
            "price_1mo": float(rec.price_1mo) if rec.price_1mo else None,
            "price_1yr": float(rec.price_1yr) if rec.price_1yr else None,
            "price_current": float(rec.price_current) if rec.price_current else None,
            "return_1mo": float(rec.return_1mo) if rec.return_1mo else None,
            "return_1yr": float(rec.return_1yr) if rec.return_1yr else None,
            "return_current": float(rec.return_current) if rec.return_current else None,
            "prices_updated_at": rec.prices_updated_at.isoformat() if rec.prices_updated_at else None,
        })
    
    return {
        "recommendations": rec_list,
        "total": total,
        "limit": limit,
        "offset": offset,
    }
