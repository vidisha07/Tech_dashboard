import hashlib
from datetime import datetime, date
import time

import duckdb
import feedparser

DB_PATH = "db/tech_intel.duckdb"

SUBREDDITS = [
    ("technology", "new"),
    ("MachineLearning", "new"),
    ("datascience", "new"),
    ("artificial", "new"),
]

def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def ensure_table(con):
    con.execute("""
    CREATE TABLE IF NOT EXISTS tech_events (
        source VARCHAR,
        entity_id VARCHAR,
        title VARCHAR,
        url VARCHAR,
        author VARCHAR,
        published_at TIMESTAMP,
        engagement INTEGER,
        content_hash VARCHAR,
        snapshot_date DATE
    );
    """)

def parse_published(entry):
    pp = entry.get("published_parsed")
    if pp:
        return datetime.fromtimestamp(time.mktime(pp))
    return None

def main():
    con = duckdb.connect(DB_PATH)
    ensure_table(con)

    today = date.today()
    staged = []

    for subreddit, sort in SUBREDDITS:
        feed_url = f"https://www.reddit.com/r/{subreddit}/{sort}.rss"
        feed = feedparser.parse(feed_url)

        for entry in feed.entries:
            title = entry.get("title", "")
            url = entry.get("link", "")
            author = entry.get("author", "[unknown]")
            published_at = parse_published(entry)

            entity_id = f"{subreddit}|{sort}"
            content_hash = sha(f"reddit_rss:{url}")

            staged.append((
                "reddit",
                entity_id,
                title,
                url,
                author,
                published_at,
                0,
                content_hash,
                today
            ))

    con.execute("CREATE TEMP TABLE _stage AS SELECT * FROM tech_events WHERE 1=0;")
    con.execute("DELETE FROM _stage;")
    con.executemany("""
        INSERT INTO _stage
        (source, entity_id, title, url, author, published_at, engagement, content_hash, snapshot_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, staged)

    inserted = con.execute("""
        INSERT INTO tech_events
        SELECT s.*
        FROM _stage s
        LEFT JOIN tech_events t
          ON t.source = s.source AND t.content_hash = s.content_hash
        WHERE t.content_hash IS NULL
        RETURNING 1;
    """).fetchall()

    con.close()
    print(f"Fetched {len(staged)} items. Inserted {len(inserted)} new rows.")

if __name__ == "__main__":
    main()
