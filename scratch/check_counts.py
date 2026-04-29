import duckdb
con = duckdb.connect('data/local.duckdb', read_only=True)
try:
    print("Yearly counts:")
    res = con.execute('SELECT YEAR(refdate), COUNT(*) FROM raw.raw_b3_cotahist_yearly GROUP BY 1 ORDER BY 1').fetchall()
    print(res)
    print("\nDaily counts:")
    res_daily = con.execute('SELECT YEAR(refdate), COUNT(*) FROM raw.raw_b3_cotahist_daily GROUP BY 1 ORDER BY 1').fetchall()
    print(res_daily)
except Exception as e:
    print(f"Error: {e}")
con.close()
