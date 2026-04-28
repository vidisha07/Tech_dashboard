import os
import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import hashlib
import time

# -------------------------
# PATHS
# -------------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

# -------------------------
# HELPERS
# -------------------------
def hash_text(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def safe_get(url, timeout=10):
    try:
        return requests.get(url, timeout=timeout)
    except Exception as e:
        print(f"[WARN] request failed for {url}: {e}")
        return None

# -------------------------
# SCRAPERS
# -------------------------
def scrape_hackernews():
    url = "https://news.ycombinator.com/"
    r = safe_get(url)
    if not r or r.status_code != 200:
        return pd.DataFrame([])
    soup = BeautifulSoup(r.text, "html.parser")

    rows = []
    for item in soup.select("tr.athing"):
        title_el = item.select_one(".titleline a")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        link = title_el.get("href")
        rows.append({
            "source": "hackernews",
            "title": title,
            "url": link,
            "fetched_at": datetime.utcnow().isoformat(),
            "hash": hash_text(title + (link or ""))
        })
    return pd.DataFrame(rows)

def scrape_github_trending():
    url = "https://github.com/trending"
    r = safe_get(url)
    if not r or r.status_code != 200:
        return pd.DataFrame([])
    soup = BeautifulSoup(r.text, "html.parser")

    rows = []
    for repo in soup.select("article.Box-row h2 a"):
        name = repo.get_text(strip=True).replace("\n", " ").strip()
        link = "https://github.com" + repo.get("href")
        rows.append({
            "source": "github_trending",
            "title": name,
            "url": link,
            "fetched_at": datetime.utcnow().isoformat(),
            "hash": hash_text(name + link)
        })
    return pd.DataFrame(rows)

# -------------------------
# PIPELINE
# -------------------------
def run():
    print("[INFO] Starting collection:", datetime.utcnow().isoformat())
    dfs = []
    dfs.append(scrape_hackernews())
    # small polite delay
    time.sleep(1)
    dfs.append(scrape_github_trending())

    df = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame([])
    if df.empty:
        print("[WARN] No rows collected.")
        return

    # dedupe by hash (within this snapshot)
    df = df.drop_duplicates(subset="hash").reset_index(drop=True)

    filename = f"snapshot_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    path = os.path.join(RAW_DIR, filename)
    df.to_csv(path, index=False)
    print(f"[INFO] Collected {len(df)} rows → {path}")

if __name__ == "__main__":
    run()
