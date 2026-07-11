CREATE INDEX idx_user_events_user_date
ON user_events(user_id, snapshot_date);






-- ============================================================================
-- FINAL MASTER DATASET — OPTIMIZED FOR LARGE TABLES
-- Groww panic-prediction project
--
-- WHY THIS VERSION IS DIFFERENT FROM THE SIMPLE CTE VERSION:
-- user_events_v2 and portfolio_snapshots each have ~3.4 million rows. Running
-- one big query with CTEs that repeatedly reference those tables forces MySQL
-- to scan/join millions of rows over and over inside a single connection —
-- that's what's causing your "lost connection" error (the server is timing
-- out or running out of memory mid-query, not a logic problem).
--
-- THE FIX: run this as separate steps. Each step touches a big table ONCE,
-- filters it down immediately using an indexed date range, and saves the
-- small result into a temporary table. Every step after that only joins
-- small tables (max ~26,000 rows), which is fast and safe.
--
-- HOW TO RUN THIS:
-- Run each STEP as its own statement, in order, top to bottom. Don't paste
-- the whole file and run it all at once the first time — run step by step
-- so if something is slow, you know exactly which step it is.
--
-- MySQL syntax throughout.
-- ============================================================================


-- ============================================================================
-- STEP 0: Add indexes if they don't already exist.
-- This is the single biggest speed lever — without these, every date-range
-- filter below has to scan the ENTIRE table instead of jumping straight to
-- the relevant rows. Run this once. If an index already exists, MySQL will
-- error harmlessly — just skip that line and move on.
-- ============================================================================
CREATE INDEX idx_transactions_user_date ON transactions (user_id, transaction_date);
CREATE INDEX idx_transactions_status ON transactions (transaction_status);
CREATE INDEX idx_user_events_user_date ON user_events (user_id, snapshot_date);
CREATE INDEX idx_portfolio_user_date ON portfolio_snapshots (user_id, snapshot_date);


-- ============================================================================
-- STEP 1: Build the eligible user list first — small (~26,000 rows), fast.
-- Every later step joins against THIS small table, never against the raw
-- transactions table directly for eligibility logic again.
-- ============================================================================
DROP TABLE constants;
CREATE TABLE constants AS 
    SELECT
        DATE('2024-10-01') AS prediction_date,
        DATE_SUB(DATE('2024-10-01'), INTERVAL 30 DAY) AS observation_start
;
SELECT * FROM constants;
DROP TABLE first_investment;
CREATE TABLE first_investment AS (
		SELECT
			user_id,
        MIN(transaction_date) AS first_investment_date
    FROM transactions 
    WHERE transaction_status = 'SUCCESS\r'
      AND transaction_type IN ('BUY', 'SIP_PAYMENT')
    GROUP BY user_id
);
SELECT * FROM first_investment;
-- SELECT COUNT(*) FROM first_investment;
/*==========================================================
STEP 1C : Eligible Users
------------------------------------------------------------
Business Rules

1. First investment before prediction date

2. First investment within previous 12 months

3. At least one BUY/SIP_PAYMENT in observation window
==========================================================*/
DROP TABLE eligible_users;
CREATE TABLE eligible_users AS (
    SELECT
        fi.user_id,
        fi.first_investment_date,
        c.prediction_date,
        c.observation_start
		FROM first_investment fi
		CROSS JOIN constants c
		WHERE fi.first_investment_date < c.prediction_date
        AND fi.first_investment_date >= DATE_SUB(c.prediction_date, INTERVAL 12 MONTH)
		AND EXISTS (
            SELECT 1	
            FROM transactions t
            WHERE t.user_id = fi.user_id
              AND t.transaction_status = 'SUCCESS\r'
              AND t.transaction_type IN ('BUY','SIP_PAYMENT')
              AND t.transaction_date BETWEEN c.observation_start
                                         AND c.prediction_date
        )
);
SELECT * FROM eligible_users;
/*==========================================================
STEP 1D : Observation Window
------------------------------------------------------------
Purpose:
Carry forward the prediction date and observation window
for every eligible user.
==========================================================*/

CREATE TABLE observation_window AS (
    SELECT
        user_id,
        first_investment_date,
        observation_start,
        prediction_date
		FROM eligible_users
);

-- ============================================================================
-- STEP 2: Outcome window transactions — filter by date FIRST, then join to
-- the small eligible list. Touches `transactions` once more, briefly.
-- ============================================================================
DROP TEMPORARY TABLE IF EXISTS tmp_outcome_summary;

CREATE TEMPORARY TABLE tmp_outcome_summary AS
SELECT
    t.user_id,
    SUM(CASE WHEN t.transaction_type IN ('SELL', 'SIP_CANCEL') THEN 1 ELSE 0 END) AS sell_or_cancel_count,
    SUM(CASE WHEN t.transaction_type IN ('BUY', 'SIP_PAYMENT') THEN 1 ELSE 0 END) AS buy_or_sip_count,
    COUNT(*) AS total_txn_count
FROM transactions t
INNER JOIN eligible_users eu ON eu.user_id = t.user_id
WHERE t.transaction_status = 'SUCCESS\r'
  AND t.transaction_date BETWEEN '2024-10-01' AND '2025-05-01'
GROUP BY t.user_id;

ALTER TABLE tmp_outcome_summary ADD PRIMARY KEY (user_id);


-- ============================================================================
-- STEP 3: Late-episode engagement — the ONLY query that touches the full
-- 3.4M-row user_events_v2 table for this purpose. Date filter narrows it to
-- 6 weeks of data before joining, so it's not scanning everything.
-- ============================================================================
SELECT COUNT(*)
FROM user_events
WHERE snapshot_date > '2025-03-14'
  AND snapshot_date <= '2025-05-01';

SELECT
    user_id,
    AVG(app_open_count)
FROM user_events
WHERE snapshot_date > '2025-03-14'
  AND snapshot_date <= '2025-05-01'
GROUP BY user_id
LIMIT 10;
EXPLAIN
SELECT
    user_id,
    AVG(app_open_count)
FROM user_events
WHERE snapshot_date > '2025-03-14'
  AND snapshot_date <= '2025-05-01'
GROUP BY user_id;
EXPLAIN

SELECT
    user_id,
    AVG(app_open_count)
FROM user_events
WHERE snapshot_date > '2025-03-14'
  AND snapshot_date <= '2025-05-01'
GROUP BY user_id;
DROP TABLE observation_events;
CREATE TABLE observation_events AS

SELECT
    user_id,
    app_open_count,
    active_days,
    portfolio_views,
    buy_page_views,
    sell_page_views,
    notifications_received,
    notifications_clicked
FROM user_events
WHERE snapshot_date BETWEEN '2025-03-14'
                        AND '2025-05-01'
                        ;
                        -- SELECT COUNT(*) FROM eligible_users;
CREATE INDEX idx_obs_user
ON observation_events(user_id);
DESCRIBE tmp_late_engagement;
SELECT
    MIN(app_open_count),
    MAX(app_open_count)
FROM user_events;
SELECT
    MIN(app_open_count),
    MAX(app_open_count)
FROM user_events;
SELECT DISTINCT(app_open_count),CHAR_LENGTH(app_open_count) AS char_length FROM user_events;
SELECT app_open_Count FROM user_events WHERE app_open_count IS NULL;
DROP TEMPORARY TABLE tmp_late_engagement;	
CREATE TEMPORARY TABLE tmp_late_engagement AS
SELECT
    oe.user_id AS user_id,
    ROUND(AVG(oe.app_open_count),2) AS avg_app_opens_last_6_weeks
FROM observation_events oe
INNER JOIN eligible_users eu
    ON eu.user_id = oe.user_id
    GROUP BY eu.user_id;
SELECT * FROM tmp_late_engagement;
    
ALTER TABLE tmp_late_engagement ADD PRIMARY KEY (user_id);


-- ============================================================================
-- STEP 4: Assign the final label using the two small temp tables above —
-- no large table involved in this step at all, so it's instant.
-- ============================================================================
DROP TEMPORARY TABLE IF EXISTS tmp_user_label;

CREATE TEMPORARY TABLE tmp_user_label AS
SELECT
    eu.user_id,
    eu.first_investment_date,
    CASE
        WHEN COALESCE(os.sell_or_cancel_count, 0) > 0
             AND COALESCE(os.buy_or_sip_count, 0) = 0
            THEN 'active_panic'

        WHEN COALESCE(os.total_txn_count, 0) = 0
             AND COALESCE(le.avg_app_opens_last_6_weeks, 0) < 1
            THEN 'disengaged'

        WHEN COALESCE(os.total_txn_count, 0) = 0
             AND COALESCE(le.avg_app_opens_last_6_weeks, 0) >= 1
            THEN 'engaged_holder'

        ELSE 'no_panic'
    END AS panic_label
FROM eligible_users eu
LEFT JOIN tmp_outcome_summary os ON os.user_id = eu.user_id
LEFT JOIN tmp_late_engagement le ON le.user_id = eu.user_id;
SELECT * FROM tmp_user_label;

ALTER TABLE tmp_user_label ADD PRIMARY KEY (user_id);

-- Sanity check — confirm the label split looks right before moving on
SELECT panic_label, COUNT(*) AS n
FROM tmp_user_label
GROUP BY panic_label;


-- ============================================================================
-- STEP 5: Feature block 1 — transaction behavior, observation window only.
-- Date filter first, then join to the small eligible list.
-- ============================================================================
DROP TEMPORARY TABLE IF EXISTS tmp_txn_features;
DROP TABLE tansactions_required ;
CREATE TABLE tansactions_required AS
SELECT
    t.user_id,
    COUNT(*) AS obs_txn_count,
    SUM(CASE WHEN t.transaction_type IN ('BUY', 'SIP_PAYMENT') THEN 1 ELSE 0 END) AS obs_buy_sip_count,
    SUM(CASE WHEN t.transaction_type IN ('BUY', 'SIP_PAYMENT') THEN t.amount ELSE 0 END) AS obs_total_invested,
    CAST(AVG(CASE WHEN t.transaction_type IN ('BUY', 'SIP_PAYMENT')
             THEN CASE WHEN t.instrument_type = 'STOCK' THEN 1 ELSE 0 END END) AS DECIMAL(5,4)) AS obs_pct_stock,
    DATEDIFF('2024-10-01',
        MAX(CASE WHEN t.transaction_type IN ('BUY', 'SIP_PAYMENT') THEN t.transaction_date END)
    ) AS obs_days_since_last_investment
FROM transactions t
WHERE t.transaction_status = 'SUCCESS\r'
  AND t.transaction_date >= DATE_SUB('2024-10-01', INTERVAL 30 DAY)
  AND t.transaction_date < '2024-10-01'
  GROUP BY t.user_id;

DROP TEMPORARY TABLE tmp_txn_features;
CREATE TEMPORARY TABLE tmp_txn_features AS
SELECT
    tr.user_id,
    tr.obs_txn_count,
    tr.obs_buy_sip_count,
    tr.obs_total_invested,
    tr.obs_pct_stock,
    tr.obs_days_since_last_investment
FROM tansactions_required tr
INNER JOIN eligible_users eu ON eu.user_id = tr.user_id;

ALTER TABLE tmp_txn_features ADD PRIMARY KEY (user_id);


-- ============================================================================
-- STEP 6: Feature block 2 — engagement, observation window only.
-- This is the other query touching the big user_events_v2 table — again,
-- filtered to a 30-day slice first, so it's a narrow indexed scan.
-- ============================================================================
DROP TEMPORARY TABLE IF EXISTS tmp_engagement_features;

CREATE TEMPORARY TABLE tmp_engagement_features AS
SELECT
    ue.user_id,
    ROUND(AVG(ue.app_open_count), 2)            AS obs_avg_app_opens,
	ROUND(AVG(ue.active_days), 2)               AS obs_avg_active_days,
	ROUND(AVG(ue.total_session_minutes), 2)     AS obs_avg_session_minutes,
	ROUND(AVG(ue.portfolio_views), 2)           AS obs_avg_portfolio_views,
	ROUND(AVG(ue.market_news_views), 2)         AS obs_avg_market_news_views,
	ROUND(AVG(ue.educational_content_views), 2) AS obs_avg_education_views,
	ROUND(AVG(ue.sell_page_views), 2)           AS obs_avg_sell_views,
	ROUND(AVG(ue.buy_page_views), 2)            AS obs_avg_buy_views,
    SUM(ue.notifications_received) AS obs_notif_received,
    SUM(ue.notifications_clicked)  AS obs_notif_clicked
FROM user_events ue
INNER JOIN eligible_users eu ON eu.user_id = ue.user_id
WHERE ue.snapshot_date >= DATE_SUB('2024-10-01', INTERVAL 30 DAY)
  AND ue.snapshot_date < '2024-10-01'
GROUP BY ue.user_id;

ALTER TABLE tmp_engagement_features ADD PRIMARY KEY (user_id);


-- ============================================================================
-- STEP 7: Feature block 3 — portfolio value, latest snapshot before the
-- correction. Same pattern: touches portfolio_snapshots once, filtered.
-- ============================================================================
DROP TEMPORARY TABLE IF EXISTS tmp_portfolio_ranked;

CREATE TEMPORARY TABLE tmp_portfolio_ranked AS
SELECT
    ps.user_id,
    ps.remaining_cost_basis,
    ps.estimated_portfolio_value,
    ps.estimated_return_pct,
    ROW_NUMBER() OVER (PARTITION BY ps.user_id ORDER BY ps.snapshot_date DESC) AS row_num
FROM portfolio_snapshots ps
INNER JOIN eligible_users eu ON eu.user_id = ps.user_id
WHERE ps.snapshot_date < '2024-10-01';

DROP TEMPORARY TABLE IF EXISTS tmp_portfolio_features;

CREATE TEMPORARY TABLE tmp_portfolio_features AS
SELECT
    user_id,
    remaining_cost_basis      AS obs_cost_basis,
    estimated_portfolio_value AS obs_portfolio_value,
    estimated_return_pct      AS obs_return_pct
FROM tmp_portfolio_ranked
WHERE row_num = 1;

ALTER TABLE tmp_portfolio_features ADD PRIMARY KEY (user_id);


-- ============================================================================
-- STEP 8: Final assembly — every table involved here is now small
-- (~26,000 rows max), so this join is fast regardless of how big the
-- original raw tables were.
-- ============================================================================
DROP TABLE IF EXISTS master_dataset_final;

CREATE TABLE master_dataset_final AS
SELECT
    ul.user_id,
    ul.first_investment_date,
    ul.panic_label,

    -- demographics
    u.age,
    u.occupation,
    u.annual_income,
    u.investment_experience,
    u.risk_profile,
    u.kyc_completion_days,

    -- transaction features
    tf.obs_buy_sip_count,
    tf.obs_txn_count,
    tf.obs_total_invested,
    tf.obs_pct_stock,
    tf.obs_days_since_last_investment,

    -- engagement features
    ef.obs_avg_app_opens,
    ef.obs_avg_active_days,
    ef.obs_avg_session_minutes,
    ef.obs_avg_portfolio_views,
    ef.obs_avg_market_news_views,
    ef.obs_avg_education_views,
    ef.obs_avg_sell_views,
    ef.obs_avg_buy_views,
    ef.obs_notif_received,
    ef.obs_notif_clicked,
    CASE WHEN ef.obs_notif_received > 0
         THEN ef.obs_notif_clicked / ef.obs_notif_received ELSE 0 END AS obs_notif_ctr,
    CASE WHEN ef.obs_avg_buy_views > 0
         THEN ef.obs_avg_sell_views / ef.obs_avg_buy_views ELSE 0 END AS obs_sell_buy_view_ratio,
    CASE WHEN ef.obs_avg_app_opens > 0
         THEN ef.obs_avg_portfolio_views / ef.obs_avg_app_opens ELSE 0 END AS obs_portfolio_check_intensity,

    -- portfolio features
    pf.obs_cost_basis,
    pf.obs_portfolio_value,
    pf.obs_return_pct

FROM tmp_user_label ul
JOIN users u ON u.user_id = ul.user_id
JOIN tmp_txn_features tf ON tf.user_id = ul.user_id
JOIN tmp_engagement_features ef ON ef.user_id = ul.user_id
JOIN tmp_portfolio_features pf ON pf.user_id = ul.user_id;


-- Final check — should match: 26,407 rows total, same label split as before
SELECT COUNT(*) AS total_rows FROM master_dataset_final;
SELECT panic_label, COUNT(*) AS n FROM master_dataset_final GROUP BY panic_label;
SELECT * FROM master_dataset_final LIMIT 27000;	

-- Master dataset is now a normal, permanent table — export it however you
-- normally export from your SQL client (e.g., right-click > Export in
-- Workbench, or SELECT * INTO OUTFILE if your server allows it).