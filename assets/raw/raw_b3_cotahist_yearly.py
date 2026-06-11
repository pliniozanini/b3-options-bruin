"""@bruin

name: raw.raw_b3_cotahist_yearly
description: 'Ingests yearly B3 COTAHIST historical files (full-year archives) into the raw layer for backfill. Parses fixed-width records with idempotent delete/reinsert logic.'
tags:
  - raw
  - b3
  - cotahist
  - ingestion
  - backfill
connection: duckdb-default
image: python:3.11

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

columns:
  - name: row_id
    checks:
      - name: not_null
      - name: unique
  - name: refdate
    checks:
      - name: not_null
  - name: symbol
    checks:
      - name: not_null

@bruin"""

import os
import zipfile
import requests
import pandas as pd
import hashlib
import time
from datetime import datetime

def get_con(db_path):
    import duckdb as _ddb
    import time
    for i in range(60):
        try:
            return _ddb.connect(db_path)
        except _ddb.Error as e:
            msg = str(e)
            if ("Could not set lock" in msg or "different configuration" in msg) and i < 59:
                time.sleep(1)
                continue
            raise e

def materialize():
    year = os.getenv('B3_YEAR', '2020')
    db_path = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'local.duckdb'))
    
    # Guard Check
    try:
        con = get_con(db_path)
        count = con.execute(f"SELECT COUNT(*) FROM raw.raw_b3_cotahist_yearly WHERE YEAR(refdate::DATE) = {year}").fetchone()[0]
        con.close()
        if count > 0 and os.getenv('B3_FORCE_RELOAD', '0') != '1':
            print(f"[SKIP] Year {year} already loaded.")
            return pd.DataFrame()
    except Exception:
        pass

    url = f"https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{year}.ZIP"
    download_dir = "data/raw_downloads"
    os.makedirs(download_dir, exist_ok=True)
    zip_path = os.path.join(download_dir, f"COTAHIST_A{year}.ZIP")
    
    if not os.path.exists(zip_path):
        session = requests.Session()
        for attempt in range(3):
            try:
                print(f"[INFO] Downloading {url}...")
                response = session.get(url, stream=True, timeout=60)
                response.raise_for_status()
                with open(zip_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                break
            except Exception as e:
                if attempt < 2: time.sleep(30)
                else: raise Exception(f"Download failed: {e}")
            
    with zipfile.ZipFile(zip_path, 'r') as z:
        txt_filename = [f for f in z.namelist() if f.upper().endswith('.TXT')][0]
        z.extract(txt_filename, path=download_dir)
        txt_path = os.path.join(download_dir, txt_filename)
        
    colspecs = [(0, 2), (2, 10), (10, 12), (12, 24), (24, 27), (27, 39), (39, 49), (49, 52), (52, 56), (56, 69), (69, 82), (82, 95), (95, 108), (108, 121), (121, 134), (134, 147), (147, 152), (152, 170), (170, 188), (188, 201), (201, 202), (202, 210), (210, 217), (217, 230), (230, 242), (242, 245)]
    names = ['regtype', 'refdate', 'bdi_code', 'symbol', 'market_type', 'corp_name', 'spec_code', 'days_to_settlement', 'currency_code', 'open_price', 'high_price', 'low_price', 'avg_price', 'close_price', 'best_bid', 'best_ask', 'trade_count', 'traded_quantity', 'financial_volume', 'strike_price', 'indopc', 'maturity_date', 'quotation_factor', 'strike_points', 'isin', 'distribution_id']
    
    reader = pd.read_fwf(txt_path, colspecs=colspecs, names=names, skiprows=1, encoding='latin1', chunksize=200000)
    total_rows = 0
    
    con = get_con(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    # Comprehensive Schema
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.raw_b3_cotahist_yearly (
            row_id VARCHAR, refdate DATE, symbol VARCHAR, bdi_code VARCHAR, market_type VARCHAR,
            corp_name VARCHAR, indopc VARCHAR, isin VARCHAR,
            open_price FLOAT, high_price FLOAT, low_price FLOAT, avg_price FLOAT, close_price FLOAT,
            best_bid FLOAT, best_ask FLOAT, trade_count INTEGER, traded_quantity BIGINT, financial_volume FLOAT,
            strike_price FLOAT, maturity_date DATE, source_file VARCHAR, ingested_at TIMESTAMP
        )
    """)
    con.close()
    
    for df in reader:
        df = df[df["regtype"].astype(str).str.strip().str.zfill(2) == "01"].copy()
        if df.empty: continue
        df["bdi_code"] = df["bdi_code"].astype(str).str.strip().str.zfill(2)
        df["market_type"] = df["market_type"].astype(str).str.strip().str.zfill(3)
        df["corp_name"] = df["corp_name"].astype(str).str.strip()
        df["indopc"] = df["indopc"].astype(str).str.strip()
        df["isin"] = df["isin"].astype(str).str.strip()
        df['refdate'] = pd.to_datetime(df['refdate'], format='%Y%m%d', errors='coerce')
        df['maturity_date'] = pd.to_datetime(df['maturity_date'], format='%Y%m%d', errors='coerce')
        for col in ['open_price', 'high_price', 'low_price', 'avg_price', 'close_price', 'financial_volume', 'strike_price', 'best_bid', 'best_ask']:
            df[col] = df[col].astype(float) / 100.0
        df['source_file'] = txt_filename
        df['ingested_at'] = pd.Timestamp.utcnow()
        combined = (df['refdate'].astype(str).fillna('') + '|' + df['symbol'].astype(str).fillna('') + '|' + df['bdi_code'].astype(str).fillna('') + '|' + df['market_type'].astype(str).fillna('') + '|' + df['close_price'].astype(str).fillna('') + '|' + df['traded_quantity'].astype(str).fillna('') + '|' + df['financial_volume'].astype(str).fillna('') + '|' + df['days_to_settlement'].astype(str).fillna(''))
        df['row_id'] = combined.apply(lambda s: hashlib.md5(s.encode()).hexdigest())
        df = df.drop_duplicates(subset=['row_id'])

        con = get_con(db_path)
        con.register('chunk_data', df)
        con.execute("DELETE FROM raw.raw_b3_cotahist_yearly WHERE row_id IN (SELECT row_id FROM chunk_data)")
        con.execute("""
            INSERT INTO raw.raw_b3_cotahist_yearly (
                row_id, refdate, symbol, bdi_code, market_type, 
                corp_name, indopc, isin,
                open_price, high_price, low_price, avg_price, close_price,
                best_bid, best_ask, trade_count, traded_quantity, financial_volume,
                strike_price, maturity_date, source_file, ingested_at
            ) SELECT 
                row_id, refdate, symbol, bdi_code, market_type,
                corp_name, indopc, isin,
                open_price, high_price, low_price, avg_price, close_price,
                best_bid, best_ask, trade_count, traded_quantity, financial_volume,
                strike_price, maturity_date, source_file, ingested_at 
            FROM chunk_data
        """)
        con.close()
        total_rows += len(df)
        time.sleep(1)

    print(f"[DONE] Yearly complete.")
    return pd.DataFrame()

if __name__ == "__main__":
    materialize()
