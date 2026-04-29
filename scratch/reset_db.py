import duckdb
import os

db_path = 'data/local.duckdb'
if os.path.exists(db_path):
    con = duckdb.connect(db_path)
    con.execute('DROP TABLE IF EXISTS raw.raw_b3_cotahist')
    con.execute('DROP TABLE IF EXISTS raw.raw_b3_cotahist_yearly')
    con.execute('DROP TABLE IF EXISTS raw.raw_b3_cotahist_daily')
    con.close()
    print("Database reset complete.")
else:
    print("Database file not found. Nothing to reset.")
