# 🛒 Olist E-Commerce Data Engineering Project

![Python](https://img.shields.io/badge/Python-3.11-blue)
![SQLite](https://img.shields.io/badge/Database-SQLite-green)
![Pandas](https://img.shields.io/badge/Pandas-2.1-orange)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)

## 📌 Project Overview

An end-to-end Data Engineering project built on the 
**Brazilian E-Commerce Public Dataset by Olist** (Kaggle).  
This project demonstrates a complete ETL pipeline — from raw CSV files 
to a queryable SQLite database with business insights.

**Dataset:** 100,000+ real orders | 9 tables | 2016–2018

---

## 🏗️ Architecture


Raw CSV Files (9 tables)
↓
[EXTRACT]
Load with Pandas
↓
[TRANSFORM]
Clean → Enrich → Merge
↓
[LOAD]
SQLite Database
↓
[ANALYZE]
SQL Business Queries

## 📁 Project Structure
olist_data_engineering/
├── notebooks/
│   ├── 01_data_exploration.ipynb   # EDA — shape, types, nulls
│   ├── 02_data_cleaning.ipynb      # Fix dates, nulls, features
│   ├── 03_merging_tables.ipynb     # Pandas JOINs + master table
│   ├── 04_etl_pipeline.ipynb       # Full ETL pipeline
│   └── 05_sql_analysis.ipynb       # SQL queries + insights
├── scripts/
│   └── etl_pipeline.py             # Standalone pipeline script
├── .gitignore
├── requirements.txt
└── README.md


---

## 🔧 Tech Stack

| Tool | Purpose |
|---|---|
| Python 3.11 | Core language |
| Pandas | Data manipulation & joins |
| SQLite3 | Database storage |
| Jupyter Notebook | Development environment |
| Git + GitHub | Version control |

---

## 📊 Dataset Tables

| Table | Rows | Description |
|---|---|---|
| orders | 99,441 | Core order records |
| customers | 99,441 | Customer info & location |
| order_items | 112,650 | Items within each order |
| payments | 103,886 | Payment methods & values |
| reviews | 99,224 | Customer ratings & comments |
| products | 32,951 | Product catalog |
| sellers | 3,095 | Seller information |

---

## ⚙️ ETL Pipeline

### Extract
- Loads all 9 raw CSV files using `pandas.read_csv()`
- Validates file existence and row counts

### Transform
- Converts 5 date columns from string → `datetime64`
- Engineers new features: `delivery_days`, `is_late_delivery`,
  `purchase_year`, `purchase_month`, `purchase_hour`
- Aggregates `order_items` and `payments` to one row per order
- Merges 6 tables into a single `master_orders` table

### Load
- Loads 8 clean tables into SQLite database (`olist.db`)
- Database size: ~84 MB | Pipeline runtime: ~9 seconds

---

## 📈 Key Business Insights (from SQL Analysis)

| Insight | Finding |
|---|---|
| 💰 Peak revenue year | 2018 |
| 🏙️ Top state by orders | SP (São Paulo) — ~42,000 orders |
| 💳 Most popular payment | Credit card (76% of orders) |
| 📦 Average delivery time | 12 days |
| ⭐ Top category by revenue | Health & Beauty |
| ⚠️ Worst state for late delivery | AL — 23.9% late rate |

---

## 🚀 How to Run

**1. Clone the repository**
```bash
git clone https://github.com/YOUR_USERNAME/olist-data-engineering.git
cd olist-data-engineering
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Download dataset**
- Go to [Kaggle Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- Download and extract all CSV files into the `data/` folder

**4. Run the ETL pipeline**
```bash
python scripts/etl_pipeline.py
```

**5. Open notebooks for analysis**
```bash
jupyter notebook
```

---

## 💡 Skills Demonstrated

- ✅ Data Extraction with Pandas
- ✅ Data Cleaning & Preprocessing  
- ✅ Handling Multi-Table Datasets
- ✅ Feature Engineering
- ✅ ETL Pipeline Design & Implementation
- ✅ SQLite Database Design & Loading
- ✅ SQL Analysis (JOIN, GROUP BY, HAVING, aggregations)
- ✅ Professional Project Structure

---

## 👤 Author

**Sneha Butani**  
📧 snehabutani14@gmail.com  
🔗 [LinkedIn](https://www.linkedin.com/in/sneha-butani-30928a2a8/)  
🐙 [GitHub](https://github.com/Snehabutani14)

---

*Dataset Source: [Brazilian E-Commerce Public Dataset by Olist](
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) — Kaggle*

