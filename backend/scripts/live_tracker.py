#!/usr/bin/env python3
"""
Live Reddit tracker for r/wallstreetbets.

Polls Reddit for new submissions and comments, extracts tickers,
and creates recommendation records.

Usage:
    python live_tracker.py [--poll-interval 60]
"""

import argparse
import json
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import praw

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.models import User, Post, Recommendation
from app.services.ticker_detector import extract_tickers
from app.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()

# State file for tracking progress
STATE_FILE = ".live_tracker_state.json"

# Global flag for graceful shutdown
running = True


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    global running
    logger.info("Shutdown signal received, finishing current batch...")
    running = False


def load_state() -> dict:
    """Load tracker state from file."""
    state_path = Path(STATE_FILE)
    if state_path.exists():
        with open(state_path) as f:
            return json.load(f)
    return {}


def save_state(state: dict):
    """Save tracker state to file."""
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f)


def get_reddit_client() -> praw.Reddit:
    """Create and return a Reddit API client."""
    if not settings.reddit_client_id or not settings.reddit_client_secret:
        raise ValueError(
            "Reddit API credentials not configured. "
            "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET environment variables."
        )
    
    return praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent,
    )


def get_or_create_user(db: Session, username: str, timestamp: datetime) -> User:
    """Get existing user or create new one."""
    if not username or username == "[deleted]":
        username = "[deleted]"
    
    user = db.query(User).filter(User.reddit_username == username).first()
    
    if user:
        if timestamp > user.last_seen:
            user.last_seen = timestamp
    else:
        user = User(
            reddit_username=username,
            first_seen=timestamp,
            last_seen=timestamp,
        )
        db.add(user)
        db.flush()
    
    return user


def check_cooldown(db: Session, user_id: int, ticker: str, timestamp: datetime) -> bool:
    """Check if user has recommended this ticker in the last 30 days."""
    cooldown_start = timestamp - timedelta(days=settings.cooldown_days)
    
    existing = db.query(Recommendation).filter(
        Recommendation.user_id == user_id,
        Recommendation.ticker == ticker,
        Recommendation.recommended_at >= cooldown_start,
        Recommendation.recommended_at < timestamp,
    ).first()
    
    return existing is None


def process_submission(db: Session, submission: praw.models.Submission) -> tuple[int, int]:
    """Process a Reddit submission."""
    posts_created = 0
    recs_created = 0
    
    try:
        reddit_id = submission.id
        author = str(submission.author) if submission.author else "[deleted]"
        created_utc = datetime.utcfromtimestamp(submission.created_utc)
        title = submission.title or ""
        body = submission.selftext or ""
        permalink = submission.permalink
        
        # Check if already processed
        existing = db.query(Post).filter(Post.reddit_id == reddit_id).first()
        if existing:
            return 0, 0
        
        # Get or create user
        user = get_or_create_user(db, author, created_utc)
        
        # Create post
        post = Post(
            reddit_id=reddit_id,
            user_id=user.id,
            type="submission",
            created_utc=created_utc,
            title=title,
            body=body,
            permalink=permalink,
            raw_data={
                "id": reddit_id,
                "author": author,
                "created_utc": submission.created_utc,
                "title": title,
                "selftext": body,
                "permalink": permalink,
                "score": submission.score,
                "num_comments": submission.num_comments,
            },
        )
        db.add(post)
        db.flush()
        posts_created = 1
        
        # Extract tickers
        text = f"{title} {body}"
        tickers = extract_tickers(text)
        
        for ticker in tickers:
            if check_cooldown(db, user.id, ticker, created_utc):
                rec = Recommendation(
                    post_id=post.id,
                    user_id=user.id,
                    ticker=ticker,
                    recommended_at=created_utc,
                )
                db.add(rec)
                recs_created += 1
        
    except Exception as e:
        logger.error(f"Error processing submission {submission.id}: {e}")
    
    return posts_created, recs_created


def process_comment(db: Session, comment: praw.models.Comment) -> tuple[int, int]:
    """Process a Reddit comment."""
    posts_created = 0
    recs_created = 0
    
    try:
        reddit_id = comment.id
        author = str(comment.author) if comment.author else "[deleted]"
        created_utc = datetime.utcfromtimestamp(comment.created_utc)
        body = comment.body or ""
        permalink = comment.permalink if hasattr(comment, 'permalink') else ""
        
        # Check if already processed
        existing = db.query(Post).filter(Post.reddit_id == reddit_id).first()
        if existing:
            return 0, 0
        
        # Get or create user
        user = get_or_create_user(db, author, created_utc)
        
        # Create post
        post = Post(
            reddit_id=reddit_id,
            user_id=user.id,
            type="comment",
            created_utc=created_utc,
            body=body,
            permalink=permalink,
            raw_data={
                "id": reddit_id,
                "author": author,
                "created_utc": comment.created_utc,
                "body": body,
                "permalink": permalink,
                "score": comment.score,
            },
        )
        db.add(post)
        db.flush()
        posts_created = 1
        
        # Extract tickers
        tickers = extract_tickers(body)
        
        for ticker in tickers:
            if check_cooldown(db, user.id, ticker, created_utc):
                rec = Recommendation(
                    post_id=post.id,
                    user_id=user.id,
                    ticker=ticker,
                    recommended_at=created_utc,
                )
                db.add(rec)
                recs_created += 1
        
    except Exception as e:
        logger.error(f"Error processing comment {comment.id}: {e}")
    
    return posts_created, recs_created


def poll_subreddit(
    reddit: praw.Reddit,
    db: Session,
    state: dict,
    limit: int = 100
) -> dict:
    """
    Poll r/wallstreetbets for new submissions and comments.
    
    Returns updated state.
    """
    subreddit = reddit.subreddit("wallstreetbets")
    
    total_posts = 0
    total_recs = 0
    
    # Fetch new submissions
    logger.info("Fetching new submissions...")
    try:
        for submission in subreddit.new(limit=limit):
            posts, recs = process_submission(db, submission)
            total_posts += posts
            total_recs += recs
    except Exception as e:
        logger.error(f"Error fetching submissions: {e}")
    
    # Fetch new comments
    logger.info("Fetching new comments...")
    try:
        for comment in subreddit.comments(limit=limit):
            posts, recs = process_comment(db, comment)
            total_posts += posts
            total_recs += recs
    except Exception as e:
        logger.error(f"Error fetching comments: {e}")
    
    db.commit()
    
    logger.info(f"Poll complete: {total_posts} new posts, {total_recs} new recommendations")
    
    # Update state
    state["last_poll"] = datetime.utcnow().isoformat()
    state["total_posts"] = state.get("total_posts", 0) + total_posts
    state["total_recs"] = state.get("total_recs", 0) + total_recs
    
    return state


def run_tracker(poll_interval: int = 60):
    """
    Main loop for the live tracker.
    
    Args:
        poll_interval: Seconds between polls
    """
    global running
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info(f"Starting live tracker (poll interval: {poll_interval}s)")
    
    # Initialize
    init_db()
    reddit = get_reddit_client()
    state = load_state()
    
    logger.info(f"Connected to Reddit as {settings.reddit_user_agent}")
    
    while running:
        db = SessionLocal()
        try:
            state = poll_subreddit(reddit, db, state)
            save_state(state)
        except Exception as e:
            logger.error(f"Error during poll: {e}")
        finally:
            db.close()
        
        if running:
            logger.info(f"Sleeping for {poll_interval} seconds...")
            # Sleep in small increments to allow for graceful shutdown
            for _ in range(poll_interval):
                if not running:
                    break
                time.sleep(1)
    
    logger.info("Tracker stopped")


def main():
    parser = argparse.ArgumentParser(
        description="Live Reddit tracker for r/wallstreetbets"
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=60,
        help="Seconds between polls (default: 60)"
    )
    
    args = parser.parse_args()
    
    try:
        run_tracker(poll_interval=args.poll_interval)
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
