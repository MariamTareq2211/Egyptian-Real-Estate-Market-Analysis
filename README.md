# 🏙️ Egyptian Real Estate Market — Data Engineering & Analytics Platform

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-CC2927?style=for-the-badge&logo=microsoft-sql-server&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-217346?style=for-the-badge&logo=microsoft-excel&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?style=for-the-badge&logo=jupyter&logoColor=white)

**Project by Mariam Tarek & Mohamed Ashraf**  

[📊 View Dashboards](#-power-bi-dashboards) · [🗄️ Database Schema](#️-database-design) · [🐍 EDA Notebook](#-eda--python-analysis) · [📈 Key Insights](#-key-insights)

</div>

---

## 📌 Project Overview

The Egyptian real estate market is one of the fastest-growing sectors in MENA, yet most agencies still operate with fragmented, unstructured data spread across WhatsApp messages, paper records, and disconnected spreadsheets. This project solves that problem by building a **complete, production-grade data platform from the ground up** — covering everything from raw web scraping to installment-level financial risk tracking.

| Metric | Value |
|--------|-------|
| 📦 Total Records | **~50,000+ rows** |
| 🗂️ Database Tables | **10 interconnected tables** |
| 🏠 Property Listings | **4,953** (scraped from Bayut.eg) |
| 💰 Total Market Value | **49.06 Billion EGP** |
| 👥 Buyer Profiles | **3,500** synthetic profiles |
| 💳 Payment Installments | **20,000+ rows** |
| 🏗️ Developers Tracked | **32** real Egyptian developers |
| 📍 Neighborhoods | **54** across 7 cities |

---

## 🎯 Problem Statement

Real estate agencies, developers, and agents in Egypt face a critical data crisis:

- **No lifecycle tracking** — zero visibility from listing → negotiation → transaction → installment
- **Fragmented sources** — data locked in spreadsheets, WhatsApp, and verbal agreements
- **Blind agent management** — no way to measure conversion rates, discount behavior, or time-to-close
- **Financial blind spots** — no real-time view of installment default risk by neighborhood
- **No structured demand signal** — buyer preferences never compared against actual inventory

---

## 🏗️ Technical Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        DATA SOURCES                              │
│   Bayut.eg (Scraped)           +        Faker (Synthetic)        │
│   - 4,953 property listings             - 3,500 buyer profiles   │
│   - 50 verified agents                  - Transactions           │
│   - Real developer / project data       - Installment schedules  │
└─────────────────────┬────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────┐
│                   DATA ENGINEERING (Python)                      │
│   pandas · BeautifulSoup · Faker · NumPy                         │
│   - Cleaning, normalization, deduplication                       │
│   - Schema enforcement to 3rd Normal Form (3NF)                  │
│   - CSV export per table for SQL bulk import                     │
└─────────────────────┬────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────┐
│                   DATABASE LAYER (SQL Server)                    │
│   - 10 tables · 15 foreign keys · referential integrity          │
│   - Full property lifecycle: listing → sale → installments       │
│   - Business intelligence queries (agent ROI, pricing, risk)     │
└──────────────┬──────────────────────┬───────────────────────────┘
               │                      │
               ▼                      ▼
┌─────────────────────┐    ┌──────────────────────────────────────┐
│   Python EDA        │    │   Visualization Layer                │
│   Jupyter Notebook  │    │   Power BI Dashboards · Excel Pivots │
│   Seaborn · Matplotlib    KPIs · Charts · Regional Benchmarks   │
└─────────────────────┘    └──────────────────────────────────────┘
```

---

## 🛠️ Tools & Technologies

| Category | Tool | Purpose |
|----------|------|---------|
| **Database** | SQL Server | Schema creation, all analytical queries |
| **Scraping** | Python + BeautifulSoup | Real listings from Bayut.eg |
| **Data Generation** | Faker | 3,500 realistic buyer profiles |
| **Data Engineering** | Pandas, NumPy | Cleaning, transformation, CSV export |
| **EDA & Analysis** | Jupyter, Seaborn, Matplotlib | Correlation, distribution, gap analysis |
| **BI Dashboards** | Power BI Desktop | Interactive KPIs, slicers, regional maps |
| **Reporting** | Excel | Pivot tables, summary reports |

---

## 🗄️ Database Design

The schema follows **3rd Normal Form (3NF)** with 15 foreign key relationships enforcing full referential integrity across the entire property lifecycle.

### Dependency Chain

```
Cities  ──►  Neighborhoods  ──►  Developers  ──►  Projects
                                                       │
                                                  Properties
                                                       │
                                 Agents ──►    Transactions  ◄── Buyers
                                                       │
                                                  Payment Plan
                                                       │
                                              Payment Installments
```

### Entity Reference

| Table | Rows | Source | Purpose |
|-------|------|--------|---------|
| `Cities` | 7 | Manual | Root reference: Cairo, Alexandria, North Coast, etc. |
| `Neighborhoods` | 54 | Manual | Avg price/sqm and demand score per area |
| `Developers` | 32 | Manual | Palm Hills, SODIC, Emaar, Talaat Mostafa, etc. |
| `Projects` | 56 | Manual | Compounds and towers with unit capacity |
| `Agents` | ~50 | Scraped | Real Bayut.eg agents with badges and URLs |
| `Buyers` | 3,500 | Faker | Synthetic Egyptian and expat buyer profiles |
| `Properties` | 4,953 | Scraped | Real listings with full attribute set |
| `Transactions` | 1,587 | Generated | Simulated deals on Sold/Rented properties |
| `Payment_Plan` | 346 | Generated | Installment plans for qualifying transactions |
| `Payment_Installments` | 20,000+ | Generated | Individual monthly payment rows per plan |

### Key Design Decisions

- **UNIQUE constraint** on `Property_ID` in Transactions — one property can only be sold or rented once
- **NULL allowed** for `Project_ID` in Properties — supporting standalone listings outside compounds
- **Payment Plan** only links to installment-based transactions; cash and mortgage deals have no plan
- **Cities** is the root parent — Neighborhoods, Developers, and Agencies all reference it

---

## 🐍 EDA & Python Analysis

The Jupyter notebook (`Egyptian_Real_Estate_Market_2026.ipynb`) covers six major analytical chapters:

### 1. 🔍 Data Quality Audit
Custom `data_check()` diagnostic function runs across all 10 tables — reporting null counts, shape, and data types. Key cleaning actions:
- Filled `Project_ID` nulls with `0` (standalone listings)
- Standardized `Monthly_Rent_EGP`, `Floor_No`, and `Completion_Status` nulls
- Replaced `Amount_Paid_EGP` nulls with `0` for overdue installments

### 2. 📊 Price Distribution Analysis
- Histogram of properties priced under 30M EGP with KDE curve
- Box plots: price vs. property type (apartments, villas, studios)
- Log-scaled price-per-sqm distribution across all 7 cities

### 3. 🔗 Feature Correlation Matrix
Pearson correlation heatmap across 12 features vs. `Price_EGP`:

```
Bedrooms        →  +0.89  (strongest driver)
Size_Sqm        →  +0.85
Bathrooms       →  +0.76
Has_Pool        →  +0.62  (pool ↔ gym coupling: 0.72)
Has_Gym         →  +0.59
Floors          →  +0.41
Has_Parking     →  +0.38
Age (Years)     →  -0.31  (newer = higher premium)
```

### 4. 💸 Buyer & Nationality Investment Analysis
- Top 10 nationalities ranked by total EGP investment volume
- Installment default risk profiled by buyer nationality segment

### 5. ⚠️ Financial Risk Mapping
Multi-table join across `Payment_Installments → Payment_Plan → Transactions → Properties → Neighborhoods` to identify the top 10 neighborhoods by total overdue debt — visualized as a red-themed horizontal bar chart.

### 6. 📍 Supply vs. Demand Gap
- `Buyer Preferred_Type` vs. `Property_Type` inventory compared as normalized bar charts
- City-level demand ratio: buyers per listing (line at 1.0 = equilibrium)
- Undersupply alert: cities where ratio > 1.0 are flagged as seller's markets

---

## 📈 Key Insights

### Market Supply
- **4,953 properties** totaling **49.06bn EGP** in combined asking value
- **65% Ready / 35% Off-Plan** split — strong immediate inventory with healthy pipeline
- **Average price per sqm: 33,020 EGP** across all property types and cities

### Developer Landscape
- **Talaat Mostafa Group** and **Orascom** lead with 19 and 17 projects respectively
- Top 2 developers control ~64% of tracked project supply — oligopolistic structure
- **112,000+ total units** across all tracked compounds

### Pricing Psychology
> Buyers are successfully negotiating prices down by an average of **7%**

| Metric | Value |
|--------|-------|
| Average Asking Price | 9.91M EGP |
| Average Closing Price | 9.22M EGP |
| Average Saving Per Deal | **690,000 EGP** |

- Villas show the largest discount gap (~12%) vs. apartments (~4.5%)
- Installment-based deals carry 9% asking price inflation — sellers pricing in default risk
- Cash deals close 23% faster with only 3–5% negotiation room

### Regional Benchmarks

| Zone | Avg Price/sqm | Key Areas |
|------|---------------|-----------|
| 🥇 North Coast | 40,700 EGP | Marassi, Hacienda Bay |
| 🥈 Cairo Premium | 34,600 EGP | Garden City, Zamalek |
| 🥉 New Cairo | 27,200 EGP | 1st Settlement, Katameya |

### Financial Risk
- **12% overall overdue rate** across 20,000+ installment records
- **Downtown Cairo** shows the highest risk at 18.4% overdue rate
- **58% on-time payment rate** — healthy but with concentrated pockets of risk

### Supply vs. Demand Gap
- **2-bedroom apartments**: demand exceeds supply by **+7%** → undersupplied
- **3-bedroom apartments**: demand exceeds supply by **+5%** → undersupplied
- **4-bedroom villas**: oversupplied by **-6%** relative to buyer demand
- 67% of buyers prefer 2–3 bedroom apartments under 5M EGP — only 55% of supply matches

---

## 📊 Power BI Dashboards

### Dashboard 1 — Market Overview
| KPI | Value |
|-----|-------|
| Properties Count | 5K |
| Projects Tracked | 38 |
| Total Market Value | 49.06bn EGP |
| Avg Price/Sqm | 33.02K EGP |

**Charts:** Properties by completion status (pie) · Total projects by developer (bar) · Properties count by city & neighborhood (matrix)

### Dashboard 2 — Property Intelligence
| KPI | Value |
|-----|-------|
| Total Unit Capacity | 112K |
| Avg Monthly Rent | 396K EGP |
| Avg Property Size | 263 sqm |
| Total Projects | 264 |

**Charts:** Target vs. actual pricing (gauge) · Price vs. size scatter by property type · Regional pricing benchmarks (bar)

---

## 📂 Project Structure

```
EGYPTIAN REAL ESTATE MARKET ANALYSIS/
│
├── 📁 Analysis/
│   ├── 📊 Real_Estate_Market_Dashboards.pbix       # Power BI interactive dashboards
│   ├── 📗 Real_Estate_Market_Excel_Analysis.xlsx   # Pivot tables & summary reports
│   ├── 📓 Real_Estate_Market_Python_Notebook.ipynb # Full EDA & analysis notebook
│   └── 🗄️ Real_Estate_Market_SQL_Analysis.sql      # BI analytical queries
│
├── 📁 Database/
│   ├── 📁 Data_Creation/
│   │   ├── 📁 Bayut Scraper/
│   │   │   ├── 📁 Data/
│   │   │   │   ├── 📄 bayut_agents_raw.csv          # Raw scraped agent data
│   │   │   │   ├── 📄 bayut_checkpoint_6950.csv     # Scraping checkpoint file
│   │   │   │   └── 📄 bayut_properties_raw.csv      # Raw scraped property listings
│   │   │   ├── 📁 Load_to_DB/
│   │   │   │   ├── 🐍 Load_Agents.py                # Bulk loader: agents → SQL Server
│   │   │   │   └── 🐍 Load_Properties.py            # Bulk loader: properties → SQL Server
│   │   │   └── 📁 Scrapers/
│   │   │       ├── 🐍 Agents_Scraper.py             # Bayut.eg agent scraper
│   │   │       └── 🐍 Bayut_Scraper.py              # Bayut.eg property listings scraper
│   │   ├── 🗄️ Database_Creation_Script.sql          # Full schema: CREATE TABLE + FK constraints
│   │   └── 📓 Faker_Real_Estate.ipynb               # Synthetic data generation (buyers, transactions)
│   │
│   ├── 📁 SQL Insertions/
│   │   ├── 🗄️ buyers_insert.sql                     # INSERT statements for buyers table
│   │   ├── 🗄️ installments_insertionnn.sql          # INSERT statements for payment installments
│   │   ├── 🗄️ payments_complete_insert.sql          # INSERT statements for payment plans
│   │   ├── 🗄️ Queries_needed_in_Excel.sql           # SQL queries powering Excel reports
│   │   └── 🗄️ transactions_insert.sql               # INSERT statements for transactions
│   │
│   ├── 🗄️ Egyptian_Real_Estate_Market_2026_Database # SQL Server database backup
│   └── 📁 Tables/                                   # Exported table data files
│
├── 📄 Documentation.pdf                             # Full project report
├── 📊 Egyptian_Real_Estate_2026.pptx                # Executive presentation (12 slides)
├── 📐 ERD_Real_Estate_Analysis.drawio               # Entity Relationship Diagram
└── 📋 README.md                                     # This file
```

---

## 🚀 Getting Started

### Prerequisites

```bash
pip install pandas numpy matplotlib seaborn faker openpyxl jupyter
```

### Running the Notebook

```bash
# Clone the repository
git clone https://github.com/MariamTareq2211/Egyptian-Real-Estate-Market-Analysis.git
cd Egyptian-Real-Estate-Market-Analysis

# Launch Jupyter
jupyter notebook Analysis/Real_Estate_Market_Python_Notebook.ipynb
```

> **Note:** The notebook was originally developed on Google Colab. Data files are expected at the path configured inside the notebook. Update the `pd.read_excel()` paths to point to your local `Database/Tables/` folder if running locally.

### Setting Up the Database

1. Open SQL Server Management Studio (SSMS)
2. Run `Database/Data_Creation/Database_Creation_Script.sql` to create all tables and constraints
3. Use `Database/Data_Creation/Bayut Scraper/Load_to_DB/Load_Properties.py` and `Load_Agents.py` to import scraped data
4. Run the scripts inside `Database/SQL Insertions/` in this order:
   - `buyers_insert.sql`
   - `transactions_insert.sql`
   - `payments_complete_insert.sql`
   - `installments_insertionnn.sql`
5. Run `Analysis/Real_Estate_Market_SQL_Analysis.sql` for the full set of BI queries

---


## 👥 Team

 Name 

 **Mariam Tarek** 
 
 **Mohamed Ashraf** 


---

## 📄 License

This project was developed as a graduation project for academic purposes. All scraped data was collected from publicly accessible listings on Bayut.eg. Synthetic data was generated using the Faker library and does not represent real individuals.

---

<div align="center">
  <sub>Built with 🏠 data, ☕ coffee, and a lot of SQL joins · Cairo, Egypt · 2026</sub>
</div>
