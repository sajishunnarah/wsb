"""Stats calculation service for user aggregate statistics."""

import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from decimal import Decimal

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from ..models import User, Recommendation

logger = logging.getLogger(__name__)


class StatsCalculator:
    """Calculates and caches user statistics."""
    
    def __init__(self, db: Session):
        """
        Initialize the stats calculator.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def calculate_user_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Calculate aggregate statistics for a user.
        
        Args:
            user_id: The user's database ID
            
        Returns:
            Dictionary containing all computed statistics
        """
        # Query for aggregate stats
        stats = self.db.query(
            func.count(Recommendation.id).label('total_recommendations'),
            func.avg(Recommendation.return_1mo).label('avg_return_1mo'),
            func.avg(Recommendation.return_1yr).label('avg_return_1yr'),
            func.avg(Recommendation.return_current).label('avg_return_current'),
            func.sum(
                case(
                    (Recommendation.return_1mo > 0, 1),
                    else_=0
                )
            ).label('winning_1mo'),
            func.sum(
                case(
                    (Recommendation.return_1yr > 0, 1),
                    else_=0
                )
            ).label('winning_1yr'),
            func.sum(
                case(
                    (Recommendation.return_current > 0, 1),
                    else_=0
                )
            ).label('winning_current'),
            func.min(Recommendation.recommended_at).label('first_recommendation'),
            func.max(Recommendation.recommended_at).label('last_recommendation'),
        ).filter(
            Recommendation.user_id == user_id,
            Recommendation.price_at_recommendation.isnot(None)
        ).first()
        
        total = stats.total_recommendations or 0
        
        return {
            'total_recommendations': total,
            'avg_return_1mo': float(stats.avg_return_1mo) if stats.avg_return_1mo else None,
            'avg_return_1yr': float(stats.avg_return_1yr) if stats.avg_return_1yr else None,
            'avg_return_current': float(stats.avg_return_current) if stats.avg_return_current else None,
            'winning_1mo': stats.winning_1mo or 0,
            'winning_1yr': stats.winning_1yr or 0,
            'winning_current': stats.winning_current or 0,
            'win_rate_1mo': (stats.winning_1mo / total * 100) if total > 0 and stats.winning_1mo else None,
            'win_rate_1yr': (stats.winning_1yr / total * 100) if total > 0 and stats.winning_1yr else None,
            'win_rate_current': (stats.winning_current / total * 100) if total > 0 and stats.winning_current else None,
            'first_recommendation': stats.first_recommendation.isoformat() if stats.first_recommendation else None,
            'last_recommendation': stats.last_recommendation.isoformat() if stats.last_recommendation else None,
            'calculated_at': datetime.utcnow().isoformat(),
        }
    
    def update_user_cached_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Calculate and cache stats for a user.
        
        Args:
            user_id: The user's database ID
            
        Returns:
            The updated statistics
        """
        stats = self.calculate_user_stats(user_id)
        
        user = self.db.query(User).filter(User.id == user_id).first()
        if user:
            user.cached_stats = stats
            user.stats_updated_at = datetime.utcnow()
            self.db.commit()
        
        return stats
    
    def bulk_update_user_stats(self, user_ids: Optional[List[int]] = None) -> int:
        """
        Update cached stats for multiple users.
        
        Args:
            user_ids: List of user IDs to update. If None, updates all users.
            
        Returns:
            Number of users updated
        """
        query = self.db.query(User)
        if user_ids:
            query = query.filter(User.id.in_(user_ids))
        
        users = query.all()
        count = 0
        
        for user in users:
            try:
                self.update_user_cached_stats(user.id)
                count += 1
            except Exception as e:
                logger.error(f"Error updating stats for user {user.id}: {e}")
        
        return count
    
    def get_leaderboard_stats(
        self,
        sort_by: str = 'avg_return_current',
        order: str = 'desc',
        limit: int = 100,
        min_recommendations: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Get leaderboard data for users ranked by performance.
        
        Args:
            sort_by: Field to sort by (avg_return_1mo, avg_return_1yr, avg_return_current)
            order: Sort order ('asc' or 'desc')
            limit: Maximum number of results
            min_recommendations: Minimum recommendations required to be ranked
            
        Returns:
            List of user stats dictionaries
        """
        # Subquery for user stats
        stats_subquery = self.db.query(
            Recommendation.user_id,
            func.count(Recommendation.id).label('total_recommendations'),
            func.avg(Recommendation.return_1mo).label('avg_return_1mo'),
            func.avg(Recommendation.return_1yr).label('avg_return_1yr'),
            func.avg(Recommendation.return_current).label('avg_return_current'),
            func.sum(
                case(
                    (Recommendation.return_current > 0, 1),
                    else_=0
                )
            ).label('winning_current'),
        ).filter(
            Recommendation.price_at_recommendation.isnot(None)
        ).group_by(
            Recommendation.user_id
        ).having(
            func.count(Recommendation.id) >= min_recommendations
        ).subquery()
        
        # Join with users and order
        sort_column = getattr(stats_subquery.c, sort_by, stats_subquery.c.avg_return_current)
        if order == 'desc':
            sort_column = sort_column.desc().nulls_last()
        else:
            sort_column = sort_column.asc().nulls_last()
        
        results = self.db.query(
            User.id,
            User.reddit_username,
            User.first_seen,
            User.last_seen,
            stats_subquery.c.total_recommendations,
            stats_subquery.c.avg_return_1mo,
            stats_subquery.c.avg_return_1yr,
            stats_subquery.c.avg_return_current,
            stats_subquery.c.winning_current,
        ).join(
            stats_subquery, User.id == stats_subquery.c.user_id
        ).order_by(
            sort_column
        ).limit(limit).all()
        
        return [
            {
                'id': r.id,
                'reddit_username': r.reddit_username,
                'first_seen': r.first_seen.isoformat() if r.first_seen else None,
                'last_seen': r.last_seen.isoformat() if r.last_seen else None,
                'total_recommendations': r.total_recommendations,
                'avg_return_1mo': float(r.avg_return_1mo) if r.avg_return_1mo else None,
                'avg_return_1yr': float(r.avg_return_1yr) if r.avg_return_1yr else None,
                'avg_return_current': float(r.avg_return_current) if r.avg_return_current else None,
                'winning_current': r.winning_current,
                'win_rate': (r.winning_current / r.total_recommendations * 100) if r.total_recommendations > 0 else None,
            }
            for r in results
        ]
    
    def get_ticker_stats(self, ticker: str) -> Dict[str, Any]:
        """
        Get aggregate statistics for a specific ticker.
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            Dictionary with ticker statistics
        """
        stats = self.db.query(
            func.count(Recommendation.id).label('total_mentions'),
            func.avg(Recommendation.return_1mo).label('avg_return_1mo'),
            func.avg(Recommendation.return_1yr).label('avg_return_1yr'),
            func.avg(Recommendation.return_current).label('avg_return_current'),
            func.count(func.distinct(Recommendation.user_id)).label('unique_users'),
            func.min(Recommendation.recommended_at).label('first_mention'),
            func.max(Recommendation.recommended_at).label('last_mention'),
        ).filter(
            Recommendation.ticker == ticker,
            Recommendation.price_at_recommendation.isnot(None)
        ).first()
        
        return {
            'ticker': ticker,
            'total_mentions': stats.total_mentions or 0,
            'unique_users': stats.unique_users or 0,
            'avg_return_1mo': float(stats.avg_return_1mo) if stats.avg_return_1mo else None,
            'avg_return_1yr': float(stats.avg_return_1yr) if stats.avg_return_1yr else None,
            'avg_return_current': float(stats.avg_return_current) if stats.avg_return_current else None,
            'first_mention': stats.first_mention.isoformat() if stats.first_mention else None,
            'last_mention': stats.last_mention.isoformat() if stats.last_mention else None,
        }
    
    def get_global_stats(self) -> Dict[str, Any]:
        """
        Get global statistics for the entire platform.
        
        Returns:
            Dictionary with platform-wide stats
        """
        total_users = self.db.query(func.count(User.id)).scalar() or 0
        total_recommendations = self.db.query(func.count(Recommendation.id)).scalar() or 0
        unique_tickers = self.db.query(
            func.count(func.distinct(Recommendation.ticker))
        ).scalar() or 0
        
        avg_stats = self.db.query(
            func.avg(Recommendation.return_1mo).label('avg_return_1mo'),
            func.avg(Recommendation.return_1yr).label('avg_return_1yr'),
            func.avg(Recommendation.return_current).label('avg_return_current'),
        ).filter(
            Recommendation.price_at_recommendation.isnot(None)
        ).first()
        
        return {
            'total_users': total_users,
            'total_recommendations': total_recommendations,
            'unique_tickers': unique_tickers,
            'avg_return_1mo': float(avg_stats.avg_return_1mo) if avg_stats and avg_stats.avg_return_1mo else None,
            'avg_return_1yr': float(avg_stats.avg_return_1yr) if avg_stats and avg_stats.avg_return_1yr else None,
            'avg_return_current': float(avg_stats.avg_return_current) if avg_stats and avg_stats.avg_return_current else None,
        }
