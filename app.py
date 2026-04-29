import streamlit as st
import duckdb
import pandas as pd
import os
import altair as alt

# Configuration
DUCKDB_PATH = os.getenv("DUCKDB_PATH", "data/local.duckdb")

st.set_page_config(page_title="B3 Options Intelligence", layout="wide")

st.title("B3 Options Intelligence Dashboard")
st.warning("⚠️ All data is end-of-day. This tool is for monitoring only. Not investment advice.")

@st.cache_resource
def get_connection():
    if not os.path.exists(DUCKDB_PATH):
        return None
    try:
        return duckdb.connect(database=DUCKDB_PATH, read_only=True)
    except Exception as e:
        st.error(f"Failed to connect to DuckDB: {e}")
        return None

def run_query(query, params=None):
    conn = get_connection()
    if conn is None:
        return pd.DataFrame()
    try:
        if params:
            return conn.execute(query, params).df()
        else:
            return conn.execute(query).df()
    except Exception as e:
        st.error(f"Query failed: {e}")
        return pd.DataFrame()

# Check DB connection
if not os.path.exists(DUCKDB_PATH):
    st.error(f"Database file not found at {DUCKDB_PATH}. Please run the pipeline first.")
    st.stop()

# Sidebar: Date Selection
available_dates_df = run_query("SELECT DISTINCT trade_date FROM marts.mart_underlying_daily ORDER BY trade_date DESC LIMIT 10")
if available_dates_df.empty:
    st.error("No data found in marts. Please run the pipeline to populate the database.")
    st.stop()

available_dates = available_dates_df['trade_date'].tolist()
latest_date = available_dates[0]

st.sidebar.header("Data Selection")
selected_date = st.sidebar.selectbox("Select Trade Date", available_dates, index=0)
st.sidebar.info(f"Data freshness: {latest_date}")

# Formatting helper
def format_df(df):
    format_dict = {}
    for col in df.columns:
        if "date" in col.lower():
            df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')
            continue
        if "count" in col.lower() or "series" in col.lower():
            format_dict[col] = "{:,.0f}"
        elif any(keyword in col.lower() for keyword in ["volume", "price", "bid", "ask", "strike"]):
            format_dict[col] = "{:,.2f}"
        elif any(keyword in col.lower() for keyword in ["factor", "spike", "ratio", "rate", "dominance", "dist", "divergence", "share", "z_score"]):
            format_dict[col] = "{:.4f}"
    return df.style.format(format_dict)

tabs = st.tabs(["📊 Market Overview", "🚨 Unusual Activity", "💧 Liquidity", "🧱 Expiry & Walls", "🪜 Strike Ladder"])

# --- Helper: Get Underlying OHLC ---
def get_underlying_ohlc(ticker, date):
    # The underlying_ticker in marts strips numbers (e.g., PETR). 
    # stg_b3_cotahist_all contains full symbols (PETR4) and uses refdate.
    df = run_query("""
        SELECT open_price as open, high_price as high, low_price as low, close_price as close
        FROM staging.stg_b3_cotahist_all 
        WHERE symbol LIKE ? || '%' 
          AND refdate = ? 
          AND length(symbol) <= 6
        ORDER BY financial_volume DESC 
        LIMIT 1
    """, [ticker, date])
    return df.iloc[0].to_dict() if not df.empty else {}

def add_ohlc_rules(chart, ohlc, axis='x'):
    if not ohlc: return chart
    rules = []
    # Using more professional palette for OHLC
    colors = {'open': '#29b6f6', 'high': '#66bb6a', 'low': '#ffa726', 'close': '#ef5350'}
    for key, val in ohlc.items():
        rule_df = pd.DataFrame({axis: [val], 'Price Type': [key.capitalize()]})
        rule = alt.Chart(rule_df).mark_rule(
            color=colors[key], 
            strokeDash=[4, 2], 
            size=2
        ).encode(
            **{axis: f'{axis}:Q'},
            tooltip=['Price Type', alt.Tooltip(f'{axis}:Q', format=',.2f')]
        )
        rules.append(rule)
    return alt.layer(chart, *rules)

# --- Tab 1: Market Overview ---
with tabs[0]:
    st.info('''**Purpose:** High-level view of the most active underlying assets and those experiencing unusual volume spikes.
    
**Key Columns:**
*   `total_financial_volume`: Total R$ traded across all options for the underlying.
*   `pcr_volume`: Put/Call ratio by financial volume (>1 indicates more money in puts).
*   `composite_volume_spike`: Total volume relative to its 10-day moving average.
    
**How to analyze:** Use this as your daily starting point. Names appearing in both the volume leaderboard and the spike list warrant immediate attention. High PCR combined with a volume spike often signals a strong directional (bearish) bet.''')
    
    st.subheader(f"Top 20 Underlyings by Volume ({selected_date})")
    overview_vol = run_query("""
        SELECT underlying_ticker, total_financial_volume, active_series_count, pcr_volume
        FROM marts.mart_underlying_daily
        WHERE trade_date = ?
        ORDER BY total_financial_volume DESC
        LIMIT 20
    """, [selected_date])
    if not overview_vol.empty:
        st.dataframe(format_df(overview_vol), use_container_width=True)
    
    st.subheader("Top 10 Volume Spikes")
    overview_spikes = run_query("""
        SELECT underlying_ticker, composite_volume_spike, total_financial_volume, nearest_expiration_date
        FROM marts.mart_underlying_daily
        WHERE trade_date = ? AND composite_volume_spike IS NOT NULL
        ORDER BY composite_volume_spike DESC
        LIMIT 10
    """, [selected_date])
    if not overview_spikes.empty:
        st.dataframe(format_df(overview_spikes), use_container_width=True)

# --- Tab 2: Unusual Activity ---
with tabs[1]:
    st.info('''**Purpose:** Contract-level anomalies highlighting specific options trading significantly above their normal historical baseline.

**Key Columns:**
*   `volume_spike_factor`: Current financial volume vs 10-day trailing average.
*   `trade_spike_factor`: Current trade count vs 10-day trailing average.
*   `financial_volume`: Total R$ traded in the specific contract today.

**How to analyze:** Values >3x are notable; >5x are highly unusual. If spikes are isolated to a single strike/expiry, it suggests targeted directional or hedging flow. If widespread, it indicates a broader volatility event on the underlying.''')
    
    with st.expander("💡 Actionable Guidance: Interpreting Spikes & Moneyness"):
        st.markdown("""
        * **Deep ITM Calls**: High probability of delta-hedging or stock replacement. Institutions might be substituting stock for options to free up capital. Action: Follow the trend, indicates strong underlying conviction.
        * **OTM Calls**: Speculative upside bets. Action: Look for near-term catalysts (earnings, news). High risk, but signals market expectation of a quick upward move.
        * **Deep ITM Puts**: Often used for downside speculation or by market makers adjusting inventory.
        * **OTM Puts**: Classic downside hedging (insurance). A sudden spike across many OTM strikes indicates broad market fear.
        """)

    st.subheader("Unusual Contract Activity Filters")
    all_tickers = run_query("SELECT DISTINCT underlying_ticker FROM marts.mart_option_unusual_activity WHERE trade_date = ? ORDER BY underlying_ticker", [selected_date])
    
    col1, col2, col3 = st.columns(3)
    selected_tickers = col1.multiselect("Filter by Underlying(s)", all_tickers['underlying_ticker'].tolist(), key="unusual_tickers")
    selected_type = col2.selectbox("Option Type", ["ALL", "CALL", "PUT"])
    min_spike = col3.slider("Minimum Volume Spike Factor", min_value=1.0, max_value=20.0, value=2.0, step=0.5)

    query = "SELECT * FROM marts.mart_option_unusual_activity WHERE trade_date = ? AND volume_spike_factor >= ?"
    params = [selected_date, min_spike]
    if selected_tickers:
        query += f" AND underlying_ticker IN ({','.join(['?']*len(selected_tickers))})"
        params.extend(selected_tickers)
    if selected_type != "ALL":
        query += " AND option_type = ?"
        params.append(selected_type)
        
    query += " ORDER BY volume_spike_factor DESC"
    
    unusual_df = run_query(query, params)
    
    if not unusual_df.empty:
        st.subheader("Unusual Contracts Visualizer")
        
        # Transparent markers
        scatter = alt.Chart(unusual_df).mark_circle(opacity=0.4).encode(
            x=alt.X('strike_price:Q', title='Strike Price (R$)', scale=alt.Scale(zero=False, padding=10)),
            y=alt.Y('volume_spike_factor:Q', title='Volume Spike Factor'),
            color=alt.Color('option_type:N', scale=alt.Scale(domain=['CALL', 'PUT'], range=['#66bb6a', '#ef5350']), title='Option Type'),
            size=alt.Size('financial_volume:Q', title='Financial Volume (R$)', scale=alt.Scale(range=[50, 1000])),
            tooltip=['option_symbol', 'underlying_ticker', 'option_type', 'expiration_date', 'strike_price', 'volume_spike_factor', 'financial_volume']
        ).properties(height=400)
        
        # Add OHLC lines if single ticker selected
        if len(selected_tickers) == 1:
            ohlc = get_underlying_ohlc(selected_tickers[0], selected_date)
            scatter = add_ohlc_rules(scatter, ohlc, axis='x')
        
        st.altair_chart(scatter, use_container_width=True)
        
        st.subheader("Data Table")
        st.dataframe(format_df(unusual_df), use_container_width=True)
    else:
        st.info("No unusual activity matches the selected filters.")

# --- Tab 3: Liquidity ---
with tabs[2]:
    st.info('''**Purpose:** Maps where actionable liquidity sits across time (expiry) and price (moneyness) for a specific underlying.

**Key Columns:**
*   `expiry_bucket` / `moneyness_bucket`: Time to expiration and strike relative to current spot price.
*   `active_series`: Number of distinct option contracts traded in that bucket.
*   `quote_presence_rate`: Percentage of contracts in the bucket with both Bid and Ask quotes present.

**How to analyze:** Look for buckets with high financial volume AND high quote presence (>0.90). These are your actionable zones. Low quote presence indicates wide spreads or single-sided quoting, making execution difficult even if volume appears high.''')
    
    ticker_liquidity = st.selectbox("Select Underlying for Liquidity & Expiry Analysis", all_tickers['underlying_ticker'].tolist(), key="liq_ticker")
    ohlc_liquidity = get_underlying_ohlc(ticker_liquidity, selected_date)
    
    st.subheader(f"Liquidity Surface Heatmap: {ticker_liquidity}")
    liquidity_df = run_query("""
        SELECT expiry_bucket, moneyness_bucket, active_series, total_financial_volume, quote_presence_rate
        FROM marts.mart_option_liquidity_surface
        WHERE trade_date = ? AND underlying_ticker = ?
        ORDER BY expiry_bucket, moneyness_bucket
    """, [selected_date, ticker_liquidity])
    
    if not liquidity_df.empty:
        # Clarify labels
        label_map = {
            '1. DEEP OTM/ITM': '1. Deep OTM Call / ITM Put',
            '2. OTM/ITM': '2. OTM Call / ITM Put',
            '3. ATM': '3. At The Money',
            '4. ITM/OTM': '4. ITM Call / OTM Put',
            '5. DEEP ITM/OTM': '5. Deep ITM Call / OTM Put'
        }
        liquidity_df['moneyness_label'] = liquidity_df['moneyness_bucket'].map(lambda x: label_map.get(x, x))
        
        # Heatmap with Log scale for better contrast
        heatmap = alt.Chart(liquidity_df).mark_rect().encode(
            x=alt.X('expiry_bucket:O', title='Expiration Bucket'),
            y=alt.Y('moneyness_label:O', title='Moneyness (Call/Put)', sort='descending'),
            color=alt.Color('total_financial_volume:Q', 
                          scale=alt.Scale(type='log', scheme='viridis'), 
                          title='Financial Volume (R$)'),
            tooltip=['expiry_bucket', 'moneyness_label', 'total_financial_volume', 'quote_presence_rate', 'active_series']
        ).properties(height=350)
        st.altair_chart(heatmap, use_container_width=True)
        st.dataframe(format_df(liquidity_df), use_container_width=True)

# --- Tab 4: Expiry & Walls ---
with tabs[3]:
    st.info('''**Purpose:** Identifies rollover pressure and dominant strike "walls" (potential support/resistance levels) for a specific underlying.

**Key Columns:**
*   `days_to_expiration`: Days until maturity. Expiries < 10 days with high volume often indicate position rolling.
*   `max_contract_volume`: Highest volume in a single contract for that expiry (identifies single-strike concentration).
*   `call_wall_strike` / `put_wall_strike`: The strike price with the highest call/put financial volume.
*   `dist_to_call_wall` / `dist_to_put_wall`: Percentage distance from the current spot price to the wall.

**How to analyze:** Walls clustered closely to the current spot price (dist < 0.05) often act as short-term technical barriers as market makers hedge their exposures. Watch for front-month expiries dominating total volume.''')
    
    st.subheader(f"Dominant Walls Map: {ticker_liquidity}")
    walls_df = run_query("""
        SELECT expiration_date, call_wall_strike, put_wall_strike, dist_to_call_wall, dist_to_put_wall, call_wall_volume, put_wall_volume
        FROM marts.mart_option_walls
        WHERE trade_date = ? AND underlying_ticker = ?
        ORDER BY expiration_date
    """, [selected_date, ticker_liquidity])
    
    if not walls_df.empty:
        walls_df['expiration_date'] = pd.to_datetime(walls_df['expiration_date'])
        
        # Calculate Y domain to remove empty bottom space
        min_wall = min(walls_df['call_wall_strike'].min(), walls_df['put_wall_strike'].min())
        max_wall = max(walls_df['call_wall_strike'].max(), walls_df['put_wall_strike'].max())
        
        # Include OHLC in domain
        if ohlc_liquidity:
            min_wall = min(min_wall, ohlc_liquidity['low'])
            max_wall = max(max_wall, ohlc_liquidity['high'])
            
        y_domain = [min_wall * 0.95, max_wall * 1.05] if not pd.isna(min_wall) else [0, 100]

        base = alt.Chart(walls_df).encode(x=alt.X('expiration_date:T', title='Expiration Date'))
        
        # Transparent bubbles
        c_wall = base.mark_circle(color='#66bb6a', opacity=0.4).encode(
            y=alt.Y('call_wall_strike:Q', title='Wall Strike Price (R$)', scale=alt.Scale(domain=y_domain)),
            size=alt.Size('call_wall_volume:Q', title='Call Vol', scale=alt.Scale(range=[50, 1500])),
            tooltip=['expiration_date', 'call_wall_strike', 'call_wall_volume']
        )
        p_wall = base.mark_circle(color='#ef5350', opacity=0.4).encode(
            y=alt.Y('put_wall_strike:Q', scale=alt.Scale(domain=y_domain)),
            size=alt.Size('put_wall_volume:Q', title='Put Vol', scale=alt.Scale(range=[50, 1500])),
            tooltip=['expiration_date', 'put_wall_strike', 'put_wall_volume']
        )
        
        combined = add_ohlc_rules(alt.layer(c_wall, p_wall), ohlc_liquidity, axis='y')
        st.altair_chart(combined, use_container_width=True)
        st.caption("🔵 Open, 🟢 High, 🟠 Low, 🔴 Close (dashed). Markers: Green = Calls, Red = Puts.")
            
        st.dataframe(format_df(walls_df.copy()), use_container_width=True)

    st.subheader(f"Expiry Concentration: {ticker_liquidity}")
    expiry_df = run_query("""
        SELECT expiration_date, days_to_expiration, total_financial_volume, option_series_count, max_contract_volume
        FROM marts.mart_expiry_daily
        WHERE trade_date = ? AND underlying_ticker = ?
        ORDER BY expiration_date
    """, [selected_date, ticker_liquidity])
    if not expiry_df.empty:
        st.dataframe(format_df(expiry_df), use_container_width=True)

# --- Tab 5: Strike Ladder ---
with tabs[4]:
    st.info('''**Purpose:** Shows the exact distribution of financial volume across all strikes for a specific underlying and expiration date.

**Key Columns:**
*   `financial_volume`: Total R$ traded at that specific strike price.
*   `strike_volume_share`: The percentage of the *entire expiration date's volume* that is concentrated at this single strike.

**How to analyze:** Look for the shape of the volume distribution. Clustering above the spot price suggests upside positioning (call spreads). Clustering below suggests downside protection (puts). Symmetric clustering around the money typically indicates volatility trading (straddles/strangles).''')
    
    expiries = run_query("SELECT DISTINCT expiration_date FROM marts.mart_option_strike_ladder WHERE trade_date = ? AND underlying_ticker = ? ORDER BY expiration_date", [selected_date, ticker_liquidity])
    if not expiries.empty:
        exp_list = pd.to_datetime(expiries['expiration_date']).dt.strftime('%Y-%m-%d').tolist()
        selected_expiry = st.selectbox("Select Expiration", exp_list, key="ladder_expiry")
        
        st.subheader(f"Strike Ladder Volume Profile: {ticker_liquidity} ({selected_expiry})")
        ladder_df = run_query("""
            SELECT strike_price, financial_volume, trade_count, strike_volume_share
            FROM marts.mart_option_strike_ladder
            WHERE trade_date = ? AND underlying_ticker = ? AND CAST(expiration_date AS DATE) = CAST(? AS DATE)
            ORDER BY strike_price
        """, [selected_date, ticker_liquidity, selected_expiry])
        
        if not ladder_df.empty:
            min_strike = ladder_df['strike_price'].min()
            max_strike = ladder_df['strike_price'].max()
            
            # Include OHLC in domain
            if ohlc_liquidity:
                min_strike = min(min_strike, ohlc_liquidity['low'])
                max_strike = max(max_strike, ohlc_liquidity['high'])
                
            chart = alt.Chart(ladder_df).mark_bar(size=12, color='#1f77b4', opacity=0.6).encode(
                x=alt.X('strike_price:Q', title='Strike Price (R$)', scale=alt.Scale(domain=[min_strike * 0.95, max_strike * 1.05])),
                y=alt.Y('financial_volume:Q', title='Financial Volume (R$)'),
                tooltip=['strike_price', 'financial_volume', 'trade_count', 'strike_volume_share']
            ).properties(height=400)
            
            chart = add_ohlc_rules(chart, ohlc_liquidity, axis='x')
            st.altair_chart(chart, use_container_width=True)
            st.caption("🔵 Open, 🟢 High, 🟠 Low, 🔴 Close (dashed). Bars represent options financial volume.")
                
            st.dataframe(format_df(ladder_df), use_container_width=True)
    else:
        st.info("No expiration data available for this ticker.")
