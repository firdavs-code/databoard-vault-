# Data Analytics Portfolio

> SQL · Python · Pandas · NumPy · Power BI · Excel

A collection of end-to-end analytics projects — from raw data to actionable insights.
Each project follows the full pipeline: extract → clean → analyze → visualize.

---

## Projects

### 1. Sales Performance Analysis
**Tools:** Python (Pandas, NumPy, Matplotlib), SQL, Power BI  
**Dataset:** 50,000+ transaction records  
**Highlights:**
- Revenue trend analysis with 7-day and 30-day rolling averages
- Regional breakdown and YoY growth tracking
- Outlier detection using IQR method
- Power BI dashboard with 8 KPI cards

📁 [`projects/sales-analysis/`](projects/sales-analysis/)

---

### 2. Customer Segmentation (RFM Analysis)
**Tools:** Python (Pandas, NumPy, Seaborn), SQL  
**Dataset:** E-commerce transaction history  
**Highlights:**
- RFM scoring (Recency, Frequency, Monetary)
- 5-tier customer segmentation
- Cohort retention analysis
- Churn prediction model (logistic regression)

📁 [`projects/customer-segmentation/`](projects/customer-segmentation/)

---

### 3. Financial KPI Dashboard
**Tools:** Python (Pandas, Plotly), SQL, Power BI, Excel  
**Dataset:** Multi-year P&L and balance sheet data  
**Highlights:**
- Automated monthly P&L report generation
- Cash flow waterfall chart
- Budget vs. actual variance analysis
- DAX measures for dynamic period comparisons

📁 [`projects/financial-dashboard/`](projects/financial-dashboard/)

---

## Stack

| Layer | Tools |
|-------|-------|
| Data extraction | SQL (PostgreSQL, SQLite) |
| Data wrangling | Python, Pandas, NumPy |
| Visualization | Matplotlib, Seaborn, Plotly, Power BI |
| Reporting | Excel (openpyxl), Power BI |
| Environment | Jupyter Lab, VS Code |

---

## Setup

```bash
git clone https://github.com/firdavs-code/DA-Portfolio.git
cd DA-Portfolio
pip install -r requirements.txt
jupyter lab
```

---

## Structure

```
DA-Portfolio/
├── projects/
│   ├── sales-analysis/
│   ├── customer-segmentation/
│   └── financial-dashboard/
├── sql/               # Reusable SQL query library
├── python/            # Shared utility functions
├── powerbi/           # DAX measures & report templates
└── requirements.txt
```
