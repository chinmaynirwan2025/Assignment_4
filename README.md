# Assignment 4 — SQL & MongoDB Implementation

This repository contains solutions for Assignment 4 using the **UCI Online Retail Dataset**.

---

## Prerequisites
1. **Python 3.8+** installed on your system.  
2. Required Python packages:
   ```bash
   pip install pandas openpyxl requests python-dateutil pymongo
   ```
3. **Database Setup**  
   - Install **MySQL** (preferred), or adjust `schema.sql` for PostgreSQL/SQLite.  
   - Install **MongoDB** (local deployment or Atlas cluster).  

---

## Step 1 — SQL (Q1)
1. Open your SQL client (MySQL Workbench / CLI).  
2. Run the schema file:
   ```sql
   SOURCE schema.sql;
   ```
3. Generate 1000 INSERT statements:
   ```bash
   python generate_inserts.py
   ```
   This creates a file `inserts_1000.sql`.  
4. Import the generated data into your database:
   ```sql
   SOURCE inserts_1000.sql;
   ```

---

## Step 2 — MongoDB (Q2 & Q4)
1. Ensure MongoDB is running locally (or have Atlas connection string ready).  
2. Run the MongoDB script:
   ```bash
   python mongodb_scripts.py --mode download_and_insert
   ```
   This downloads 1000 rows, then inserts into:  
   - `retail_db.transactions` (transaction-centric documents)  
   - `retail_db.customers` (customer-centric documents)  

3. To use a local Excel file instead of downloading:
   ```bash
   python mongodb_scripts.py --mode sample_from_file --file "Online Retail.xlsx"
   ```

4. To connect to Atlas, edit the file `mongodb_scripts.py` and replace `MONGO_URI_ATLAS` with your cluster string, then run:
   ```bash
   python mongodb_scripts.py --mode download_and_insert --use_atlas
   ```

---

## Step 3 — CRUD & Performance (Q3)
- Use SQL queries and PyMongo methods to perform **Create, Read, Update, Delete**.  
- Measure execution time (e.g., with Python’s `time` module or database EXPLAIN plans).  
- Compare SQL joins vs. MongoDB embedded documents.  
- Document findings in a PDF and upload as required.  

---

## Notes
- **SQL dialects:**  
  - MySQL → works as-is.  
  - PostgreSQL → change `AUTO_INCREMENT` to `SERIAL`.  
  - SQLite → change to `INTEGER PRIMARY KEY AUTOINCREMENT`.  

- **MongoDB Atlas:** Make sure IP whitelist and credentials are set.  

- **Data size:** Only 1000 rows are inserted for testing; you can adjust in `generate_inserts.py`.  

---
