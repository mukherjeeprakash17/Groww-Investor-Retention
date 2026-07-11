"""
Model Training — Groww Panic Prediction Model
Run feature_engineerin first — this script loads the files
it saves (X_train/X_test/y_train/y_test for both logistic and xgboost).
# """

# import pandas as pd
# import numpy as np
# import json
# import matplotlib.pyplot as plt

# # ============================================================
# # STEP 0: Load everything the feature engineering script saved
# # ============================================================
# X_train_log = pd.read_csv('X_train_logistic.csv')
# X_test_log = pd.read_csv('X_test_logistic.csv')
# X_train_xgb = pd.read_csv('X_train_xgboost.csv')
# X_test_xgb = pd.read_csv('X_test_xgboost.csv')
# y_train = pd.read_csv('y_train.csv').squeeze()
# y_test = pd.read_csv('y_test.csv').squeeze()

# with open('label_map.json') as f:
#     label_map = json.load(f)
# label_names = {v: k for k, v in label_map.items()}   # reverse lookup: 0 -> 'no_panic', etc.

# print("Loaded. Train size:", len(X_train_xgb), " Test size:", len(X_test_xgb))


# # ============================================================
# # STEP 1: Baseline — Logistic Regression
# # Interpretable anchor. Look at the coefficients directly before trusting
# # the fancier model — this is where you check "expected direction" against
# # what actually came out.
# # ============================================================
# print("\n" + "=" * 60)
# print("STEP 1: LOGISTIC REGRESSION (baseline)")
# print("=" * 60)

# from sklearn.linear_model import LogisticRegression
# from sklearn.preprocessing import StandardScaler

# # Scale features first — logistic regression coefficients aren't comparable
# # to each other unless everything is on the same scale.
# scaler = StandardScaler()
# X_train_log_scaled = scaler.fit_transform(X_train_log)
# X_test_log_scaled = scaler.transform(X_test_log)

# log_model = LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42)
# log_model.fit(X_train_log_scaled, y_train)

# # Coefficients per class — one row per class, one column per feature.
# # Positive coefficient = higher feature value pushes TOWARD that class.
# coef_df = pd.DataFrame(log_model.coef_, columns=X_train_log.columns,
#                         index=[label_names[i] for i in log_model.classes_])
# print("\nTop 5 features pushing toward active_panic:")
# print(coef_df.loc['active_panic'].sort_values(ascending=False).head())
# print("\nTop 5 features pushing toward disengaged:")
# print(coef_df.loc['disengaged'].sort_values(ascending=False).head())

# from sklearn.metrics import classification_report
# log_preds = log_model.predict(X_test_log_scaled)
# print("\nLogistic regression performance on test set:")
# print(classification_report(y_test, log_preds, target_names=[label_names[i] for i in sorted(label_names)]))


# # ============================================================
# # STEP 2: Main model — XGBoost, multiclass
# # ============================================================
# print("\n" + "=" * 60)
# print("STEP 2: XGBOOST (main model)")
# print("=" * 60)

# from xgboost import XGBClassifier
# for col in X_train_xgb.columns:
#     if "[" in col or "]" in col or "<" in col:
#         print(col)
# xgb_model = XGBClassifier(
#     objective='multi:softprob',
#     num_class=len(label_map),
#     max_depth=5,
#     n_estimators=200,
#     learning_rate=0.05,
#     eval_metric='mlogloss',
#     random_state=42
# )
# xgb_model.fit(X_train_xgb, y_train)

# xgb_preds = xgb_model.predict(X_test_xgb)
# print("\nXGBoost performance on test set:")
# print(classification_report(y_test, xgb_preds, target_names=[label_names[i] for i in sorted(label_names)]))

# # Confusion matrix — shows exactly which classes get confused with which
# from sklearn.metrics import confusion_matrix
# cm = confusion_matrix(y_test, xgb_preds)
# cm_df = pd.DataFrame(cm,
#                       index=[label_names[i] for i in sorted(label_names)],
#                       columns=[label_names[i] for i in sorted(label_names)])
# print("\nConfusion matrix (rows = actual, columns = predicted):")
# print(cm_df)


# # ============================================================
# # STEP 3: Re-run XGBoost WITHOUT investment_experience
# # investment_experience dominated the EDA (47.2% panic rate for first-timers
# # vs <1% for everyone else) — worth checking what else matters once that
# # one feature is controlled for, for a more nuanced deck slide.
# # ============================================================
# print("\n" + "=" * 60)
# print("STEP 3: XGBOOST WITHOUT investment_experience (secondary signals)")
# print("=" * 60)

# experience_cols = [c for c in X_train_xgb.columns if c.startswith('investment_experience_')]
# X_train_no_exp = X_train_xgb.drop(columns=experience_cols)
# X_test_no_exp = X_test_xgb.drop(columns=experience_cols)

# xgb_no_exp = XGBClassifier(
#     objective='multi:softprob',
#     num_class=len(label_map),
#     max_depth=5,
#     n_estimators=200,
#     learning_rate=0.05,
#     eval_metric='mlogloss',
#     random_state=42
# )
# xgb_no_exp.fit(X_train_no_exp, y_train)
# preds_no_exp = xgb_no_exp.predict(X_test_no_exp)
# print("\nPerformance without investment_experience:")
# print(classification_report(y_test, preds_no_exp, target_names=[label_names[i] for i in sorted(label_names)]))


# # ============================================================
# # STEP 4: SHAP — feature importance for the main model
# # This is the chart for your deck.
# # # ============================================================
# # print("\n" + "=" * 60)
# # print("STEP 4: SHAP FEATURE IMPORTANCE")
# # print("=" * 60)

# # import shap

# # explainer = shap.TreeExplainer(xgb_model)
# # shap_values = explainer.shap_values(X_test_xgb)

# # # Summary plot across all classes
# # shap.summary_plot(shap_values, X_test_xgb, class_names=[label_names[i] for i in sorted(label_names)],
# #                    show=False)
# # plt.tight_layout()
# # plt.savefig('shap_summary_all_classes.png')
# # plt.close()
# # print("\nSaved: shap_summary_all_classes.png")

# # # Focused plot for active_panic specifically (index 3) and disengaged (index 2)
# # # — these are the two most product-relevant classes to explain
# # for class_idx, class_name in [(3, 'active_panic'), (2, 'disengaged')]:
# #     shap.summary_plot(shap_values[:, :, class_idx] if len(np.array(shap_values).shape) == 3 else shap_values[class_idx],
# #                        X_test_xgb, show=False)
# #     plt.title(f'SHAP — {class_name}')
# #     plt.tight_layout()
# #     plt.savefig(f'shap_{class_name}.png')
# #     plt.close()
# #     print(f"Saved: shap_{class_name}.png")

# print("\n" + "=" * 60)
# print("STEP 4: XGBOOST FEATURE IMPORTANCE")
# print("=" * 60)

# feature_importance = pd.DataFrame({
#     "Feature": X_train_xgb.columns,
#     "Importance": xgb_model.feature_importances_
# })

# feature_importance = feature_importance.sort_values(
#     by="Importance",
#     ascending=False
# )

# print("\nTop 20 Important Features:")
# print(feature_importance.head(20))

# plt.figure(figsize=(10,8))
# plt.barh(
#     feature_importance.head(20)["Feature"][::-1],
#     feature_importance.head(20)["Importance"][::-1]
# )
# plt.xlabel("Importance Score")
# plt.title("Top 20 Feature Importances (XGBoost)")
# plt.tight_layout()
# plt.savefig("xgboost_feature_importance.png")
# plt.close()

# print("Saved: xgboost_feature_importance.png")
# # ============================================================
# # STEP 5: Save the trained model + predictions for the segmentation step
# # ============================================================
# print("\n" + "=" * 60)
# print("STEP 5: SAVING MODEL + PREDICTIONS")
# print("=" * 60)

# import pickle
# with open('xgb_model.pkl', 'wb') as f:
#     pickle.dump(xgb_model, f)

# # Predicted probabilities for every test-set user — this becomes the input
# # to the segmentation/intervention-mapping step
# proba = xgb_model.predict_proba(X_test_xgb)
# proba_df = pd.DataFrame(proba, columns=[label_names[i] for i in sorted(label_names)])
# proba_df['predicted_label'] = [label_names[p] for p in xgb_preds]
# proba_df.to_csv('test_set_predictions.csv', index=False)

# print("\nSaved: xgb_model.pkl, test_set_predictions.csv")
# print("\nDone. Ready for segmentation + intervention mapping.")




"""
Model Training — Groww Panic Prediction Model
Run 13_feature_engineering_and_eda.py first — this script loads the files
it saves (X_train/X_test/y_train/y_test for both logistic and xgboost).
"""

import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt

# ============================================================
# STEP 0: Load everything the feature engineering script saved
# ============================================================
X_train_log = pd.read_csv('X_train_logistic.csv')
X_test_log = pd.read_csv('X_test_logistic.csv')
X_train_xgb = pd.read_csv('X_train_xgboost.csv')
X_test_xgb = pd.read_csv('X_test_xgboost.csv')
y_train = pd.read_csv('y_train.csv').squeeze()
y_test = pd.read_csv('y_test.csv').squeeze()

with open('label_map.json') as f:
    label_map = json.load(f)
label_names = {v: k for k, v in label_map.items()}   # reverse lookup: 0 -> 'no_panic', etc.

print("Loaded. Train size:", len(X_train_xgb), " Test size:", len(X_test_xgb))


# ============================================================
# STEP 1: Baseline — Logistic Regression
# Interpretable anchor. Look at the coefficients directly before trusting
# the fancier model — this is where you check "expected direction" against
# what actually came out.
# ============================================================
print("\n" + "=" * 60)
print("STEP 1: LOGISTIC REGRESSION (baseline)")
print("=" * 60)

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

# Scale features first — logistic regression coefficients aren't comparable
# to each other unless everything is on the same scale.
scaler = StandardScaler()
X_train_log_scaled = scaler.fit_transform(X_train_log)
X_test_log_scaled = scaler.transform(X_test_log)

log_model = LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42)
log_model.fit(X_train_log_scaled, y_train)

# Coefficients per class — one row per class, one column per feature.
# Positive coefficient = higher feature value pushes TOWARD that class.
coef_df = pd.DataFrame(log_model.coef_, columns=X_train_log.columns,
                        index=[label_names[i] for i in log_model.classes_])
print("\nTop 5 features pushing toward active_panic:")
print(coef_df.loc['active_panic'].sort_values(ascending=False).head())
print("\nTop 5 features pushing toward disengaged:")
print(coef_df.loc['disengaged'].sort_values(ascending=False).head())

from sklearn.metrics import classification_report
log_preds = log_model.predict(X_test_log_scaled)
print("\nLogistic regression performance on test set:")
print(classification_report(y_test, log_preds, target_names=[label_names[i] for i in sorted(label_names)]))


# ============================================================
# STEP 2: Main model — XGBoost, multiclass
# ============================================================
print("\n" + "=" * 60)
print("STEP 2: XGBOOST (main model)")
print("=" * 60)

from xgboost import XGBClassifier

xgb_model = XGBClassifier(
    objective='multi:softprob',
    num_class=len(label_map),
    max_depth=5,
    n_estimators=200,
    learning_rate=0.05,
    eval_metric='mlogloss',
    random_state=42
)
xgb_model.fit(X_train_xgb, y_train)

xgb_preds = xgb_model.predict(X_test_xgb)
print("\nXGBoost performance on test set:")
print(classification_report(y_test, xgb_preds, target_names=[label_names[i] for i in sorted(label_names)]))

# Confusion matrix — shows exactly which classes get confused with which
from sklearn.metrics import confusion_matrix
cm = confusion_matrix(y_test, xgb_preds)
cm_df = pd.DataFrame(cm,
                      index=[label_names[i] for i in sorted(label_names)],
                      columns=[label_names[i] for i in sorted(label_names)])
print("\nConfusion matrix (rows = actual, columns = predicted):")
print(cm_df)


# ============================================================
# STEP 2b: Same XGBoost, but with class-balanced sample weights.
# engaged_holder and disengaged are only ~4-5% of the data each, and
# XGBoost (unlike sklearn's LogisticRegression) doesn't auto-rebalance —
# this tests whether weighting improves their recall.
# ============================================================
print("\n" + "=" * 60)
print("STEP 2b: XGBOOST WITH CLASS-BALANCED SAMPLE WEIGHTS")
print("=" * 60)

from sklearn.utils.class_weight import compute_sample_weight
sample_weights = compute_sample_weight(class_weight='balanced', y=y_train)

xgb_weighted = XGBClassifier(
    objective='multi:softprob',
    num_class=len(label_map),
    max_depth=5,
    n_estimators=200,
    learning_rate=0.05,
    eval_metric='mlogloss',
    random_state=42
)
xgb_weighted.fit(X_train_xgb, y_train, sample_weight=sample_weights)
weighted_preds = xgb_weighted.predict(X_test_xgb)
print("\nXGBoost (class-balanced) performance on test set:")
print(classification_report(y_test, weighted_preds, target_names=[label_names[i] for i in sorted(label_names)]))
print("\nCompare this to Step 2's numbers above — check whether recall improved")
print("on engaged_holder/disengaged, and how much precision was traded away for it.")
print("Whichever version has the better trade-off for your use case is the one to keep.")


# ============================================================
# STEP 3: Re-run XGBoost WITHOUT investment_experience
# investment_experience dominated the EDA (47.2% panic rate for first-timers
# vs <1% for everyone else) — worth checking what else matters once that
# one feature is controlled for, for a more nuanced deck slide.
# ============================================================
print("\n" + "=" * 60)
print("STEP 3: XGBOOST WITHOUT investment_experience (secondary signals)")
print("=" * 60)

experience_cols = [c for c in X_train_xgb.columns if c.startswith('investment_experience_')]
X_train_no_exp = X_train_xgb.drop(columns=experience_cols)
X_test_no_exp = X_test_xgb.drop(columns=experience_cols)

xgb_no_exp = XGBClassifier(
    objective='multi:softprob',
    num_class=len(label_map),
    max_depth=5,
    n_estimators=200,
    learning_rate=0.05,
    eval_metric='mlogloss',
    random_state=42
)
xgb_no_exp.fit(X_train_no_exp, y_train)
preds_no_exp = xgb_no_exp.predict(X_test_no_exp)
print("\nPerformance without investment_experience:")
print(classification_report(y_test, preds_no_exp, target_names=[label_names[i] for i in sorted(label_names)]))

print("\n" + "=" * 60)
print("STEP 4: XGBOOST FEATURE IMPORTANCE")
print("=" * 60)

feature_importance = pd.DataFrame({
    "Feature": X_train_xgb.columns,
    "Importance": xgb_model.feature_importances_
})

feature_importance = feature_importance.sort_values(
    by="Importance",
    ascending=False
)

print("\nTop 20 Important Features:")
print(feature_importance.head(20))

plt.figure(figsize=(10,8))
plt.barh(
    feature_importance.head(20)["Feature"][::-1],
    feature_importance.head(20)["Importance"][::-1]
)
plt.xlabel("Importance Score")
plt.title("Top 20 Feature Importances (XGBoost)")
plt.tight_layout()
plt.savefig("xgboost_feature_importance.png")
plt.close()

print("Saved: xgboost_feature_importance.png")

# ============================================================
# STEP 4: SHAP — feature importance for the main model
# This is the chart for your deck.
# ============================================================
# print("\n" + "=" * 60)
# print("STEP 4: SHAP FEATURE IMPORTANCE")
# print("=" * 60)

# import shap

# explainer = shap.TreeExplainer(xgb_model)
# shap_values = explainer.shap_values(X_test_xgb)

# # Summary plot across all classes
# shap.summary_plot(shap_values, X_test_xgb, class_names=[label_names[i] for i in sorted(label_names)],
#                    show=False)
# plt.tight_layout()
# plt.savefig('shap_summary_all_classes.png')
# plt.close()
# print("\nSaved: shap_summary_all_classes.png")

# # Focused plot for active_panic specifically (index 3) and disengaged (index 2)
# # — these are the two most product-relevant classes to explain
# for class_idx, class_name in [(3, 'active_panic'), (2, 'disengaged')]:
#     shap.summary_plot(shap_values[:, :, class_idx] if len(np.array(shap_values).shape) == 3 else shap_values[class_idx],
#                        X_test_xgb, show=False)
#     plt.title(f'SHAP — {class_name}')
#     plt.tight_layout()
#     plt.savefig(f'shap_{class_name}.png')
#     plt.close()
#     print(f"Saved: shap_{class_name}.png")


# ============================================================
# STEP 5: Save the trained model + predictions for the segmentation step
# ============================================================
print("\n" + "=" * 60)
print("STEP 5: SAVING MODEL + PREDICTIONS")
print("=" * 60)

import pickle
with open('xgb_model.pkl', 'wb') as f:
    pickle.dump(xgb_model, f)

# Predicted probabilities for every test-set user — this becomes the input
# to the segmentation/intervention-mapping step
proba = xgb_model.predict_proba(X_test_xgb)
proba_df = pd.DataFrame(proba, columns=[label_names[i] for i in sorted(label_names)])
proba_df['actual_label'] = [label_names[a] for a in y_test]
proba_df['hard_predicted_label'] = [label_names[p] for p in xgb_preds]   # kept for reference only
proba_df.to_csv('test_set_predictions.csv', index=False)
print("\nSaved: xgb_model.pkl, test_set_predictions.csv")

# ============================================================
# STEP 6: Threshold trade-off — precision vs recall at different
# confidence cutoffs, per class. This is what lets the business pick
# "how sure does the model need to be before we act" per segment,
# instead of being stuck with whatever .predict() defaults to.
# ============================================================
print("\n" + "=" * 60)
print("STEP 6: THRESHOLD TRADE-OFF PER CLASS")
print("=" * 60)
 
from sklearn.metrics import precision_recall_curve
 
y_test_arr = np.array(y_test)
for class_idx, class_name in label_names.items():
    y_true_binary = (y_test_arr == class_idx).astype(int)
    y_scores = proba[:, class_idx]
    precisions, recalls, thresholds = precision_recall_curve(y_true_binary, y_scores)
 
    print(f"\n--- {class_name} ---")
    # show precision/recall at a few sample thresholds so you can see the shape
    # of the trade-off without staring at the full curve
    for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        idx = np.searchsorted(thresholds, t)
        if idx < len(precisions):
            print(f"  threshold={t:.1f}  ->  precision={precisions[idx]:.2f}  recall={recalls[idx]:.2f}")
 
    # also save the full curve as a chart per class
    plt.figure(figsize=(6, 4))
    plt.plot(recalls, precisions)
    plt.xlabel('Recall')
    plt.ylabel('Precision')
    plt.title(f'Precision-Recall trade-off: {class_name}')
    plt.tight_layout()
    plt.savefig(f'pr_curve_{class_name}.png')
    plt.close()
 
print("\nSaved pr_curve_<class>.png for all 4 classes.")
print("Pick a threshold per class based on how costly a false positive is")
print("for that segment's intervention — see the chat explanation for the")
print("reasoning (active_panic can favor recall, engaged_holder/disengaged")
print("should favor precision since their interventions are more proactive).")
print("\nDone. Ready for segmentation + intervention mapping.")
 