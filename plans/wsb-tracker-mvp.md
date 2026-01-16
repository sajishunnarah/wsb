# WSB Stock Picks Tracker - MVP Plan

## Overview

A website that tracks r/wallstreetbets stock recommendations from submissions and comments, monitors their performance over time, and ranks users by their track record of successful early picks.

## Key Requirements Summary

| Requirement | Decision |
|-------------|----------|
| Data Source | Historical: Academic Torrents dump (through 2024); Live: Reddit API |
| Content Scope | Submissions + all comments |
| Stock Data Provider | Yahoo Finance (yfinance) - free, no API key |
| Tech Stack | FastAPI (Python) + Next.js (React) + PostgreSQL |
| Ticker Detection | Regex-based for MVP, designed for future LLM upgrade |
| Duplicate Handling | 30-day cooldown per user per ticker |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Data Sources
        DUMP[Academic Torrents Dump<br/>wallstreetbets_submissions.zst<br/>wallstreetbets_comments.zst]
        REDDIT[Reddit API<br/>Live streaming]
    end

    subgraph Ingestion Pipeline
        PARSER[ZST Parser<br/>Line-by-line processing]
        DETECTOR[Ticker Detector<br/>Regex + validation]
        DEDUP[Deduplication<br/>30-day cooldown check]
    end

    subgraph Data Storage
        PG[(PostgreSQL)]
    end

    subgraph Price Service
        YFINANCE[yfinance API]
        PRICECACHE[Price Cache]
    end

    subgraph Backend
        FASTAPI[FastAPI Server]
        CALC[Performance Calculator]
    end

    subgraph Frontend
        NEXTJS[Next.js App]
    end

    DUMP --> PARSER
    REDDIT --> PARSER
    PARSER --> DETECTOR
    DETECTOR --> DEDUP
    DEDUP --> PG

    PG --> FASTAPI
    YFINANCE --> PRICECACHE
    PRICECACHE --> CALC
    CALC --> FASTAPI
    FASTAPI --> NEXTJS
```

---

## Database Schema

```mermaid
erDiagram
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
        string type "submission or comment"
        timestamp created_utc
        text title
        text body
        string permalink
        jsonb raw_data
    }

    recommendations {
        bigint id PK
        bigint post_id FK
        bigint user_id FK
        string ticker
        timestamp recommended_at
        decimal price_at_recommendation
        decimal price_1mo
        decimal price_1yr
        decimal price_current
        decimal return_1mo
        decimal return_1yr
        decimal return_current
        timestamp prices_updated_at
    }

    users ||--o{ posts : creates
    users ||--o{ recommendations : makes
    posts ||--o{ recommendations : contains
```

### Key Tables

#### `users`
- Stores Reddit usernames
- `cached_stats`: Pre-computed aggregate stats for fast queries (total recs, avg return, etc.)

#### `posts`
- Both submissions and comments
- `raw_data`: Full JSON from Reddit for future re-processing

#### `recommendations`
- One row per unique (user, ticker) with 30-day cooldown
- Tracks price at recommendation time and at various intervals
- Pre-computed returns for fast sorting/filtering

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
| GET | `/api/recommendations/top` | Top performing recommendations |
| GET | `/api/tickers/{ticker}` | All recommendations for a specific ticker |

### Leaderboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/leaderboard` | Users ranked by performance metrics |

### Query Parameters (common)

- `sort_by`: `return_1mo`, `return_1yr`, `return_current`, `recommended_at`
- `order`: `asc`, `desc`
- `limit`, `offset`: Pagination
- `ticker`: Filter by ticker
- `user`: Filter by username
- `from_date`, `to_date`: Date range filter

---

## Frontend Pages

### 1. Home / Leaderboard
- Top users ranked by aggregate returns
- Quick stats: total users tracked, total recommendations, etc.
- Time period selector (1mo, 1yr, all-time)

### 2. User Profile `/user/{username}`
- User stats summary
- List of all recommendations with performance
- Charts showing performance over time

### 3. Recommendations Feed `/recommendations`
- Chronological list of recommendations
- Filters: ticker, date range, min upvotes
- Sort by performance or date

### 4. Ticker Page `/ticker/{TICKER}`
- All recommendations for a specific stock
- Price chart with recommendation markers
- Which users recommended it and when

### 5. About / How It Works
- Explanation of methodology
- Data sources
- Disclaimers

---

## Data Ingestion Pipeline

### Phase 1: Historical Dump Processing

```mermaid
flowchart LR
    A[Download ZST files<br/>from Academic Torrents] --> B[Stream decompress<br/>line by line]
    B --> C[Parse JSON]
    C --> D[Extract tickers<br/>from text]
    D --> E[Check 30-day<br/>cooldown]
    E --> F[Insert to PostgreSQL]
```

**Processing Strategy:**
1. Use `zstandard` Python library for streaming decompression
2. Process one line (post/comment) at a time to manage memory
3. Batch inserts (1000 rows per batch) for performance
4. Track progress to allow resume on failure

### Phase 2: Live Reddit Tracking

```mermaid
flowchart LR
    A[Reddit API<br/>PRAW library] --> B[Poll subreddit<br/>every 60 seconds]
    B --> C[New posts/comments] --> D[Same processing<br/>pipeline]
    D --> E[Insert to PostgreSQL]
```

**Reddit API Setup:**
- Use PRAW (Python Reddit API Wrapper)
- Create Reddit app for OAuth credentials
- Poll r/wallstreetbets for new submissions and comments
- Store `after` token for pagination continuity

---

## Ticker Detection Logic

### MVP Approach (Regex)

```python
import re

# Pattern matches $TICKER format (most reliable) and standalone TICKER-like strings
TICKER_PATTERN = r'\$([A-Z]{1,5})\b|\b([A-Z]{2,5})\b'

# Common false positives to exclude (WSB slang, common words, etc.)
EXCLUDE_WORDS = {
    # Single letters and common words
    'I', 'A', 'AM', 'PM', 'OR', 'AN', 'AS', 'AT', 'BE', 'BY', 'DO', 'GO', 'IF',
    'IN', 'IS', 'IT', 'ME', 'MY', 'NO', 'OF', 'ON', 'SO', 'TO', 'UP', 'US', 'WE',
    # WSB/Reddit slang
    'DD', 'CEO', 'IPO', 'ATH', 'EOD', 'IMO', 'YOLO', 'FOMO', 'FD', 'HODL', 'BTFD',
    'OP', 'TL', 'DR', 'TLDR', 'ELI', 'ELIA', 'OG', 'IV', 'DTE', 'OTM', 'ITM', 'ATM',
    # Finance terms that aren't tickers
    'ETF', 'SEC', 'FED', 'GDP', 'CPI', 'PE', 'EPS', 'ROI', 'YOY', 'QOQ', 'MOM',
    # Time/date related
    'EST', 'PST', 'UTC', 'EOW', 'EOM', 'EOY',
    # Common abbreviations
    'USA', 'UK', 'EU', 'IMF', 'USD', 'EUR', 'GBP', 'JPY', 'CAD',
}

def extract_tickers(text: str) -> list[str]:
    """
    Extract potential stock tickers from text.
    
    NOTE: This is the MVP approach - we accept all matches except known false positives.
    We do NOT validate against a list of valid tickers to avoid missing new/obscure stocks.
    Invalid tickers will fail gracefully when we try to fetch their price.
    """
    matches = re.findall(TICKER_PATTERN, text)
    tickers = []
    for m in matches:
        ticker = m[0] or m[1]
        if ticker not in EXCLUDE_WORDS:
            tickers.append(ticker)
    return list(set(tickers))
```

**Key Design Decision:** We do NOT validate against a whitelist of known tickers. This means:
- We may capture some false positives (which will fail price lookup gracefully)
- We won't miss new IPOs, SPACs, or obscure tickers
- Price fetching acts as implicit validation (if yfinance can't find it, it's not a real ticker)

### Future Enhancement Path

The detection logic is designed to be replaceable. Key considerations for future upgrades:

1. **Sentiment Analysis**: Add a `sentiment` column to recommendations (bullish/bearish/neutral)
   - Requires ALTER TABLE, not full schema rebuild
   - Historical data can be re-processed with new logic

2. **Confidence Scoring**: Add a `confidence` float column
   - LLM-based detection could provide confidence scores
   - Allows filtering by detection quality

3. **Re-processing Pipeline**: Store raw post data in `posts.raw_data` JSONB
   - Can re-run improved detection on historical posts
   - Original recommendations preserved, new ones added with different `detection_version`

4. **Schema Evolution Plan**:
```sql
-- Future migration example
ALTER TABLE recommendations ADD COLUMN sentiment VARCHAR(10);
ALTER TABLE recommendations ADD COLUMN confidence FLOAT;
ALTER TABLE recommendations ADD COLUMN detection_version INT DEFAULT 1;
```

---

## Performance Calculation

### Price Fetching Strategy

```python
import yfinance as yf

def get_price_at_date(ticker: str, date: datetime) -> float | None:
    # yfinance returns OHLCV data
    # Use adjusted close for accuracy with splits/dividends
    stock = yf.Ticker(ticker)
    hist = stock.history(start=date, end=date + timedelta(days=5))
    if not hist.empty:
        return hist['Close'].iloc[0]
    return None
```

### Return Calculation

```
return_1mo = (price_1mo - price_at_recommendation) / price_at_recommendation * 100
return_1yr = (price_1yr - price_at_recommendation) / price_at_recommendation * 100
return_current = (price_current - price_at_recommendation) / price_at_recommendation * 100
```

### User Aggregate Stats

```sql
-- Average return across all recommendations
SELECT 
    user_id,
    AVG(return_1mo) as avg_return_1mo,
    AVG(return_1yr) as avg_return_1yr,
    AVG(return_current) as avg_return_current,
    COUNT(*) as total_recommendations,
    SUM(CASE WHEN return_1mo > 0 THEN 1 ELSE 0 END) as winning_1mo,
    SUM(CASE WHEN return_1yr > 0 THEN 1 ELSE 0 END) as winning_1yr
FROM recommendations
WHERE price_at_recommendation IS NOT NULL
GROUP BY user_id
```

### Caching Strategy
- Update prices daily via background job
- Cache user stats in `users.cached_stats` JSONB column
- Refresh stats after processing new recommendations

---

## 30-Day Cooldown Logic

```python
def should_create_recommendation(user_id: int, ticker: str, timestamp: datetime) -> bool:
    # Check if user has recommended this ticker in the last 30 days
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
│   │   │   └── recommendation.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── users.py
│   │   │   ├── recommendations.py
│   │   │   └── leaderboard.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── ticker_detector.py
│   │   │   ├── price_fetcher.py
│   │   │   └── stats_calculator.py
│   │   └── schemas/
│   │       ├── __init__.py
│   │       └── ...
│   ├── scripts/
│   │   ├── ingest_dump.py       # Historical data ingestion
│   │   ├── live_tracker.py      # Reddit live polling
│   │   └── update_prices.py     # Daily price update job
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
│   │   │   └── ticker/
│   │   │       └── [ticker]/
│   │   │           └── page.tsx
│   │   ├── components/
│   │   │   ├── Leaderboard.tsx
│   │   │   ├── RecommendationCard.tsx
│   │   │   ├── UserStats.tsx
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

1. **Database Setup**
   - PostgreSQL schema creation
   - SQLAlchemy models

2. **Ticker Detection Service**
   - Regex patterns
   - Exclusion list for common false positives (no whitelist validation)

3. **Historical Data Ingestion**
   - ZST file parser
   - Batch processing script
   - Progress tracking

4. **Price Fetching Service**
   - yfinance integration
   - Caching layer
   - Batch update job

5. **Backend API**
   - FastAPI routes
   - Query parameter handling
   - Response schemas

6. **Frontend MVP**
   - Leaderboard page
   - User profile page
   - Basic styling with Tailwind CSS

7. **Live Tracking**
   - Reddit API integration
   - Polling service
   - Real-time updates

---

## Data Volume Estimates

| Data Type | Estimated Count |
|-----------|-----------------|
| Historical Submissions | ~5-10 million |
| Historical Comments | ~50-100 million |
| Extracted Recommendations | ~1-5 million (after dedup) |
| Active Users | ~100K-500K |

**Storage Estimate:** 20-50 GB for PostgreSQL with indexes

---

## Future Enhancements

1. **Sentiment Analysis**: Distinguish between bullish and bearish mentions (schema designed to support this with ALTER TABLE)

---

## Getting Started (After Implementation)

```bash
# Clone the repo
git clone <repo-url>
cd wsb

# Start services
docker-compose up -d

# Download WSB data dump
# (Manual step: use qBittorrent to download from Academic Torrents)

# Run historical ingestion
python backend/scripts/ingest_dump.py /path/to/wallstreetbets_submissions.zst
python backend/scripts/ingest_dump.py /path/to/wallstreetbets_comments.zst

# Start live tracking
python backend/scripts/live_tracker.py

# Access the site
open http://localhost:3000
```
