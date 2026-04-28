import duckdb
import pandas as pd

# Connect to your DuckDB database
con = duckdb.connect("db/tech_intel.duckdb")

# --- This is where your SQL query goes ---
query = """
SELECT
    source,
    title,
    url,
    engagement AS score,          -- use engagement instead of score
    published_at,                 -- original published date
    snapshot_date AS collected_date, -- alias snapshot_date
    LENGTH(title) AS title_length  -- optional: title length for analysis
FROM tech_events
ORDER BY published_at DESC
"""


# Execute query and get a DataFrame
df = con.execute(query).fetchdf()

# Save to CSV
df.to_csv("data/output/dashboard_data.csv", index=False)
print(f"[OK] Exported {len(df)} rows → data/output/dashboard_data.csv")
