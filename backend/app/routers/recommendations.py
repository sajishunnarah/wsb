"""Recommendations API router."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, and_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Recommendation, Post
from ..schemas.recommendation import (
    RecommendationResponse, 
    RecommendationListResponse,
    TickerStatsResponse,
    TickerDetailResponse,
)
from ..services.stats_calculator import StatsCalculator

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/recommendations", response_model=RecommendationListResponse)
async def list_recommendations(
    sort_by: str = Query(
        default="recommended_at",
        description="Field to sort by",
        enum=["recommended_at", "return_current", "return_1mo", "return_1yr", "ticker"]
    ),
    order: str = Query(default="desc", enum=["asc", "desc"]),
    ticker: Optional[str] = Query(default=None, description="Filter by ticker symbol"),
    user: Optional[str] = Query(default=None, description="Filter by username"),
    from_date: Optional[datetime] = Query(default=None, description="Filter from date"),
    to_date: Optional[datetime] = Query(default=None, description="Filter to date"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """
    List all recommendations with filtering and sorting.
    """
    # Build base query
    query = db.query(Recommendation)
    
    # Apply filters
    if ticker:
        query = query.filter(Recommendation.ticker == ticker.upper())
    
    if user:
        user_obj = db.query(User).filter(User.reddit_username == user).first()
        if user_obj:
            query = query.filter(Recommendation.user_id == user_obj.id)
        else:
            # Return empty if user not found
            return RecommendationListResponse(
                recommendations=[],
                total=0,
                limit=limit,
                offset=offset,
            )
    
    if from_date:
        query = query.filter(Recommendation.recommended_at >= from_date)
    
    if to_date:
        query = query.filter(Recommendation.recommended_at <= to_date)
    
    # Get total count
    total = query.count()
    
    # Apply sorting
    sort_column = getattr(Recommendation, sort_by, Recommendation.recommended_at)
    if order == "desc":
        query = query.order_by(sort_column.desc().nulls_last())
    else:
        query = query.order_by(sort_column.asc().nulls_last())
    
    # Get paginated results
    recommendations = query.offset(offset).limit(limit).all()
    
    # Format response
    rec_list = []
    for rec in recommendations:
        user_obj = db.query(User).filter(User.id == rec.user_id).first()
        post = db.query(Post).filter(Post.id == rec.post_id).first()
        
        rec_list.append(RecommendationResponse(
            id=rec.id,
            ticker=rec.ticker,
            recommended_at=rec.recommended_at,
            user_id=rec.user_id,
            reddit_username=user_obj.reddit_username if user_obj else None,
            post_id=rec.post_id,
            post_type=post.type if post else None,
            post_title=post.title if post else None,
            permalink=post.permalink if post else None,
            price_at_recommendation=float(rec.price_at_recommendation) if rec.price_at_recommendation else None,
            price_1mo=float(rec.price_1mo) if rec.price_1mo else None,
            price_1yr=float(rec.price_1yr) if rec.price_1yr else None,
            price_current=float(rec.price_current) if rec.price_current else None,
            return_1mo=float(rec.return_1mo) if rec.return_1mo else None,
            return_1yr=float(rec.return_1yr) if rec.return_1yr else None,
            return_current=float(rec.return_current) if rec.return_current else None,
            prices_updated_at=rec.prices_updated_at,
        ))
    
    return RecommendationListResponse(
        recommendations=rec_list,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/recommendations/top")
async def get_top_recommendations(
    period: str = Query(
        default="current",
        description="Return period to rank by",
        enum=["1mo", "1yr", "current"]
    ),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get top performing recommendations.
    """
    # Map period to column
    column_map = {
        "1mo": Recommendation.return_1mo,
        "1yr": Recommendation.return_1yr,
        "current": Recommendation.return_current,
    }
    sort_column = column_map.get(period, Recommendation.return_current)
    
    # Query top recommendations
    query = db.query(Recommendation).filter(
        Recommendation.price_at_recommendation.isnot(None),
        sort_column.isnot(None)
    ).order_by(sort_column.desc()).limit(limit)
    
    recommendations = query.all()
    
    # Format response
    rec_list = []
    for rec in recommendations:
        user_obj = db.query(User).filter(User.id == rec.user_id).first()
        post = db.query(Post).filter(Post.id == rec.post_id).first()
        
        rec_list.append({
            "id": rec.id,
            "ticker": rec.ticker,
            "recommended_at": rec.recommended_at.isoformat() if rec.recommended_at else None,
            "user_id": rec.user_id,
            "reddit_username": user_obj.reddit_username if user_obj else None,
            "post_id": rec.post_id,
            "post_type": post.type if post else None,
            "post_title": post.title if post else None,
            "permalink": post.permalink if post else None,
            "price_at_recommendation": float(rec.price_at_recommendation) if rec.price_at_recommendation else None,
            "return_1mo": float(rec.return_1mo) if rec.return_1mo else None,
            "return_1yr": float(rec.return_1yr) if rec.return_1yr else None,
            "return_current": float(rec.return_current) if rec.return_current else None,
        })
    
    return {
        "recommendations": rec_list,
        "period": period,
        "limit": limit,
    }


@router.get("/tickers/{ticker}", response_model=TickerDetailResponse)
async def get_ticker(
    ticker: str,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get all information about a specific ticker.
    """
    ticker = ticker.upper()
    
    # Check if ticker has any recommendations
    exists = db.query(Recommendation).filter(Recommendation.ticker == ticker).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Ticker not found")
    
    # Get stats
    calculator = StatsCalculator(db)
    stats_dict = calculator.get_ticker_stats(ticker)
    
    stats = TickerStatsResponse(
        ticker=stats_dict['ticker'],
        total_mentions=stats_dict['total_mentions'],
        unique_users=stats_dict['unique_users'],
        avg_return_1mo=stats_dict.get('avg_return_1mo'),
        avg_return_1yr=stats_dict.get('avg_return_1yr'),
        avg_return_current=stats_dict.get('avg_return_current'),
        first_mention=stats_dict.get('first_mention'),
        last_mention=stats_dict.get('last_mention'),
    )
    
    # Get recent recommendations
    recent_recs = db.query(Recommendation).filter(
        Recommendation.ticker == ticker
    ).order_by(
        Recommendation.recommended_at.desc()
    ).limit(limit).all()
    
    rec_list = []
    for rec in recent_recs:
        user_obj = db.query(User).filter(User.id == rec.user_id).first()
        post = db.query(Post).filter(Post.id == rec.post_id).first()
        
        rec_list.append(RecommendationResponse(
            id=rec.id,
            ticker=rec.ticker,
            recommended_at=rec.recommended_at,
            user_id=rec.user_id,
            reddit_username=user_obj.reddit_username if user_obj else None,
            post_id=rec.post_id,
            post_type=post.type if post else None,
            post_title=post.title if post else None,
            permalink=post.permalink if post else None,
            price_at_recommendation=float(rec.price_at_recommendation) if rec.price_at_recommendation else None,
            price_1mo=float(rec.price_1mo) if rec.price_1mo else None,
            price_1yr=float(rec.price_1yr) if rec.price_1yr else None,
            price_current=float(rec.price_current) if rec.price_current else None,
            return_1mo=float(rec.return_1mo) if rec.return_1mo else None,
            return_1yr=float(rec.return_1yr) if rec.return_1yr else None,
            return_current=float(rec.return_current) if rec.return_current else None,
            prices_updated_at=rec.prices_updated_at,
        ))
    
    return TickerDetailResponse(
        stats=stats,
        recent_recommendations=rec_list,
    )


@router.get("/tickers")
async def list_tickers(
    sort_by: str = Query(
        default="total_mentions",
        enum=["total_mentions", "avg_return_current", "avg_return_1mo", "avg_return_1yr", "unique_users"]
    ),
    order: str = Query(default="desc", enum=["asc", "desc"]),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """
    List all tickers with aggregate stats.
    """
    # Get aggregate stats per ticker
    query = db.query(
        Recommendation.ticker,
        func.count(Recommendation.id).label('total_mentions'),
        func.count(func.distinct(Recommendation.user_id)).label('unique_users'),
        func.avg(Recommendation.return_1mo).label('avg_return_1mo'),
        func.avg(Recommendation.return_1yr).label('avg_return_1yr'),
        func.avg(Recommendation.return_current).label('avg_return_current'),
    ).filter(
        Recommendation.price_at_recommendation.isnot(None)
    ).group_by(
        Recommendation.ticker
    )
    
    # Get total count
    total = db.query(func.count(func.distinct(Recommendation.ticker))).scalar() or 0
    
    # Apply sorting
    sort_map = {
        "total_mentions": "total_mentions",
        "unique_users": "unique_users",
        "avg_return_current": "avg_return_current",
        "avg_return_1mo": "avg_return_1mo",
        "avg_return_1yr": "avg_return_1yr",
    }
    
    # For SQLAlchemy we need to construct the order dynamically
    if sort_by == "total_mentions":
        if order == "desc":
            query = query.order_by(func.count(Recommendation.id).desc())
        else:
            query = query.order_by(func.count(Recommendation.id).asc())
    elif sort_by == "unique_users":
        if order == "desc":
            query = query.order_by(func.count(func.distinct(Recommendation.user_id)).desc())
        else:
            query = query.order_by(func.count(func.distinct(Recommendation.user_id)).asc())
    else:
        sort_func = {
            "avg_return_current": func.avg(Recommendation.return_current),
            "avg_return_1mo": func.avg(Recommendation.return_1mo),
            "avg_return_1yr": func.avg(Recommendation.return_1yr),
        }.get(sort_by, func.count(Recommendation.id))
        
        if order == "desc":
            query = query.order_by(sort_func.desc().nulls_last())
        else:
            query = query.order_by(sort_func.asc().nulls_last())
    
    results = query.offset(offset).limit(limit).all()
    
    tickers = []
    for r in results:
        tickers.append({
            "ticker": r.ticker,
            "total_mentions": r.total_mentions,
            "unique_users": r.unique_users,
            "avg_return_1mo": float(r.avg_return_1mo) if r.avg_return_1mo else None,
            "avg_return_1yr": float(r.avg_return_1yr) if r.avg_return_1yr else None,
            "avg_return_current": float(r.avg_return_current) if r.avg_return_current else None,
        })
    
    return {
        "tickers": tickers,
        "total": total,
        "limit": limit,
        "offset": offset,
    }
