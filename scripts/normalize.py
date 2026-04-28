import os
import duckdb
import pandas as pd
from hashlib import md5
from datetime import datetime

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
DB_PATH = os.path.join(BASE_DIR, "db", "tech_intel.duckdb")
os.makedirs(os.path.join(BASE_DIR, "db"), exist_ok=True)

# Connect to DuckDB
con = duckdb.connect(DB_PATH)

# Create canonical table if not exists
con.execute("""
CREATE TABLE IF NOT EXISTS tech_events (
    source TEXT,
    entity_id TEXT,
    title TEXT,
    url TEXT,
    author TEXT,
    published_at TIMESTAMP,
    engagement INT,
    content_hash TEXT,
    snapshot_date DATE
);
""")

# Helper to hash content
def hash_text(text: str) -> str:
    return md5(text.encode("utf-8")).hexdigest()

# Process each snapshot
for file in sorted(os.listdir(RAW_DIR)):
    if not file.endswith(".csv"):
        continue

    df = pd.read_csv(os.path.join(RAW_DIR, file))

    # Map columns based on source
    df['source'] = df.get('source', 'unknown')
    df['author'] = df.get('author', '')
    df['published_at'] = pd.to_datetime(df.get('published_at', datetime.utcnow()))
    df['engagement'] = df.get('engagement', 0)
    df['snapshot_date'] = pd.to_datetime(datetime.utcnow().date())
    df['entity_id'] = df['url'].apply(lambda x: hash_text(str(x)))
    df['content_hash'] = df['title'].apply(lambda x: hash_text(str(x)))

    # Keep only canonical columns
    df = df[['source', 'entity_id', 'title', 'url', 'author', 'published_at',
             'engagement', 'content_hash', 'snapshot_date']]

    # Append to DuckDB
    con.execute("INSERT INTO tech_events SELECT * FROM df")

print("[INFO] Normalization complete ✅")
con.close()

