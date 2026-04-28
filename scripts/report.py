import os
import duckdb
from datetime import datetime

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(BASE_DIR, "db", "tech_intel.duckdb")

# Connect to DuckDB
con = duckdb.connect(DB_PATH)

# Summary counts
summary = con.execute("""
SELECT
    change_type,
    COUNT(*) AS count
FROM changes
GROUP BY change_type
""").fetchall()

print("\n=== Tech Intelligence Change Summary ===")
for change_type, count in summary:
    print(f"{change_type:10} : {count}")

# Optionally, show top new/updated items
print("\n--- Top NEW / UPDATED items ---")
top_changes = con.execute("""
SELECT change_type, title, url
FROM changes
WHERE change_type IN ('NEW','UPDATED')
ORDER BY detected_at DESC
LIMIT 10
""").fetchall()

for change_type, title, url in top_changes:
    print(f"[{change_type}] {title} → {url}")

con.close()
print("\n[INFO] Report generated ✅")
