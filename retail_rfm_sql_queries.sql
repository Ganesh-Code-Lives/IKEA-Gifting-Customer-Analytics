-- IKEA Gifting Customer Analytics & RFM Segmentation — SQL Queries
-- Author: Ganesh Mamidisethy
-- Compatible with SQL Server (SSMS) & adaptable to PostgreSQL

-- 1. Combine both yearly sheets and handle mixed date formats (ISO & DD-MM-YYYY)
SELECT
    Invoice,
    StockCode,
    Description,
    Quantity,
    COALESCE(
        TRY_CONVERT(datetime2, InvoiceDate, 120),
        TRY_CONVERT(datetime2, InvoiceDate, 105)
    ) AS InvoiceDate,
    TRY_CONVERT(decimal(10, 2), Price) AS Price,
    TRY_CAST([Customer ID] AS int) AS CustomerID,
    Country
INTO dbo.RetailCombined
FROM (
    SELECT * FROM dbo.[online_retail_II_2009_2010]
    UNION ALL
    SELECT * FROM dbo.[online_retail_II_2010_2011]
) raw;


-- 2. Remove exact duplicates using ROW_NUMBER(), drop nulls, cancellations & invalid values
WITH deduped AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country
            ORDER BY Invoice
        ) AS rn
    FROM dbo.RetailCombined
)
SELECT
    Invoice,
    StockCode,
    Description,
    Quantity,
    InvoiceDate,
    Price,
    CAST(Quantity * Price AS decimal(12, 2)) AS Revenue,
    CustomerID,
    Country
INTO dbo.RetailCleaned
FROM deduped
WHERE rn = 1
  AND CustomerID IS NOT NULL
  AND Invoice NOT LIKE 'C%'
  AND Quantity > 0
  AND Price > 0;


-- 3. Data validation summary (row count, date range, customers, total revenue)
SELECT
    COUNT(*) AS cleaned_rows,
    MIN(InvoiceDate) AS min_date,
    MAX(InvoiceDate) AS max_date,
    COUNT(DISTINCT CustomerID) AS total_customers,
    COUNT(DISTINCT Invoice) AS total_invoices,
    COUNT(DISTINCT Country) AS total_countries,
    ROUND(SUM(Revenue), 2) AS total_revenue
FROM dbo.RetailCleaned;


-- 4. Build customer-level RFM metrics (snapshot date = max InvoiceDate + 1 day)
WITH snapshot AS (
    SELECT DATEADD(day, 1, CAST(MAX(InvoiceDate) AS date)) AS ref_date
    FROM dbo.RetailCleaned
)
SELECT
    c.CustomerID,
    DATEDIFF(day, CAST(MAX(c.InvoiceDate) AS date), s.ref_date) AS Recency,
    COUNT(DISTINCT c.Invoice) AS Frequency,
    ROUND(SUM(c.Revenue), 2) AS Monetary,
    CASE
        WHEN DATEDIFF(day, CAST(MAX(c.InvoiceDate) AS date), s.ref_date) > 90 THEN 1
        ELSE 0
    END AS Is_Churned
INTO dbo.CustomerRFM
FROM dbo.RetailCleaned c
CROSS JOIN snapshot s
GROUP BY c.CustomerID, s.ref_date;


-- 5. Score customers 1-5 on Recency, Frequency, and Monetary using NTILE(5)
WITH scored AS (
    SELECT
        CustomerID,
        Recency,
        Frequency,
        Monetary,
        Is_Churned,
        NTILE(5) OVER (ORDER BY Recency DESC) AS R_Score,
        NTILE(5) OVER (ORDER BY Frequency ASC) AS F_Score,
        NTILE(5) OVER (ORDER BY Monetary ASC) AS M_Score
    FROM dbo.CustomerRFM
)
SELECT
    *,
    CASE
        WHEN R_Score >= 4 AND F_Score >= 4 AND M_Score >= 4 THEN 'Champions'
        WHEN R_Score >= 3 AND F_Score >= 3 THEN 'Loyal'
        WHEN R_Score >= 4 AND F_Score <= 2 THEN 'New'
        WHEN R_Score <= 2 AND F_Score >= 3 THEN 'At Risk'
        WHEN R_Score = 3 AND F_Score <= 2 THEN 'Needs Attention'
        ELSE 'Lost'
    END AS Segment
INTO dbo.CustomerSegments
FROM scored;


-- 6. Segment performance summary (customers, revenue share, avg value, churn rate)
SELECT
    Segment,
    COUNT(*) AS Customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS Customer_Share_Pct,
    ROUND(SUM(Monetary), 2) AS Total_Revenue,
    ROUND(100.0 * SUM(Monetary) / SUM(SUM(Monetary)) OVER (), 2) AS Revenue_Share_Pct,
    ROUND(AVG(Monetary), 2) AS Avg_Customer_Value,
    ROUND(100.0 * AVG(CAST(Is_Churned AS float)), 2) AS Churn_Rate_Pct
FROM dbo.CustomerSegments
GROUP BY Segment
ORDER BY Total_Revenue DESC;


-- 7. Monthly revenue and order trend
SELECT
    FORMAT(InvoiceDate, 'yyyy-MM') AS YearMonth,
    COUNT(DISTINCT Invoice) AS Orders,
    COUNT(DISTINCT CustomerID) AS Active_Customers,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM dbo.RetailCleaned
GROUP BY FORMAT(InvoiceDate, 'yyyy-MM')
ORDER BY YearMonth;


-- 8. Quarterly revenue seasonality (Q4 gifting spike)
SELECT
    DATEPART(quarter, InvoiceDate) AS Quarter,
    COUNT(DISTINCT Invoice) AS Orders,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM dbo.RetailCleaned
GROUP BY DATEPART(quarter, InvoiceDate)
ORDER BY Quarter;


-- 9. Top 10 countries by total revenue
SELECT TOP 10
    Country,
    COUNT(DISTINCT CustomerID) AS Customers,
    COUNT(DISTINCT Invoice) AS Orders,
    ROUND(SUM(Revenue), 2) AS Total_Revenue
FROM dbo.RetailCleaned
GROUP BY Country
ORDER BY Total_Revenue DESC;


-- 10. Top 10 At-Risk high-value customers for targeted win-back campaigns
SELECT TOP 10
    CustomerID,
    Recency,
    Frequency,
    Monetary,
    R_Score,
    F_Score,
    M_Score
FROM dbo.CustomerSegments
WHERE Segment = 'At Risk'
ORDER BY Monetary DESC;
