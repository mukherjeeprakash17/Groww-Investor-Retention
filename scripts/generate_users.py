import os
import sqlite3
import numpy as np
import pandas as pd
from datetime import timedelta
import config
import time

# --- CONFIGURATION ---
TOTAL_TARGET_USERS = 50000
SEED = 42

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data', 'raw')
DB_DIR = os.path.join(BASE_DIR, 'db')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(DB_DIR, exist_ok=True)

CSV_PATH = os.path.join(DATA_DIR, 'users.csv')
DB_PATH = os.path.join(DB_DIR, 'groww_retention.db')
SQL_DUMP_PATH = os.path.join(DATA_DIR, 'users.sql')
SUMMARY_PATH = os.path.join(BASE_DIR, 'dataset_summary.md')
LOG_PATH = os.path.join(BASE_DIR, 'generation_log.md')

np.random.seed(SEED)

# --- GENERATION FUNCTIONS (PROBABILISTIC CASCADE) ---

def get_signup_date():
    days_in_window = (config.SIGNUP_END - config.SIGNUP_START).days
    random_days = np.random.randint(0, days_in_window + 1)
    return (config.SIGNUP_START + timedelta(days=random_days)).strftime("%Y-%m-%d")

def get_age():
    r = np.random.rand()
    if r < 0.58:
        return np.random.randint(18, 31)
    elif r < 0.85:
        return np.random.randint(31, 46)
    else:
        return np.random.randint(46, 66)

def get_occupation(age):
    if age <= 21:
        choices = ["Student", "Freelancer/Gig Worker", "Salaried - Private", "Unemployed"]
        probs = [0.70, 0.20, 0.05, 0.05]
    elif age <= 30:
        choices = ["Salaried - Private", "Student", "Freelancer/Gig Worker", "Self-Employed/Business", "Unemployed", "Homemaker"]
        probs = [0.55, 0.15, 0.15, 0.10, 0.03, 0.02]
    elif age <= 45:
        choices = ["Salaried - Private", "Self-Employed/Business", "Salaried - Government", "Freelancer/Gig Worker", "Homemaker", "Unemployed"]
        probs = [0.45, 0.25, 0.15, 0.05, 0.08, 0.02]
    else:
        choices = ["Self-Employed/Business", "Salaried - Government", "Homemaker", "Salaried - Private", "Unemployed"]
        probs = [0.35, 0.35, 0.15, 0.13, 0.02]
    return np.random.choice(choices, p=probs)

def get_income(age, occ):
    if occ == "Student":
        choices = ["No Income", "<1L", "1L-3L"]
        probs = [0.75, 0.20, 0.05]
    elif occ == "Unemployed":
        choices = ["No Income", "<1L"]
        probs = [0.80, 0.20]
    elif occ == "Homemaker":
        choices = ["No Income", "<1L", "1L-3L"]
        probs = [0.60, 0.30, 0.10]
    elif occ == "Salaried - Government":
        choices = ["3L-5L", "5L-10L", "10L-20L", "20L-50L", "50L+"]
        probs = [0.10, 0.45, 0.35, 0.08, 0.02]
    elif occ == "Salaried - Private":
        if age <= 25:
            choices = ["<1L", "1L-3L", "3L-5L", "5L-10L", "10L-20L"]
            probs = [0.05, 0.25, 0.40, 0.25, 0.05]
        else:
            choices = ["1L-3L", "3L-5L", "5L-10L", "10L-20L", "20L-50L", "50L+"]
            probs = [0.05, 0.15, 0.30, 0.30, 0.15, 0.05]
    elif occ == "Self-Employed/Business":
        if age <= 25:
            choices = ["<1L", "1L-3L", "3L-5L", "5L-10L", "10L-20L"]
            probs = [0.15, 0.30, 0.35, 0.15, 0.05]
        else:
            choices = ["1L-3L", "3L-5L", "5L-10L", "10L-20L", "20L-50L", "50L+"]
            probs = [0.05, 0.15, 0.20, 0.30, 0.20, 0.10]
    elif occ == "Freelancer/Gig Worker":
        choices = ["<1L", "1L-3L", "3L-5L", "5L-10L", "10L-20L", "20L-50L"]
        probs = [0.15, 0.30, 0.30, 0.15, 0.08, 0.02]
    else:
        choices = ["No Income"]
        probs = [1.0]
    return np.random.choice(choices, p=probs)

def get_experience(age):
    if age == 18:
        choices = ["First-time Investor", "0-1 years", "1-3 years", "3+ years"]
        probs = [0.995, 0.005, 0.0, 0.0]
    elif age <= 20:
        choices = ["First-time Investor", "0-1 years", "1-3 years", "3+ years"]
        probs = [0.85, 0.14, 0.01, 0.0]
    elif age <= 24:
        choices = ["First-time Investor", "0-1 years", "1-3 years", "3+ years"]
        probs = [0.65, 0.25, 0.096, 0.004]
    else:
        choices = ["First-time Investor", "0-1 years", "1-3 years", "3+ years"]
        probs = [0.55, 0.22, 0.14, 0.09]
    return np.random.choice(choices, p=probs)

def get_risk_profile(age, occ, inc, exp):
    score = 0
    
    # Age factor (younger = higher risk)
    if age < 30: score += 2
    elif age < 45: score += 1
    elif age >= 45: score -= 1
    
    # Occupation factor
    if occ in ["Salaried - Government", "Homemaker", "Unemployed"]: score -= 2
    elif occ in ["Student", "Freelancer/Gig Worker"]: score += 1
    elif occ == "Self-Employed/Business": score += 1
    
    # Experience factor (Strengthened for experienced investors)
    if exp == "3+ years": score += 3
    elif exp == "1-3 years": score += 1
    elif exp == "First-time Investor": score -= 2
    
    # Income factor
    if inc in ["50L+", "20L-50L", "10L-20L"]: score += 1
    elif inc in ["No Income", "<1L"]: score -= 1

    # Add some randomness
    score += np.random.randint(-1, 2)
    
    if score >= 4:
        choices = ["Aggressive", "Moderate"]
        probs = [0.8, 0.2]
    elif score >= 1:
        choices = ["Moderate", "Aggressive", "Conservative"]
        probs = [0.6, 0.3, 0.1]
    else:
        choices = ["Conservative", "Moderate"]
        probs = [0.7, 0.3]
        
    return np.random.choice(choices, p=probs)

def get_kyc_status():
    is_completed = np.random.choice([True, False], p=[0.98, 0.02])
    if is_completed:
        r = np.random.rand()
        if r < 0.80:
            days = np.random.randint(0, 4)
        elif r < 0.95:
            days = np.random.randint(4, 11)
        else:
            days = np.random.randint(11, 31)
        return True, days
    else:
        return False, -1

# --- CONSTRAINT-BASED VALIDATION ENGINE ---

def validate_age_occupation(age, occ):
    if age >= 45 and occ == "Student": return False
    if age <= 21 and occ == "Salaried - Government": return False
    if age <= 21 and occ == "Homemaker": return False
    if age <= 23 and occ == "Self-Employed/Business": return False
    return True

def validate_income_occupation(inc, occ):
    if occ == "Student" and inc in ["5L-10L", "10L-20L", "20L-50L", "50L+"]: return False
    if occ == "Homemaker" and inc in ["3L-5L", "5L-10L", "10L-20L", "20L-50L", "50L+"]: return False
    if occ == "Unemployed" and inc not in ["No Income", "<1L"]: return False
    if occ == "Salaried - Government" and inc in ["No Income", "<1L"]: return False
    return True

def validate_age_experience(age, exp):
    # Hard bounds
    if age <= 20 and exp == "3+ years": return False
    if age <= 18 and exp in ["1-3 years", "3+ years"]: return False
    
    # Soft bounds for rare combinations (further probability penalty)
    if 21 <= age <= 24 and exp == "3+ years":
        if np.random.rand() > 0.05: # 95% chance to reject even if generated
            return False
    return True

def validate_income_age(inc, age):
    if age < 22 and inc == "50L+": return False
    
    # Soft bound for very young high earners
    if age <= 20 and inc in ["20L-50L", "50L+"]:
        if np.random.rand() > 0.0000005: 
            return False
    return True

def validate_risk(risk, age, occ, inc, exp):
    if risk == "Aggressive" and age >= 60 and occ == "Salaried - Government": return False
    if risk == "Aggressive" and inc == "No Income": return False
    
    # Soft penalty to pull First-time away from aggressive if they are older or lower income
    if exp == "First-time Investor" and risk == "Aggressive":
        if age > 30 and inc in ["No Income", "<1L", "1L-3L"]:
            if np.random.rand() > 0.1: # 90% chance to reject
                return False
    return True

def validate_student_constraints(age, occ, inc, exp):
    if occ == "Student":
        if inc not in ["No Income", "<1L", "1L-3L"]: return False
        if exp == "3+ years": return False
    return True

def validate_user(row):
    age, occ, inc, exp, risk = row['age'], row['occupation'], row['annual_income'], row['investment_experience'], row['risk_profile']
    
    if not validate_age_occupation(age, occ): return False
    if not validate_income_occupation(inc, occ): return False
    if not validate_age_experience(age, exp): return False
    if not validate_income_age(inc, age): return False
    if not validate_student_constraints(age, occ, inc, exp): return False
    if not validate_risk(risk, age, occ, inc, exp): return False
    
    return True

# --- MAIN EXECUTION ---

def main():
    print(f"Targeting {TOTAL_TARGET_USERS} users...")
    
    new_rows = []
    rejected_count = 0
    current_id_val = 1
    
    start_time = time.time()
    
    while len(new_rows) < TOTAL_TARGET_USERS:
        signup = get_signup_date()
        age = get_age()
        occ = get_occupation(age)
        inc = get_income(age, occ)
        exp = get_experience(age)
        risk = get_risk_profile(age, occ, inc, exp)
        kyc_comp, kyc_days = get_kyc_status()
        
        row = {
            "user_id": f"U{str(current_id_val).zfill(6)}",
            "signup_date": signup,
            "age": age,
            "occupation": occ,
            "annual_income": inc,
            "investment_experience": exp,
            "risk_profile": risk,
            "kyc_completed": kyc_comp,
            "kyc_completion_days": kyc_days
        }
        
        if validate_user(row):
            new_rows.append(row)
            current_id_val += 1
        else:
            rejected_count += 1
            
        if len(new_rows) % 10000 == 0 and len(new_rows) > 0 and len(new_rows) == current_id_val - 1:
            print(f"  Generated {len(new_rows)} / {TOTAL_TARGET_USERS} users...")
            
    final_df = pd.DataFrame(new_rows)
    end_time = time.time()
    
    print("\n--- Dataset-Level Validation ---")
    warnings = []
    
    # Verify exact constraints
    assert final_df['user_id'].nunique() == TOTAL_TARGET_USERS, "Duplicate user_ids found!"
    assert final_df.isnull().sum().sum() == 0, "Null values found!"
    assert final_df['signup_date'].min() >= config.SIGNUP_START.strftime("%Y-%m-%d"), "Signup date before window"
    assert final_df['signup_date'].max() <= config.SIGNUP_END.strftime("%Y-%m-%d"), "Signup date after window"
    
    # Check distributions
    age_18_30 = (final_df['age'] <= 30).mean() * 100
    age_31_45 = ((final_df['age'] > 30) & (final_df['age'] <= 45)).mean() * 100
    age_46_65 = (final_df['age'] > 45).mean() * 100
    if not (53 <= age_18_30 <= 62): warnings.append(f"Age 18-30 is {age_18_30:.1f}% (Target 55-60%)")
    if not (23 <= age_31_45 <= 32): warnings.append(f"Age 31-45 is {age_31_45:.1f}% (Target 25-30%)")
    if not (8 <= age_46_65 <= 17): warnings.append(f"Age 46-65 is {age_46_65:.1f}% (Target 10-15%)")
        
    for w in warnings:
        print(f"[WARNING] {w}")
    if not warnings:
        print("[PASS] All demographic distributions within ±2% tolerance.")
        
    print(f"\nExporting to CSV at {CSV_PATH}...")
    final_df.to_csv(CSV_PATH, index=False)
    
    print(f"Exporting to SQLite Database at {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    final_df.to_sql('users', conn, if_exists='replace', index=False)
    
    print(f"Dumping SQL to {SQL_DUMP_PATH}...")
    with open(SQL_DUMP_PATH, 'w', encoding='utf-8') as f:
        for line in conn.iterdump():
            f.write(f"{line}\n")
    conn.close()

    # --- REPORTING ---
    
    def map_income(inc_str):
        mapping = {
            "No Income": 0, "<1L": 50000, "1L-3L": 200000, "3L-5L": 400000,
            "5L-10L": 750000, "10L-20L": 1500000, "20L-50L": 3500000, "50L+": 6000000
        }
        return mapping.get(inc_str, 0)
        
    final_df['approx_income_num'] = final_df['annual_income'].apply(map_income)
    
    # Feature for Crosstabs
    final_df['age_group'] = pd.cut(final_df['age'], bins=[17, 20, 24, 30, 45, 100], labels=["18-20", "21-24", "25-30", "31-45", "46+"])
    
    total_generated = TOTAL_TARGET_USERS + rejected_count
    acceptance_rate = (TOTAL_TARGET_USERS / total_generated) * 100 if total_generated > 0 else 0

    summary_md = f"""# Synthetic User Dataset Summary

## Overall Generation Stats
- **Total Users Generated**: {TOTAL_TARGET_USERS}
- **Rejected Rows**: {rejected_count}
- **Acceptance Rate**: {acceptance_rate:.2f}%

## Demographic Distributions

### Age Distribution
- **18-30 (Target 55-60%)**: {age_18_30:.2f}%
- **31-45 (Target 25-30%)**: {age_31_45:.2f}%
- **46-65 (Target 10-15%)**: {age_46_65:.2f}%

### Occupation Counts
{final_df['occupation'].value_counts(normalize=True).mul(100).round(2).astype(str).add('%').to_markdown()}

### Risk Profile Counts
{final_df['risk_profile'].value_counts(normalize=True).mul(100).round(2).astype(str).add('%').to_markdown()}

### Investment Experience Counts
{final_df['investment_experience'].value_counts(normalize=True).mul(100).round(2).astype(str).add('%').to_markdown()}

## Cross-Validation Reports (Crosstabs)

### Age Group × Experience
{pd.crosstab(final_df['age_group'], final_df['investment_experience']).to_markdown()}

### Age Group × Occupation
{pd.crosstab(final_df['age_group'], final_df['occupation']).to_markdown()}

### Occupation × Income
{pd.crosstab(final_df['occupation'], final_df['annual_income']).to_markdown()}

### Experience × Risk Profile
{pd.crosstab(final_df['investment_experience'], final_df['risk_profile']).to_markdown()}

### Income Bracket × Risk Profile
{pd.crosstab(final_df['annual_income'], final_df['risk_profile']).to_markdown()}

## Financial Metrics

### Average Annual Income by Occupation (Approximated midpoint)
{final_df.groupby('occupation')['approx_income_num'].mean().apply(lambda x: f"₹{{:,.0f}}".format(x)).to_markdown()}

- **Overall Average Income**: ₹{final_df['approx_income_num'].mean():,.0f}
- **Overall Median Income**: ₹{final_df['approx_income_num'].median():,.0f}

## Platform Metrics
- **Signup Window**: {config.SIGNUP_START.strftime("%Y-%m-%d")} to {config.SIGNUP_END.strftime("%Y-%m-%d")}
- **KYC Completed**: {(final_df['kyc_completed'].mean() * 100):.2f}%

### Validation Summary
"""
    if warnings:
        summary_md += "The following distributions deviated beyond ±2% tolerance:\\n"
        for w in warnings:
            summary_md += f"- {w}\\n"
    else:
        summary_md += "All required demographic distributions are strictly within ±2% tolerance limits.\\n"

    with open(SUMMARY_PATH, 'w', encoding='utf-8') as f:
        f.write(summary_md)
        
    log_md = f"""# Generation Log

- **Run Time**: {time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}
- **Generation Duration**: {end_time - start_time:.2f} seconds
- **Rows Generated**: {TOTAL_TARGET_USERS}
- **Rows Rejected**: {rejected_count}
- **Acceptance Rate**: {acceptance_rate:.2f}%
- **Validation Pass Count**: {TOTAL_TARGET_USERS} (100% of accepted rows)

## Validation Engine Output
✓ Checked Duplicate `user_id` (0 duplicates found)
✓ Checked missing/null values (0 nulls found)
✓ Enforced Strict Age-Occupation business rules
✓ Enforced Strict Occupation-Income business rules
✓ Enforced Soft penalties for extreme age-experience outliers
✓ Dataset-level distribution validations executed

## Warnings
"""
    if warnings:
        for w in warnings: log_md += f"- {w}\\n"
    else:
        log_md += "- None. All distributions within expected tolerance.\\n"

    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        f.write(log_md)

    print("\\nSuccessfully generated dataset and saved all artifacts.")
    print(f"Total rows rejected during strict validation: {rejected_count}")
    print(f"Generation completed in {end_time - start_time:.2f}s")
    
    # Specific targeted check requested
    age_18_20_exp = final_df[(final_df['age'] <= 20) & (final_df['investment_experience'] == '3+ years')]
    age_21_24_exp = final_df[(final_df['age'] >= 21) & (final_df['age'] <= 24) & (final_df['investment_experience'] == '3+ years')]
    print(f"\\n--- Specialized Verification ---")
    print(f"18-20 yr olds with 3+ yrs experience: {len(age_18_20_exp)} users")
    print(f"21-24 yr olds with 3+ yrs experience: {len(age_21_24_exp)} users")

if __name__ == "__main__":
    main()
