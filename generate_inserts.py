#!/usr/bin/env python3
\"\"\"generate_inserts.py

Downloads the Online Retail dataset from UCI, samples (or takes) the first 1000 valid rows,
normalizes the data into Customer, Product, Invoice, InvoiceDetail and writes SQL INSERT statements
into inserts_1000.sql.

Usage:
    python generate_inserts.py

Requirements:
    pip install pandas openpyxl requests python-dateutil

Notes:
 - The script avoids cancelled invoices (InvoiceNo starting with 'C') and rows with missing CustomerID.
 - It deduplicates Customers and Products and writes INSERTs in dependency order.
\"\"\"
import requests
import pandas as pd
from io import BytesIO
from dateutil import parser
import html
import sys

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx"
OUT_SQL = "inserts_1000.sql"
SAMPLE_N = 1000

def download_excel(url):
    print("Downloading dataset from:", url)
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return BytesIO(r.content)

def clean_description(s):
    if pd.isna(s):
        return ""
    return str(s).replace("'", "''")[:255]

def format_datetime(dt):
    # Ensure format compatible with MySQL/Postgres: YYYY-MM-DD HH:MM:SS
    if pd.isna(dt):
        return None
    if isinstance(dt, str):
        # try parse
        try:
            dt = parser.parse(dt)
        except Exception:
            return None
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def main():
    bio = download_excel(URL)
    df = pd.read_excel(bio, engine="openpyxl")
    # drop cancelled invoices and rows with missing CustomerID
    df = df[~df['InvoiceNo'].astype(str).str.startswith('C', na=False)]
    df = df.dropna(subset=['CustomerID'])
    df = df.head(SAMPLE_N).copy()
    # cast types
    df['CustomerID'] = df['CustomerID'].astype(int)
    df['StockCode'] = df['StockCode'].astype(str)
    df['InvoiceNo'] = df['InvoiceNo'].astype(str)
    df['Quantity'] = df['Quantity'].astype(int)
    df['UnitPrice'] = df['UnitPrice'].astype(float)
    df['Description'] = df['Description'].fillna('').astype(str)

    customers = {}
    products = {}
    invoices = {}
    invoice_details = []

    for _, row in df.iterrows():
        cid = int(row['CustomerID'])
        if cid not in customers:
            customers[cid] = row.get('Country', '') or ''

        sk = str(row['StockCode'])
        if sk not in products:
            products[sk] = {
                'Description': row.get('Description','') or '',
                'UnitPrice': float(row.get('UnitPrice', 0.0) or 0.0)
            }

        inv = str(row['InvoiceNo'])
        if inv not in invoices:
            invoices[inv] = {
                'InvoiceDate': row.get('InvoiceDate', None),
                'CustomerID': cid
            }

        invoice_details.append({
            'InvoiceNo': inv,
            'StockCode': sk,
            'Quantity': int(row.get('Quantity',0))
        })

    # write SQL file
    with open(OUT_SQL, 'w', encoding='utf-8') as f:
        f.write("-- inserts_1000.sql generated from Online Retail dataset (first 1000 valid rows)\n\n")
        # Customers
        f.write("-- Customers\n")
        for cid, country in customers.items():
            country_esc = str(country).replace("'", "''")
            f.write(f"INSERT INTO Customer (CustomerID, Country) VALUES ({cid}, '{country_esc}');\n")
        f.write("\n")
        # Products
        f.write("-- Products\n")
        for sk, p in products.items():
            desc = str(p['Description']).replace("'", "''")[:255]
            price = float(p['UnitPrice'] or 0.0)
            f.write(f"INSERT INTO Product (StockCode, Description, UnitPrice) VALUES ('{sk}', '{desc}', {price:.2f});\n")
        f.write("\n")
        # Invoices
        f.write("-- Invoices\n")
        for inv, v in invoices.items():
            invdt = v['InvoiceDate']
            invdt_fmt = None
            if pd.isna(invdt):
                invdt_fmt = "NULL"
            else:
                try:
                    invdt_fmt = pd.to_datetime(invdt).strftime('%Y-%m-%d %H:%M:%S')
                    invdt_fmt = f"'{invdt_fmt}'"
                except Exception:
                    invdt_fmt = "NULL"
            cid = v['CustomerID']
            f.write(f"INSERT INTO Invoice (InvoiceNo, InvoiceDate, CustomerID) VALUES ('{inv}', {invdt_fmt}, {cid});\n")
        f.write("\n")
        # InvoiceDetails
        f.write("-- InvoiceDetail\n")
        for d in invoice_details:
            f.write(f"INSERT INTO InvoiceDetail (InvoiceNo, StockCode, Quantity) VALUES ('{d['InvoiceNo']}', '{d['StockCode']}', {d['Quantity']});\n")

    print(f"Wrote SQL inserts to {OUT_SQL}. Next: run this SQL file against your SQL server after creating schema (schema.sql).")

if __name__ == '__main__':
    main()
