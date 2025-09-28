#!/usr/bin/env python3
\"\"\"mongodb_scripts.py

PyMongo example to insert transaction-centric and customer-centric documents from the Online Retail dataset.
This script expects a local MongoDB instance running or an Atlas connection string.

Usage:
    python mongodb_scripts.py --mode download_and_insert
    python mongodb_scripts.py --mode sample_from_file path/to/your/OnlineRetail.xlsx

Requirements:
    pip install pymongo pandas openpyxl requests

Notes:
 - The script shows how to use connection pooling (MongoClient default supports pooling).
 - It includes basic error handling for connectivity.
 - For Atlas, replace MONGO_URI with your connection string.

\"\"\"
import argparse
import pandas as pd
import requests
from io import BytesIO
from pymongo import MongoClient, errors
import sys

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx"
MONGO_URI_LOCAL = "mongodb://localhost:27017/?maxPoolSize=100"
# For Atlas use something like:
MONGO_URI_ATLAS = "mongodb+srv://<username>:<password>@cluster0.mongodb.net/?retryWrites=true&w=majority"

def download_df(url, nrows=1000):
    print("Downloading dataset...")
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    df = pd.read_excel(BytesIO(r.content), engine='openpyxl')
    df = df[~df['InvoiceNo'].astype(str).str.startswith('C', na=False)]
    df = df.dropna(subset=['CustomerID'])
    df = df.head(nrows).copy()
    df['CustomerID'] = df['CustomerID'].astype(int)
    return df

def to_transaction_docs(df):
    docs = []
    grouped = df.groupby('InvoiceNo')
    for inv, g in grouped:
        items = []
        first = g.iloc[0]
        for _, row in g.iterrows():
            items.append({
                'StockCode': str(row['StockCode']),
                'Description': str(row.get('Description','')),
                'Quantity': int(row.get('Quantity',0)),
                'UnitPrice': float(row.get('UnitPrice',0.0))
            })
        doc = {
            'InvoiceNo': str(inv),
            'InvoiceDate': pd.to_datetime(first['InvoiceDate']).to_pydatetime(),
            'CustomerID': int(first['CustomerID']),
            'Country': first.get('Country',''),
            'Items': items
        }
        docs.append(doc)
    return docs

def to_customer_docs(df):
    docs = []
    grouped = df.groupby('CustomerID')
    for cid, g in grouped:
        invoices = []
        for inv, gg in g.groupby('InvoiceNo'):
            items = []
            for _, row in gg.iterrows():
                items.append({
                    'StockCode': str(row['StockCode']),
                    'Quantity': int(row.get('Quantity',0)),
                    'UnitPrice': float(row.get('UnitPrice',0.0))
                })
            invoices.append({
                'InvoiceNo': str(inv),
                'InvoiceDate': pd.to_datetime(gg.iloc[0]['InvoiceDate']).to_pydatetime(),
                'Items': items
            })
        docs.append({
            'CustomerID': int(cid),
            'Country': g.iloc[0].get('Country',''),
            'Invoices': invoices
        })
    return docs

def insert_docs(uri, dbname='retail_db', collname='transactions', docs=None):
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000, maxPoolSize=100)
        db = client[dbname]
        coll = db[collname]
        if docs:
            print(f"Inserting {len(docs)} documents into {dbname}.{collname} ...")
            coll.insert_many(docs)
            print("Insert complete.")
    except errors.ServerSelectionTimeoutError as e:
        print("Could not connect to MongoDB:", e)
    except Exception as e:
        print("Error during insert:", e)
    finally:
        try:
            client.close()
        except:
            pass

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['download_and_insert','sample_from_file'], default='download_and_insert')
    parser.add_argument('--file', help='path to local Online Retail xlsx file when using sample_from_file')
    parser.add_argument('--use_atlas', action='store_true', help='Use Atlas connection (edit MONGO_URI_ATLAS)')
    args = parser.parse_args()

    if args.mode == 'download_and_insert':
        df = download_df(URL, nrows=1000)
    else:
        if not args.file:
            print("Provide --file path when using sample_from_file mode")
            sys.exit(1)
        df = pd.read_excel(args.file, engine='openpyxl')
        df = df[~df['InvoiceNo'].astype(str).str.startswith('C', na=False)]
        df = df.dropna(subset=['CustomerID']).head(1000).copy()
        df['CustomerID'] = df['CustomerID'].astype(int)

    tx_docs = to_transaction_docs(df)
    cust_docs = to_customer_docs(df)

    uri = MONGO_URI_ATLAS if args.use_atlas else MONGO_URI_LOCAL
    # insert transactions
    insert_docs(uri, dbname='retail_db', collname='transactions', docs=tx_docs)
    # insert customers
    insert_docs(uri, dbname='retail_db', collname='customers', docs=cust_docs)

if __name__ == '__main__':
    main()
