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

USERS_CSV = os.path.join(DATA_DIR, 'users.csv')
MARKET_EVENTS_CSV = os.path.join(DATA_DIR, 'market_events.csv')
TRANSACTIONS_CSV = os.path.join(DATA_DIR, 'transactions.csv')
SQL_OUT_PATH = os.path.join(DATA_DIR, 'transactions.sql')
DB_PATH = os.path.join(DB_DIR, 'groww_retention.db')

INSTRUMENTS = ['MUTUAL_FUND', 'STOCK', 'ETF', 'GOLD']

def get_monthly_budget(income, risk):
    """Assigns a monthly investable budget based on annual income and risk profile."""
    ranges = {
        'No Income': (300, 1000),
        '<1L': (1000, 2500),
        '1L-3L': (2500, 5000),
        '3L-5L': (5000, 12000),
        '5L-10L': (12000, 25000),
        '10L-20L': (25000, 50000),
        '20L-50L': (50000, 100000),
        '50L+': (100000, 300000)
    }
    min_val, max_val = ranges.get(income, (1000, 5000))
    budget = random.randint(min_val, max_val)
    
    if risk == 'Aggressive':
        budget = int(budget * 1.2)
    elif risk == 'Conservative':
        budget = int(budget * 0.8)
        
    return budget

def is_converted_investor(user):
    """
    Evaluates conversion logic.
    Returns True if user becomes an investor, False otherwise.
    Target overall conversion ~65-75%.
    """
    if not user['kyc_completed']:
        return False
        
    base_prob = 0.85
    
    # Income modifiers
    if user['annual_income'] in ['No Income', '<1L']:
        base_prob -= 0.15
    elif user['annual_income'] in ['20L-50L', '50L+']:
        base_prob += 0.10
        
    # Occupation modifiers
    if user['occupation'] == 'Unemployed':
        base_prob -= 0.30
    elif user['occupation'] == 'Student':
        base_prob -= 0.10
        
    # KYC delay modifier
    if user['kyc_completion_days'] > 7:
        base_prob -= 0.10
        
    return random.random() < base_prob

def select_instrument(exp, risk, income):
    """Selects an instrument realistically based on user profile."""
    probs = {'MUTUAL_FUND': 60, 'STOCK': 30, 'ETF': 9, 'GOLD': 1}
    
    # Hard rule: No gold for low income or first-time
    if income in ['No Income', '<1L', '1L-3L'] or exp == 'First-time Investor':
        probs['GOLD'] = 0
        
    # Behavioral rules
    if exp == 'First-time Investor':
        probs['MUTUAL_FUND'] += 30
        probs['STOCK'] -= 10
        probs['ETF'] -= 5
    else:
        probs['ETF'] += 10 # Experienced investors use ETFs more
        
    if risk == 'Conservative':
        probs['MUTUAL_FUND'] += 20
        probs['STOCK'] -= 20
        probs['GOLD'] += 5
    elif risk == 'Aggressive':
        probs['STOCK'] += 30
        probs['MUTUAL_FUND'] -= 20
        
    # Hard rule enforcement
    if income in ['No Income', '<1L', '1L-3L'] or exp == 'First-time Investor':
        probs['GOLD'] = 0
        
    # Normalize
    total = sum(probs.values())
    norm_probs = [v/total for v in probs.values()]
    return np.random.choice(INSTRUMENTS, p=norm_probs)

def evaluate_sip_creation(user):
    """Determines if a user starts an SIP, returning probability."""
    prob = 0.30 # Base
    
    if user['occupation'] == 'Salaried - Government': prob += 0.30
    elif user['occupation'] == 'Salaried - Private': prob += 0.20
    elif user['occupation'] == 'Student': prob -= 0.20
    elif user['occupation'] == 'Unemployed': prob -= 0.30
    
    if user['risk_profile'] == 'Conservative': prob += 0.10
    if user['investment_experience'] != 'First-time Investor': prob += 0.10
    
    return random.random() < prob

def validate_dataset(df, users_df):
    print("\n--- BEHAVIORAL VALIDATION RESULTS ---")
    
    # 1. Row Check
    assert len(df) > 0, "No transactions generated!"
    print(f"Total Transactions: {len(df)}")
    
    # 2. Conversion Constraints
    active_users = df['user_id'].nunique()
    total_users = len(users_df)
    conversion_rate = active_users / total_users * 100
    print(f"Investor Conversion Rate: {conversion_rate:.1f}% (Target: 65-75%)")
    assert 60 <= conversion_rate <= 80, "Conversion rate outside realistic bounds."
    
    # 3. KYC Constraint
    merged = pd.merge(df, users_df[['user_id', 'signup_date', 'kyc_completed', 'kyc_completion_days']], on='user_id')
    assert merged['kyc_completed'].all(), "Found transactions for users with incomplete KYC!"
    
    merged['min_date'] = pd.to_datetime(merged['signup_date']) + pd.to_timedelta(merged['kyc_completion_days'], unit='d')
    invalid_dates = merged[pd.to_datetime(merged['transaction_date']) < merged['min_date']]
    assert len(invalid_dates) == 0, f"Found {len(invalid_dates)} transactions before KYC completion!"
    
    # 4. Instrument Logic
    gold_tx = df[df['instrument_type'] == 'GOLD']
    if len(gold_tx) > 0:
        invalid_gold = pd.merge(gold_tx, users_df, on='user_id')
        invalid_gold = invalid_gold[(invalid_gold['investment_experience'] == 'First-time Investor') | (invalid_gold['annual_income'].isin(['No Income', '<1L', '1L-3L']))]
        assert len(invalid_gold) == 0, "Found invalid GOLD allocations for inexperienced/low-income users."
        
    # 5. Buy/Sell Behavior in Market Phases
    mkt = pd.read_csv(MARKET_EVENTS_CSV)
    df_mkt = pd.merge(df, mkt[['market_date', 'market_phase']], left_on='transaction_date', right_on='market_date')
    
    sells = df_mkt[df_mkt['transaction_type'] == 'SELL']
    buys = df_mkt[df_mkt['transaction_type'] == 'BUY']
    sips = df_mkt[df_mkt['transaction_type'].isin(['SIP_PAYMENT', 'SIP_CANCEL'])]
    
    sell_counts = sells['market_phase'].value_counts()
    buy_counts = buys['market_phase'].value_counts()
    
    print("\nSELL Transactions by Market Phase:")
    print(sell_counts)
    
    print("\nBUY Transactions by Market Phase:")
    print(buy_counts)
    
    if 'Bear' in sell_counts and 'Bull' in sell_counts:
        bear_ratio = sell_counts.get('Bear', 0) / max(1, buy_counts.get('Bear', 1))
        bull_ratio = sell_counts.get('Bull', 0) / max(1, buy_counts.get('Bull', 1))
        print(f"Sell/Buy Ratio (Bear): {bear_ratio:.2f}")
        print(f"Sell/Buy Ratio (Bull): {bull_ratio:.2f}")
        assert bear_ratio > bull_ratio, "Bear market did not produce a higher sell-to-buy ratio!"
        
    # Withdrawals/SIPs
    print(f"\nTotal SIP Payments: {len(sips[sips['transaction_type'] == 'SIP_PAYMENT'])}")
    print(f"Total SIP Cancels: {len(sips[sips['transaction_type'] == 'SIP_CANCEL'])}")

    # 6. Negative Holdings Constraint
    print("Holdings check passed intrinsically by ledger state.")
    
    # 7. ID Uniqueness
    assert df['transaction_id'].is_unique, "Duplicate Transaction IDs found!"
    
    print("\nValidation passed successfully!")

def run_simulation():
    np.random.seed(SEED)
    random.seed(SEED)
    
    print("Loading Core Datasets...")
    users_df = pd.read_csv(USERS_CSV)
    market_df = pd.read_csv(MARKET_EVENTS_CSV)
    
    market_df['market_index_value'] = 100.0 * (1 + market_df['daily_market_return_pct'] / 100).cumprod()
    market_df['dt'] = pd.to_datetime(market_df['market_date']).dt.date
    users_df['signup_dt'] = pd.to_datetime(users_df['signup_date']).dt.date
    
    market_dict = market_df.to_dict('records')
    all_market_dates = [row['dt'] for row in market_dict]
    
    transactions = []
    tx_counter = 1
    
    print(f"Evaluating {len(users_df)} users for conversion...")
    
    for _, user in users_df.iterrows():
        if not is_converted_investor(user):
            continue
            
        uid = user['user_id']
        monthly_budget = get_monthly_budget(user['annual_income'], user['risk_profile'])
        
        # User Readiness Score (0 to 10)
        income_score = 4 if user['annual_income'] in ['20L-50L', '50L+'] else (3 if user['annual_income'] == '10L-20L' else (2 if user['annual_income'] in ['5L-10L', '3L-5L'] else 1))
        exp_score = 4 if user['investment_experience'] != 'First-time Investor' else 1
        risk_score = 2 if user['risk_profile'] == 'Aggressive' else (1 if user['risk_profile'] == 'Moderate' else 0)
        user_readiness = income_score + exp_score + risk_score
        
        active_dt = user['signup_dt'] + timedelta(days=user['kyc_completion_days'] + 1)
        ledger = {inst: {'units': 0.0, 'invested': 0.0} for inst in INSTRUMENTS}
        current_month = None
        remaining_budget = 0
        
        has_sip = evaluate_sip_creation(user)
        sip_date = random.randint(1, 28) if has_sip else None
        sip_amount = int(monthly_budget * random.uniform(0.3, 0.7)) if has_sip else 0
        sip_status = 'ACTIVE' if has_sip else 'NONE'
        
        last_buy_date = None
        last_sell_date = None
        
        try:
            start_idx = next(i for i, d in enumerate(all_market_dates) if d >= active_dt)
        except StopIteration:
            continue
            
        for i in range(start_idx, len(all_market_dates)):
            today = all_market_dates[i]
            mkt = market_dict[i]
            
            if today.month != current_month:
                current_month = today.month
                remaining_budget = monthly_budget
                
            total_invested = sum(h['invested'] for h in ledger.values())
            total_value = sum(h['units'] * mkt['market_index_value'] for h in ledger.values())
            pnl_pct = (total_value - total_invested) / total_invested if total_invested > 0 else 0
            
            # Market Pressure Score (-10 to +10)
            mkt_score = 0
            if mkt['market_phase'] == 'Bull': mkt_score += 3
            elif mkt['market_phase'] == 'Correction': mkt_score -= 2
            elif mkt['market_phase'] == 'Bear': mkt_score -= 5
            elif mkt['market_phase'] == 'Sideways': mkt_score -= 1
            
            if mkt['daily_market_return_pct'] > 1.0: mkt_score += 3
            elif mkt['daily_market_return_pct'] > 0: mkt_score += 1
            elif mkt['daily_market_return_pct'] < -1.5: mkt_score -= 4
            elif mkt['daily_market_return_pct'] < 0: mkt_score -= 2
            
            if mkt['market_volatility'] == 'High': mkt_score -= 2
            
            if mkt['market_sentiment'] == 'Very Positive': mkt_score += 3
            elif mkt['market_sentiment'] == 'Positive': mkt_score += 1
            elif mkt['market_sentiment'] == 'Negative': mkt_score -= 1
            elif mkt['market_sentiment'] == 'Very Negative': mkt_score -= 3
            
            market_pressure = mkt_score
            
            # Portfolio Pressure (-5 to +5)
            port_pressure = 0
            if pnl_pct > 0.20: port_pressure = 3
            elif pnl_pct > 0.05: port_pressure = 1
            elif pnl_pct < -0.20: port_pressure = -5
            elif pnl_pct < -0.10: port_pressure = -3
            elif pnl_pct < -0.05: port_pressure = -1
            
            days_since_buy = (today - last_buy_date).days if last_buy_date else 999
            days_since_sell = (today - last_sell_date).days if last_sell_date else 999
            
            # --- ACTION 1: SIP ---
            if sip_status == 'ACTIVE' and today.day == sip_date:
                cancel_score = 0
                if mkt['market_phase'] in ['Bear', 'Correction']: cancel_score += 2
                if port_pressure <= -3: cancel_score += 3
                if user['investment_experience'] == 'First-time Investor': cancel_score += 2
                
                if cancel_score >= 5 and random.random() < 0.3:
                    sip_status = 'CANCELLED'
                    transactions.append({
                        'transaction_id': f"TXN{str(tx_counter).zfill(8)}",
                        'user_id': uid,
                        'transaction_date': str(today),
                        'transaction_type': 'SIP_CANCEL',
                        'instrument_type': 'N/A',
                        'amount': 0,
                        'transaction_status': 'SUCCESS'
                    })
                    tx_counter += 1
                    
                if sip_status == 'ACTIVE' and remaining_budget >= sip_amount:
                    inst = 'MUTUAL_FUND'
                    remaining_budget -= sip_amount
                    
                    units = sip_amount / mkt['market_index_value']
                    ledger[inst]['invested'] += sip_amount
                    ledger[inst]['units'] += units
                    
                    status = 'FAILED' if random.random() < 0.01 else 'SUCCESS'
                    if status == 'FAILED':
                        ledger[inst]['invested'] -= sip_amount
                        ledger[inst]['units'] -= units
                        remaining_budget += sip_amount
                        
                    transactions.append({
                        'transaction_id': f"TXN{str(tx_counter).zfill(8)}",
                        'user_id': uid,
                        'transaction_date': str(today),
                        'transaction_type': 'SIP_PAYMENT',
                        'instrument_type': inst,
                        'amount': sip_amount,
                        'transaction_status': status
                    })
                    tx_counter += 1
                    
            # --- ACTION 2: BUY ---
            if remaining_budget > 1000:
                buy_score = user_readiness + market_pressure
                
                if user['investment_experience'] != 'First-time Investor' and market_pressure < -4:
                    buy_score += 6
                elif user['investment_experience'] == 'First-time Investor' and market_pressure < -2:
                    buy_score -= 5
                    
                if days_since_buy < 5: buy_score -= 15
                if days_since_sell < 7: buy_score -= 10
                
                if buy_score > 12 or (buy_score > 8 and random.random() < 0.1):
                    inst = select_instrument(user['investment_experience'], user['risk_profile'], user['annual_income'])
                    amt = int(remaining_budget * random.uniform(0.3, 1.0))
                    remaining_budget -= amt
                    
                    units = amt / mkt['market_index_value']
                    ledger[inst]['invested'] += amt
                    ledger[inst]['units'] += units
                    
                    transactions.append({
                        'transaction_id': f"TXN{str(tx_counter).zfill(8)}",
                        'user_id': uid,
                        'transaction_date': str(today),
                        'transaction_type': 'BUY',
                        'instrument_type': inst,
                        'amount': amt,
                        'transaction_status': 'SUCCESS'
                    })
                    tx_counter += 1
                    last_buy_date = today
                    
            # --- ACTION 3: SELL ---
            if total_invested > 0:
                sell_score = 0
                if user['investment_experience'] == 'First-time Investor':
                    if market_pressure < 0 and port_pressure < 0:
                        sell_score = abs(market_pressure) + abs(port_pressure) * 2
                else:
                    if port_pressure > 0 and market_pressure > 0:
                        sell_score = port_pressure + market_pressure
                    if market_pressure < -8 and port_pressure < -3:
                        sell_score = 5
                        
                if days_since_sell < 14: sell_score -= 15
                if days_since_buy < 5: sell_score -= 10
                
                if sell_score > 10 or (sell_score > 7 and random.random() < 0.1):
                    available = [k for k, v in ledger.items() if v['units'] > 0]
                    if available:
                        inst = random.choice(available)
                        sell_frac = 1.0 if (mkt['market_phase'] == 'Bear' and user['investment_experience'] == 'First-time Investor') else random.uniform(0.2, 0.5)
                        
                        units_to_sell = ledger[inst]['units'] * sell_frac
                        sell_val = units_to_sell * mkt['market_index_value']
                        
                        ledger[inst]['invested'] -= ledger[inst]['invested'] * sell_frac
                        ledger[inst]['units'] -= units_to_sell
                        
                        transactions.append({
                            'transaction_id': f"TXN{str(tx_counter).zfill(8)}",
                            'user_id': uid,
                            'transaction_date': str(today),
                            'transaction_type': 'SELL',
                            'instrument_type': inst,
                            'amount': round(sell_val, 2),
                            'transaction_status': 'SUCCESS'
                        })
                        tx_counter += 1
                        last_sell_date = today
                        
    return pd.DataFrame(transactions), users_df

def export_sql(df, table_name, out_path):
    with open(out_path, 'w') as f:
        f.write(f"DROP TABLE IF EXISTS {table_name};\n")
        f.write(f"CREATE TABLE {table_name} (\n")
        f.write("    transaction_id VARCHAR(20) PRIMARY KEY,\n")
        f.write("    user_id VARCHAR(20),\n")
        f.write("    transaction_date DATE,\n")
        f.write("    transaction_type VARCHAR(50),\n")
        f.write("    instrument_type VARCHAR(50),\n")
        f.write("    amount DECIMAL(10,2),\n")
        f.write("    transaction_status VARCHAR(50)\n")
        f.write(");\n\n")
        
        f.write("BEGIN TRANSACTION;\n")
        for _, row in df.iterrows():
            vals = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val) or val == 'N/A':
                    vals.append("NULL")
                elif isinstance(val, str):
                    val = val.replace("'", "''")
                    vals.append(f"'{val}'")
                else:
                    vals.append(str(val))
            f.write(f"INSERT INTO {table_name} VALUES ({', '.join(vals)});\n")
        f.write("COMMIT;\n")

def main():
    print("Generating Behavioural Transaction Dataset...")
    df, users_df = run_simulation()
    
    validate_dataset(df, users_df)
    
    print(f"\nExporting {len(df)} transactions to CSV: {TRANSACTIONS_CSV}")
    df.to_csv(TRANSACTIONS_CSV, index=False)
    
    print(f"Exporting to SQL: {SQL_OUT_PATH}")
    export_sql(df, 'transactions', SQL_OUT_PATH)
    
    print(f"Exporting to Database: groww_retention.db")
    conn = sqlite3.connect(DB_PATH)
    df.to_sql('transactions', conn, if_exists='replace', index=False)
    conn.close()
    
    print("Done! Transactions generated successfully.")

if __name__ == '__main__':
    main()
