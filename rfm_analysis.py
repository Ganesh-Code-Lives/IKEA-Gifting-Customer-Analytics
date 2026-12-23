"""Simple, readable data cleaning & RFM customer segmentation script.

Author: Ganesh Mamidisethy
Input:  IKEA Gifting Dataset.zip (Online Retail II, ~1.07M rows)
Output: rfm_customer_segments.csv, summary CSVs, and analysis_summary.json
"""

import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
ZIP_PATH = ROOT / "IKEA Gifting Dataset.zip"


def load_raw_data(zip_path: Path) -> pd.DataFrame:
    frames = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in sorted(zf.namelist()):
            if name.endswith(".csv"):
                with zf.open(name) as f:
                    df_part = pd.read_csv(f, dtype={"Invoice": str, "StockCode": str}, encoding="latin1")
                    print(f"Loaded {name}: {len(df_part):,} rows")
                    frames.append(df_part)
    return pd.concat(frames, ignore_index=True)


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    """Parse mixed YYYY-MM-DD and DD-MM-YYYY date strings cleanly."""
    s = series.astype(str).str.strip()
    iso_mask = s.str.match(r"^\d{4}-\d{2}-\d{2}")
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    if iso_mask.any():
        parsed.loc[iso_mask] = pd.to_datetime(s.loc[iso_mask], format="mixed", dayfirst=False, errors="coerce")
    if (~iso_mask).any():
        parsed.loc[~iso_mask] = pd.to_datetime(s.loc[~iso_mask], format="mixed", dayfirst=True, errors="coerce")
    return parsed


def assign_segment(row: pd.Series) -> str:
    r, f, m = row["R_Score"], row["F_Score"], row["M_Score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal"
    if r >= 4 and f <= 2:
        return "New"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r == 3 and f <= 2:
        return "Needs Attention"
    return "Lost"


def main() -> None:
    df = load_raw_data(ZIP_PATH)
    raw_rows = len(df)

    # Standardize column names
    df = df.rename(columns={"Customer ID": "CustomerID"})

    # Parse dates safely
    df["InvoiceDate"] = parse_mixed_dates(df["InvoiceDate"])
    invalid_dates = int(df["InvoiceDate"].isna().sum())
    df = df.dropna(subset=["InvoiceDate"])

    # Remove exact duplicate rows
    dup_rows = int(df.duplicated().sum())
    df = df.drop_duplicates()

    # Remove rows with missing CustomerID
    missing_cust = int(df["CustomerID"].isna().sum())
    df = df.dropna(subset=["CustomerID"]).copy()
    df["CustomerID"] = df["CustomerID"].astype(int)

    # Remove cancelled invoices (Invoice starts with 'C')
    cancel_mask = df["Invoice"].astype(str).str.startswith("C")
    cancelled_rows = int(cancel_mask.sum())
    df = df.loc[~cancel_mask].copy()

    # Keep only valid positive quantity and unit price
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    invalid_qty_price = int(((df["Quantity"] <= 0) | (df["Price"] <= 0) | df["Quantity"].isna() | df["Price"].isna()).sum())
    df = df.loc[(df["Quantity"] > 0) & (df["Price"] > 0)].copy()

    # Total line revenue
    df["Revenue"] = (df["Quantity"] * df["Price"]).round(2)
    df["Year"] = df["InvoiceDate"].dt.year
    df["Quarter"] = df["InvoiceDate"].dt.quarter
    df["Month"] = df["InvoiceDate"].dt.month
    df["YearMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)

    clean_rows = len(df)
    total_revenue = round(float(df["Revenue"].sum()), 2)
    min_date = df["InvoiceDate"].min()
    max_date = df["InvoiceDate"].max()
    snapshot_date = max_date + pd.Timedelta(days=1)

    # Primary country per customer (most frequent order country)
    cust_country = (
        df.groupby("CustomerID")["Country"]
        .agg(lambda s: s.value_counts().idxmax())
    )

    # RFM calculation
    rfm = (
        df.groupby("CustomerID")
        .agg(
            LastPurchaseDate=("InvoiceDate", "max"),
            Frequency=("Invoice", "nunique"),
            Monetary=("Revenue", "sum"),
        )
        .reset_index()
    )
    rfm["Recency"] = (snapshot_date - rfm["LastPurchaseDate"]).dt.days
    rfm["Monetary"] = rfm["Monetary"].round(2)
    rfm["Country"] = rfm["CustomerID"].map(cust_country)

    # Quintile scores (1-5)
    rfm["R_Score"] = pd.qcut(rfm["Recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["RFM_Score"] = rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)
    rfm["Segment"] = rfm.apply(assign_segment, axis=1)
    rfm["Is_Churned"] = (rfm["Recency"] > 90).astype(int)  # 90-day inactivity rule

    # Save customer-level RFM output
    rfm_out = rfm[[
        "CustomerID", "Country", "LastPurchaseDate", "Recency", "Frequency",
        "Monetary", "R_Score", "F_Score", "M_Score", "RFM_Score", "Segment", "Is_Churned"
    ]].sort_values("Monetary", ascending=False)
    rfm_out.to_csv(ROOT / "rfm_customer_segments.csv", index=False)

    # Merge segment back to transactions for trend summaries
    df_seg = df.merge(rfm[["CustomerID", "Segment", "Is_Churned"]], on="CustomerID", how="left")

    # Segment summary
    seg_summary = (
        rfm.groupby("Segment")
        .agg(
            Customers=("CustomerID", "count"),
            Total_Revenue=("Monetary", "sum"),
            Avg_Customer_Value=("Monetary", "mean"),
            Avg_Recency=("Recency", "mean"),
            Avg_Frequency=("Frequency", "mean"),
            Avg_R=("R_Score", "mean"),
            Avg_F=("F_Score", "mean"),
            Avg_M=("M_Score", "mean"),
            Churned_Customers=("Is_Churned", "sum"),
        )
        .reset_index()
        .sort_values("Total_Revenue", ascending=False)
    )
    seg_summary["Revenue_Share_Pct"] = (100.0 * seg_summary["Total_Revenue"] / total_revenue).round(2)
    seg_summary["Customer_Share_Pct"] = (100.0 * seg_summary["Customers"] / len(rfm)).round(2)
    seg_summary["Churn_Rate_Pct"] = (100.0 * seg_summary["Churned_Customers"] / seg_summary["Customers"]).round(2)
    seg_summary = seg_summary.round(2)
    seg_summary.to_csv(ROOT / "segment_summary.csv", index=False)

    # Monthly summary (for dashboard & charts)
    monthly = (
        df_seg.groupby(["YearMonth", "Year", "Quarter", "Month"])
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("Invoice", "nunique"),
            Customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("YearMonth")
        .round(2)
    )
    monthly.to_csv(ROOT / "monthly_revenue_summary.csv", index=False)

    # Country summary
    country = (
        rfm.groupby("Country")
        .agg(
            Customers=("CustomerID", "count"),
            Total_Revenue=("Monetary", "sum"),
            Avg_Customer_Value=("Monetary", "mean"),
            Churned_Customers=("Is_Churned", "sum"),
        )
        .reset_index()
        .sort_values("Total_Revenue", ascending=False)
    )
    country["Churn_Rate_Pct"] = (100.0 * country["Churned_Customers"] / country["Customers"]).round(2)
    country = country.round(2)
    country.to_csv(ROOT / "country_revenue_summary.csv", index=False)

    # Compact JSON summary for charts/PDF/README/HTML
    summary = {
        "raw_rows": raw_rows,
        "invalid_dates_removed": invalid_dates,
        "duplicate_rows_removed": dup_rows,
        "missing_customer_id_removed": missing_cust,
        "cancelled_rows_removed": cancelled_rows,
        "invalid_qty_price_removed": invalid_qty_price,
        "cleaned_rows": clean_rows,
        "date_min": str(min_date.date()),
        "date_max": str(max_date.date()),
        "snapshot_date": str(snapshot_date.date()),
        "total_customers": int(len(rfm)),
        "total_invoices": int(df["Invoice"].nunique()),
        "total_countries": int(rfm["Country"].nunique()),
        "total_revenue": total_revenue,
        "avg_customer_value": round(float(rfm["Monetary"].mean()), 2),
        "churned_customers": int(rfm["Is_Churned"].sum()),
        "churn_rate_pct": round(100.0 * float(rfm["Is_Churned"].mean()), 2),
        "segments": seg_summary.to_dict(orient="records"),
        "monthly": monthly.to_dict(orient="records"),
        "top_countries": country.head(12).to_dict(orient="records"),
        "yearly": (
            df.groupby("Year")
            .agg(Revenue=("Revenue", "sum"), Orders=("Invoice", "nunique"), Customers=("CustomerID", "nunique"))
            .reset_index()
            .round(2)
            .to_dict(orient="records")
        ),
        "quarterly": (
            df.groupby("Quarter")
            .agg(Revenue=("Revenue", "sum"), Orders=("Invoice", "nunique"))
            .reset_index()
            .round(2)
            .to_dict(orient="records")
        ),
    }
    (ROOT / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== Data Cleaning Summary ===")
    print(f"Raw rows:               {raw_rows:,}")
    print(f"Invalid dates dropped:  {invalid_dates:,}")
    print(f"Exact duplicates:       {dup_rows:,}")
    print(f"Missing CustomerID:     {missing_cust:,}")
    print(f"Cancelled invoices:     {cancelled_rows:,}")
    print(f"Invalid Qty/Price <= 0: {invalid_qty_price:,}")
    print(f"Cleaned rows:           {clean_rows:,}")
    print(f"\nDate range: {summary['date_min']} to {summary['date_max']} (snapshot: {summary['snapshot_date']})")
    print(f"Customers:  {summary['total_customers']:,} | Countries: {summary['total_countries']} | Invoices: {summary['total_invoices']:,}")
    print(f"Revenue:    ${summary['total_revenue']:,.2f} | Avg Value: ${summary['avg_customer_value']:,.2f}")
    print(f"Churn Rate: {summary['churn_rate_pct']:.2f}% ({summary['churned_customers']:,} inactive > 90 days)")
    print("\n=== RFM Segment Summary ===")
    print(seg_summary[["Segment", "Customers", "Customer_Share_Pct", "Total_Revenue", "Revenue_Share_Pct", "Avg_Customer_Value", "Churn_Rate_Pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
