"""
Segmentation + Intervention Mapping — Groww Panic Prediction Model
Run 14_model_training.py first — this script loads test_set_predictions.csv,
which has one row per user with a probability for each of the 4 classes.

Output: one table, one row per user, with a risk score, a segment, and a
recommended intervention. This is the actual product deliverable — the
model on its own isn't useful to Groww, this table is.
"""

import pandas as pd
import numpy as np

# ============================================================
# STEP 0: Load the probability output from model training
# ============================================================
proba_df = pd.read_csv('test_set_predictions.csv')
print("Loaded:", proba_df.shape)
print(proba_df.head())


# ============================================================
# STEP 1: Set per-class thresholds
# These are business decisions, not statistical ones — how confident does
# the model need to be before Groww acts, for each segment. Look at the
# pr_curve_<class>.png charts and the printed threshold table from
# 14_model_training.py Step 6 before picking these; the values below are
# reasonable starting points, not gospel.
#
# active_panic: lower threshold — missing a real panic case is costly,
#   and the intervention (Decision Coach) is a low-cost, in-the-moment nudge.
# engaged_holder / disengaged: higher threshold — the intervention is more
#   proactive outreach, and flooding users with unnecessary nudges has its
#   own cost, so we'd rather be more confident before acting.
# ============================================================
THRESHOLDS = {
    'active_panic': 0.35,
    'engaged_holder': 0.50,
    'disengaged': 0.50,
    'no_panic': 0.50,   # not really actionable, but kept for completeness
}

print("\nThresholds in use:")
for k, v in THRESHOLDS.items():
    print(f"  {k}: {v}")


# ============================================================
# STEP 2: Assign a segment per user based on thresholds
# A user can, in principle, clear more than one threshold — when that
# happens, prioritize by severity: active_panic > disengaged >
# engaged_holder > no_panic. That ordering reflects how costly it is to
# miss each one, not the model's confidence ranking.
# ============================================================
PRIORITY_ORDER = ['active_panic', 'disengaged', 'engaged_holder', 'no_panic']

def assign_segment(row):
    for label in PRIORITY_ORDER:
        if row[label] >= THRESHOLDS[label]:
            return label
    return 'no_panic'   # fallback if nothing clears its threshold

proba_df['assigned_segment'] = proba_df.apply(assign_segment, axis=1)

# WATCHLIST TIER: many users don't cross the action threshold but still
# have a meaningfully elevated score — e.g. 45% probability of disengaged
# is very different from 2%, even though neither crosses the 50% action
# bar. Without this, both look identical ("no_panic") in the output table.
# This catches them as "monitor" instead of silently discarding the signal.
WATCHLIST_THRESHOLDS = {
    'active_panic': 0.20,
    'disengaged': 0.25,
    'engaged_holder': 0.25,
}

def assign_watchlist(row):
    if row['assigned_segment'] != 'no_panic':
        return 'not_applicable'   # already got a real action segment
    for label in ['active_panic', 'disengaged', 'engaged_holder']:
        if row[label] >= WATCHLIST_THRESHOLDS[label]:
            return f'watch_{label}'
    return 'clear'

proba_df['risk_tier'] = proba_df.apply(assign_watchlist, axis=1)

print("\nRisk tier breakdown (only meaningful for users assigned no_panic):")
print(proba_df['risk_tier'].value_counts())


# ============================================================
# STEP 3: Map each segment to its intervention
# ============================================================
INTERVENTION_MAP = {
    'active_panic': 'Decision Coach',
    'engaged_holder': 'Market Companion',
    'disengaged': 'LifeOS',
    'no_panic': 'None',
}

proba_df['recommended_intervention'] = proba_df['assigned_segment'].map(INTERVENTION_MAP)

# risk_score = the model's confidence in whichever segment it assigned —
# a single number a PM can sort/filter by without needing to look at all
# 4 probability columns at once
proba_df['risk_score'] = proba_df.apply(lambda r: r[r['assigned_segment']], axis=1)


# ============================================================
# STEP 4: Build the final output table
# ============================================================
output_table = proba_df[[
    'assigned_segment', 'risk_tier', 'recommended_intervention', 'risk_score',
    'no_panic', 'active_panic', 'engaged_holder', 'disengaged',
    'actual_label'   # kept for validation only — wouldn't exist in real deployment
]].copy()
output_table.columns = [
    'segment', 'risk_tier', 'recommended_intervention', 'risk_score',
    'prob_no_panic', 'prob_active_panic', 'prob_engaged_holder', 'prob_disengaged',
    'actual_label_for_validation'
]

print("\nFinal output table preview:")
print(output_table.head(10))

output_table.to_csv('segmentation_output.csv', index=False)
print("\nSaved: segmentation_output.csv")


# ============================================================
# STEP 5: Quick validation — how well does the assigned segment match
# the actual label? This isn't a formal metric, just a sanity check that
# the thresholding logic produces something reasonable before it goes in
# a dashboard.
# ============================================================
print("\n" + "=" * 60)
print("STEP 5: SANITY CHECK")
print("=" * 60)

match_rate = (output_table['segment'] == output_table['actual_label_for_validation']).mean()
print(f"\nOverall match rate between assigned segment and actual label: {match_rate:.2%}")

print("\nBreakdown by actual label:")
for label in PRIORITY_ORDER:
    subset = output_table[output_table['actual_label_for_validation'] == label]
    if len(subset) > 0:
        correct = (subset['segment'] == label).mean()
        print(f"  {label}: {correct:.2%} correctly assigned ({len(subset)} users)")

print("\nDone. This table is what feeds the dashboard next.")