#!/usr/bin/env python3
"""
Historical data ingestion script for WSB dump files.

Processes ZST-compressed Reddit dump files from Academic Torrents.
Extracts tickers from posts/comments and creates recommendation records.

Usage:
    python ingest_dump.py /path/to/wallstreetbets_submissions.zst
    python ingest_dump.py /path/to/wallstreetbets_comments.zst
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Generator, Dict, Any

import zstandard as zstd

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

# Progress tracking
PROGRESS_FILE = ".ingest_progress.json"
BATCH_SIZE = 1000


def load_progress(file_path: str) -> Dict[str, Any]:
    """Load progress from checkpoint file."""
    progress_path = Path(PROGRESS_FILE)
    if progress_path.exists():
        with open(progress_path) as f:
            progress = json.load(f)
            if progress.get("file") == file_path:
                return progress
    return {"file": file_path, "lines_processed": 0, "posts_created": 0, "recs_created": 0}


def save_progress(progress: Dict[str, Any]):
    """Save progress to checkpoint file."""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f)


def stream_zst_file(file_path: str, skip_lines: int = 0) -> Generator[str, None, None]:
    """
    Stream lines from a ZST compressed file.
    
    Args:
        file_path: Path to the .zst file
        skip_lines: Number of lines to skip (for resume)
        
    Yields:
        Individual lines from the file
    """
    dctx = zstd.ZstdDecompressor()
    
    with open(file_path, 'rb') as fh:
        stream_reader = dctx.stream_reader(fh)
        text_stream = stream_reader.read1()
        buffer = b''
        line_count = 0
        
        while True:
            chunk = stream_reader.read(65536)  # 64KB chunks
            if not chunk:
                # Process remaining buffer
                if buffer:
                    if line_count >= skip_lines:
                        yield buffer.decode('utf-8', errors='replace')
                break
            
            buffer += chunk
            while b'\n' in buffer:
                line, buffer = buffer.split(b'\n', 1)
                line_count += 1
                if line_count > skip_lines:
                    yield line.decode('utf-8', errors='replace')


def get_or_create_user(db: Session, username: str, timestamp: datetime) -> User:
    """Get existing user or create new one."""
    if not username or username == "[deleted]":
        username = "[deleted]"
    
    user = db.query(User).filter(User.reddit_username == username).first()
    
    if user:
        # Update last_seen if this post is newer
        if timestamp > user.last_seen:
            user.last_seen = timestamp
        if timestamp < user.first_seen:
            user.first_seen = timestamp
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


def process_submission(db: Session, data: Dict[str, Any]) -> tuple[int, int]:
    """
    Process a Reddit submission.
    
    Returns:
        Tuple of (posts_created, recommendations_created)
    """
    posts_created = 0
    recs_created = 0
    
    try:
        reddit_id = data.get('id', '')
        author = data.get('author', '[deleted]')
        created_utc_ts = data.get('created_utc', 0)
        if isinstance(created_utc_ts, str):
            try:
                created_utc_ts = float(created_utc_ts)
            except ValueError:
                created_utc_ts = 0
        created_utc = datetime.utcfromtimestamp(created_utc_ts)
        title = data.get('title', '').replace('\x00', '')
        body = data.get('selftext', '').replace('\x00', '')
        permalink = data.get('permalink', '')
        
        # Skip if no reddit_id
        if not reddit_id:
            return 0, 0
        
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
            raw_data=data,
        )
        db.add(post)
        db.flush()
        posts_created = 1
        
        # Extract tickers from title and body
        text = f"{title} {body}"
        tickers = extract_tickers(text)
        
        # Create recommendations for each ticker (with cooldown check)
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
        logger.error(f"Error processing submission {data.get('id')}: {e}")
    
    return posts_created, recs_created


def process_comment(db: Session, data: Dict[str, Any]) -> tuple[int, int]:
    """
    Process a Reddit comment.
    
    Returns:
        Tuple of (posts_created, recommendations_created)
    """
    posts_created = 0
    recs_created = 0
    
    try:
        reddit_id = data.get('id', '')
        author = data.get('author', '[deleted]')
        created_utc_ts = data.get('created_utc', 0)
        if isinstance(created_utc_ts, str):
            try:
                created_utc_ts = float(created_utc_ts)
            except ValueError:
                created_utc_ts = 0
        created_utc = datetime.utcfromtimestamp(created_utc_ts)
        body = data.get('body', '').replace('\x00', '')
        permalink = data.get('permalink', '')
        
        # Skip if no reddit_id
        if not reddit_id:
            return 0, 0
        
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
            raw_data=data,
        )
        db.add(post)
        db.flush()
        posts_created = 1
        
        # Extract tickers
        tickers = extract_tickers(body)
        
        # Create recommendations for each ticker (with cooldown check)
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
        logger.error(f"Error processing comment {data.get('id')}: {e}")
    
    return posts_created, recs_created


def ingest_file(file_path: str, file_type: Optional[str] = None):
    """
    Ingest a ZST dump file into the database.
    
    Args:
        file_path: Path to the .zst file
        file_type: 'submission' or 'comment' (auto-detected if not provided)
    """
    # Auto-detect file type
    if file_type is None:
        if 'submission' in file_path.lower():
            file_type = 'submission'
        elif 'comment' in file_path.lower():
            file_type = 'comment'
        else:
            raise ValueError("Could not detect file type. Please specify --type")
    
    logger.info(f"Starting ingestion of {file_path} as {file_type}s")
    
    # Load progress
    progress = load_progress(file_path)
    lines_processed = progress.get("lines_processed", 0)
    total_posts = progress.get("posts_created", 0)
    total_recs = progress.get("recs_created", 0)
    
    if lines_processed > 0:
        logger.info(f"Resuming from line {lines_processed}")
    
    # Initialize database
    init_db()
    db = SessionLocal()
    
    try:
        batch_posts = 0
        batch_recs = 0
        
        processor = process_submission if file_type == 'submission' else process_comment
        
        for line in stream_zst_file(file_path, skip_lines=lines_processed):
            lines_processed += 1
            
            try:
                data = json.loads(line)
                posts_created, recs_created = processor(db, data)
                batch_posts += posts_created
                batch_recs += recs_created
                total_posts += posts_created
                total_recs += recs_created
                
            except json.JSONDecodeError:
                continue
            except Exception as e:
                logger.error(f"Error processing line {lines_processed}: {e}")
                continue
            
            # Batch commit
            if lines_processed % BATCH_SIZE == 0:
                db.commit()
                
                # Update progress
                progress = {
                    "file": file_path,
                    "lines_processed": lines_processed,
                    "posts_created": total_posts,
                    "recs_created": total_recs,
                }
                save_progress(progress)
                
                logger.info(
                    f"Processed {lines_processed:,} lines | "
                    f"Posts: {total_posts:,} | "
                    f"Recs: {total_recs:,} | "
                    f"Batch: +{batch_posts}/{batch_recs}"
                )
                batch_posts = 0
                batch_recs = 0
        
        # Final commit
        db.commit()
        
        logger.info(
            f"Completed! Total lines: {lines_processed:,} | "
            f"Posts: {total_posts:,} | Recommendations: {total_recs:,}"
        )
        
        # Clean up progress file
        Path(PROGRESS_FILE).unlink(missing_ok=True)
        
    except KeyboardInterrupt:
        logger.info("Interrupted! Saving progress...")
        db.commit()
        progress = {
            "file": file_path,
            "lines_processed": lines_processed,
            "posts_created": total_posts,
            "recs_created": total_recs,
        }
        save_progress(progress)
        logger.info(f"Progress saved. Resume with the same command.")
        
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Ingest WSB dump files into the database"
    )
    parser.add_argument(
        "file",
        help="Path to the .zst dump file"
    )
    parser.add_argument(
        "--type",
        choices=["submission", "comment"],
        help="Type of content in the file (auto-detected if not provided)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset progress and start from beginning"
    )
    
    args = parser.parse_args()
    
    if args.reset and Path(PROGRESS_FILE).exists():
        Path(PROGRESS_FILE).unlink()
        logger.info("Progress reset")
    
    if not Path(args.file).exists():
        logger.error(f"File not found: {args.file}")
        sys.exit(1)
    
    ingest_file(args.file, args.type)


if __name__ == "__main__":
    main()
