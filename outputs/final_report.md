# 📊 Comprehensive Business Intelligence Report
## Sales Performance & Data Quality Analysis — `sales_data.csv`
**Report Date:** 2024 | **Prepared by:** Insight Reporter — Business Intelligence Division
**Data Scope:** January 5, 2024 → March 10, 2024 | **Classification:** Executive Use

---

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [Dataset Overview](#2-dataset-overview)
3. [Data Quality Assessment](#3-data-quality-assessment)
4. [Statistical Analysis](#4-statistical-analysis)
5. [Key Findings](#5-key-findings)
6. [Business Recommendations](#6-business-recommendations)
7. [Limitations & Next Steps](#7-limitations--next-steps)

---

## 1. Executive Summary

This report synthesizes a full data quality audit and statistical analysis of 66 sales transactions recorded between January 5 and March 10, 2024, spanning four regions (North, South, East, West) and three products (Widget A, Widget B, Widget C). The dataset is **92% clean** with no duplicate records and minimal missing data, but contains **one critical data anomaly** — a single transaction on February 26, 2024 (Row 52) recording 1,500 units sold and $74,985 in revenue, which is 7.14 standard deviations above the mean and inflates aggregate revenue figures by approximately 19%. After adjusting for this outlier, total revenue stands at **$316,121.69** across 65 valid transactions, with Widget B ($49.99 price point) driving **58.1% of revenue** despite representing only one-third of transaction volume. The East region exhibits the highest return rate at **3.95%** — 67% above the company average — representing the most urgent operational risk identified in this analysis. Five specific, data-backed recommendations are provided to address revenue concentration risk, return rate anomalies, data integrity gaps, and regional performance disparities.

---

## 2. Dataset Overview

### 2A. Structural Summary

| Attribute | Value |
|-----------|-------|
| **Total Rows** | 66 |
| **Total Columns** | 9 |
| **Total Cells** | 594 |
| **Date Range** | 2024-01-05 → 2024-03-10 |
| **Calendar Span** | 65 days |
| **Months Covered** | January 2024, February 2024, March 2024 (partial) |

### 2B. Column Inventory

| Column | Data Type | Role | Description |
|--------|-----------|------|-------------|
| `date` | String (→ should be datetime) | Dimension | Transaction date |
| `region` | String (categorical) | Dimension | Geographic sales region |
| `product` | String (categorical) | Dimension | Product sold |
| `units_sold` | Float64 (→ should be Int64) | Measure | Number of units sold per transaction |
| `unit_price` | Float64 | Measure | Price per unit ($) |
| `revenue` | Float64 | Measure | Total transaction revenue (units × price) |
| `returns` | Int64 | Measure | Number of units returned |
| `customer_age` | Int64 | Dimension/Measure | Age of purchasing customer |
| `satisfaction_score` | Float64 | Measure | Customer satisfaction (1.0–5.0 scale) |

### 2C. Dimensional Coverage

| Dimension | Values | Distribution |
|-----------|--------|-------------|
| **Regions** | North, South, East, West | 17, 17, 16, 15 transactions respectively |
| **Products** | Widget A, Widget B, Widget C | 22 transactions each (perfectly balanced) |
| **Price Points** | $19.99, $29.99, $49.99 | 33.3% each (Widget C, A, B respectively) |
| **Customer Age Range** | 26–67 years | Mean: 41.44 years |

---

## 3. Data Quality Assessment

> **Overall Data Quality Score: 🟡 MODERATE — 92% Clean**
> The dataset is largely well-structured with no duplicates and minimal missing data. One critical outlier (Row 52) must be resolved before any aggregate analysis is trusted.

### 3A. Missing Values Analysis

| Column | Missing Count | Missing % | Status | Notes |
|--------|--------------|-----------|--------|-------|
| `date` | 0 | 0.00% | ✅ Complete | — |
| `region` | 0 | 0.00% | ✅ Complete | — |
| `product` | 0 | 0.00% | ✅ Complete | — |
| `units_sold` | **1** | **1.52%** | ⚠️ Incomplete | Row 55 (2024-02-29) — blank value |
| `unit_price` | 0 | 0.00% | ✅ Complete | — |
| `revenue` | **1** | **1.52%** | ⚠️ Incomplete | Row 55 — cascading null from `units_sold` |
| `returns` | 0 | 0.00% | ✅ Complete | — |
| `customer_age` | 0 | 0.00% | ✅ Complete | — |
| `satisfaction_score` | 0 | 0.00% | ✅ Complete | — |

**Total missing cells: 2 of 594 (0.34%)**

> 🔎 **Root Cause:** Both missing values reside on the **same row (Row 55, date: 2024-02-29)**. Revenue is a derived field (`units_sold × unit_price`), so the null in `revenue` is a **cascading null** — one source error producing two missing cells. Note: 2024-02-29 is a valid leap day.

### 3B. Duplicate Row Analysis

| Metric | Value |
|--------|-------|
| **Duplicate Rows Found** | **0** |
| **Status** | ✅ No duplicates detected |

### 3C. Data Type Verification

| Column | Detected Type | Expected Type | Status | Issue |
|--------|--------------|---------------|--------|-------|
| `date` | `str` (object) | `datetime` | ⚠️ **Type Mismatch** | Must be parsed for time-series operations |
| `region` | `str` | `str` (categorical) | ✅ Correct | — |
| `product` | `str` | `str` (categorical) | ✅ Correct | — |
| `units_sold` | `float64` | `int64` | ⚠️ **Type Mismatch** | Coerced to float due to missing value in Row 55 |
| `unit_price` | `float64` | `float64` | ✅ Correct | — |
| `revenue` | `float64` | `float64` | ✅ Correct | — |
| `returns` | `int64` | `int64` | ✅ Correct | — |
| `customer_age` | `int64` | `int64` | ✅ Correct | — |
| `satisfaction_score` | `float64` | `float64` | ✅ Correct | — |

### 3D. Anomalies & Outliers Register

| # | Row | Date | Column | Value | Anomaly Type | Z-Score | Severity |
|---|-----|------|--------|-------|-------------|---------|----------|
| 1 | **Row 52** | 2024-02-26 | `units_sold` | **1,500** | Z-score + IQR Outlier | **7.14** | 🔴 HIGH |
| 2 | **Row 52** | 2024-02-26 | `revenue` | **$74,985.00** | Z-score + IQR Outlier | **7.50** | 🔴 HIGH |
| 3 | Row 11 | 2024-01-16 | `units_sold` | 400 | IQR Outlier | ~1.21 | 🟡 MEDIUM |
| 4 | Row 11 | 2024-01-16 | `returns` | 20 | Z-score + IQR Outlier | **3.04** | 🟡 MEDIUM |
| 5 | Row 4 | 2024-01-09 | `revenue` | $14,997.00 | IQR Outlier | ~0.97 | 🟡 MEDIUM |
| 6 | Row 34 | 2024-02-08 | `revenue` | $11,997.60 | IQR Outlier | ~0.65 | 🟡 MEDIUM |
| 7 | Row 46 | 2024-02-20 | `revenue` | $13,497.30 | IQR Outlier | ~0.81 | 🟡 MEDIUM |
| 8 | Row 38 | 2024-02-12 | `returns` | 18 | Z-score + IQR Outlier | **2.62** | 🟡 MEDIUM |
| 9 | Row 55 | 2024-02-29 | `units_sold` | NULL | Missing Value | — | 🟡 MEDIUM |
| 10 | Row 55 | 2024-02-29 | `revenue` | NULL | Missing Value | — | 🟡 MEDIUM |

**Total Issues: 10 | High Severity: 2 | Medium Severity: 8 | Unique Affected Rows: 5**

### 3E. Prioritized Cleaning Actions

| Priority | Action | Target | Recommended Resolution |
|----------|--------|--------|----------------------|
| 🔴 P1 — Critical | Investigate extreme outlier | Row 52 (`units_sold = 1,500`) | Cross-check source system. Likely `150` mistyped as `1,500`. Cap or remove if unverifiable. |
| 🔴 P2 — Critical | Resolve cascading null | Row 55 (`units_sold`, `revenue`) | Recover from source or impute with column median (≈155 units); derive revenue as `units_sold × $49.99`. |
| 🟡 P3 — Important | Convert date column | `date` (all rows) | Apply `pd.to_datetime()` to enable time-series analysis. |
| 🟡 P4 — Important | Fix integer type | `units_sold` | After resolving Row 55, cast `float64` → `Int64` (nullable integer). |
| 🟡 P5 — Important | Validate bulk orders | Rows 4, 34, 46 | Mathematically consistent; confirm with stakeholders and flag as `is_bulk_order = True`. |
| 🟢 P6 — Best Practice | Add revenue validation | `revenue` column | Add computed check: `revenue_check = units_sold × unit_price`; flag discrepancies > $0.01. |
| 🟢 P7 — Best Practice | Add primary key | Dataset-wide | No unique row identifier exists; add auto-incremented `sale_id` for traceability. |
| 🟢 P8 — Best Practice | Enforce categorical types | `region`, `product` | Convert to `pandas.Categorical` with defined allowed values to prevent invalid entries. |

---

## 4. Statistical Analysis

> ⚠️ **Anomaly Disclosure:** All statistics are presented in two forms where material — **Raw (N=66, includes Row 52 outlier)** and **Adjusted (Row 52 excluded, N=65)**. The adjusted figures are the recommended basis for business decisions.

### 4A. Full Descriptive Statistics

| Statistic | `units_sold` | `unit_price` | `revenue` | `returns` | `customer_age` | `satisfaction_score` |
|-----------|-------------|-------------|----------|----------|---------------|---------------------|
| **Count (valid)** | 65 | 66 | 65 | 66 | 66 | 66 |
| **Mean (raw)** | 174.78 | $33.32 | $6,017.03 | 5.48 | 41.44 | 4.17 |
| **Mean (adjusted)** | **158.44** | $33.32 | **$4,862.18** | 5.48 | 41.44 | 4.17 |
| **Median** | 140.00 | $29.99 | $4,348.55 | 4.00 | 40.50 | 4.15 |
| **Std Dev (raw)** | 185.65 | $12.57 | $9,192.91 | 4.77 | 10.47 | 0.36 |
| **Std Dev (adjusted)** | **79.32** | $12.57 | **$2,891.44** | 4.77 | 10.47 | 0.36 |
| **Min** | 40.00 | $19.99 | $899.55 | 0 | 26 | 3.50 |
| **25th Percentile** | 90.00 | $19.99 | $2,849.05 | 2.00 | 33.00 | 3.90 |
| **75th Percentile** | 200.00 | $49.99 | $6,297.90 | 8.00 | 48.00 | 4.50 |
| **Max (raw)** | 1,500.00 | $49.99 | $74,985.00 | 20 | 67 | 5.00 |
| **Max (adjusted)** | **400.00** | $49.99 | **$14,997.00** | 20 | 67 | 5.00 |
| **IQR** | 110.00 | $30.00 | $3,448.85 | 6.00 | 15.00 | 0.60 |
| **Coeff. of Variation** | 106.2% | 37.7% | 152.8% | 87.0% | 25.3% | **8.7%** |

> 📌 **Outlier Impact:** Removing Row 52 alone reduces mean revenue by **$1,154.85 (−19.2%)** and revenue standard deviation by **$6,301.47 (−68.5%)**. Satisfaction score has the lowest coefficient of variation (8.7%), indicating it is the most consistent metric in the dataset.

### 4B. Revenue Breakdown by Region

| Region | Total Revenue | % of Total | Avg Revenue/Txn | Total Units Sold | Return Rate | # Transactions |
|--------|-------------|-----------|----------------|-----------------|------------|---------------|
| **North** | **$165,458.00** | **42.3%** | $9,732.82 | 4,230 | **2.36%** | 17 |
| East | $96,730.62 | 24.7% | $6,045.66 | 2,938 | **3.95%** | 16 |
| West | $65,287.87 | 16.7% | $4,352.52 | 2,213 | 3.70% | 15 |
| South | $63,630.20 | 16.3% | $3,742.95 | 1,980 | 3.23% | 17 |
| **TOTAL** | **$391,106.69** | **100%** | — | **11,361** | **3.19%** | **65** |

> ⚠️ North's figures are inflated by Row 52 (the extreme outlier). Adjusted North revenue ≈ **$90,473.00**, reducing its share to approximately **28.6%** of adjusted total revenue.

### 4C. Revenue Breakdown by Product

| Product | Unit Price | Total Revenue | % of Total | Total Units Sold | Avg Revenue/Txn | Return Rate | # Transactions |
|---------|-----------|-------------|-----------|-----------------|----------------|------------|---------------|
| **Widget B** | $49.99 | **$227,204.55** | **58.1%** | 4,545 | $10,819.26 | 2