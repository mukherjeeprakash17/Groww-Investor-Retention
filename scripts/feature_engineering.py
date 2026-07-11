

# print(df.groupby("panic_label")["obs_return_pct"].mean())
# print(df.groupby("panic_label")["obs_sell_buy_view_ratio"].mean())

# # print(pd.crosstab(df["investment_experience"],
# #             df["panic_label"],
# #             normalize="index"))

# # # print(df.groupby("panic_label")["obs_notif_ctr"].mean())
# # print(df.groupby("panic_label")["obs_avg_portfolio_views"].mean())

# numeric = df.select_dtypes(include="number")

# corr = numeric.corr()
# print(corr.shape)
# print(corr)

"""
# Feature Engineering + EDA — Groww Panic Prediction Model
# Assumes: df = your master dataset already loaded as a pandas DataFrame.
# Run this top to bottom. Every step prints its output so you can check it
# looks right before moving to the next one — don't skip the print statements.
# """

# import pandas as pd
# import numpy as np
# import matplotlib.pyplot as plt

# pd.set_option('display.max_columns', None)
"""
Feature Engineering + EDA — Groww Panic Prediction Model
Assumes: df = your master dataset already loaded as a pandas DataFrame.
Run this top to bottom. Every step prints its output so you can check it
looks right before moving to the next one — don't skip the print statements.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
df=pd.read_csv("data/processed/master_dataset_final_clean.csv")

pd.set_option('display.max_columns', None)

# # ============================================================
# STEP 0: Basic sanity checks — always look at your data first
# ============================================================
print("=" * 60)
print("STEP 0: SANITY CHECKS")
print("=" * 60)

print("Shape:", df.shape)

print("\nColumn types:")
print(df.dtypes)

print("\nAny missing values? (should be none if you used the cleaned file)")
nulls = df.isnull().sum()
print(nulls[nulls > 0] if nulls.sum() > 0 else "None — good.")

print("\nDuplicate user_id check:")
print(df['user_id'].duplicated().sum(), "duplicates found")

print("\nTarget label distribution:")
print(df['panic_label'].value_counts())
print(df['panic_label'].value_counts(normalize=True).round(3))


# ============================================================
# STEP 1: EDA — check whether your hypotheses actually hold
# This is the evidence that goes in your deck, independent of the model.
# ============================================================
print("\n" + "=" * 60)
print("STEP 1: EDA")
print("=" * 60)

# 1a. Does portfolio cushion predict panic?
# Expectation: active_panic and disengaged should show LOWER obs_return_pct
# (thinner cushion going in) than no_panic and engaged_holder.
print("\n[1a] Average pre-correction return %, by label (lower = thinner cushion):")
print(df.groupby('panic_label')['obs_return_pct'].mean().round(2).sort_values())

# 1b. Does being a first-time investor increase panic rate?
# Expectation: 'First-time Investor' row should show higher active_panic +
# disengaged percentages than the more experienced rows.
print("\n[1b] Label breakdown (%) by investment experience:")
print((pd.crosstab(df['investment_experience'], df['panic_label'], normalize='index') * 100).round(1))

# 1c. Does the sell/buy view ratio separate the classes?
# Expectation: active_panic should have the highest ratio — already
# leaning toward the exit before the correction even started.
print("\n[1c] Average sell/buy page view ratio, by label:")
print(df.groupby('panic_label')['obs_sell_buy_view_ratio'].mean().round(2).sort_values())

# 1c-follow-up: if 1c came back opposite of expectation (active_panic
# LOWEST instead of highest), check whether it's actually a first-time-investor
# confound — first-timers may just browse every page less, sell page included.
print("\n[1c-followup] Average sell/buy view ratio, by investment experience:")
print(df.groupby('investment_experience')['obs_sell_buy_view_ratio'].mean().round(2))
print("(If 'First-time Investor' is notably lower than the rest here too, the")
print(" 1c result is likely explained by general inexperience, not a genuine")
print(" reversal of the original hypothesis — worth stating exactly that way.)")

# 1d. Correlation check — find features that move almost identically
# together, useful for deciding what's redundant in Step 2.
numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
print("\n[1d] Features most correlated with obs_return_pct:")
print(df[numeric_cols].corr()['obs_return_pct'].sort_values(ascending=False).round(2))

# 1e. Quick visual — return % distribution by label
fig, ax = plt.subplots(figsize=(8, 5))
df.boxplot(column='obs_return_pct', by='panic_label', ax=ax)
ax.set_title('Pre-correction return % by panic label')
ax.set_ylabel('obs_return_pct')
plt.suptitle('')
plt.tight_layout()
plt.savefig('eda_return_pct_by_label.png')
print("\nSaved chart: eda_return_pct_by_label.png")
plt.close()


# ============================================================
# STEP 2: Feature engineering
# ============================================================
print("\n" + "=" * 60)
print("STEP 2: FEATURE ENGINEERING")
print("=" * 60)

# 2a. Drop columns that are IDs / bookkeeping, not predictive signal.
# Keep a copy of user_id separately in case you need to trace a row back
# to a specific user later (e.g. for the dashboard drilldown).
user_ids = df['user_id'].copy()
df_features = df.drop(columns=['user_id', 'first_investment_date'])
print("\n[2a] Dropped id/bookkeeping columns. Shape now:", df_features.shape)

# 2b. Encode the target label as numbers — models need numbers, not text.
# Using a fixed mapping (not an automatic one) so we control the order
# and can always translate a prediction back to a readable label.
label_map = {
    'no_panic': 0,
    'engaged_holder': 1,
    'disengaged': 2,
    'active_panic': 3
}
df_features['panic_label_encoded'] = df_features['panic_label'].map(label_map)
print("\n[2b] Label encoding:")
print(df_features[['panic_label', 'panic_label_encoded']].drop_duplicates().sort_values('panic_label_encoded'))

# 2c. One-hot encode the categorical demographic columns.
# drop_first=True avoids creating a redundant column (e.g. if you know
# someone isn't Salaried/Business/Professional/Other, they must be Student —
# no need for a 5th column to say so).
categorical_cols = ['occupation', 'annual_income', 'investment_experience', 'risk_profile']
df_encoded = pd.get_dummies(df_features, columns=categorical_cols, drop_first=True)
# Clean column names for XGBoost compatibility
df_encoded.columns = (
    df_encoded.columns
    .str.replace("<", "less_than_", regex=False)
    .str.replace(">", "greater_than_", regex=False)
    .str.replace("[", "(", regex=False)
    .str.replace("]", ")", regex=False)
)

print("\n[2c] Shape after one-hot encoding:", df_encoded.shape)

# 2d. Money columns are heavily right-skewed (confirmed via boxplot — a
# handful of users invest 5-10x the typical amount). Raw skewed values
# destabilize a linear model's coefficients, so log-transform them for
# logistic regression. XGBoost doesn't need this — tree splits are
# rank-based, skew doesn't matter there.
log_transform_cols = ['obs_total_invested', 'obs_cost_basis', 'obs_portfolio_value']
for col in log_transform_cols:
    df_encoded[col + '_log'] = np.log1p(df_encoded[col])
print("\n[2d] Added log-transformed versions:", [c + '_log' for c in log_transform_cols])

# 2e. Build TWO feature lists.
# Logistic regression gets the ratios/log versions only, not the raw pairs
# they were built from — feeding both versions of the same information to a
# linear model makes its coefficients unstable and hard to interpret.
# XGBoost gets everything raw — tree models handle correlated and skewed
# features fine, no transform needed.
redundant_for_logistic = [
    'obs_notif_received', 'obs_notif_clicked',
    'obs_avg_sell_views', 'obs_avg_buy_views',
    'obs_avg_portfolio_views', 'obs_avg_app_opens',
    'obs_txn_count', 'obs_avg_session_minutes',                                 # near-duplicate of obs_buy_sip_count
    'obs_total_invested', 'obs_cost_basis', 'obs_portfolio_value'  # replaced by the _log versions
]
# kept for logistic: obs_notif_ctr, obs_sell_buy_view_ratio,
# obs_portfolio_check_intensity, obs_buy_sip_count, obs_return_pct,
# and the three _log columns added above

drop_always = ['panic_label', 'panic_label_encoded']

logistic_features = [c for c in df_encoded.columns
                      if c not in redundant_for_logistic and c not in drop_always]
xgboost_features = [c for c in df_encoded.columns
                     if c not in drop_always and not c.endswith('_log')]

print(f"\n[2e] Logistic regression feature count: {len(logistic_features)}")
print(f"XGBoost feature count: {len(xgboost_features)}")




# ============================================================
# STEP 3: Train/test split — stratified, so the small classes
# (engaged_holder, disengaged — only ~1,000-1,400 users each) don't end up
# almost empty in either the train or test set by random chance.
# ============================================================
print("\n" + "=" * 60)
print("STEP 3: TRAIN/TEST SPLIT")
print("=" * 60)

from sklearn.model_selection import train_test_split

X_logistic = df_encoded[logistic_features]
X_xgboost = df_encoded[xgboost_features]
y = df_encoded['panic_label_encoded']

X_train_log, X_test_log, y_train, y_test = train_test_split(
    X_logistic, y, test_size=0.2, stratify=y, random_state=42
)
X_train_xgb, X_test_xgb, _, _ = train_test_split(
    X_xgboost, y, test_size=0.2, stratify=y, random_state=42
)
# same random_state and same stratify column means both splits line up
# on the same rows — y_train/y_test work for either feature set

print("\nTrain shape:", X_train_xgb.shape)
print("Test shape:", X_test_xgb.shape)

print("\nLabel balance in train set (should match the full dataset's %):")
print(y_train.value_counts(normalize=True).round(3).sort_index())
print("\nLabel balance in test set:")
print(y_test.value_counts(normalize=True).round(3).sort_index())


# ============================================================
# STEP 4: Save everything for the next step (model training)
# ============================================================
print("\n" + "=" * 60)
print("STEP 4: SAVING OUTPUTS")
print("=" * 60)

X_train_log.to_csv('X_train_logistic.csv', index=False)
X_test_log.to_csv('X_test_logistic.csv', index=False)
X_train_xgb.to_csv('X_train_xgboost.csv', index=False)
X_test_xgb.to_csv('X_test_xgboost.csv', index=False)
y_train.to_csv('y_train.csv', index=False)
y_test.to_csv('y_test.csv', index=False)

import json
with open('label_map.json', 'w') as f:
    json.dump(label_map, f)

print("\nSaved: X_train_logistic.csv, X_test_logistic.csv,")
print("       X_train_xgboost.csv, X_test_xgboost.csv,")
print("       y_train.csv, y_test.csv, label_map.json")
print("\nDone. Ready for model training.")