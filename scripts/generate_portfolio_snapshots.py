import pandas as pd
import numpy as np
import os
import datetime

def generate_snapshots():
    data_dir = r"c:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw"
    txns_path = os.path.join(data_dir, "transactions_refined_v3.csv")
    market_path = os.path.join(data_dir, "market_events.csv")
    users_path = os.path.join(data_dir, "users.csv")
    out_path = os.path.join(data_dir, "portfolio_snapshots.csv")
    
    print("Loading datasets...")
    txns = pd.read_csv(txns_path)
    market = pd.read_csv(market_path)
    users = pd.read_csv(users_path)
    
    print("Reconstructing Synthetic Market Index...")
    market['market_date_dt'] = pd.to_datetime(market['market_date'])
    market = market.sort_values('market_date_dt').reset_index(drop=True)
    
    index_levels = [100.0]
    for i in range(1, len(market)):
        ret = market.loc[i, 'daily_market_return_pct']
        next_val = index_levels[-1] * (1 + ret / 100.0)
        index_levels.append(next_val)
        
    market['index_level'] = index_levels
    
    market['implied_cumulative'] = market['index_level'] / 100.0
    diff = np.abs(market['implied_cumulative'] - market['cumulative_return']).max()
    if diff > 0.01:
        raise ValueError(f"Reconstructed index deviates from cumulative_return by {diff}")
    else:
        print(f"Index successfully validated against cumulative_return (Max diff: {diff:.6f})")
    
    print("Determining User Timelines...")
    txns_success = txns[txns['transaction_status'] == 'SUCCESS'].copy()
    investments = txns_success[txns_success['transaction_type'].isin(['BUY', 'SIP_PAYMENT'])]
    investments['transaction_date_dt'] = pd.to_datetime(investments['transaction_date'])
    first_inv = investments.groupby('user_id')['transaction_date_dt'].min().reset_index()
    first_inv.columns = ['user_id', 'first_inv_date']
    
    valid_users = set(first_inv['user_id']).intersection(set(users['user_id']))
    first_inv = first_inv[first_inv['user_id'].isin(valid_users)]
    print(f"Eligible users for snapshots: {len(valid_users)}")
    
    txns_valid = txns_success[txns_success['user_id'].isin(valid_users)].copy()
    txns_valid['transaction_date_dt'] = pd.to_datetime(txns_valid['transaction_date'])
    
    snapshots = []
    user_first_inv_map = dict(zip(first_inv['user_id'], first_inv['first_inv_date']))
    
    # Precompute Index Level by date, ffilling missing dates (like weekends)
    min_date = market['market_date_dt'].min()
    max_date = pd.to_datetime('2025-12-31')
    all_dates = pd.date_range(start=min_date, end=max_date)
    idx_df = pd.DataFrame({'date': all_dates})
    idx_df = idx_df.merge(market[['market_date_dt', 'index_level']], left_on='date', right_on='market_date_dt', how='left')
    idx_df['index_level'] = idx_df['index_level'].ffill()
    date_to_index = dict(zip(idx_df['date'].dt.date, idx_df['index_level']))
    
    # Pre-generate all possible Fridays
    all_cal_fridays = pd.date_range(start=min_date, end=max_date, freq='W-FRI').date
    
    # Instead of group_by over DataFrame (slow), convert to dictionaries for speed
    txns_records = txns_valid.to_dict('records')
    txns_by_user = {u: [] for u in valid_users}
    for rec in txns_records:
        txns_by_user[rec['user_id']].append(rec)
        
    print("Generating Snapshots (this may take a moment)...")
    for u in valid_users:
        u_txns = txns_by_user.get(u, [])
        f_inv = user_first_inv_map[u].date()
        
        # User's Fridays start on or after their first investment
        user_fridays = [f for f in all_cal_fridays if f >= f_inv]
        
        events = []
        for r in u_txns:
            events.append((r['transaction_date_dt'].date(), 0, r)) # 0 for TXN
        for f in user_fridays:
            events.append((f, 1, None)) # 1 for SNAPSHOT
            
        # Sort chronologically. If on same day, TXN (0) executes before SNAPSHOT (1).
        events.sort(key=lambda x: (x[0], x[1]))
        
        running_units = 0.0
        remaining_cost_basis = 0.0
        
        for date, ev_type, data in events:
            if ev_type == 0: # TXN
                ttype = data['transaction_type']
                amt = data['amount']
                idx_val = date_to_index.get(date)
                
                if not idx_val: continue
                
                if ttype in ['BUY', 'SIP_PAYMENT']:
                    units = amt / idx_val
                    running_units += units
                    remaining_cost_basis += amt
                elif ttype == 'SELL':
                    units_sold = amt / idx_val
                    if running_units > 1e-6:
                        fraction_sold = units_sold / running_units
                        fraction_sold = min(1.0, fraction_sold)
                    else:
                        fraction_sold = 1.0
                        
                    running_units -= units_sold
                    running_units = max(0.0, running_units)
                    remaining_cost_basis -= (remaining_cost_basis * fraction_sold)
                    remaining_cost_basis = max(0.0, remaining_cost_basis)
                    
            elif ev_type == 1: # SNAPSHOT
                idx_val = date_to_index.get(date)
                est_val = running_units * idx_val
                
                if remaining_cost_basis > 1e-6:
                    est_ret_pct = ((est_val - remaining_cost_basis) / remaining_cost_basis) * 100.0
                else:
                    est_ret_pct = None
                    
                snapshots.append({
                    'user_id': u,
                    'snapshot_date': date,
                    'remaining_cost_basis': round(remaining_cost_basis, 2),
                    'estimated_portfolio_value': round(est_val, 2),
                    'estimated_return_pct': round(est_ret_pct, 4) if est_ret_pct is not None else None
                })
                
    print("Formatting and Validating Final Output...")
    res_df = pd.DataFrame(snapshots)
    res_df = res_df.sort_values(['snapshot_date', 'user_id']).reset_index(drop=True)
    
    # Generate sequential PS IDs
    res_df['snapshot_id'] = ["PS" + str(i+1).zfill(8) for i in range(len(res_df))]
    
    # Convert dates back to string
    res_df['snapshot_date'] = pd.to_datetime(res_df['snapshot_date']).dt.strftime('%Y-%m-%d')
    
    # Final Columns
    res_df = res_df[['snapshot_id', 'user_id', 'snapshot_date', 'remaining_cost_basis', 'estimated_portfolio_value', 'estimated_return_pct']]
    
    # Validations
    res_df['snapshot_date_dt'] = pd.to_datetime(res_df['snapshot_date'])
    assert (res_df['snapshot_date_dt'].dt.dayofweek == 4).all(), "Validation Failed: Not all dates are Fridays"
    assert res_df['remaining_cost_basis'].min() >= 0, "Validation Failed: Negative cost basis found"
    assert res_df['estimated_portfolio_value'].min() >= 0, "Validation Failed: Negative portfolio value found"
    assert res_df['snapshot_id'].nunique() == len(res_df), "Validation Failed: Duplicate snapshot IDs"
    assert res_df.duplicated(subset=['user_id', 'snapshot_date']).sum() == 0, "Validation Failed: Duplicate user-date snapshots"
    
    res_df = res_df.drop(columns=['snapshot_date_dt'])
    
    res_df.to_csv(out_path, index=False)
    print(f"Validation successful!")
    print(f"Generated {len(res_df)} snapshot rows for {res_df['user_id'].nunique()} unique users.")
    print(f"Saved to: {out_path}")

if __name__ == "__main__":
    generate_snapshots()
