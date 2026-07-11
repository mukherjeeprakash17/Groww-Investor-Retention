-- ==============================================================================
-- GROWW-STYLE CHURN PREDICTION DATASET IMPORT SCRIPT
-- ==============================================================================
-- Description: Efficiently bulk-loads the 5 foundational CSV files into MySQL.
-- Uses LOAD DATA LOCAL INFILE for maximum performance.
-- Assuming all tables have already been created with the correct schema.
-- ==============================================================================

-- 1. Disable constraints for performance and to avoid ordering deadlocks
SET FOREIGN_KEY_CHECKS = 0;
SET UNIQUE_CHECKS = 0;

START TRANSACTION;

-- ==============================================================================
-- TABLE 1: users
-- ==============================================================================
-- Note: Replace 'C:/PATH/users.csv' with the actual path to your file.
LOAD DATA LOCAL INFILE 'C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw\users.csv'
INTO TABLE users
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' -- Or '\r\n' if running on Windows generated files
IGNORE 1 ROWS
(
    user_id, 
    signup_date, 
    age, 
    occupation, 
    annual_income, 
    investment_experience, 
    risk_profile, 
    kyc_completed, 
    kyc_completion_days
)
SET kyc_completed = CASE 
    WHEN kyc_completed IN ('True', 'true', '1') THEN 1 
    WHEN kyc_completed IN ('False', 'false', '0') THEN 0 
    ELSE 0 
END;

SELECT COUNT(*) AS 'Users Loaded' FROM users;


-- ==============================================================================
-- TABLE 2: market_events
-- ==============================================================================
-- Note: Replace 'C:/PATH/market_events.csv' with the actual path to your file.
LOAD DATA LOCAL INFILE 'C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw\market_events.csv'
INTO TABLE market_events
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
    market_day_id, 
    market_date, 
    market_phase, 
    daily_market_return_pct, 
    market_volatility, 
    market_sentiment, 
    cumulative_return
);

SELECT COUNT(*) AS 'Market Events Loaded' FROM market_events;


-- ==============================================================================
-- TABLE 3: transactions
-- ==============================================================================
-- Note: Replace 'C:/PATH/transactions_refined_v3.csv' with the actual path.
LOAD DATA LOCAL INFILE 'C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw\transactions_refined_v3.csv'
INTO TABLE transactions
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
    transaction_id, 
    user_id, 
    transaction_date, 
    transaction_type, 
    instrument_type, 
    amount, 
    transaction_status
);

SELECT COUNT(*) AS 'Transactions Loaded' FROM transactions;


-- ==============================================================================
-- TABLE 4: portfolio_snapshots
-- ==============================================================================
-- Note: Replace 'C:/PATH/portfolio_snapshots.csv' with the actual path.
LOAD DATA LOCAL INFILE 'C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw\portfolio_snapshots.csv'
INTO TABLE portfolio_snapshots
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
    snapshot_id, 
    user_id, 
    snapshot_date, 
    remaining_cost_basis,
    estimated_portfolio_value,       
    estimated_return_pct
)
-- Handle empty strings as NULL for the return pct
SET estimated_return_pct = NULLIF(estimated_return_pct, '');

SELECT COUNT(*) AS 'Portfolio Snapshots Loaded' FROM portfolio_snapshots;


-- ==============================================================================
-- TABLE 5: user_events
-- ==============================================================================
-- Note: Replace 'C:/PATH/user_events.csv' with the actual path.
LOAD DATA LOCAL INFILE 'C:\Users\SUBRO\OneDrive\Desktop\Groww Investor Retention Platform\data\raw\user_events_v2.csv'
INTO TABLE user_events
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
    event_snapshot_id, 
    user_id, 
    snapshot_date, 
    app_open_count, 
    active_days, 
    total_session_minutes, 
    portfolio_views, 
    market_news_views, 
    educational_content_views, 
    buy_page_views, 
    sell_page_views, 
    notifications_received, 
    notifications_clicked
);

SELECT COUNT(*) AS 'User Events Loaded' FROM user_events;


-- ==============================================================================
-- FINAL COMMIT AND RESTORE CHECKS
-- ==============================================================================
COMMIT;

SET FOREIGN_KEY_CHECKS = 1;
SET UNIQUE_CHECKS = 1;

-- ==============================================================================
-- POST-IMPORT SUMMARY
-- ==============================================================================
SELECT 'users' AS Table_Name, COUNT(*) AS Row_Count FROM users
UNION ALL
SELECT 'market_events', COUNT(*) FROM market_events
UNION ALL
SELECT 'transactions', COUNT(*) FROM transactions
UNION ALL
SELECT 'portfolio_snapshots', COUNT(*) FROM portfolio_snapshots
UNION ALL
SELECT 'user_events', COUNT(*) FROM user_events;

SHOW VARIABLES LIKE 'local_infile';
SELECT VERSION();
SET GLOBAL local_infile = ON;
SHOW VARIABLES LIKE 'local_infile';
