import os
import random
import sqlite3
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# --- CONFIGURATION ---
SEED = 42

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data', 'raw')
DB_DIR = os.path.join(BASE_DIR, 'db')

CSV_OUT_PATH = os.path.join(DATA_DIR, 'market_events.csv')
SQL_OUT_PATH = os.path.join(DATA_DIR, 'market_events.sql')

# Make sure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(DB_DIR, exist_ok=True)

def get_market_phase(dt):
    """
    Returns the fixed market phase based on the timeline.
    """
    if dt < pd.to_datetime('2024-10-01').date():
        return 'Bull'
    elif dt < pd.to_datetime('2025-01-01').date():
        return 'Correction'
    elif dt < pd.to_datetime('2025-05-01').date():
        return 'Bear'
    else:
        return 'Sideways'

def interpolate(start_val, end_val, progress):
    """Linear interpolation between two values."""
    return start_val + (end_val - start_val) * progress

def get_phase_parameters(phase, progress):
    """Returns interpolated (mu, sigma) based on intra-phase progression."""
    if phase == 'Bull':
        mu = interpolate(0.10, 0.25, progress)
        sigma = interpolate(0.45, 0.70, progress)
    elif phase == 'Correction':
        mu = interpolate(-0.05, -0.15, progress)
        sigma = interpolate(0.80, 1.20, progress)
    elif phase == 'Bear':
        mu = interpolate(-0.40, -0.10, progress)
        sigma = interpolate(1.80, 1.20, progress)
    elif phase == 'Sideways':
        mu = interpolate(0.00, -0.05, progress)
        sigma = interpolate(0.80, 0.40, progress)
    else:
        mu, sigma = 0, 0.5
    return mu, sigma

def generate_daily_returns(dates, phases):
    """
    Generates daily returns with AR(1) short-term correlation, intra-phase evolution, 
    and strict Bear market rules (suppressed rallies, forced crashes).
    """
    n = len(dates)
    returns = np.zeros(n)
    
    # Pre-calculate progress within phases
    phase_progress = np.zeros(n)
    current_phase = phases[0]
    phase_start_idx = 0
    
    for i in range(1, n + 1):
        if i == n or phases[i] != current_phase:
            length = i - phase_start_idx
            for j in range(phase_start_idx, i):
                phase_progress[j] = (j - phase_start_idx) / (length - 1) if length > 1 else 0
            if i < n:
                current_phase = phases[i]
                phase_start_idx = i
                
    # AR(1) parameters
    rho = 0.25 
    prev_return = 0.0
    
    for i in range(n):
        phase = phases[i]
        progress = phase_progress[i]
        
        mu, sigma = get_phase_parameters(phase, progress)
        base_return = np.random.normal(mu, sigma)
        
        # AR(1) process
        ret = rho * prev_return + (1 - rho) * base_return
        
        # Suppress unrealistic Bear market rallies (except specific recovery days)
        if phase == 'Bear' and ret > 1.5:
            ret = np.random.uniform(0.1, 1.5)
            
        returns[i] = ret
        prev_return = ret
        
    # Force crashes in the Bear phase
    bear_indices = [i for i, p in enumerate(phases) if p == 'Bear']
    
    # 5 intentional extreme crashes
    if len(bear_indices) > 5:
        crash_indices = random.sample(bear_indices, 5)
        for idx in crash_indices:
            returns[idx] = np.random.uniform(-5.0, -3.0)
            
    # 2 intentional strong recovery rallies in Bear phase
    remaining_bear = list(set(bear_indices) - set(crash_indices))
    if len(remaining_bear) > 2:
        rally_indices = random.sample(remaining_bear, 2)
        for idx in rally_indices:
            returns[idx] = np.random.uniform(2.0, 3.0)
            
    return returns

def get_volatilities(returns):
    """
    Derives behavioural volatility from a 5-day EWMA of absolute returns,
    creating realistic volatility persistence after market shocks.
    """
    abs_ret_ewma = pd.Series(np.abs(returns)).ewm(span=5, adjust=False).mean()
    
    vols = []
    for val in abs_ret_ewma:
        # Slight probabilistic boundaries for realism
        noise = np.random.uniform(-0.1, 0.1)
        adjusted_val = val + noise
        
        if adjusted_val < 0.5:
            vols.append('Low')
        elif adjusted_val < 1.0:
            vols.append('Medium')
        elif adjusted_val < 1.7:
            vols.append('High')
        else:
            vols.append('Very High')
    return vols

def get_sentiments(returns, phases):
    """
    Derives market sentiment using a 14-day EWMA of returns with 
    strict single-step state transition constraints to simulate emotional inertia.
    """
    ret_ewma = pd.Series(returns).ewm(span=14, adjust=False).mean()
    
    # State mapping: 0: Very Negative, 1: Negative, 2: Neutral, 3: Positive, 4: Very Positive
    state_names = {0: 'Very Negative', 1: 'Negative', 2: 'Neutral', 3: 'Positive', 4: 'Very Positive'}
    
    def map_raw_to_state(val):
        if val > 0.25: return 4
        elif val > 0.05: return 3
        elif val > -0.05: return 2
        elif val > -0.25: return 1
        else: return 0

    sentiments = []
    current_state = 2 # Start at Neutral
    
    for i in range(len(returns)):
        raw_state = map_raw_to_state(ret_ewma[i])
        
        # Sideways Phase Rule: Suppress persistent optimism. Cap at Neutral (2).
        if phases[i] == 'Sideways' and raw_state > 2:
            raw_state = 2
            
        # Transition Logic
        if returns[i] <= -3.0:
            # Market Crash Exception: Allowed to drop rapidly (up to 2 levels)
            current_state = max(0, min(raw_state, current_state - 1))
        else:
            # Inertia Rule: Move at most 1 step towards the raw indicator
            if raw_state > current_state:
                current_state += 1
            elif raw_state < current_state:
                current_state -= 1
                
        sentiments.append(state_names[current_state])
        
    return sentiments

def validate_dataset(df):
    """
    Validates the dataset against both structural and strict behavioral rules.
    """
    print("Validating dataset...")
    
    # 1. Structural Validation
    assert 600 <= len(df) <= 650, f"Expected ~620-630 rows, got {len(df)}"
    assert df['market_date'].is_unique, "Duplicate dates found!"
    assert df['market_day_id'].is_unique, "Duplicate IDs found!"
    
    dates = pd.to_datetime(df['market_date'])
    assert (dates.diff().dropna() > pd.Timedelta(days=0)).all(), "Dates not strictly increasing"
    assert all(dates.dt.dayofweek < 5), "Weekends found in trading days"
    
    # 2. Phase Behaviors (Averages & Constraints)
    phase_stats = df.groupby('market_phase')['daily_market_return_pct'].agg(['mean', 'std'])
    
    if 'Bull' in phase_stats.index:
        bull_mean = phase_stats.loc['Bull', 'mean']
        assert bull_mean > 0, f"Bull average should be positive, got {bull_mean}"
        
    if 'Correction' in phase_stats.index:
        corr_mean = phase_stats.loc['Correction', 'mean']
        assert corr_mean < 0, f"Correction average should be negative, got {corr_mean}"
        
    if 'Bear' in phase_stats.index:
        bear_mean = phase_stats.loc['Bear', 'mean']
        assert bear_mean < 0, f"Bear average should be negative, got {bear_mean}"
        
        # Check suppressed rallies (max return should rarely exceed 3.0, and most days < 1.5 except forced rallies)
        bear_max = df[df['market_phase'] == 'Bear']['daily_market_return_pct'].max()
        assert bear_max <= 3.2, f"Unrealistic Bear rally found: {bear_max}"
        
    if 'Sideways' in phase_stats.index:
        sideways_mean = phase_stats.loc['Sideways', 'mean']
        assert abs(sideways_mean) < 0.15, f"Sideways average should be near zero, got {sideways_mean}"
        
        # Ensure Sideways has no Very Positive sentiment
        assert 'Very Positive' not in df[df['market_phase'] == 'Sideways']['market_sentiment'].values, "Optimism leaked into Sideways phase"
        
    # 3. Crash Constraints
    crashes = df[df['daily_market_return_pct'] <= -3.0]
    for _, row in crashes.iterrows():
        assert row['market_phase'] == 'Bear', f"Extreme crash found outside Bear phase on {row['market_date']}"
    assert len(crashes) >= 3, f"Expected forced crashes in bear phase, found only {len(crashes)}"
    
    # 4. Volatility Context
    # Check that Very High volatility is concentrated in Bear and Correction
    vh_counts = df[df['market_volatility'] == 'Very High']['market_phase'].value_counts()
    if 'Bear' in vh_counts and 'Bull' in vh_counts:
        assert vh_counts.get('Bear', 0) > vh_counts.get('Bull', 0), "Very High volatility should be more common in Bear than Bull"
        
    # 5. Cumulative Trajectory Verification
    df['cumulative_return'] = (1 + df['daily_market_return_pct']/100).cumprod()
    final_bull = df[df['market_phase'] == 'Bull']['cumulative_return'].iloc[-1]
    final_bear = df[df['market_phase'] == 'Bear']['cumulative_return'].iloc[-1]
    
    assert final_bull > 1.0, f"Bull market did not accumulate positive returns, ended at {final_bull}"
    assert final_bear < final_bull, "Bear market did not cause a drawdown relative to Bull peak."
    
    print("Dataset validation passed! Cumulative and Behavioral constraints satisfied.")

def generate_market_events():
    np.random.seed(SEED)
    random.seed(SEED)
    
    # 1. Trading Dates (July 1, 2023 to Dec 31, 2025)
    b_days = pd.bdate_range(start='2023-07-01', end='2025-12-31')
    
    # Fixed deterministic list of major Indian holidays (approximate for timeline)
    holidays = pd.to_datetime([
        '2023-08-15', '2023-09-19', '2023-10-02', '2023-10-24', '2023-11-14', '2023-12-25',
        '2024-01-22', '2024-01-26', '2024-03-08', '2024-03-25', '2024-03-29', '2024-04-11', 
        '2024-04-17', '2024-05-01', '2024-06-17', '2024-07-17', '2024-08-15', '2024-10-02', 
        '2024-11-01', '2024-11-15', '2024-12-25', '2025-01-26', '2025-02-26', '2025-03-14', 
        '2025-03-31', '2025-04-10', '2025-04-14', '2025-04-18', '2025-05-01', '2025-08-15', 
        '2025-08-27', '2025-10-02', '2025-10-21', '2025-11-05', '2025-12-25'
    ])
    
    trading_days = [d for d in b_days if d not in holidays]
    
    # 2. Phase logic
    phases = [get_market_phase(d.date()) for d in trading_days]
    
    # 3. Market Return
    returns = generate_daily_returns(trading_days, phases)
    
    # 4. Market Volatility (5-day absolute return EWMA)
    vols = get_volatilities(returns)
    
    # 5. Market Sentiment (14-day EWMA with constrained transitions)
    sentiments = get_sentiments(returns, phases)
    
    # 6. Build Dataset
    events = []
    for i in range(len(trading_days)):
        date_str = trading_days[i].strftime('%Y-%m-%d')
        day_id = f"MD{str(i+1).zfill(6)}"
        phase = phases[i]
        ret = round(returns[i], 2)
        vol = vols[i]
        sentiment = sentiments[i]
        
        events.append({
            'market_day_id': day_id,
            'market_date': date_str,
            'market_phase': phase,
            'daily_market_return_pct': ret,
            'market_volatility': vol,
            'market_sentiment': sentiment
        })
        
    df = pd.DataFrame(events)
    return df

def export_sql(df, table_name, out_path):
    # Generates a basic SQL dump
    with open(out_path, 'w') as f:
        f.write(f"DROP TABLE IF EXISTS {table_name};\n")
        f.write(f"CREATE TABLE {table_name} (\n")
        f.write("    market_day_id VARCHAR(20) PRIMARY KEY,\n")
        f.write("    market_date DATE,\n")
        f.write("    market_phase VARCHAR(50),\n")
        f.write("    daily_market_return_pct DECIMAL(6,2),\n")
        f.write("    market_volatility VARCHAR(50),\n")
        f.write("    market_sentiment VARCHAR(50)\n")
        f.write(");\n\n")
        
        f.write("BEGIN TRANSACTION;\n")
        for _, row in df.iterrows():
            vals = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    vals.append("NULL")
                elif isinstance(val, str):
                    val = val.replace("'", "''")
                    vals.append(f"'{val}'")
                else:
                    vals.append(str(val))
            f.write(f"INSERT INTO {table_name} VALUES ({', '.join(vals)});\n")
        f.write("COMMIT;\n")

def main():
    print("Generating Daily Market State Dataset (Behaviorally Refined)...")
    df = generate_market_events()
    
    validate_dataset(df)
    
    print(f"Exporting to CSV: {CSV_OUT_PATH}")
    df.to_csv(CSV_OUT_PATH, index=False)
    
    print(f"Exporting to SQL: {SQL_OUT_PATH}")
    export_sql(df, 'market_events', SQL_OUT_PATH)
    
    print(f"Exporting to Database: groww_retention.db")
    db_path = os.path.join(DB_DIR, 'groww_retention.db')
    conn = sqlite3.connect(db_path)
    df.to_sql('market_events', conn, if_exists='replace', index=False)
    conn.close()
    
    # Reporting
    print(f"\n--- GENERATION SUMMARY ---")
    print(f"Total Rows Generated: {len(df)}")
    print(f"Date Range: {df['market_date'].min()} to {df['market_date'].max()}")
    
    # Calculate cumulative returns per phase roughly to show in log
    df['cumulative'] = (1 + df['daily_market_return_pct']/100).cumprod()
    print("\nPhase Statistics:")
    phase_stats = df.groupby('market_phase').agg({
        'daily_market_return_pct': ['count', 'mean', 'std'],
        'cumulative': ['last']
    })
    print(phase_stats)
    
    vol_stats = df['market_volatility'].value_counts(normalize=True) * 100
    print("\nVolatility Distribution (%):")
    print(vol_stats)
    
    sent_stats = df['market_sentiment'].value_counts(normalize=True) * 100
    print("\nSentiment Distribution (%):")
    print(sent_stats)
    
    print("\nDone! Generated behaviorally refined Daily Market State successfully.")

if __name__ == '__main__':
    main()
