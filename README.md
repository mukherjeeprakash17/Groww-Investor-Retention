# Groww Investor Retention Platform

## Overview
Welcome to the Groww Investor Retention Platform! This project is designed to tackle a critical challenge in the investing world: **panic-driven churn**. During market downturns, many investors get anxious and hastily withdraw their funds, which can harm their long-term wealth creation. This platform uses behavioral data and machine learning to predict when an investor is about to panic and recommends proactive product interventions to retain them.

## What Does This Project Do?
This project acts as the "brain" behind a proactive retention strategy. Instead of waiting for an investor to withdraw their money and then trying to win them back, this platform:
1. **Monitors** behavioral warning signs (e.g., refreshing the portfolio obsessively, pausing SIPs, frequently viewing the sell page).
2. **Predicts** which users are at the highest risk of panic-withdrawing.
3. **Recommends** specific product interventions (like a 'Decision Coach' popup or educational 'Market Companion' content) tailored to the investor's specific behavioral persona.

## About the Dataset & SQL Tables
Since real financial data is highly sensitive and strictly regulated, this project is built entirely on a custom **synthetic dataset**. We wrote Python scripts to simulate realistic investor behaviors before, during, and after a simulated market crash. 

The raw synthetic data is structured into five core SQL tables:
- **`users`**: Contains demographic details (e.g., age, income bracket, self-declared risk appetite) and account creation dates.
- **`market_events`**: Tracks daily market performance (e.g., Nifty 50 index values) and identifies market phases (bull market, correction).
- **`transactions`**: A ledger of all user trades (lumpsum buys, panic sells, SIP executions).
- **`portfolio_snapshots`**: Daily snapshots of each user's portfolio value, calculated dynamically based on their transactions and market movements.
- **`user_events`**: Behavioral logs tracking app usage (e.g., daily app opens, portfolio views, sell page clicks, notifications interacted with).

## System Architecture
The project is built with a straightforward, easy-to-understand architecture:

```mermaid
flowchart TD
    %% Subgraphs for logical grouping
    subgraph Phase1 ["1. Data Generation & Storage (SQL)"]
        direction TB
        Sim[Python Simulation Scripts] -->|Generates CSVs| SQL[(SQLite Database)]
        SQL -->|SQL Joins| Master[Master Dataset]
    end

    subgraph Phase2 ["2. AI & Analytics Pipeline"]
        direction TB
        Master -->|Raw Data| FE[Feature Engineering]
        FE -->|Behavioral Signals| ML{{XGBoost Prediction Model}}
        ML -->|Risk Probabilities| Seg[Persona Segmentation]
    end

    subgraph Phase3 ["3. Product Strategy & UI"]
        direction TB
        Seg -->|Intervention Mapping| App[Streamlit Web Dashboard]
        App -->|Business Action| Goal(((Investor Retention)))
    end

    %% Cross-phase connections
    Phase1 --> Phase2
    Phase2 --> Phase3

    %% Styling
    style Phase1 fill:#f8f9fa,stroke:#dee2e6,stroke-width:2px,stroke-dasharray: 5 5
    style Phase2 fill:#f8f9fa,stroke:#dee2e6,stroke-width:2px,stroke-dasharray: 5 5
    style Phase3 fill:#f8f9fa,stroke:#dee2e6,stroke-width:2px,stroke-dasharray: 5 5
    
    classDef dataLayer fill:#e3f2fd,stroke:#1976d2,stroke-width:2px,color:#000
    classDef aiLayer fill:#e8f5e9,stroke:#388e3c,stroke-width:2px,color:#000
    classDef uiLayer fill:#fff3e0,stroke:#f57c00,stroke-width:2px,color:#000
    
    class Sim,SQL,Master dataLayer
    class FE,ML,Seg aiLayer
    class App,Goal uiLayer
```

1. **Data Layer (Storage & Generation):** Python scripts generate realistic user data, market events, and transactions, storing them in a structured format (like a local SQLite database or CSV files).
2. **Data Processing (Feature Engineering):** Raw data is processed into meaningful "features" or signals (e.g., calculating the average number of portfolio views per week).
3. **Machine Learning Engine:** An advanced AI model (XGBoost) analyzes these features to assign a "Panic Risk Score" to each investor.
4. **Segmentation Module:** Based on their scores and behaviors, investors are categorized into distinct personas (e.g., *Active Panic*, *Engaged Holder*, *Disengaged*, *No Panic*).
5. **Presentation Layer (Dashboard):** A highly visual, interactive Streamlit web application that business leaders and product managers can use to view the insights and recommended strategies.

## How to Adopt and Recreate This Project
If you are adopting or reading this project, here is exactly **which file does what** and the chronological order to run them to build the project from scratch.

### Prerequisites
Make sure you have Python installed, then install the required packages:
```bash
pip install -r requirements.txt
```

### Step 1: Generate the Synthetic Data
Navigate to the `scripts/` folder. Run these files in order to generate the raw CSV data (they will be saved in the `data/` folder):
1. `generate_market_events.py` - Simulates the stock market phases.
2. `generate_users.py` - Creates the virtual investors.
3. `generate_transactions.py` - Simulates their trading activity.
4. `generate_portfolio_snapshots.py` - Calculates their daily portfolio values.
5. `generate_user_events.py` - Generates their daily behavioral app usage logs.

### Step 2: Build the SQL Database
Now that you have the raw CSV files, you need to load them into a SQLite database.
1. **Import Tables**: Run `import_all_tables.sql` in your SQLite environment. This creates the tables mentioned above and imports the CSV data into them.
2. **Create Master Dataset**: Run `master_dataset.sql`. This is a massive SQL join that aggregates the 5 tables together into one flat view, representing each user's behavior and financial state right before the market correction.

### Step 3: Train the Machine Learning Model
Go back to running the Python scripts in the `scripts/` folder:
1. `feature_engineering.py` - Takes the master dataset, cleans it, and engineers specific ML features (like 'Sell Page Views in last 7 days').
2. `model_training.py` - Trains the XGBoost model to predict panic withdrawal risk and saves the trained model (`xgb_model.pkl`).
3. `segmentation_and_intervention_mapping.py` - Uses the model predictions to assign personas (e.g., Active Panic) and recommends product interventions.

### Step 4: Launch the Dashboard
Now that the data is generated, the model is trained, and users are segmented, you can view the final business presentation!
1. From the root directory, start the interactive web application:
   ```bash
   streamlit run app.py
   ```
2. Open the provided Local URL (usually `http://localhost:8501`) in your web browser. 

You can use the sidebar to navigate through the platform:
- **Executive Overview:** See the high-level business metrics and how many users are at risk.
- **Investor Segmentation:** Dive into the data showing how the ML model separates different types of investors.
- **Persona Behaviour Profiles:** Understand the distinct habits of different investor groups.
- **Intervention Strategy:** View the final business recommendations mapping behaviors to product features.
