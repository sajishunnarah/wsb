# WSB Data Directory

This directory is where you should place the downloaded Reddit dump files.

## ⚠️ Important: You DON'T need to download the entire 3.28TB torrent!

The torrent contains data for the top 40,000 subreddits, but you only need the **wallstreetbets** files. When you open the torrent in qBittorrent, select only the wallstreetbets files (about 20GB total).

## Required Files

- `wallstreetbets_submissions.zst` - All WSB submissions through end of 2024
- `wallstreetbets_comments.zst` - All WSB comments through end of 2024

## How to Get the Data

### Using Academic Torrents (Recommended)

1. **Download a torrent client**: Install [qBittorrent](https://www.qbittorrent.org/download) (free, open source)

2. **Get the torrent metadata file**: Go to [Academic Torrents](https://academictorrents.com/details/1614740ac8c94505e4ecb9d88be8bed7b6afddd4) and click "Download"
   - This downloads a tiny `.torrent` file (~1KB) that contains metadata about all available files

3. **Select only WSB files**:
   - Open the `.torrent` file in qBittorrent
   - The client will show you a list of ALL 40,000+ subreddit files in the torrent
   - Click "Select None" to deselect all files
   - Use the filter box to search for "wallstreetbets"
   - Check only: `wallstreetbets_submissions.zst` and `wallstreetbets_comments.zst`
   - Click OK to start downloading only those 2 files

4. **Wait for download**: Set the download location to this `data/` directory

### File Sizes

| File | Compressed Size | Uncompressed Size |
|------|-----------------|-------------------|
| wallstreetbets_submissions.zst | ~5.5 GB | ~30 GB |
| wallstreetbets_comments.zst | ~15 GB | ~100+ GB |

**Note**: The ingestion script streams compressed files directly - you do NOT need to extract them.

## Prerequisites

- Install PostgreSQL (required for psycopg2-binary):
  ```bash
  brew install postgresql
  ```

## Running Ingestion

After placing the files here, run:

```bash
cd ../backend
uv pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/wsb_tracker

# Ingest submissions first
uv run scripts/ingest_dump.py ../data/wallstreetbets_submissions.zst

# Then comments
uv run scripts/ingest_dump.py ../data/wallstreetbets_comments.zst
```

## Data Attribution

- Data prior to April 2023: Collected by Pushshift
- Data after April 2023: Collected by u/raiderbdev
- Extracted and packaged by: u/Watchful1
- Hosted on: academictorrents.com

## Notes

- `.zst` files are ZStandard compressed
- Each line in the decompressed file is a JSON object
- The script handles resume if interrupted
