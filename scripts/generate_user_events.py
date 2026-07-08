import pandas as pd
import numpy as np
import os
import random
import datetime

def bounded_noise(base, min_val, max_val, std_dev=1.0):
    val = round(np.random.normal(base, std_dev))
    return max(min_val, min(max_val, val))

def generate_events():
    data_dir = r"c:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw"
    snaps_path = os.path.join(data_dir, "portfolio_snapshots.csv")
    users_path = os.path.join(data_dir, "users.csv")
    market_path = os.path.join(data_dir, "market_events.csv")
    txns_path = os.path.join(data_dir, "transactions_refined_v3.csv")
    out_path = os.path.join(data_dir, "user_events.csv")
    
    print("Loading data...")
    snaps = pd.read_csv(snaps_path)
    users = pd.read_csv(users_path).set_index('user_id').to_dict('index')
    
    market = pd.read_csv(market_path)
    market['market_date_dt'] = pd.to_datetime(market['market_date'])
    market = market.sort_values('market_date_dt')
    market_phase_dict = pd.Series(market.market_phase.values, index=market.market_date_dt.dt.date).to_dict()
    
    txns = pd.read_csv(txns_path)
    txns['transaction_date_dt'] = pd.to_datetime(txns['transaction_date'])
    
    # Map txns to their respective Friday week ending
    # A transaction belongs to the next upcoming Friday
    txns['week_end_friday'] = txns['transaction_date_dt'] + pd.offsets.Week(weekday=4)
    txns['week_end_friday'] = txns['week_end_friday'].dt.date
    # Since some txns might fall exactly on a Friday, pandas Week(weekday=4) adds 7 days. We want the SAME Friday.
    is_friday = txns['transaction_date_dt'].dt.dayofweek == 4
    txns.loc[is_friday, 'week_end_friday'] = txns.loc[is_friday, 'transaction_date_dt'].dt.date
    
    txn_user_week = txns.groupby(['user_id', 'week_end_friday'])['transaction_type'].apply(set).to_dict()
    
    print("Pre-computing true churn dates...")
    snaps['snapshot_date_dt'] = pd.to_datetime(snaps['snapshot_date'])
    snaps_sort = snaps.sort_values(['user_id', 'snapshot_date_dt'])
    
    # True churn is when remaining_cost_basis hits 0 and STAYS 0.
    # Since our earlier audit proved 0 continuity failures, the FIRST time it hits 0 is the churn date.
    zero_snaps = snaps_sort[snaps_sort['remaining_cost_basis'] == 0]
    churn_dates = zero_snaps.groupby('user_id')['snapshot_date_dt'].min().dt.date.to_dict()
    
    # To lookup the market phase for any Friday
    all_dates = pd.date_range(market['market_date_dt'].min(), '2025-12-31').date
    phase_ffill = {}
    last_phase = "Sideways"
    for d in all_dates:
        if d in market_phase_dict:
            last_phase = market_phase_dict[d]
        phase_ffill[d] = last_phase
        
    print("Generating behavioural events...")
    records = snaps_sort.to_dict('records')
    
    events = []
    
    prev_user = None
    state = {}
    
    def reset_state():
        return {
            'app_opens': random.randint(2, 4),
            'active_days': random.randint(2, 3),
            'session_mins': random.uniform(15, 40),
            'port_views': random.randint(1, 3),
            'news_views': random.randint(0, 2),
            'edu_views': random.randint(0, 1),
            'buy_views': random.randint(0, 2),
            'sell_views': random.randint(0, 1),
            'notif_rec': random.randint(1, 3),
            'notif_click': random.randint(0, 2)
        }
        
    # We will process sequentially
    for i, row in enumerate(records):
        u = row['user_id']
        date = row['snapshot_date_dt'].date()
        ret = row['estimated_return_pct']
        cb = row['remaining_cost_basis']
        
        if u != prev_user:
            state = reset_state()
            prev_user = u
            
        user_info = users.get(u, {})
        is_first_time = user_info.get('investment_experience') == 'First-time Investor'
        risk = user_info.get('risk_profile', 'Moderate')
        
        phase = phase_ffill.get(date, 'Sideways')
        
        week_txns = txn_user_week.get((u, date), set())
        has_buy = 'BUY' in week_txns or 'SIP_PAYMENT' in week_txns
        has_sell = 'SELL' in week_txns
        
        churn_date = churn_dates.get(u)
        
        # Determine if post-churn or pre-churn
        is_post_churn = False
        weeks_to_churn = 999
        if churn_date:
            days_diff = (churn_date - date).days
            if days_diff < 0:
                is_post_churn = True
            elif days_diff >= 0:
                weeks_to_churn = days_diff // 7
                
        if is_post_churn:
            # Absolute zero state
            state = {k: 0 for k in state}
            state['notif_rec'] = random.randint(0, 1) # marketing nudges
            state['session_mins'] = 0.0
            
            ev = {
                'user_id': u,
                'snapshot_date': str(date),
                'app_open_count': 0,
                'active_days': 0,
                'total_session_minutes': 0.0,
                'portfolio_views': 0,
                'market_news_views': 0,
                'educational_content_views': 0,
                'buy_page_views': 0,
                'sell_page_views': 0,
                'notifications_received': state['notif_rec'],
                'notifications_clicked': 0
            }
            events.append(ev)
            continue
            
        # BASE EXPECTATIONS (Sideways / Flat)
        exp_opens = 3
        exp_port = 2
        exp_news = 1
        exp_edu = 0
        exp_buy = 1
        exp_sell = 0
        exp_notif = 2
        
        # 1. Market Phase Effects
        if phase == 'Bear':
            exp_opens += 2
            exp_port += 3
            exp_news += 3
            exp_edu += 2
            exp_sell += 2
            exp_buy -= 1
            exp_notif += 1
        elif phase == 'Correction':
            exp_opens += 1
            exp_port += 2
            exp_news += 1
            exp_edu += 1
            exp_sell += 1
        elif phase == 'Bull':
            exp_opens -= 1
            exp_port -= 1
            exp_news -= 1
            exp_buy += 2
            
        # 2. Portfolio Effects
        if pd.notna(ret):
            if ret < -10:
                exp_opens += 3
                exp_port += 4
                exp_news += 2
                exp_edu += 2
                exp_sell += 3
            elif ret < -3:
                exp_opens += 1
                exp_port += 1
                exp_sell += 1
            elif ret > 10:
                exp_opens -= 1
                exp_port -= 1
                exp_buy += 1
                
        # 3. Persona Effects
        if is_first_time:
            exp_port += 1
            exp_edu += 1
            exp_news += 1
            if phase == 'Bear' or (pd.notna(ret) and ret < 0):
                exp_sell += 2 # extreme anxiety
        else:
            exp_port -= 1
            exp_edu -= 1
            if phase == 'Bear':
                exp_sell -= 1 # calmer
                
        if risk == 'Conservative':
            exp_sell += 1
            exp_port += 1
        elif risk == 'Aggressive':
            exp_buy += 2
            exp_sell -= 1
            
        # 4. Transaction Overrides
        if has_buy:
            exp_buy += 3
            exp_opens += 1
        if has_sell:
            exp_sell += 3
            exp_port += 2
            exp_opens += 1
            
        # 5. Pre-Churn Decay
        if weeks_to_churn <= 4:
            # Engagement decays rapidly
            decay_factor = weeks_to_churn / 5.0 # 0.2 at week 1, 0.8 at week 4
            exp_opens = max(0, int(exp_opens * decay_factor))
            exp_news = max(0, int(exp_news * decay_factor))
            exp_edu = max(0, int(exp_edu * decay_factor))
            exp_buy = 0
            # Anxiety (sell) remains or spikes
            exp_sell += (5 - weeks_to_churn)
            exp_port += (5 - weeks_to_churn)
            
        # AUTOREGRESSIVE SMOOTHING
        # Next state = 0.6 * prev + 0.4 * expected + noise
        state['app_opens'] = bounded_noise(state['app_opens'] * 0.6 + exp_opens * 0.4, 0, 30, 1.5)
        state['port_views'] = bounded_noise(state['port_views'] * 0.6 + exp_port * 0.4, 0, state['app_opens'] * 3, 1.0)
        state['news_views'] = bounded_noise(state['news_views'] * 0.6 + exp_news * 0.4, 0, state['app_opens'] * 2, 1.0)
        state['edu_views'] = bounded_noise(state['edu_views'] * 0.6 + exp_edu * 0.4, 0, state['app_opens'] * 2, 0.5)
        state['buy_views'] = bounded_noise(state['buy_views'] * 0.6 + exp_buy * 0.4, 0, state['app_opens'] * 2, 0.5)
        state['sell_views'] = bounded_noise(state['sell_views'] * 0.6 + exp_sell * 0.4, 0, state['app_opens'] * 2, 0.5)
        state['notif_rec'] = bounded_noise(state['notif_rec'] * 0.6 + exp_notif * 0.4, 0, 10, 1.0)
        
        if state['app_opens'] == 0:
            state['active_days'] = 0
            state['session_mins'] = 0.0
            state['notif_click'] = 0
        else:
            state['active_days'] = bounded_noise(state['active_days'] * 0.6 + (state['app_opens'] * 0.5) * 0.4, 1, min(7, state['app_opens']), 1.0)
            avg_session = 3.5
            if phase == 'Bear' or (pd.notna(ret) and ret < -5):
                avg_session = 6.0
            elif phase == 'Bull':
                avg_session = 2.0
            state['session_mins'] = round(max(1.0, state['app_opens'] * random.normalvariate(avg_session, 1.0)), 1)
            
            click_rate = 0.3 if weeks_to_churn > 4 else 0.05
            state['notif_click'] = bounded_noise(state['notif_rec'] * click_rate, 0, state['notif_rec'], 0.5)
            
        # Strictly ensure transaction overrides are met
        if has_buy and state['buy_views'] == 0:
            state['buy_views'] = 1
            if state['app_opens'] == 0: state['app_opens'] = 1; state['active_days'] = 1
        if has_sell and state['sell_views'] == 0:
            state['sell_views'] = 1
            if state['app_opens'] == 0: state['app_opens'] = 1; state['active_days'] = 1
            
        # Type casting
        ev = {
            'user_id': u,
            'snapshot_date': str(date),
            'app_open_count': int(state['app_opens']),
            'active_days': int(state['active_days']),
            'total_session_minutes': float(state['session_mins']),
            'portfolio_views': int(state['port_views']),
            'market_news_views': int(state['news_views']),
            'educational_content_views': int(state['edu_views']),
            'buy_page_views': int(state['buy_views']),
            'sell_page_views': int(state['sell_views']),
            'notifications_received': int(state['notif_rec']),
            'notifications_clicked': int(state['notif_click'])
        }
        events.append(ev)
        
    print("Formatting and writing output...")
    res_df = pd.DataFrame(events)
    
    # Generate sequential EV IDs
    res_df['event_snapshot_id'] = ["EV" + str(i+1).zfill(9) for i in range(len(res_df))]
    
    # Reorder columns
    cols = ['event_snapshot_id', 'user_id', 'snapshot_date', 'app_open_count', 'active_days', 
            'total_session_minutes', 'portfolio_views', 'market_news_views', 'educational_content_views', 
            'buy_page_views', 'sell_page_views', 'notifications_received', 'notifications_clicked']
    res_df = res_df[cols]
    
    # Validations
    print("Running strict validations...")
    assert res_df.duplicated(subset=['user_id', 'snapshot_date']).sum() == 0
    assert (res_df['active_days'] <= 7).all()
    assert (res_df['active_days'] <= res_df['app_open_count']).all()
    assert (res_df['notifications_clicked'] <= res_df['notifications_received']).all()
    
    res_df.to_csv(out_path, index=False)
    print(f"Validation successful! Generated {len(res_df)} behavioral rows.")
    print(f"Saved to: {out_path}")

if __name__ == "__main__":
    generate_events()
