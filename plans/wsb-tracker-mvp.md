# Stock Picks Tracker - MVP Plan

## Overview

A website that tracks stock recommendations from Reddit investment subreddits (e.g., r/wallstreetbets, r/stocks, r/investing), monitors their performance over time, and ranks users by their track record of successful early picks.

## Key Requirements Summary

| Requirement | Decision |
|-------------|----------|
| Data Source | Web scraping via Redlib instances or Reddit JSON endpoints |
| Subreddits | Configurable list (default: wallstreetbets, stocks, investing) |
| Content Scope | Submissions + all comments (captured continuously) |
| Stock Data Provider | Yahoo Finance (yfinance) - free, no API key |
| Tech Stack | FastAPI (Python) + Next.js (React) + PostgreSQL |
| Ticker Detection | Regex-based (Interface-driven for future ML swap) |
| Duplicate Handling | 30-day cooldown per user per ticker |
| Price Tracking | Daily prices stored in `ticker_prices` table (no 1mo/1yr checkpoints) |
| Charts | Daily price chart with mention markers using yfinance data |
| Proxy Strategy | Architecture supports routing Redlib through a proxy/VPN if server IP is blocked |

---

## Web Scraping Strategy

Since the Reddit API now requires approval and is difficult to obtain keys for, we'll use web scraping via **Redlib**.

### What is Redlib?

[Redlib](https://github.com/redlib-org/redlib) is a private, open-source Reddit frontend that:
- Proxies all Reddit requests through the server
- Returns data in JSON format (accessible via Python with `httpx`)
- Can be self-hosted for reliability

### Our Approach: Self-Hosted Redlib

To avoid IP blocking concerns with public instances, we'll **self-host Redlib** as part of our Docker stack:

```yaml
# Included in docker-compose.yml
services:
  redlib:
    image: quay.io/redlib/redlib:latest
    ports:
      - "8081:8080"
    environment:
      - REDLIB_DEFAULT_SHOW_NSFW=off
    restart: unless-stopped
```

**Benefits of self-hosting:**
- No risk of public instance downtime
- No concerns about IP blocking (Redlib handles the scraping)
- Full control over request timing
- Consistent API responses

### How Redlib Works for Us

```mermaid
flowchart LR
    A[Our Scraper<br/>Python + httpx] --> B[Self-Hosted Redlib<br/>localhost:8081]
    B --> C[Reddit.com<br/>Rate-limited by Redlib]
    C --> B
    B --> A
    A --> D[PostgreSQL<br/>Store posts]
```

1. Our Python scraper makes requests to our local Redlib instance
2. Redlib handles all communication with Reddit (including rate limiting)
3. Redlib returns JSON data that we parse and store
4. We control our request rate to Redlib (no external rate limits to worry about)

### Scraping Endpoints

Redlib exposes Reddit data at these endpoints:

| Endpoint | Description |
|----------|-------------|
| `/r/{subreddit}/new.json` | Latest posts |
| `/r/{subreddit}/comments.json` | Recent comments |
| `/r/{subreddit}/hot.json` | Hot posts (useful for finding stickied threads) |

### Special Handling: Daily Discussion Threads

Subreddits like r/wallstreetbets have "Daily Discussion" threads that are stickied and contain thousands of comments. These are high-value targets.

**Strategy:**
1. Check `/r/{subreddit}/hot.json` to identify stickied posts.
2. If a post title matches patterns like "Daily Discussion" or "Moves Tomorrow":
   - Scrape it more frequently.
   - Fetch a deeper pagination of comments compared to normal posts.

### Implementation Validation (First Step)

Before full implementation, we'll create a test script to validate:

1. ✓ Redlib container starts successfully
2. ✓ JSON endpoints return expected data structure
3. ✓ Posts and comments contain required fields (author, body, timestamp)
4. ✓ Rate limiting behavior is acceptable

```python
# Test script to validate Redlib scraping
import httpx

async def test_redlib_scraping():
    """Validate that Redlib scraping works as expected."""
    redlib_url = "http://localhost:8081"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test fetching posts
        posts_response = await client.get(
            f"{redlib_url}/r/wallstreetbets/new.json"
        )
        posts = posts_response.json()
        
        # Validate structure
        assert "data" in posts
        assert "children" in posts["data"]
        
        # Test fetching comments
        comments_response = await client.get(
            f"{redlib_url}/r/wallstreetbets/comments.json"
        )
        comments = comments_response.json()
        
        print(f"✓ Found {len(posts['data']['children'])} posts")
        print(f"✓ Found {len(comments['data']['children'])} comments")
        
        return True
```

### Rate Limiting (Our Side)

Even though Redlib handles Reddit rate limits, we'll be respectful:

| Setting | Value | Rationale |
|---------|-------|-----------|
| Request delay | 5 seconds | Give Redlib breathing room |
| Scrape interval | 2 minutes | Balance freshness vs load |
| Max retries | 3 | Handle temporary failures |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Docker Stack
        REDLIB[Self-Hosted Redlib<br/>localhost:8081]
        SCRAPER[Python Scraper<br/>httpx + scheduling]
        PG[(PostgreSQL)]
        FASTAPI[FastAPI Server]
        NEXTJS[Next.js App]
    end

    subgraph External
        REDDIT[Reddit.com]
        YFINANCE[yfinance API]
    end

    SCRAPER -->|HTTP requests| REDLIB
    REDLIB -->|Proxied requests| REDDIT
    REDDIT -->|JSON data| REDLIB
    REDLIB -->|JSON response| SCRAPER
    SCRAPER -->|Insert| PG
    
    PG --> FASTAPI
    YFINANCE --> FASTAPI
    FASTAPI --> NEXTJS
```

**Components:**
- **Redlib**: Self-hosted Reddit frontend that handles all Reddit communication
- **Python Scraper**: Fetches data from Redlib, extracts tickers, stores in DB
- **FastAPI**: REST API for frontend
- **Next.js**: User-facing web application

---

## Multi-Subreddit Support

The tracker supports monitoring multiple subreddits simultaneously.

### Configuration

```python
# config.py
class Settings(BaseSettings):
    # Subreddits to track (comma-separated)
    tracked_subreddits: str = "wallstreetbets,stocks,investing"
    
    # Redlib instances (comma-separated)
    redlib_instances: str = ""  # Auto-fetched if empty
    
    # Scraping settings
    scrape_interval_seconds: int = 120
    request_delay_seconds: float = 3.0
    max_posts_per_subreddit: int = 100
    max_comments_per_subreddit: int = 200
```

### Database Schema Update

The `posts` table tracks which subreddit each post came from:

```sql
-- Subreddits table for tracking and configuration
CREATE TABLE subreddits (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    display_name VARCHAR(100),
    is_active BOOLEAN DEFAULT true,
    last_scraped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Posts table includes subreddit reference
ALTER TABLE posts ADD COLUMN subreddit_id BIGINT REFERENCES subreddits(id);
```

---

## Database Schema

```mermaid
erDiagram
    subreddits {
        bigint id PK
        string name UK
        string display_name
        boolean is_active
        timestamp last_scraped_at
        timestamp created_at
    }

    users {
        bigint id PK
        string reddit_username UK
        timestamp first_seen
        timestamp last_seen
        jsonb cached_stats
        timestamp stats_updated_at
    }

    posts {
        bigint id PK
        string reddit_id UK
        bigint user_id FK
        bigint subreddit_id FK
        string type "submission or comment"
        timestamp created_utc
        text title
        text body
        string permalink
        jsonb raw_data
    }

    tickers {
        bigint id PK
        string symbol UK
        string name
        boolean is_valid
        timestamp created_at
    }

    recommendations {
        bigint id PK
        bigint post_id FK
        bigint user_id FK
        bigint ticker_id FK
        timestamp recommended_at
        decimal price_at_recommendation
        float confidence
        string detection_method
        timestamp prices_updated_at
    }

    ticker_prices {
        bigint id PK
        bigint ticker_id FK
        date price_date UK
        decimal close_price
        timestamp created_at
    }

    subreddits ||--o{ posts : contains
    users ||--o{ posts : creates
    users ||--o{ recommendations : makes
    posts ||--o{ recommendations : contains
    tickers ||--o{ recommendations : referenced_in
    tickers ||--o{ ticker_prices : has_history
```

### Key Tables

#### `subreddits`
- Tracks which subreddits are being monitored
- `is_active`: Enable/disable tracking for specific subreddits
- `last_scraped_at`: Track when we last fetched data

#### `users`
- Stores Reddit usernames
- `cached_stats`: Pre-computed aggregate stats for fast queries

#### `posts`
- Both submissions and comments
- `raw_data`: Full JSON for future re-processing
- Links to subreddit for filtering

#### `tickers` (New)
- Normalized table for stock symbols
- `is_valid`: Flag to mark tickers that have been validated by yfinance
- Allows for central management of "bad" tickers (false positives)

#### `recommendations`
- One row per unique (user, ticker) with 30-day cooldown
- Tracks price at recommendation time only (no 1mo/1yr checkpoints)
- `confidence`: Float (0.0-1.0) for detection confidence (ready for ML)
- `detection_method`: 'regex', 'ml_v1', etc.

#### `ticker_prices`
- Daily closing prices for all tracked tickers
- Enables charting price history after mentions
- Updated daily via background job using yfinance

---

## API Endpoints

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users` | List users with stats, sortable by returns |
| GET | `/api/users/{username}` | User profile with all recommendations |

### Recommendations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/recommendations` | List all recommendations, filterable |
| GET | `/api/recommendations/top` | Top performing recommendations (by current return) |
| GET | `/api/tickers/{ticker}` | All recommendations for a specific ticker |

### Ticker Prices (for charts)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/tickers/{ticker}/prices` | Daily price history for charting |
| GET | `/api/tickers/{ticker}/prices?from={date}` | Prices from a specific date |

### Leaderboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/leaderboard` | Users ranked by average current return |

### Subreddits

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/subreddits` | List tracked subreddits |
| GET | `/api/subreddits/{name}` | Subreddit stats and recent recommendations |

### Query Parameters (common)

- `sort_by`: `return_current`, `recommended_at`, `total_picks`
- `order`: `asc`, `desc`
- `limit`, `offset`: Pagination
- `ticker`: Filter by ticker
- `user`: Filter by username
- `subreddit`: Filter by subreddit
- `from_date`, `to_date`: Date range filter

---

## Frontend Pages

### 1. Home / Leaderboard
- Top users ranked by aggregate current returns
- Quick stats: total users tracked, total recommendations, etc.
- Subreddit filter

### 2. User Profile `/user/{username}`
- User stats summary (total picks, win rate, avg return)
- List of all recommendations with current performance
- Simple aggregate stats (no time-period breakdowns)

### 3. Recommendations Feed `/recommendations`
- Chronological list of recommendations
- Filters: ticker, subreddit, date range
- Sort by current return or date

### 4. Ticker Page `/ticker/{TICKER}`
- All recommendations for a specific stock
- **Daily price chart with recommendation markers** (using `ticker_prices` data)
- Shows when each user recommended it
- Visual markers on chart for each mention date

### 5. Subreddit Page `/subreddit/{name}`
- Stats for a specific subreddit
- Top users in that subreddit
- Recent recommendations

### 6. About / How It Works
- Explanation of methodology
- Data sources
- Disclaimers

---

## Data Scraping Pipeline

### Live Scraping Flow

```mermaid
flowchart LR
    A[Scheduler<br/>Every 2 minutes] --> B[For Each Subreddit]
    B --> C[Fetch Posts<br/>from Redlib]
    C --> D[Fetch Comments<br/>from Redlib]
    D --> E[Parse JSON]
    E --> F[Extract Tickers]
    F --> G[Check 30-day<br/>Cooldown]
    G --> H[Insert to PostgreSQL]
```

### Scraper Service

```python
import httpx
import asyncio
from datetime import datetime

class RedlibScraper:
    """Scraper that fetches Reddit data via self-hosted Redlib."""
    
    def __init__(self, settings: Settings):
        self.redlib_url = settings.redlib_url  # http://redlib:8080
        self.subreddits = settings.tracked_subreddits.split(",")
        self.request_delay = settings.request_delay_seconds
    
    async def fetch_posts(self, subreddit: str) -> list[dict]:
        """Fetch new posts from a subreddit."""
        url = f"{self.redlib_url}/r/{subreddit}/new.json"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            data = response.json()
            
        return data.get("data", {}).get("children", [])
    
    async def fetch_comments(self, subreddit: str) -> list[dict]:
        """Fetch recent comments from a subreddit."""
        url = f"{self.redlib_url}/r/{subreddit}/comments.json"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            data = response.json()
            
        return data.get("data", {}).get("children", [])
    
    async def scrape_subreddit(self, subreddit: str) -> dict:
        """Scrape a single subreddit."""
        posts = await self.fetch_posts(subreddit)
        await asyncio.sleep(self.request_delay)  # Be nice to Redlib
        comments = await self.fetch_comments(subreddit)
        
        return {
            "subreddit": subreddit,
            "posts": posts,
            "comments": comments,
            "scraped_at": datetime.utcnow(),
        }
    
    async def run_scrape_cycle(self) -> dict:
        """Scrape all configured subreddits."""
        results = {}
        for subreddit in self.subreddits:
            try:
                results[subreddit] = await self.scrape_subreddit(subreddit)
                await asyncio.sleep(self.request_delay)
            except Exception as e:
                logger.error(f"Failed to scrape {subreddit}: {e}")
        return results
```

---

## Ticker Detection Logic

### Interface-Driven Design

To support future ML upgrades, we define a `TickerDetector` interface.

```python
from abc import ABC, abstractmethod

class TickerDetector(ABC):
    @abstractmethod
    def extract_tickers(self, text: str) -> list[tuple[str, float]]:
        """
        Extract tickers from text.
        Returns list of (ticker, confidence_score).
        """
        pass

class RegexTickerDetector(TickerDetector):
    def extract_tickers(self, text: str) -> list[tuple[str, float]]:
        # ... regex implementation ...
        return [(ticker, 1.0) for ticker in tickers]

class MLTickerDetector(TickerDetector):
    def extract_tickers(self, text: str) -> list[tuple[str, float]]:
        # ... future BERT/LLM implementation ...
        pass
```

### MVP Approach (Regex)

```python
import re

# Pattern matches $TICKER format and standalone TICKER-like strings
TICKER_PATTERN = r'\$([A-Z]{1,5})\b|\b([A-Z]{2,5})\b'

# Common false positives to exclude
EXCLUDE_WORDS = {
    # Single letters and common words
    'I', 'A', 'AM', 'PM', 'OR', 'AN', 'AS', 'AT', 'BE', 'BY', 'DO', 'GO', 'IF',
    'IN', 'IS', 'IT', 'ME', 'MY', 'NO', 'OF', 'ON', 'SO', 'TO', 'UP', 'US', 'WE',
    # WSB/Reddit slang
    'DD', 'CEO', 'IPO', 'ATH', 'EOD', 'IMO', 'YOLO', 'FOMO', 'FD', 'HODL', 'BTFD',
    # Finance terms that aren't tickers
    'ETF', 'SEC', 'FED', 'GDP', 'CPI', 'PE', 'EPS', 'ROI', 'YOY', 'QOQ', 'MOM',
    # Time/date related
    'EST', 'PST', 'UTC', 'EOW', 'EOM', 'EOY',
    # Common abbreviations
    'USA', 'UK', 'EU', 'IMF', 'USD', 'EUR', 'GBP', 'JPY', 'CAD',
}

def extract_tickers(text: str) -> list[str]:
    """Extract potential stock tickers from text."""
    matches = re.findall(TICKER_PATTERN, text)
    tickers = []
    for m in matches:
        ticker = m[0] or m[1]
        if ticker not in EXCLUDE_WORDS:
            tickers.append(ticker)
    return list(set(tickers))
```

**Key Design Decision:** We do NOT validate against a whitelist of known tickers:
- May capture some false positives (which will fail price lookup gracefully)
- Won't miss new IPOs, SPACs, or obscure tickers
- Price fetching acts as implicit validation

### Future Enhancement Path

1. **Sentiment Analysis**: Add `sentiment` column (bullish/bearish/neutral)
2. **Confidence Scoring**: Add `confidence` float column for detection quality
3. **Re-processing Pipeline**: Store raw data for re-processing with improved detection

---

## Performance Calculation

### Price Fetching Strategy

Using yfinance to fetch daily closing prices:

```python
import yfinance as yf
from datetime import datetime, timedelta

def fetch_daily_prices(ticker: str, start_date: datetime) -> list[dict]:
    """Fetch daily closing prices from start_date to today."""
    stock = yf.Ticker(ticker)
    hist = stock.history(start=start_date, end=datetime.now())
    
    prices = []
    for date, row in hist.iterrows():
        prices.append({
            'ticker': ticker,
            'price_date': date.date(),
            'close_price': row['Close']
        })
    return prices


def get_price_at_date(ticker: str, date: datetime) -> float | None:
    """Get price on a specific date (for price_at_recommendation)."""
    stock = yf.Ticker(ticker)
    hist = stock.history(start=date, end=date + timedelta(days=5))
    if not hist.empty:
        return hist['Close'].iloc[0]
    return None
```

### Daily Price Update Job

```python
def update_ticker_prices():
    """Daily job to update ticker_prices table."""
    # Get all unique tickers with recommendations
    tickers = db.query(Recommendation.ticker).distinct().all()
    
    for ticker in tickers:
        # Get last recorded date for this ticker
        last_price = db.query(TickerPrice).filter(
            TickerPrice.ticker == ticker
        ).order_by(TickerPrice.price_date.desc()).first()
        
        start_date = last_price.price_date + timedelta(days=1) if last_price else None
        
        if start_date is None:
            # New ticker - get price from first recommendation date
            first_rec = db.query(Recommendation).filter(
                Recommendation.ticker == ticker
            ).order_by(Recommendation.recommended_at).first()
            start_date = first_rec.recommended_at.date()
        
        # Fetch and store new prices
        prices = fetch_daily_prices(ticker, start_date)
        for p in prices:
            db.merge(TickerPrice(**p))
    
    db.commit()
```

### Return Calculation (Simplified)

Returns are calculated on-the-fly when displaying charts, using `ticker_prices` table:

```python
def get_return_since_recommendation(ticker: str, recommendation_date: date) -> float | None:
    """Calculate return from recommendation date to latest price."""
    rec_price = db.query(TickerPrice).filter(
        TickerPrice.ticker == ticker,
        TickerPrice.price_date >= recommendation_date
    ).order_by(TickerPrice.price_date).first()
    
    latest_price = db.query(TickerPrice).filter(
        TickerPrice.ticker == ticker
    ).order_by(TickerPrice.price_date.desc()).first()
    
    if rec_price and latest_price and rec_price.close_price > 0:
        return ((latest_price.close_price - rec_price.close_price)
                / rec_price.close_price * 100)
    return None
```

### User Aggregate Stats

```sql
-- Calculate user stats using latest prices from ticker_prices
SELECT
    r.user_id,
    COUNT(*) as total_recommendations,
    AVG(
        (latest.close_price - r.price_at_recommendation)
        / r.price_at_recommendation * 100
    ) as avg_return_current,
    SUM(CASE WHEN latest.close_price > r.price_at_recommendation THEN 1 ELSE 0 END) as winning_picks
FROM recommendations r
LEFT JOIN LATERAL (
    SELECT close_price
    FROM ticker_prices tp
    WHERE tp.ticker = r.ticker
    ORDER BY price_date DESC
    LIMIT 1
) latest ON true
WHERE r.price_at_recommendation IS NOT NULL
GROUP BY r.user_id
```

### Caching Strategy
- Update `ticker_prices` daily via background job
- Cache user stats in `users.cached_stats` JSONB column
- Refresh stats after daily price update

---

## 30-Day Cooldown Logic

```python
def should_create_recommendation(user_id: int, ticker: str, timestamp: datetime) -> bool:
    last_rec = db.query("""
        SELECT recommended_at FROM recommendations 
        WHERE user_id = %s AND ticker = %s 
        ORDER BY recommended_at DESC LIMIT 1
    """, (user_id, ticker))
    
    if not last_rec:
        return True
    
    days_since = (timestamp - last_rec.recommended_at).days
    return days_since >= 30
```

---

## Project Structure

```
wsb/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings
│   │   ├── database.py          # DB connection
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── post.py
│   │   │   ├── subreddit.py     # NEW: Subreddit model
│   │   │   ├── ticker.py        # NEW: Ticker model
│   │   │   ├── ticker_price.py  # NEW: Daily price history
│   │   │   └── recommendation.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── users.py
│   │   │   ├── recommendations.py
│   │   │   ├── tickers.py       # NEW: Ticker prices for charts
│   │   │   ├── subreddits.py    # NEW: Subreddit endpoints
│   │   │   └── leaderboard.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── ticker_detector.py
│   │   │   ├── price_fetcher.py # UPDATED: Fetch daily prices
│   │   │   ├── stats_calculator.py
│   │   │   ├── scraper.py       # NEW: Web scraper
│   │   │   └── instance_manager.py  # NEW: Redlib instance management
│   │   └── schemas/
│   │       ├── __init__.py
│   │       └── ...
│   ├── scripts/
│   │   ├── live_scraper.py      # RENAMED: Live scraping service
│   │   └── update_prices.py     # Daily price update job (ticker_prices table)
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx         # Home/Leaderboard
│   │   │   ├── user/
│   │   │   │   └── [username]/
│   │   │   │       └── page.tsx
│   │   │   ├── recommendations/
│   │   │   │   └── page.tsx
│   │   │   ├── ticker/
│   │   │   │   └── [ticker]/
│   │   │   │       └── page.tsx
│   │   │   └── subreddit/       # NEW: Subreddit pages
│   │   │       └── [name]/
│   │   │           └── page.tsx
│   │   ├── components/
│   │   │   ├── Leaderboard.tsx
│   │   │   ├── RecommendationCard.tsx
│   │   │   ├── UserStats.tsx
│   │   │   ├── SubredditFilter.tsx  # NEW
│   │   │   └── PriceChart.tsx
│   │   └── lib/
│   │       └── api.ts           # API client
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── plans/
│   └── wsb-tracker-mvp.md
└── README.md
```

---

## Implementation Order

1. **Validate Redlib Scraping** (First!)
   - Add Redlib to docker-compose
   - Test JSON endpoints work as expected
   - Validate data structure matches our needs
   - Document any limitations discovered

2. **Database Updates**
   - Add `subreddits` table
   - Add `tickers` table
   - Add `subreddit_id` to posts
   - Add `ticker_prices` table for daily price history
   - Remove `price_1mo`, `price_1yr`, `return_1mo`, `return_1yr` from `recommendations`
   - Migration scripts

3. **Live Scraper Service**
   - Create new scraper using httpx
   - Replace PRAW-based tracker
   - Implement multi-subreddit polling
   - Add "Daily Discussion" thread handling
   - Add error handling and retries

4. **Price Service Updates**
   - Update `price_fetcher.py` to populate `ticker_prices` table
   - Create daily price update job that fetches prices for all tracked tickers
   - Simplify return calculations (current return only)

5. **Backend API Updates**
   - Add subreddit endpoints
   - Add `/api/tickers/{ticker}/prices` endpoint for chart data
   - Update leaderboard to use current returns only
   - Update filters to support subreddit

6. **Frontend Updates**
   - Add subreddit filter component
   - Create subreddit detail page
   - Update ticker page with daily price chart + mention markers
   - Simplify stats displays (remove 1mo/1yr references)

7. **Testing & Cleanup**
   - Remove old PRAW code
   - Delete ingest_dump.py (no longer needed)
   - Update documentation

---

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@db:5432/wsb_tracker

# Self-hosted Redlib URL (internal Docker network)
REDLIB_URL=http://redlib:8080

# Subreddits to track (comma-separated)
TRACKED_SUBREDDITS=wallstreetbets,stocks,investing

# Scraping settings
SCRAPE_INTERVAL_SECONDS=120
REQUEST_DELAY_SECONDS=5.0

# Application
DEBUG=false
CORS_ORIGINS=http://localhost:3000

# Recommendation settings
COOLDOWN_DAYS=30

# Price updates
PRICE_UPDATE_BATCH_SIZE=100
```

---

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Redlib gets blocked by Reddit | Can't scrape data | **Proxy Strategy**: Route Redlib traffic through a residential proxy or VPN container (e.g., Gluetun) |
| Redlib crashes | Scraping stops | Docker restart policy, health checks |
| Reddit changes API/format | Parser breaks | Monitor for changes, abstract parsing |
| High scrape frequency | IP blocked | Conservative delays (5s+), low frequency |

### Docker Compose Stack

The complete stack including self-hosted Redlib:

```yaml
# docker-compose.yml
services:
  redlib:
    image: quay.io/redlib/redlib:latest
    environment:
      - REDLIB_DEFAULT_SHOW_NSFW=off
    restart: unless-stopped
    
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: wsb_tracker
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
      
  backend:
    build: ./backend
    depends_on:
      - db
      - redlib
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/wsb_tracker
      - REDLIB_URL=http://redlib:8080
      
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
```

---

## Future Enhancements

1. **Sentiment Analysis**: Distinguish between bullish and bearish mentions
2. **Proxy for Redlib**: Add proxy if Reddit blocks our server IP
3. **WebSocket Updates**: Real-time recommendation feed
4. **Email Alerts**: Notify users when tracked stocks are mentioned
5. **ML Ticker Detection**: Replace Regex with BERT/LLM model for higher accuracy

---

## Getting Started (After Implementation)

```bash
# Clone the repo
git clone <repo-url>
cd wsb

# Configure environment
cp .env.example .env
# Edit .env - configure TRACKED_SUBREDDITS

# Start all services (including Redlib)
docker-compose up -d

# Verify Redlib is working
curl http://localhost:8081/r/wallstreetbets/new.json

# View logs
docker-compose logs -f

# Access the site
open http://localhost:3000
```
