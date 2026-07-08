# Generation Summary - Synthetic Groww Users Dataset

This document summarizes the rationale, assumptions, and distribution choices made while generating the synthetic `users` dataset for the Groww Investor Retention Platform project.

## Goal

To construct a realistic, high-fidelity synthetic database of 15,000 retail investors that closely mirrors real-world demographics found on Indian fintech platforms like Groww. This base table serves as the foundation for a churn prediction and behavioral data science project.

## Why These Distributions Were Chosen

1. **Age (Young Skew)**:
   - **Rationale**: Indian retail investment apps have seen explosive growth primarily driven by Gen-Z and Millennials in Tier-2 and Tier-3 cities.
   - **Execution**: A custom weighted distribution was used to ensure roughly 58% of the user base falls within the 18-30 bracket.

2. **Signup Date (Market Boom Alignment)**:
   - **Rationale**: Fintech platforms do not acquire users linearly. Acquisition spikes during bull markets when retail FOMO (Fear Of Missing Out) is high.
   - **Execution**: The signup dates were binned into three phases. The 2023-2024 period was given a weight of `3x` compared to 2022 (`1x`), representing the massive retail participation boom in the Indian stock market during that period.

3. **Occupation & Demographics**:
   - **Rationale**: Groww’s user base is predominantly salaried professionals, but they also capture a massive segment of students and self-employed individuals who are onboarding into mutual funds and stocks for the first time.
   - **Execution**: Targets were set to ~40% Salaried-Private, ~15% Student, ~16% Self-Employed. Crucially, strict probabilistic mapping tied age to occupation (e.g. users above 25 cannot be students).

4. **Income (Slabs instead of Raw Numbers)**:
   - **Rationale**: Real onboarding systems rarely ask for exact income numbers, as it introduces noise and friction. They use categorical slabs.
   - **Execution**: Income brackets were heavily restricted based on occupation. This prevents anomalies like a 19-year-old student declaring 70 LPA in income, ensuring machine learning models later trained on this data don't learn nonsensical correlations.

5. **KYC Completion (Frictionless Onboarding)**:
   - **Rationale**: Groww markets a "sub-5-minute paperless KYC". Consequently, the vast majority of users should complete KYC instantly or within a couple of days.
   - **Execution**: ~70% of completed KYCs take 0-2 days. The remaining ~30% follow an exponential decay up to 30 days, representing edge cases (document mismatch, CKYC failures). A 2% absolute drop-off rate was added to represent users abandoning the funnel.

## Assumptions Made

- The "current date" context of the platform data is assumed to be early 2026, meaning the signup window generated is perfectly bounded between 2022 and 2025.
- Users strictly adhere to logical financial constraints (e.g., Unemployed individuals have zero or minimal income).
- Self-declared risk profiles accurately reflect a user's true risk appetite, driven by their age, income stability, and occupation.
- The dataset assumes a clean data ingestion pipeline where edge cases have been resolved, meaning there are no NULLs in critical demographic columns, only in behavioral/state columns (like KYC completion).

## How Relationships Were Enforced

The generation script (`generate_users.py`) did not use independent random variables for each column. Instead, it used a **conditional probabilistic cascade**:

1. **Age** was generated first.
2. **Occupation** probabilities were conditioned on the generated Age.
3. **Annual Income** probabilities were conditioned on the generated Occupation.
4. **Investment Experience** probabilities were conditioned on Age (ensuring young users are primarily beginners).
5. **Risk Profile** probabilities were conditioned on a matrix of Age and Occupation.

## resemblance to a Production Users Table

This dataset avoids the "uniform randomness" problem common in dummy data. By anchoring the data in real-world Indian demographic realities and enforcing cross-column integrity, this `users` table looks exactly like an anonymized snapshot from a production data warehouse (e.g., Snowflake or BigQuery) at a high-growth fintech startup. It is explicitly designed to allow for complex feature engineering (like identifying high-income beginners or aggressive-risk students) necessary for a sophisticated churn model.

## Portfolio Snapshots - Simulation Methodology

The `portfolio_snapshots` table simulates the 52-week financial journey of every user, starting from their individual `signup_date`. The objective is not mathematical asset pricing, but rather to generate believable behavioral data suitable for downstream Data Science and Product Analytics.

### 1. How Portfolio Evolution Works
Instead of generating random independent rows, every snapshot mathematically evolves from the prior week's snapshot. The return in a given week is a randomized shock built upon a baseline drift and volatility modifier. The portfolio value only grows through this market return and periodic SIP deposits.

### 2. Market Phases Influencing Returns
Market phases are constructed on a global timeline (2022-2027) so that all users active during a specific calendar week experience the same global macroeconomic event (e.g., the Q1 2022 Correction). 
- **Bull Markets**: Positive global drift (`mu`), normal volatility.
- **Corrections**: Negative global drift, higher volatility.
- **Steady**: Small positive drift, low volatility.
A user's `signup_date` is mapped to this global timeline so their first-year journey explicitly interacts with historical market regimes.

### 3. User Characteristics Influencing Volatility
- **Risk Profile**: Users with an `Aggressive` risk profile multiply the global volatility by 1.5x, causing wider portfolio swings. `Conservative` users multiply it by 0.5x, creating smoother curves.
- **Investment Experience**: `Experienced` investors (3+ years) have their volatility slightly dampened to simulate better diversification, whereas `First-time Investors` have amplified volatility to represent trend-chasing behaviors.

### 4. Monthly SIP Simulation
SIPs are simulated on a monthly cadence (every 4th week). 
- **Probability**: Tied to occupation and income. A `Student` has only a 10% chance of activating an SIP, whereas a `Salaried` professional earning `20L-50L` has an 80% chance.
- **Amount**: Constrained by the income slab (e.g., users earning `<1L` can only SIP ₹500-₹1000).
- When triggered, the SIP amount explicitly increases the `invested_value` and `portfolio_value`.

### 5. Validation and Data Quality
Every simulated trajectory is bound by strict validation rules to ensure data quality:
- Hard bounds on weekly returns prevent impossible portfolio jumps.
- A `max(0, ...)` floor prevents negative portfolio balances.
- `invested_value` is insulated from market movements, serving as a reliable baseline metric for user contributions.

This highly structured generation pipeline ensures that downstream SQL logic can effortlessly extract crucial ML features like `max_drawdown`, `weekly_cash_flow`, and `consecutive_down_weeks`.

## Market Events - The Synthetic "Weather System"

The `market_events` dataset acts as the foundational macroeconomic simulator for the entire retention ecosystem. Before any user portfolios or interactions are simulated, the platform establishes the historical market conditions.

### 1. Markov-Chain Phase Transitions
The core driver is a `market_phase` variable generated by a transition matrix rather than being completely randomized. This ensures that market conditions persist reasonably (momentum) and cycle realistically (e.g. `Bull` transitions frequently to `Correction`, but rarely straight to `Bear`). This gives the overall synthetic timeline an organic feel comparable to real world financial history between 2022 and 2027.

### 2. The Fear-Greed Bounded Drift
The `fear_greed_index` (0-100) acts as the primary behavioral metric linking macro conditions to simulated sentiment. It moves as a random walk bounded by 0 and 100, but crucially experiences drift dependent on the current market phase. This means that if a `Correction` starts, fear gradually increases over several weeks rather than dropping from 80 to 20 overnight.

### 3. Fully Dependent Variable Generation
Every attribute in `market_events` is inter-dependent:
- `market_sentiment` is deterministically derived from the `fear_greed_index`.
- `market_volatility` probabilities change based on the `market_phase` (e.g., Bear markets see vastly more "High" volatility than Sideways markets).
- `nifty_weekly_return_pct` uses phase-specific normal distributions to guarantee that macro descriptors match the simulated numerical returns.
- `major_market_event` occurs sparsely and its thematic relevance aligns with the phase (e.g. "Interest Rate Cuts" in Bull runs, "Recession Fears" in Bear markets).

This internal consistency ensures that downstream data science projects predicting churn will discover logical macro-economic relationships (e.g., "Users in Extreme Fear weeks with High Volatility have a 3x probability to pause SIPs").

## Transactions - The Behavioral Engine

The `transactions` table bridges the gap between static user demographics and the evolving market/portfolio state. It translates financial context into explicit user actions.

### 1. Probabilistic State Machines (SIP Lifecycle)
Instead of generating random independent events, SIPs are governed by a state machine (`ACTIVE`, `PAUSED`, `CANCELLED`). Transitions are probabilistically driven by the user's current portfolio state and market phases. For example, a user experiencing a 10% loss during a `Bear` market has a significantly elevated probability of transitioning their SIP from `ACTIVE` to `PAUSED`.

### 2. Discretionary Trades tied to Context
Discretionary `BUY` and `SELL` transactions are not uniformly distributed. 
- **Young, First-Time Aggressive Investors** exhibit "bursty" behavior, executing more frequent discretionary trades and reacting sharply to market swings.
- **Experienced Investors** exhibit "steady" behavior, trading less frequently and often buying the dip during `Bear` markets.
- **Profit Booking & Panic Selling**: A user sitting on a 25% profit is much more likely to execute a `SELL` (profit booking). Conversely, a user with a 15% drawdown has an elevated probability of panic selling.

### 3. Affordability and Failures
The simulation strictly enforces the reality of retail banking limits. The `amount` of any transaction is bounded by the user's `annual_income`. Moreover, users in the `<1L` or `No Income` brackets experience a much higher rate of `FAILED` transactions due to insufficient funds, introducing a crucial feature for downstream churn prediction models. 

### 4. Zero-Transaction Drop-offs
To ensure realism, ~28.9% of users who sign up never execute a single transaction. This natural drop-off represents "empty signups" or users who failed to convert, matching typical funnel metrics for consumer fintech apps.
