# Groww Investor Retention Platform

## Overview
Welcome to the Groww Investor Retention Platform! This project is designed to tackle a critical challenge in the investing world: **panic-driven churn**. During market downturns, many investors get anxious and hastily withdraw their funds, which can harm their long-term wealth creation. This platform uses behavioral data and machine learning to predict when an investor is about to panic and recommends proactive product interventions to retain them.

## What Does This Project Do?
This project acts as the "brain" behind a proactive retention strategy. Instead of waiting for an investor to withdraw their money and then trying to win them back, this platform:
1. **Monitors** behavioral warning signs (e.g., refreshing the portfolio obsessively, pausing SIPs, frequently viewing the sell page).
2. **Predicts** which users are at the highest risk of panic-withdrawing.
3. **Recommends** specific product interventions (like a 'Decision Coach' popup or educational 'Market Companion' content) tailored to the investor's specific behavioral persona.

## About the Dataset
The project relies on a comprehensive, simulated dataset that mimics realistic investor behavior on a platform like Groww before, during, and after a market correction. The data includes:
- **User Demographics:** Information like age, income bracket, and stated risk appetite.
- **Transactions & Portfolio:** History of buys, sells, SIP statuses, and daily portfolio snapshots.
- **Behavioral Events:** Detailed logs of app usage, such as how often a user opens the app, views their portfolio, clicks on the sell page, or interacts with notifications.

This rich combination of financial and behavioral data is what allows the predictive model to spot anxiety early.

## System Architecture
The project is built with a straightforward, easy-to-understand architecture:

1. **Data Layer (Storage & Generation):** Python scripts generate realistic user data, market events, and transactions, storing them in a structured format (like a local SQLite database or CSV files).
2. **Data Processing (Feature Engineering):** Raw data is processed into meaningful "features" or signals (e.g., calculating the average number of portfolio views per week).
3. **Machine Learning Engine:** An advanced AI model (XGBoost) analyzes these features to assign a "Panic Risk Score" to each investor.
4. **Segmentation Module:** Based on their scores and behaviors, investors are categorized into distinct personas (e.g., *Active Panic*, *Engaged Holder*, *Disengaged*, *No Panic*).
5. **Presentation Layer (Dashboard):** A highly visual, interactive Streamlit web application that business leaders and product managers can use to view the insights and recommended strategies.

## Complete Workflow
Here is how the entire system operates end-to-end:
1. **Market Correction Happens:** The stock market dips, causing a ripple of anxiety among investors.
2. **Behavior Captured:** The platform continuously logs how investors react (e.g., user starts checking their portfolio 10 times a day).
3. **Risk Predicted:** The Machine Learning model processes this behavior and flags the user as "High Risk".
4. **Persona Identified:** The system classifies the user into the **Active Panic** persona.
5. **Intervention Recommended:** The dashboard recommends deploying the **Decision Coach** intervention for this user before they hit the "Sell" button.
6. **Improved Retention:** The user receives the right guidance at the right time, preventing a hasty withdrawal and keeping them on track for long-term wealth.

## How to Get Started
If you are adopting or reading this project, you can easily spin it up on your own machine to see it in action!

### Prerequisites
Make sure you have Python installed on your computer.

### Step 1: Install Dependencies
Open your terminal or command prompt, navigate to the project folder, and install the required packages using the `requirements.txt` file:
```bash
pip install -r requirements.txt
```

### Step 2: Run the Dashboard
Start the interactive web application by running the following command:
```bash
streamlit run app.py
```

### Step 3: Explore the Platform
Once the command runs, it will provide a local URL (usually `http://localhost:8501`). Open this link in your web browser. 

You can use the sidebar to navigate through the platform:
- **Executive Overview:** See the high-level business metrics and how many users are at risk.
- **Investor Segmentation:** Dive into the data showing how the ML model separates different types of investors.
- **Persona Behaviour Profiles:** Understand the distinct habits of different investor groups.
- **Intervention Strategy:** View the final business recommendations mapping behaviors to product features.
