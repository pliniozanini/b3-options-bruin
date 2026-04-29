#!/bin/bash
set -e

# Configuration
DUCKDB_PATH="data/local.duckdb"
VENV_PATH=".venv"

# Check if DuckDB file exists
if [ ! -f "$DUCKDB_PATH" ]; then
    echo "Error: DuckDB file not found at $DUCKDB_PATH"
    exit 1
fi

# Activate virtual environment if it exists
if [ -d "$VENV_PATH" ]; then
    source "$VENV_PATH/bin/activate"
fi

# Get the most recent trade date
LATEST_DATE=$(duckdb "$DUCKDB_PATH" -noheader -list -c "SELECT MAX(trade_date) FROM marts.mart_option_daily;")

if [ -z "$LATEST_DATE" ] || [ "$LATEST_DATE" == "NULL" ]; then
    echo "Error: No data found in marts.mart_option_daily"
    exit 1
fi

EXPORT_DIR="output/monitoring/$LATEST_DATE"
mkdir -p "$EXPORT_DIR"

echo "Exporting monitoring pack for $LATEST_DATE to $EXPORT_DIR..."

function export_query() {
    local filename=$1
    local query=$2
    local output_path="$EXPORT_DIR/$filename"
    
    # Export to CSV using DuckDB CLI
    duckdb "$DUCKDB_PATH" -c "COPY ($query) TO '$output_path' (HEADER, DELIMITER ',');"
    
    # Get row count (subtract 1 for header)
    local row_count=$(wc -l < "$output_path")
    row_count=$((row_count - 1))
    
    echo "  - $filename: $row_count rows exported ($LATEST_DATE)"
}

# 1. Unusual Activity (Query 1)
export_query "unusual_activity.csv" "
    SELECT trade_date, underlying_ticker, option_symbol, option_type, expiration_date, strike_price, financial_volume, trade_count, volume_spike_factor, trade_spike_factor 
    FROM marts.mart_option_unusual_activity 
    WHERE trade_date = '$LATEST_DATE'
    ORDER BY volume_spike_factor DESC
"

# 2. Underlying Volume Leaderboard (Query 3)
export_query "underlying_volume.csv" "
    SELECT trade_date, underlying_ticker, active_series_count, total_financial_volume, total_trades, total_traded_quantity 
    FROM marts.mart_underlying_daily 
    WHERE trade_date = '$LATEST_DATE'
    ORDER BY total_financial_volume DESC
"

# 3. Underlying Volume Spikes (Query 4)
export_query "underlying_spike.csv" "
    SELECT trade_date, underlying_ticker, total_financial_volume, composite_volume_spike, active_series_count, nearest_expiration_date 
    FROM marts.mart_underlying_daily 
    WHERE trade_date = '$LATEST_DATE'
      AND composite_volume_spike IS NOT NULL
    ORDER BY composite_volume_spike DESC
"

# 4. PCR Shift Divergence (Query 5)
export_query "pcr_shift.csv" "
    SELECT trade_date, underlying_ticker, put_volume, call_volume, pcr_volume, pcr_volatility_divergence, total_financial_volume 
    FROM marts.mart_underlying_daily 
    WHERE trade_date = '$LATEST_DATE'
      AND pcr_volume IS NOT NULL
    ORDER BY pcr_volatility_divergence DESC
"

# 5. Top Unusual Contracts (Query 15 Step 3)
export_query "top_contracts.csv" "
    SELECT trade_date, underlying_ticker, option_symbol, option_type, expiration_date, strike_price, financial_volume, volume_spike_factor 
    FROM marts.mart_option_unusual_activity 
    WHERE trade_date = '$LATEST_DATE'
    ORDER BY volume_spike_factor DESC 
    LIMIT 20
"

echo "Monitoring pack export complete."
