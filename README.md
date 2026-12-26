# Zippto Night Owl — Profitability & Experiment Analysis

Analysis of Zippto's midnight-to-4 AM delivery pilot (4 cities, 16 night-enabled stores, 8 weeks post-launch from **28 Sep 2026**).

## Key Findings
- **Night orders lose money** at **₹-21.52/order** vs. **₹+97.17/order** during the day.
- **None of the 4 cities is margin-positive at night**: Bengaluru (₹-1.77), Mumbai (₹-9.41), Gurugram (₹-50.65), Hyderabad (₹-52.14).
- **Free delivery's +14.85% lift is a novelty effect**: lift decayed from **+36.57% (Week 1)** to **-0.03% (Week 8)**.
- **Organic night demand is sticky**: **85.72%** repeat rate and **80.31%** on-time delivery.

## 12 Business Questions — Summary
| # | Question | Answer |
|---:|---|---|
| 1 | Delivered orders (all 16 weeks) | 316,981 |
| 2 | Net GMV by city since launch (ranked) | Bengaluru ₹3.21 Cr, Mumbai ₹2.92 Cr, Gurugram ₹1.70 Cr, Hyderabad ₹1.68 Cr |
| 3 | Night order share since launch | 16.89% |
| 4 | AOV (GMV) since launch | Night ₹475.08 \| Day ₹575.30 |
| 5 | On-time % since launch | Night 80.31% \| Day 66.58% |
| 6 | CM per order since launch | Night ₹-21.52 \| Day ₹+97.17 |
| 7 | Most negative night CM city | Hyderabad (₹-52.14) |
| 8 | Night repeat rate (≥2 orders) | 85.72% |
| 9 | Refund rate (refunded GMV / GMV) | Night 2.72% \| Day 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows in UTC | 102,224 |
| 12 | Free delivery vs Control lift | 0.7467 vs 0.6501 (**+14.85%**) |

## Files
- `analysis.py` — Full cleaning, unit economics, and A/B test script.
- `app.py` — Interactive Streamlit dashboard.
- `requirements.txt` — Python dependencies.
