# IKEA Gifting: Customer Analytics & RFM Segmentation

**Author:** Ganesh Mamidisethy  
**Tools:** Python (`pandas`) · SQL (SQL Server / SSMS) · Interactive HTML Dashboard & Power BI Theme

An end-to-end customer analytics project analyzing **1,067,371 raw retail transactions** (Dec 2009 – Dec 2011) to identify high-value customer segments, quantify 90-day churn risk, and deliver actionable retention recommendations.

> **Disclaimer:** *"IKEA Gifting"* is a fictional brand name used for this educational portfolio project built on the public **Online Retail II** dataset (UCI Machine Learning Repository, CC BY 4.0). It is not affiliated with IKEA.

---

## Executive Snapshot

| Metric | Value |
| --- | --- |
| **Raw Transaction Rows** | 1,067,371 |
| **Cleaned Transaction Rows** | 779,425 |
| **Unique Customers** | 5,878 (across 41 countries) |
| **Total Revenue (GBP)** | **£17.37M** (£17,374,804.25) |
| **Average Customer Value** | **£2,955.90** |
| **Overall Churn Rate (>90 days)** | **50.85%** (2,989 customers) |
| **Top Segment** | **Champions** — 22.1% of users drive **68.3%** of revenue (£11.86M) |

---

## Charts & Key Findings

![Revenue by RFM Segment](revenue_by_segment.svg)

![Monthly Revenue Trend](monthly_revenue_trend.svg)

![Churn Rate by Segment](churn_by_segment.svg)

### RFM Segment Summary

| Segment | Customers | Cust Share | Total Revenue | Rev Share | Avg Value | Churn % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Champions** | 1,297 | 22.1% | £11,859,591 | 68.3% | £9,144 | 0.0% |
| **Loyal** | 1,406 | 23.9% | £2,674,785 | 15.4% | £1,902 | 31.4% |
| **At Risk** | 824 | 14.0% | £1,589,384 | 9.2% | £1,929 | 100.0% |
| **Lost** | 1,523 | 25.9% | £654,427 | 3.8% | £430 | 100.0% |
| **New** | 443 | 7.5% | £392,267 | 2.3% | £885 | 0.0% |
| **Needs Attention** | 385 | 6.6% | £204,350 | 1.2% | £531 | 51.9% |

---

## Data Cleaning Steps (1,067,371 → 779,425 Rows)

1. Parsed mixed `YYYY-MM-DD` and `DD-MM-YYYY` `InvoiceDate` formats (**0 invalid dates**).
2. Removed **34,335** exact duplicate rows.
3. Removed **235,151** rows with missing `CustomerID`.
4. Removed **18,390** cancelled invoices (invoice numbers starting with `C`).
5. Removed **70** invalid rows with `Quantity <= 0` or `Price <= 0`.

---

## Recommended Business Actions

- **Protect Champions (1,297):** Prioritize VIP early access, loyalty perks, and dedicated support for the 22.1% of buyers generating 68.3% of revenue.
- **Win Back At-Risk Buyers (824):** Target with personalized reactivation offers — they represent £1.59M in historical revenue and are all past 90 days inactive.
- **Convert Loyal & New Customers (1,849):** Send 30-day second-order incentives to New shoppers and bundle offers to lift Loyal customers (31.4% churned) into Champions.
- **Plan for Q4 Gifting Peaks:** Revenue spikes sharply in **November 2010 and November 2011** — align inventory and campaigns ahead of Q4.

---

## Project Files

```text
├── rfm_analysis.py                      # Clean Python ETL & RFM segmentation script
├── IKEA_RFM_Segmentation_Analysis.ipynb # Step-by-step Jupyter notebook
├── retail_rfm_sql_queries.sql           # 10 SQL queries (dedup, RFM, NTILE, trends)
├── dashboard.html                       # Interactive HTML dashboard (open in browser)
├── IKEA_Customer_Analytics_Report.pdf   # 1-page executive summary PDF report
├── IKEA Project Theme.json              # Scandi Blue & Yellow Power BI theme
├── IKEA Gifting Dataset.zip             # Online Retail II dataset (compressed, ~15 MB)
├── rfm_customer_segments.csv            # 5,878 scored & segmented customers
├── segment_summary.csv                  # Segment KPI rollup table
├── monthly_revenue_summary.csv          # 24-month revenue & order rollup
├── country_revenue_summary.csv          # Country-level revenue & churn rollup
├── revenue_by_segment.svg               # README visual
├── monthly_revenue_trend.svg            # README visual
├── churn_by_segment.svg                 # README visual
├── requirements.txt                     # Python dependencies
└── README.md
```

---

## How to Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the cleaning & RFM segmentation pipeline (reads directly from zip)
python rfm_analysis.py

# 3. Open the interactive dashboard
# Double-click dashboard.html in your browser — no server required!
```

## Data Attribution
Dataset: **Online Retail II**, UCI Machine Learning Repository (donated by Daqing Chen), licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).
