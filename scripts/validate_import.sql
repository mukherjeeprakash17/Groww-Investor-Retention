
-- ==============================================================================
-- GROWW-STYLE CHURN PREDICTION: IMPORT VALIDATION SCRIPT
-- ==============================================================================
-- Description: Run this script after import_all_tables.sql to ensure data
-- integrity, relational consistency, and correct date boundaries.
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- 1. ROW COUNTS OVERVIEW
-- ------------------------------------------------------------------------------
SELECT 'users' AS Table_Name, COUNT(*) AS Row_Count FROM users
UNION ALL
SELECT 'market_events', COUNT(*) FROM market_events
UNION ALL
SELECT 'transactions', COUNT(*) FROM transactions
UNION ALL
SELECT 'portfolio_snapshots', COUNT(*) FROM portfolio_snapshots
UNION ALL
SELECT 'user_events', COUNT(*) FROM user_events;

-- ------------------------------------------------------------------------------
-- 2. DUPLICATE PRIMARY KEY DETECTION
-- ------------------------------------------------------------------------------
-- If any of these return > 0, you have duplicate data.
SELECT 'Duplicate Users' AS Check_Type, COUNT(user_id) - COUNT(DISTINCT user_id) AS Duplicates FROM users
UNION ALL
SELECT 'Duplicate Market Days', COUNT(market_day_id) - COUNT(DISTINCT market_day_id) FROM market_events
UNION ALL
SELECT 'Duplicate Transactions', COUNT(transaction_id) - COUNT(DISTINCT transaction_id) FROM transactions
UNION ALL
SELECT 'Duplicate Snapshots', COUNT(snapshot_id) - COUNT(DISTINCT snapshot_id) FROM portfolio_snapshots
UNION ALL
SELECT 'Duplicate User Events', COUNT(event_snapshot_id) - COUNT(DISTINCT event_snapshot_id) FROM user_events;

-- ------------------------------------------------------------------------------
-- 3. FOREIGN KEY CONSISTENCY (ORPHAN DETECTION)
-- ------------------------------------------------------------------------------
-- Should return 0 orphans across the board.
SELECT 'Orphaned Transactions' AS Check_Type, COUNT(*) AS Orphan_Count 
FROM transactions t 
LEFT JOIN users u ON t.user_id = u.user_id 
WHERE u.user_id IS NULL;

SELECT 'Orphaned Snapshots' AS Check_Type, COUNT(*) AS Orphan_Count 
FROM portfolio_snapshots s 
LEFT JOIN users u ON s.user_id = u.user_id 
WHERE u.user_id IS NULL;

SELECT 'Orphaned User Events' AS Check_Type, COUNT(*) AS Orphan_Count 
FROM user_events e 
LEFT JOIN users u ON e.user_id = u.user_id 
WHERE u.user_id IS NULL;

-- ------------------------------------------------------------------------------
-- 4. NULL CHECKS ON MANDATORY COLUMNS
-- ------------------------------------------------------------------------------
-- These essential columns should never be NULL. If > 0, data is corrupted.
SELECT 
    (SELECT COUNT(*) FROM users WHERE risk_profile IS NULL OR investment_experience IS NULL) AS users_null_issues,
    (SELECT COUNT(*) FROM transactions WHERE amount IS NULL OR transaction_type IS NULL) AS transactions_null_issues,
    (SELECT COUNT(*) FROM portfolio_snapshots WHERE estimated_portfolio_value IS NULL OR remaining_cost_basis IS NULL) AS snapshot_null_issues,
    (SELECT COUNT(*) FROM user_events WHERE app_open_count IS NULL) AS event_null_issues;

-- ------------------------------------------------------------------------------
-- 5. DATE RANGE BOUNDARY CHECKS
-- ------------------------------------------------------------------------------
-- Validates that events don't fall outside the expected historical timeline.
SELECT 
    MIN(market_date) AS first_market_day, 
    MAX(market_date) AS last_market_day 
FROM market_events;

SELECT 
    MIN(transaction_date) AS first_transaction, 
    MAX(transaction_date) AS last_transaction 
FROM transactions;

SELECT 
    MIN(snapshot_date) AS first_snapshot, 
    MAX(snapshot_date) AS last_snapshot 
FROM portfolio_snapshots;

-- ------------------------------------------------------------------------------
-- 6. BEHAVIOURAL LOGIC CHECKS
-- ------------------------------------------------------------------------------
-- Validates the integrity rules implemented during dataset generation
SELECT 
    'Events where active_days > 7' AS Rule_Check, 
    COUNT(*) AS Violation_Count 
FROM user_events 
WHERE active_days > 7;

SELECT 
    'Events where active_days > app_opens' AS Rule_Check, 
    COUNT(*) AS Violation_Count 
FROM user_events 
WHERE active_days > app_open_count;

SELECT 
    'Events where clicks > received' AS Rule_Check, 
    COUNT(*) AS Violation_Count 
FROM user_events 
WHERE notifications_clicked > notifications_received;
SHOW VARIABLES LIKE 'local_infile';