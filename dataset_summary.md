# Synthetic User Dataset Summary

## Overall Generation Stats
- **Total Users Generated**: 50000
- **Rejected Rows**: 1918
- **Acceptance Rate**: 96.31%

## Demographic Distributions

### Age Distribution
- **18-30 (Target 55-60%)**: 56.59%
- **31-45 (Target 25-30%)**: 27.88%
- **46-65 (Target 10-15%)**: 15.53%

### Occupation Counts
| occupation             | proportion   |
|:-----------------------|:-------------|
| Salaried - Private     | 38.0%        |
| Student                | 16.82%       |
| Self-Employed/Business | 15.74%       |
| Freelancer/Gig Worker  | 11.47%       |
| Salaried - Government  | 9.68%        |
| Homemaker              | 5.23%        |
| Unemployed             | 3.05%        |

### Risk Profile Counts
| risk_profile   | proportion   |
|:---------------|:-------------|
| Moderate       | 42.15%       |
| Conservative   | 40.74%       |
| Aggressive     | 17.1%        |

### Investment Experience Counts
| investment_experience   | proportion   |
|:------------------------|:-------------|
| First-time Investor     | 61.89%       |
| 0-1 years               | 20.68%       |
| 1-3 years               | 11.41%       |
| 3+ years                | 6.02%        |

## Cross-Validation Reports (Crosstabs)

### Age Group × Experience
| age_group   |   0-1 years |   1-3 years |   3+ years |   First-time Investor |
|:------------|------------:|------------:|-----------:|----------------------:|
| 18-20       |         580 |          37 |          0 |                  5919 |
| 21-24       |        2050 |         793 |          1 |                  5527 |
| 25-30       |        2947 |        1764 |       1046 |                  7630 |
| 31-45       |        3057 |        2030 |       1275 |                  7577 |
| 46+         |        1705 |        1083 |        686 |                  4293 |

### Age Group × Occupation
| age_group   |   Freelancer/Gig Worker |   Homemaker |   Salaried - Government |   Salaried - Private |   Self-Employed/Business |   Student |   Unemployed |
|:------------|------------------------:|------------:|------------------------:|---------------------:|-------------------------:|----------:|-------------:|
| 18-20       |                    1342 |           0 |                       0 |                  343 |                        0 |      4493 |          358 |
| 21-24       |                    1594 |         147 |                       0 |                 3804 |                      226 |      2283 |          317 |
| 25-30       |                    2079 |         241 |                       0 |                 7627 |                     1399 |      1635 |          406 |
| 31-45       |                     719 |        1044 |                    2118 |                 6252 |                     3525 |         0 |          281 |
| 46+         |                       0 |        1185 |                    2722 |                  976 |                     2719 |         0 |          165 |

### Occupation × Income
| occupation             |   10L-20L |   1L-3L |   20L-50L |   3L-5L |   50L+ |   5L-10L |   <1L |   No Income |
|:-----------------------|----------:|--------:|----------:|--------:|-------:|---------:|------:|------------:|
| Freelancer/Gig Worker  |       451 |    1706 |        95 |    1772 |      0 |      882 |   828 |           0 |
| Homemaker              |         0 |     235 |         0 |       0 |      0 |        0 |   804 |        1578 |
| Salaried - Government  |      1675 |       0 |       395 |     477 |     77 |     2216 |     0 |           0 |
| Salaried - Private     |      4394 |    2029 |      2068 |    4164 |    644 |     5427 |   276 |           0 |
| Self-Employed/Business |      2223 |     496 |      1506 |    1266 |    681 |     1629 |    68 |           0 |
| Student                |         0 |     469 |         0 |       0 |      0 |        0 |  1893 |        6049 |
| Unemployed             |         0 |       0 |         0 |       0 |      0 |        0 |   305 |        1222 |

### Experience × Risk Profile
| investment_experience   |   Aggressive |   Conservative |   Moderate |
|:------------------------|-------------:|---------------:|-----------:|
| 0-1 years               |         2402 |           2637 |       5300 |
| 1-3 years               |         2053 |           1121 |       2533 |
| 3+ years                |         1797 |            288 |        923 |
| First-time Investor     |         2299 |          16326 |      12321 |

### Income Bracket × Risk Profile
| annual_income   |   Aggressive |   Conservative |   Moderate |
|:----------------|-------------:|---------------:|-----------:|
| 10L-20L         |         2198 |           2901 |       3644 |
| 1L-3L           |         1173 |           1629 |       2133 |
| 20L-50L         |         1074 |           1258 |       1732 |
| 3L-5L           |         1609 |           2866 |       3204 |
| 50L+            |          378 |            418 |        606 |
| 5L-10L          |         1603 |           4437 |       4114 |
| <1L             |          516 |           2013 |       1645 |
| No Income       |            0 |           4850 |       3999 |

## Financial Metrics

### Average Annual Income by Occupation (Approximated midpoint)
| occupation             | approx_income_num   |
|:-----------------------|:--------------------|
| Freelancer/Gig Worker  | ₹481,671            |
| Homemaker              | ₹33,321             |
| Salaried - Government  | ₹1,283,017          |
| Salaried - Private     | ₹1,255,049          |
| Self-Employed/Business | ₹1,845,501          |
| Student                | ₹22,405             |
| Unemployed             | ₹9,987              |

- **Overall Average Income**: ₹952,666
- **Overall Median Income**: ₹400,000

## Platform Metrics
- **Signup Window**: 2023-07-01 to 2024-06-30
- **KYC Completed**: 97.92%

### Validation Summary
All required demographic distributions are strictly within ±2% tolerance limits.\n