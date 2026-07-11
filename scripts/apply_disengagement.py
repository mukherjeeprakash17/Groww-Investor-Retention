import pandas as pd
import numpy as np
import os
import random

def main():
    base_dir = r"C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw"
    users_path = os.path.join(base_dir, "users.csv")
    txn_path = os.path.join(base_dir, "transactions_refined_v3.csv")
    portfolio_path = os.path.join(base_dir, "portfolio_snapshots.csv")
    events_path = os.path.join(base_dir, "user_events.csv")
    events_v2_path = os.path.join(base_dir, "user_events_v2.csv")

    print("Loading data...")
    # Read transactions
    txn_df = pd.read_csv(txn_path)
    txn_df['transaction_date'] = pd.to_datetime(txn_df['transaction_date'])
    
    # Successful transactions
    success_txn = txn_df[txn_df['transaction_status'] == 'SUCCESS']
    
    # 1. Identify eligible users
    print("Identifying eligible users...")
    investments = success_txn[success_txn['transaction_type'].isin(['BUY', 'SIP_PAYMENT'])]
    
    # First successful investment
    first_investments = investments.groupby('user_id')['transaction_date'].min().reset_index()
    first_investments.columns = ['user_id', 'first_inv_date']
    
    # Cond 1: First investment between Oct 1, 2023 and Sep 30, 2024
    cond1_users = first_investments[(first_investments['first_inv_date'] >= '2023-10-01') & 
                                    (first_investments['first_inv_date'] < '2024-10-01')]['user_id']
    
    # Cond 2: At least one investment in 30 days right before Oct 1, 2024 (Sep 1 to Sep 30)
    cond2_investments = investments[(investments['transaction_date'] >= '2024-09-01') & 
                                    (investments['transaction_date'] < '2024-10-01')]
    cond2_users = cond2_investments['user_id'].unique()
    
    # Cond 3: Zero transactions (any type) during Oct 1, 2024 - May 1, 2025
    downturn_txns = success_txn[(success_txn['transaction_date'] >= '2024-10-01') & 
                                (success_txn['transaction_date'] <= '2025-05-01')]
    active_in_downturn = downturn_txns['user_id'].unique()
    
    eligible_pool = set(cond1_users).intersection(set(cond2_users)) - set(active_in_downturn)
    eligible_list = list(eligible_pool)
    print(f"Eligible pool size: {len(eligible_list)}")
    
    # 2. Ranking criteria
    print("Calculating ranking criteria...")
    users_df = pd.read_csv(users_path)
    exp_map = users_df.set_index('user_id')['investment_experience'].to_dict()
    
    # Pre-correction cushion
    portfolio_df = pd.read_csv(portfolio_path)
    portfolio_df['snapshot_date'] = pd.to_datetime(portfolio_df['snapshot_date'])
    pre_oct_port = portfolio_df[portfolio_df['snapshot_date'] < '2024-10-01']
    # Get closest snapshot for each user
    idx = pre_oct_port.groupby('user_id')['snapshot_date'].idxmax()
    closest_port = pre_oct_port.loc[idx]
    cushion_map = closest_port.set_index('user_id')['estimated_return_pct'].to_dict()
    
    # Stock share
    pre_oct_investments = investments[investments['transaction_date'] < '2024-10-01']
    stock_inv = pre_oct_investments[pre_oct_investments['instrument_type'] == 'STOCK']
    
    total_inv_vol = pre_oct_investments.groupby('user_id')['amount'].sum()
    stock_inv_vol = stock_inv.groupby('user_id')['amount'].sum()
    
    stock_share_df = pd.DataFrame({'total': total_inv_vol, 'stock': stock_inv_vol}).fillna(0)
    stock_share_df['share'] = stock_share_df['stock'] / stock_share_df['total']
    stock_share_map = stock_share_df['share'].to_dict()
    
    # Build ranking dataframe
    rank_data = []
    for uid in eligible_list:
        is_first_time = 1 if exp_map.get(uid) == 'First-time Investor' else 0
        cushion = cushion_map.get(uid, 0.0)
        stock_share = stock_share_map.get(uid, 0.0)
        rank_data.append((uid, is_first_time, cushion, stock_share))
        
    rank_df = pd.DataFrame(rank_data, columns=['user_id', 'is_first_time', 'cushion', 'stock_share'])
    
    # Sort: First-time (desc, True=1), Cushion (asc), Stock share (desc)
    rank_df = rank_df.sort_values(by=['is_first_time', 'cushion', 'stock_share'], 
                                  ascending=[False, True, False])
    
    # 3. Find breaking points and select users
    print("Finding breaking points...")
    post_oct_port = portfolio_df[portfolio_df['snapshot_date'] >= '2024-10-01']
    neg_return_port = post_oct_port[post_oct_port['estimated_return_pct'] < 0]
    first_neg_idx = neg_return_port.groupby('user_id')['snapshot_date'].idxmin()
    breaking_points = neg_return_port.loc[first_neg_idx].set_index('user_id')['snapshot_date'].to_dict()
    
    target_count = int(len(eligible_list) * 0.6)
    selected_users = {}
    
    for uid in rank_df['user_id']:
        if uid in breaking_points:
            selected_users[uid] = breaking_points[uid]
            if len(selected_users) == target_count:
                break
                
    print(f"Target count: {target_count}, Selected users: {len(selected_users)}")
    
    # 4. Process events
    print("Processing events...")
    # We will process chunks or iterate efficiently since user_events is large
    # It's 190MB, can fit in memory. Let's read the whole thing, modify, and save.
    events_df = pd.read_csv(events_path)
    events_df['snapshot_date_dt'] = pd.to_datetime(events_df['snapshot_date'])
    
    original_row_count = len(events_df)
    original_avg_opens = events_df[(events_df['snapshot_date_dt'] >= '2024-10-01') & 
                                   (events_df['snapshot_date_dt'] <= '2025-05-01')]['app_open_count'].mean()
                                   
    # Create mask for selected users
    is_selected = events_df['user_id'].isin(selected_users.keys())
    selected_events = events_df[is_selected].copy()
    unselected_events = events_df[~is_selected]
    
    # Apply modifications
    def apply_decline(group):
        uid = group['user_id'].iloc[0]
        bp_date = selected_users[uid]
        
        # Sort by date
        group = group.sort_values('snapshot_date_dt')
        
        cols_to_decline = [
            'app_open_count', 'active_days', 'total_session_minutes',
            'portfolio_views', 'market_news_views', 'educational_content_views',
            'buy_page_views', 'sell_page_views', 'notifications_clicked'
        ]
        
        post_bp_mask = group['snapshot_date_dt'] >= bp_date
        
        # Calculate weeks since breaking point
        if post_bp_mask.any():
            post_bp_indices = group.index[post_bp_mask]
            for i, idx in enumerate(post_bp_indices):
                weeks_since = i
                
                if weeks_since <= 1:
                    scale = 1.0
                elif weeks_since == 2:
                    scale = 0.5
                elif weeks_since == 3:
                    scale = 0.25
                elif weeks_since == 4:
                    scale = 0.125
                else:
                    scale = 0.0 # Floor logic applied later
                    
                for col in cols_to_decline:
                    val = group.at[idx, col]
                    if scale > 0:
                        if col == 'total_session_minutes':
                            new_val = round(val * scale, 1)
                        else:
                            # Add slight randomness in rounding? Just standard int cast
                            new_val = int(val * scale)
                    else:
                        # Low floor
                        if col == 'app_open_count':
                            new_val = random.choices([0, 1, 2], weights=[0.8, 0.15, 0.05])[0]
                        elif col == 'active_days':
                            new_val = random.choices([0, 1], weights=[0.9, 0.1])[0]
                        elif col == 'total_session_minutes':
                            new_val = random.choices([0.0, 0.5, 1.2], weights=[0.8, 0.1, 0.1])[0]
                        else:
                            new_val = 0
                            
                    group.at[idx, col] = new_val
                
                # Floor consistency enforcement (for scale==0 case)
                if scale == 0:
                    group.at[idx, 'active_days'] = min(group.at[idx, 'active_days'], group.at[idx, 'app_open_count'])
                    
                # Enforce constraints always for modified rows
                # active_days <= app_open_count
                if group.at[idx, 'active_days'] > group.at[idx, 'app_open_count']:
                    group.at[idx, 'active_days'] = group.at[idx, 'app_open_count']
                
                # notifications_clicked <= notifications_received
                if group.at[idx, 'notifications_clicked'] > group.at[idx, 'notifications_received']:
                    group.at[idx, 'notifications_clicked'] = group.at[idx, 'notifications_received']
                    
        return group
    
    print("Applying decline function...")
    selected_events_mod = selected_events.groupby('user_id', group_keys=False).apply(apply_decline)
    
    print("Combining and saving...")
    final_df = pd.concat([unselected_events, selected_events_mod])
    
    # Ensure order is same as original (can sort by original index)
    final_df = final_df.sort_index()
    
    # Calculate new average
    new_avg_opens = final_df[(final_df['snapshot_date_dt'] >= '2024-10-01') & 
                             (final_df['snapshot_date_dt'] <= '2025-05-01')]['app_open_count'].mean()
    
    # Drop temp column
    final_df = final_df.drop(columns=['snapshot_date_dt'])
    
    # Output metrics for validation
    print("\n--- VALIDATION RESULTS ---")
    print(f"1. Row count match: {len(final_df) == original_row_count} ({len(final_df)} vs {original_row_count})")
    print(f"2. Unique users modified: {len(selected_users)} (Target was {target_count})")
    
    print("3. Sample of modified user app_open_count week by week (Oct 2024 - Dec 2025):")
    sample_users = list(selected_users.keys())[:3]
    for su in sample_users:
        print(f"User: {su}, Breaking Point: {selected_users[su].date()}")
        mask = (final_df['user_id'] == su) & (final_df['snapshot_date'] >= '2024-10-01')
        print(final_df[mask][['snapshot_date', 'app_open_count']].to_string(index=False))
        print("-")
        
    print("4. Sample of unselected user match:")
    unselected_sample = list(set(eligible_list) - set(selected_users.keys()))[:1]
    if unselected_sample:
        uu = unselected_sample[0]
        orig_uu = events_df[events_df['user_id'] == uu].drop(columns=['snapshot_date_dt'])
        new_uu = final_df[final_df['user_id'] == uu]
        print(f"Unselected user {uu} identical: {orig_uu.equals(new_uu)}")
        
    print("5. Constraint checks:")
    invalid_days = final_df[final_df['active_days'] > final_df['app_open_count']]
    invalid_notifs = final_df[final_df['notifications_clicked'] > final_df['notifications_received']]
    print(f"Rows with active_days > app_open_count: {len(invalid_days)}")
    print(f"Rows with notifications_clicked > notifications_received: {len(invalid_notifs)}")
    
    print(f"6. Average app_open_count (Oct 24-May 25):")
    print(f"Original: {original_avg_opens:.4f}")
    print(f"New:      {new_avg_opens:.4f}")
    
    print("Saving to file...")
    final_df.to_csv(events_v2_path, index=False)
    print("Done.")

if __name__ == "__main__":
    main()
