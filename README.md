# WSB Stock Picks Tracker 🚀

A website that tracks r/wallstreetbets stock recommendations from submissions and comments, monitors their performance over time, and ranks users by their track record of successful early picks.

## Features

- **Leaderboard**: Rank users by their average stock pick performance
- **User Profiles**: See individual user stats and all their recommendations
- **Recommendations Feed**: Browse all stock picks with filtering
- **Ticker Pages**: View stats and recommendations for specific stocks
- **Historical Data**: Process years of WSB data from Reddit dumps
- **Live Tracking**: Real-time tracking of new recommendations

## Tech Stack

### Backend
- **FastAPI** (Python) - REST API
- **PostgreSQL** - Database
- **SQLAlchemy** - ORM
- **yfinance** - Stock price data

### Frontend
- **Next.js 14** - React framework
- **Tailwind CSS** - Styling
- **TypeScript** - Type safety

## Quick Start

### Production (Docker)

```bash
# Clone the repo
git clone <repo-url>
cd wsb

# Start all services
docker-compose up -d

# Access the site
open http://localhost:3000

# API docs available at
open http://localhost:8000/docs
```

### Development (Local with Hot Reload)

For development with debugging capabilities:

#### Option 1: Docker Development Environment

```bash
# Start development services with hot reload
docker-compose -f docker-compose.dev.yml up

# Frontend: http://localhost:3000 (with hot reload)
# Backend: http://localhost:8000 (with hot reload)
# API docs: http://localhost:8000/docs
```

#### Option 2: Local Development Scripts

```bash
# Full stack (backend + frontend + database)
./dev.sh

# Frontend only (assumes backend is running separately)
./frontend-dev.sh
```

#### Option 3: Manual Local Setup

See the Local Development section below for manual setup instructions.

### Local Development

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/wsb_tracker

# Run the server
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## Data Ingestion

### Historical Data

The historical WSB data is available through Academic Torrents. This data contains all submissions and comments from r/wallstreetbets through the end of 2024.

#### Step 1: Install a Torrent Client

Download and install [qBittorrent](https://www.qbittorrent.org/download) (free, open source) or another torrent client.

#### Step 2: Download the WSB Data

1. Go to the [Academic Torrents page](https://academictorrents.com/details/1614740ac8c94505e4ecb9d88be8bed7b6afddd4)
2. Click "Download" to get the `.torrent` file (tiny metadata file, ~1KB)
3. Open the torrent file in qBittorrent
4. The client will show you a list of ALL 40,000+ subreddit files
5. Click "Select None" to deselect all files
6. Use the filter box to search for "wallstreetbets"
7. Select only these files:
   - `wallstreetbets_submissions.zst` (~5.5 GB compressed)
   - `wallstreetbets_comments.zst` (~15 GB compressed)
8. Click OK to start downloading only those 2 files (~20GB total)

**Note**: Torrent download speed depends on how many people are seeding. It may take several hours.

#### Step 3: Create the Data Directory

```bash
# Create a data directory in the project root
mkdir -p data

# Move or symlink downloaded files
mv /path/to/wallstreetbets_submissions.zst ./data/
mv /path/to/wallstreetbets_comments.zst ./data/
```

#### Step 4: Run Ingestion Scripts

```bash
cd backend

# Create virtual environment if not already done
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Set database URL (adjust if using Docker)
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/wsb_tracker

# Ingest submissions (runs first to get posts, ~30 mins for full dataset)
python scripts/ingest_dump.py ../data/wallstreetbets_submissions.zst

# Ingest comments (larger file, may take several hours)
python scripts/ingest_dump.py ../data/wallstreetbets_comments.zst
```

**Resume Support**: If the script crashes or you interrupt it (Ctrl+C), just run it again with the same command - it will resume from where it left off.

#### Understanding the ZST Files

The files are ZStandard compressed NDJSON (Newline Delimited JSON). Each line is a separate JSON object representing a Reddit submission or comment with fields like:
- `id` - Reddit post ID
- `author` - Username
- `created_utc` - Unix timestamp
- `title` - Post title (submissions only)
- `selftext`/`body` - Post content

The ingestion script streams through the compressed file without extracting it fully (which would require 30+ GB of disk space).

### Live Tracking

1. Create a Reddit app at https://www.reddit.com/prefs/apps
2. Set environment variables:

```bash
export REDDIT_CLIENT_ID=your_client_id
export REDDIT_CLIENT_SECRET=your_client_secret
```

3. Start the tracker:

```bash
python scripts/live_tracker.py
```

### Price Updates

Update stock prices for recommendations:

```bash
python scripts/update_prices.py --batch-size 100
```

Run this as a daily cron job to keep prices current.

## API Endpoints

### Leaderboard
- `GET /api/leaderboard` - Users ranked by performance
- `GET /api/stats` - Global platform statistics

### Users
- `GET /api/users` - List users with stats
- `GET /api/users/{username}` - User profile
- `GET /api/users/{username}/recommendations` - User's picks

### Recommendations
- `GET /api/recommendations` - List all recommendations
- `GET /api/recommendations/top` - Top performing picks

### Tickers
- `GET /api/tickers` - List all tickers with stats
- `GET /api/tickers/{ticker}` - Ticker details and recommendations

## Configuration

Environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@localhost:5432/wsb_tracker` |
| `REDDIT_CLIENT_ID` | Reddit API client ID | (required for live tracking) |
| `REDDIT_CLIENT_SECRET` | Reddit API client secret | (required for live tracking) |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` |
| `COOLDOWN_DAYS` | Days between duplicate picks | `30` |

## Project Structure

```
wsb/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings
│   │   ├── database.py          # DB connection
│   │   ├── models/              # SQLAlchemy models
│   │   ├── routers/             # API routes
│   │   ├── schemas/             # Pydantic schemas
│   │   └── services/            # Business logic
│   ├── scripts/
│   │   ├── ingest_dump.py       # Historical ingestion
│   │   ├── live_tracker.py      # Reddit live tracking
│   │   └── update_prices.py     # Price update job
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js pages
│   │   ├── components/          # React components
│   │   └── lib/                 # API client
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── plans/
│   └── wsb-tracker-mvp.md       # MVP plan
└── README.md
```

## How It Works

1. **Ticker Detection**: Scans posts for stock ticker patterns ($AAPL, TSLA, etc.)
2. **Deduplication**: 30-day cooldown per user per ticker
3. **Price Tracking**: Fetches price at mention time and tracks 1mo/1yr/current
4. **Performance Calculation**: Computes returns and aggregates stats

## Limitations

- Cannot determine bullish vs bearish sentiment (all mentions treated as buys)
- Options plays not tracked (only underlying stock)
- Some false positives may occur in ticker detection
- Deleted posts may not be captured

## Disclaimer

⚠️ **This is NOT financial advice.** This project is for entertainment and educational purposes only. Past performance does not guarantee future results. Always do your own research before investing.

## License

MIT
