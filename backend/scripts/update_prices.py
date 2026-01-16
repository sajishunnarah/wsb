#!/usr/bin/env python3
"""
Price update script for recommendations.

Fetches and updates stock prices for recommendations that need updating.
Designed to be run as a daily cron job.

Usage:
    python update_prices.py [--batch-size 100] [--max-age-days 1]
"""

import argparse
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import or_, and_
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.models import Recommendation
from app.services.price_fetcher import PriceFetcher
from app.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()


def get_recommendations_needing_update(
    db: Session, 
    max_age_days: int = 1,
    batch_size: int = 100
) -> List[Recommendation]:
    """
    Get recommendations that need price updates.
    
    Prioritizes:
    1. Recommendations that have never had prices fetched
    2. Recommendations with stale prices (older than max_age_days)
    """
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    
    # Get recommendations needing updates
    query = db.query(Recommendation).filter(
        or_(
            Recommendation.price_at_recommendation.is_(None),
            Recommendation.prices_updated_at.is_(None),
            Recommendation.prices_updated_at < cutoff,
        )
    ).order_by(
        # Prioritize recommendations without any price data
        Recommendation.price_at_recommendation.is_(None).desc(),
        # Then by age (oldest first)
        Recommendation.prices_updated_at.asc().nulls_first(),
    ).limit(batch_size)
    
    return query.all()


def update_recommendation_prices(
    db: Session,
    rec: Recommendation,
    fetcher: PriceFetcher
) -> bool:
    """
    Update prices for a single recommendation.
    
    Returns:
        True if prices were successfully updated
    """
    try:
        prices = fetcher.get_prices_for_recommendation(
            rec.ticker,
            rec.recommended_at
        )
        
        # Only update if we got at least the initial price
        if prices['price_at_recommendation'] is None:
            logger.warning(f"Could not fetch initial price for {rec.ticker}")
            # Mark as updated to avoid repeated failures
            rec.prices_updated_at = datetime.utcnow()
            return False
        
        rec.price_at_recommendation = prices['price_at_recommendation']
        rec.price_1mo = prices['price_1mo']
        rec.price_1yr = prices['price_1yr']
        rec.price_current = prices['price_current']
        
        # Calculate returns
        if rec.price_at_recommendation:
            if rec.price_1mo:
                rec.return_1mo = fetcher.calculate_return(
                    rec.price_at_recommendation, 
                    rec.price_1mo
                )
            if rec.price_1yr:
                rec.return_1yr = fetcher.calculate_return(
                    rec.price_at_recommendation, 
                    rec.price_1yr
                )
            if rec.price_current:
                rec.return_current = fetcher.calculate_return(
                    rec.price_at_recommendation, 
                    rec.price_current
                )
        
        rec.prices_updated_at = datetime.utcnow()
        return True
        
    except Exception as e:
        logger.error(f"Error updating prices for {rec.ticker}: {e}")
        return False


def update_prices(batch_size: int = 100, max_age_days: int = 1):
    """
    Main function to update prices for recommendations.
    """
    logger.info(f"Starting price update (batch_size={batch_size}, max_age_days={max_age_days})")
    
    init_db()
    db = SessionLocal()
    fetcher = PriceFetcher()
    
    try:
        updated = 0
        failed = 0
        
        recommendations = get_recommendations_needing_update(
            db, 
            max_age_days=max_age_days,
            batch_size=batch_size
        )
        
        logger.info(f"Found {len(recommendations)} recommendations to update")
        
        for idx, rec in enumerate(recommendations, 1):
            success = update_recommendation_prices(db, rec, fetcher)
            
            if success:
                updated += 1
            else:
                failed += 1
            
            # Commit every 10 updates
            if idx % 10 == 0:
                db.commit()
                logger.info(f"Progress: {idx}/{len(recommendations)} | Updated: {updated} | Failed: {failed}")
        
        db.commit()
        logger.info(f"Completed! Updated: {updated} | Failed: {failed}")
        
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Update stock prices for recommendations"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of recommendations to update per run"
    )
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=1,
        help="Update prices older than this many days"
    )
    
    args = parser.parse_args()
    update_prices(batch_size=args.batch_size, max_age_days=args.max_age_days)


if __name__ == "__main__":
    main()
