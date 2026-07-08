# Groww Synthetic Users Dataset - Documentation

This document describes the schema, generation logic, and constraints for the synthetic `users` dataset designed for the Groww Investor Retention Platform project.

## Table: `users`

The `users` table contains demographic and account-level information about the registered users on the platform. It specifically mirrors the characteristics of an Indian retail investment platform focusing on first-time investors.

### Schema Details

| Column Name | Data Type | Description | Generation Constraints |
| :--- | :--- | :--- | :--- |
| `user_id` | `VARCHAR` | Primary Key. Unique identifier for the user. | Sequential string, format `U000001` to `U015000`. |
| `signup_date` | `DATE` | The date the user registered on the platform. | Ranging from `2022-01-01` to `2025-12-31`. Weighted heavily towards 2023-2024 to simulate retail investing boom periods. |
| `age` | `INTEGER` | User's age in years. | Range: 18 to 65. Right-skewed distribution simulating the Gen-Z/Millennial heavy user base (approx. 58% are between 18-30). |
| `occupation` | `VARCHAR` | User's primary employment category. | Categories include: Student, Salaried - Private, Salaried - Government, Self-Employed/Business, Freelancer/Gig Worker, Unemployed, Homemaker. Heavily dependent on `age`. |
| `annual_income` | `VARCHAR` | Income bracket (in INR). | Categorical slabs. **Strictly constrained** by `occupation`. For example, Students can only have "No Income" or "<1L". |
| `investment_experience` | `VARCHAR` | Self-declared prior investment experience. | Categorical. Heavily weighted towards "First-time Investor" (~50%). Constrained by `age` (e.g., users under 21 cannot have 3+ years experience). |
| `risk_profile` | `VARCHAR` | Self-declared risk tolerance during KYC. | Categories: Conservative, Moderate, Aggressive. Dependent on `age` and `occupation` (e.g., Students skew Aggressive, older users skew Conservative). |
| `kyc_completed` | `BOOLEAN` | Whether the user has successfully completed their KYC. | ~98% True, ~2% False (simulating onboarding drop-offs). |
| `kyc_completion_days` | `INTEGER` | Days taken between signup and KYC completion. | 0 to 30. Heavily skewed towards 0-2 days (simulating fast, paperless KYC). `-1` if `kyc_completed` is False. |

## Inter-Column Dependencies & Logic

1. **Age vs. Occupation**:
   - `Student` occupation only occurs for ages 18-24.
   - `Homemaker` and `Self-Employed` generally increase in likelihood with higher ages.
   - `Salaried - Private` peaks in the 25-35 age bracket.

2. **Occupation vs. Income**:
   - **Student / Unemployed**: Exclusively restricted to `No Income` or `<1L`.
   - **Salaried - Government**: Tends to fall within the mid-tier slabs (`3L-5L` through `10L-20L`); caps exist reflecting realistic government pay scales.
   - **Salaried - Private**: Spans all brackets but is concentrated in middle-to-high income slabs.
   - **Self-Employed/Business**: Widest variance, capturing both lower incomes (small shop owners) and very high incomes (`50L+`).

3. **Age vs. Investment Experience**:
   - Users aged 18-19 are strictly limited to `First-time Investor` or `0-1 years`.
   - Experience logically aligns with the maximum time the user could have been legally investing (since turning 18).

4. **Demographics vs. Risk Profile**:
   - **Younger / Gig Economy**: Students and Freelancers skew significantly towards `Aggressive`.
   - **Stable / Older Demographics**: Homemakers, Government Employees, and users aged 45+ skew heavily towards `Conservative`.
   - General retail investors mostly default to `Moderate`.

## Deliverables Created
- `data/raw/users.csv`: Raw CSV output.
- `db/groww_retention.db`: SQLite database containing the `users` table.
- `data/raw/users.sql`: SQL dump of the database schema and data.

## Table: `portfolio_snapshots`

The `portfolio_snapshots` table simulates the weekly portfolio evolution for every user over a 52-week period, starting from their individual `signup_date`.

### Schema Details

| Column Name | Data Type | Description | Generation Constraints |
| :--- | :--- | :--- | :--- |
| `snapshot_id` | `INTEGER` | Primary Key. | Sequential auto-incrementing integer. |
| `user_id` | `VARCHAR` | Foreign Key. | References `user_id` in the `users` table. |
| `snapshot_date` | `DATE` | End of the trading week. | Weekly intervals starting on the first Friday on or after the user's `signup_date`. |
| `market_phase` | `VARCHAR` | The global market regime for this week. | Bull, Bear, Correction, Steady, Recovery. Drives baseline drift and volatility. |
| `portfolio_value` | `DECIMAL(15,2)`| The total market value of the user's portfolio. | Evolves based on previous week's value, market conditions, user risk profile, and monthly SIP deposits. Cannot be negative. |
| `invested_value` | `DECIMAL(15,2)`| Cumulative money explicitly invested by the user. | Only increases when a deposit (e.g. SIP) is made. Unaffected by market movements. |
| `weekly_change_pct` | `DECIMAL(6,2)` | Percentage movement of the portfolio this week. | Determined by market phase, risk profile (determines volatility scale), and experience level. |
| `weekly_cash_flow` | `DECIMAL(15,2)`| Cash flow deposited into the portfolio this week. | Derived from user demographics. (Recommended ML Feature). |

## Portfolio Evolution Logic

- **Initialization**: Initial investments are explicitly anchored to the user's `annual_income` bracket and `occupation`. Students or lower-income users start with smaller portfolios compared to Business Owners.
- **Single Source of Truth**: The `portfolio_snapshots` table is completely subservient to the `market_events` table. `snapshot_date` strictly maps to existing dates in the market table.
- **Market Sensitivity**:
  - `weekly_change_pct` represents the market return on capital (excluding manual deposits/withdrawals for that specific week).
  - **Aggressive Users**: Multiply the global market return by ~1.3x to 1.6x. If the market is up +2%, they might see +3%; if the market is down -2%, they might see -3%.
  - **Conservative Users**: Dampen the global market return to ~0.4x to 0.7x. They experience much lower volatility and smaller swings.
- **Experience Modifiers**: Experienced investors (3+ years) experience lower idiosyncratic noise in their weekly returns, representing better diversification. First-time investors have higher noise.
- **Cash Flows**:
  - `invested_value` ONLY increases due to explicit actions (SIP deposits, manual 'buy the dip' investments) or decreases due to rare withdrawals. Market movements NEVER change `invested_value`.
  - Monthly SIPs occur every 4 weeks. The probability and amount are constrained by income slabs.
  - Manual investments have a slightly higher probability of occurring during `Correction` or `Bear` market phases.

## Table: `transactions`

The `transactions` table contains the full ledger of synthetic trades, SIP payments, and deposits/withdrawals for each user. It simulates how users behave and react to their own portfolio state and external market conditions.

### Schema Details

| Column Name | Data Type | Description | Generation Constraints |
| :--- | :--- | :--- | :--- |
| `transaction_id` | `VARCHAR` | Primary Key. | Auto-incrementing identifier (e.g., T0000001). |
| `user_id` | `VARCHAR` | Foreign Key. | References `user_id` in the `users` table. |
| `transaction_date` | `DATE` | Execution date. | Must be greater than or equal to `signup_date` + `kyc_completion_days`. |
| `transaction_type` | `VARCHAR` | Action performed. | `BUY`, `SELL`, `DEPOSIT`, `WITHDRAWAL`, `SIP_PAYMENT`, `SIP_PAUSE`, `SIP_RESUME`, `SIP_CANCEL`. |
| `instrument_type` | `VARCHAR` | Asset class (if applicable). | `MUTUAL_FUND`, `STOCK`, `ETF`, `GOLD`. NULL for DEPOSIT/WITHDRAWAL/SIP_lifecycle. Cannot be GOLD for First-Time or Low-Income users. |
| `sip_id` | `VARCHAR` | Link to SIP mandate. | Format `SIP0001`. NULL for discretionary trades. |
| `amount` | `DECIMAL(15,2)` | Rupee value. | Driven by `annual_income` bracket. |
| `units` | `DECIMAL(15,4)` | Units purchased/sold. | Calculated based on synthetic NAV/Price per instrument. NULL if transaction FAILED. |
| `transaction_status`| `VARCHAR` | Execution result. | `SUCCESS`, `FAILED`, `CANCELLED`. FAILED rates are inversely proportional to income (simulate insufficient funds). |

## Transactions Documentation

- **Dataset Path**: `data/raw/transactions.csv` (and `.sql`)
- **Scale**: Proportional to 50k users (with ~28.9% natural zero-transaction drop-off representing inactive signups). WIDE variance in transaction frequency (10s to 100s per active user).
- **Behavioral Mechanics**:
  - `SIP_PAYMENT`: Forms the bulk of long-term conservative investments (Mutual Funds). Governed by a lifecycle (`ACTIVE`, `PAUSED`, `RESUME`, `CANCELLED`).
  - `BUY` / `SELL`: Discretionary orders. Dominate the activity of Young + Aggressive + First-Time investors.
  - **Market Drivers**: Bear markets increase the probability of `SELL` and `SIP_PAUSE`. Bull markets encourage `BUY` and `SIP_RESUME`.
  - **Portfolio Drivers**: If a user is facing a 15%+ loss in their `portfolio_value`, the probability of `SELL` jumps up (panic selling). If they are up 25%+, `SELL` probability also jumps (profit booking).
- **Affordability Enforcement**: The `amount` column is bounded strictly by `annual_income`. Lower income users have smaller order sizes, and they never purchase `GOLD`. Low-income students also see a much higher rate of `FAILED` transactions due to insufficient funds.

## Additional Deliverables Created
- `data/raw/portfolio_snapshots.csv`: Raw CSV output (~2.6M rows).
- Updated SQLite DB with `portfolio_snapshots` table.

## Table: `market_events`

The `market_events` table simulates the macroeconomic environment of the Indian equity market on a weekly basis from January 2022 to December 2027. It serves as the foundational "weather system" that drives portfolio movements, user behavior, and downstream churn indicators.

### Schema Details

| Column Name | Data Type | Description | Generation Constraints |
| :--- | :--- | :--- | :--- |
| `market_week_id` | `INTEGER` | Primary Key. | Sequential auto-incrementing integer (1 to 313). |
| `snapshot_date` | `DATE` | End of the trading week (Fridays). | Weekly intervals starting `2022-01-07` through `2027-12-31`. |
| `market_phase` | `VARCHAR` | Global market regime. | Allowed values: `Bull`, `Correction`, `Bear`, `Recovery`, `Sideways`. Generated via Markov Chain. |
| `nifty_weekly_return_pct` | `DECIMAL(6,2)` | Weekly movement of the overall market. | Normally distributed based on `market_phase` (e.g., Bull generates positive returns, Bear generates negative). |
| `market_volatility` | `VARCHAR` | Uncertainty in the market. | `Low`, `Medium`, `High`. Tied strictly to `market_phase`. |
| `market_sentiment` | `VARCHAR` | Overall investor psychology. | `Very Positive`, `Positive`, `Neutral`, `Negative`, `Very Negative`. Derived directly from `fear_greed_index`. |
| `fear_greed_index` | `INTEGER` | Market psychology score (0-100). | Random walk bounded between 0 and 100, drifting toward a target dictated by the `market_phase`. |
| `news_intensity` | `VARCHAR` | Dominance of financial news. | `Low`, `Medium`, `High`. Dependent on `market_phase`. |
| `major_market_event` | `VARCHAR` | Specific significant events. | Usually "No Major Event". Randomly injected based on `news_intensity` and `market_phase` (e.g., Interest Rate Cut mostly in Bull). |

## Inter-Column Dependencies & Logic (Market Events)

1. **State Machine (Market Phase)**:
   - Market phases are generated using a defined transition matrix to simulate momentum and cyclic behavior (e.g. `Bull` -> `Correction` -> `Bear` -> `Recovery` -> `Sideways` -> `Bull`). It strictly avoids alternating unrealistically between `Bull` and `Bear` directly.

2. **Fear-Greed Index**:
   - The index evolves smoothly week-over-week (no sudden random jumps) but experiences drift depending on the market phase. A `Bull` market pulls the index towards 85 (Greed), while a `Bear` market pulls it towards 15 (Extreme Fear).
   - `market_sentiment` is 100% deterministically mapped from this index (e.g., 0-25 -> Very Negative).

3. **Returns and Volatility**:
   - `nifty_weekly_return_pct` is sampled from different normal distributions depending on the phase.
   - `market_volatility` is highly correlated with the phase; `Bear` and `Correction` have high chances of `High` volatility, whereas `Bull` and `Sideways` are predominantly `Low` or `Medium`.

## Additional Deliverables Created
- `data/raw/market_events.csv`: Raw CSV output (313 rows).
- Updated SQLite DB with `market_events` table.
- `data/raw/market_events.sql`: SQL dump for the table.
