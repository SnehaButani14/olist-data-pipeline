"""
================================================================
Olist E-Commerce ETL Pipeline
================================================================
Author  : Your Name
Dataset : Brazilian E-Commerce Public Dataset by Olist (Kaggle)
GitHub  : https://github.com/YOUR_USERNAME/olist-data-engineering

Description:
    Standalone ETL pipeline script.
    Extracts 9 raw CSV files, transforms and cleans data,
    loads into SQLite database (olist.db).

Usage:
    Run from project root directory:
    $ python scripts/etl_pipeline.py

Output:
    output/olist.db — SQLite database with 9 clean tables
================================================================
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import warnings
from datetime import datetime

warnings.filterwarnings('ignore')

# ================================================================
# CONFIG — All settings in one place
# ================================================================
CONFIG = {
    'data_path'   : os.path.join('data'),
    'output_path' : os.path.join('output'),
    'db_name'     : os.path.join('output', 'olist.db'),
}

# ================================================================
# EXTRACT
# ================================================================
def extract(data_path):
    """
    Loads all 9 raw CSV files from data folder.
    Returns dictionary of DataFrames.
    """
    print("\n" + "=" * 50)
    print("🅴  EXTRACT PHASE")
    print("=" * 50)

    data = {}

    files = [
        ('orders',               'olist_orders_dataset.csv'),
        ('customers',            'olist_customers_dataset.csv'),
        ('order_items',          'olist_order_items_dataset.csv'),
        ('payments',             'olist_order_payments_dataset.csv'),
        ('reviews',              'olist_order_reviews_dataset.csv'),
        ('products',             'olist_products_dataset.csv'),
        ('sellers',              'olist_sellers_dataset.csv'),
        ('category_translation', 'product_category_name_translation.csv'),
    ]

    for key, filename in files:
        filepath = os.path.join(data_path, filename)

        # Check file exists before loading
        if not os.path.exists(filepath):
            raise FileNotFoundError(
                f"❌ File not found: {filepath}\n"
                f"   Please download dataset from Kaggle and "
                f"place CSVs in the data/ folder."
            )

        data[key] = pd.read_csv(filepath)
        print(f"  ✅ {key:<25} → {len(data[key]):>7,} rows")

    print(f"\n  Total tables loaded: {len(data)}")
    return data


# ================================================================
# TRANSFORM — Individual table functions
# ================================================================
def transform_orders(df):
    """Cleans orders table — fixes dates, engineers features."""

    df = df.copy()

    # Convert date columns from string to datetime
    date_cols = [
        'order_purchase_timestamp',
        'order_approved_at',
        'order_delivered_carrier_date',
        'order_delivered_customer_date',
        'order_estimated_delivery_date'
    ]
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors='coerce')

    # Extract date features
    df['purchase_year']      = df['order_purchase_timestamp'].dt.year
    df['purchase_month']     = df['order_purchase_timestamp'].dt.month
    df['purchase_dayofweek'] = df['order_purchase_timestamp'].dt.dayofweek
    df['purchase_hour']      = df['order_purchase_timestamp'].dt.hour

    # Calculate delivery duration
    df['delivery_days'] = (
        df['order_delivered_customer_date'] -
        df['order_purchase_timestamp']
    ).dt.days

    # Flag late deliveries (1 = late, 0 = on time)
    df['is_late_delivery'] = (
        df['order_delivered_customer_date'] >
        df['order_estimated_delivery_date']
    ).astype(int)

    return df


def transform_order_items(df):
    """
    Creates revenue column.
    Aggregates to 1 row per order.
    Also returns raw version with seller_id intact.
    """

    df = df.copy()

    # Create revenue column
    df['total_item_value'] = df['price'] + df['freight_value']

    # Aggregated version (1 row per order)
    aggregated = (
        df.groupby('order_id')
        .agg(
            total_revenue   = ('total_item_value', 'sum'),
            total_items     = ('order_item_id',    'count'),
            avg_item_price  = ('price',            'mean'),
            total_freight   = ('freight_value',    'sum')
        )
        .reset_index()
    )

    # Return BOTH versions
    # raw = has seller_id, product_id (for detailed analysis)
    # aggregated = 1 row per order (for master table joins)
    return df, aggregated


def transform_payments(df):
    """Aggregates payments to 1 row per order."""

    df = df.copy()

    aggregated = (
        df.groupby('order_id')
        .agg(
            total_payment    = ('payment_value',        'sum'),
            payment_type     = ('payment_type',         'first'),
            num_installments = ('payment_installments', 'max')
        )
        .reset_index()
    )

    return aggregated


def transform_reviews(df):
    """Fills missing review text with empty string."""

    df = df.copy()
    df['review_comment_title']   = df['review_comment_title'].fillna('')
    df['review_comment_message'] = df['review_comment_message'].fillna('')
    return df


def transform_products(df, translation_df):
    """Adds English category names."""

    df = df.copy()
    df = df.merge(translation_df, on='product_category_name', how='left')
    return df


def build_master_table(orders, customers, order_revenue,
                        payment_summary, reviews):
    """Merges all tables into single master table."""

    # Average review score per order
    avg_review = (
        reviews.groupby('order_id')['review_score']
        .mean()
        .reset_index()
        .rename(columns={'review_score': 'avg_review_score'})
    )

    master = (
        orders
        .merge(customers,       on='customer_id', how='left')
        .merge(order_revenue,   on='order_id',    how='left')
        .merge(payment_summary, on='order_id',    how='left')
        .merge(avg_review,      on='order_id',    how='left')
    )

    return master


def transform(raw_data):
    """
    Main transform function.
    Calls all individual transform functions.
    Returns dictionary of all cleaned tables.
    """

    print("\n" + "=" * 50)
    print("🆃  TRANSFORM PHASE")
    print("=" * 50)

    clean = {}

    # Transform each table
    clean['orders']    = transform_orders(raw_data['orders'])
    print(f"  ✅ orders transformed        → {len(clean['orders']):>7,} rows")

    # order_items returns TWO versions
    raw_items, agg_items     = transform_order_items(raw_data['order_items'])
    clean['order_items_raw'] = raw_items   # has seller_id, product_id
    clean['order_items']     = agg_items   # aggregated for joins
    print(f"  ✅ order_items_raw           → {len(raw_items):>7,} rows")
    print(f"  ✅ order_items (aggregated)  → {len(agg_items):>7,} rows")

    clean['payments']  = transform_payments(raw_data['payments'])
    print(f"  ✅ payments transformed      → {len(clean['payments']):>7,} rows")

    clean['reviews']   = transform_reviews(raw_data['reviews'])
    print(f"  ✅ reviews transformed       → {len(clean['reviews']):>7,} rows")

    clean['products']  = transform_products(
                            raw_data['products'],
                            raw_data['category_translation']
                         )
    print(f"  ✅ products transformed      → {len(clean['products']):>7,} rows")

    clean['customers'] = raw_data['customers'].copy()
    clean['sellers']   = raw_data['sellers'].copy()
    print(f"  ✅ customers loaded          → {len(clean['customers']):>7,} rows")
    print(f"  ✅ sellers loaded            → {len(clean['sellers']):>7,} rows")

    # Build master table
    clean['master'] = build_master_table(
        clean['orders'],
        clean['customers'],
        clean['order_items'],
        clean['payments'],
        clean['reviews']
    )
    print(f"  ✅ master_orders built       → {clean['master'].shape}")

    return clean


# ================================================================
# LOAD
# ================================================================
def load(clean_data, db_path):
    """
    Saves all cleaned DataFrames into SQLite database.
    """

    print("\n" + "=" * 50)
    print("🅻  LOAD PHASE")
    print(f"   Database: {db_path}")
    print("=" * 50)

    # Create output folder if not exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)

    # Tables to load → name in DB : DataFrame
    tables = {
        'orders'          : clean_data['orders'],
        'customers'       : clean_data['customers'],
        'order_items'     : clean_data['order_items'],
        'order_items_raw' : clean_data['order_items_raw'],
        'payments'        : clean_data['payments'],
        'reviews'         : clean_data['reviews'],
        'products'        : clean_data['products'],
        'sellers'         : clean_data['sellers'],
        'master_orders'   : clean_data['master'],
    }

    for table_name, df in tables.items():

        # Convert datetime columns to string for SQLite
        df_save = df.copy()
        for col in df_save.select_dtypes(include=['datetime64']).columns:
            df_save[col] = df_save[col].astype(str)

        df_save.to_sql(
            name      = table_name,
            con       = conn,
            if_exists = 'replace',
            index     = False
        )
        print(f"  ✅ {table_name:<25} → {len(df):>7,} rows loaded")

    conn.close()

    # Show final database size
    size_mb = os.path.getsize(db_path) / (1024 * 1024)
    print(f"\n  💾 Database size: {size_mb:.2f} MB")
    print(f"  📁 Location: {os.path.abspath(db_path)}")


# ================================================================
# MAIN PIPELINE
# ================================================================
def run_pipeline(config):
    """
    Master function — runs complete ETL pipeline.
    Single entry point for the entire pipeline.
    """

    start_time = datetime.now()

    print("=" * 50)
    print("🚀 OLIST ETL PIPELINE STARTED")
    print(f"   Time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # Run all 3 phases
    raw_data   = extract(config['data_path'])
    clean_data = transform(raw_data)
    load(clean_data, config['db_name'])

    # Summary
    end_time = datetime.now()
    duration = (end_time - start_time).seconds

    print("\n" + "=" * 50)
    print("🎉 PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"   Duration : {duration} seconds")
    print(f"   Database : {config['db_name']}")
    print("=" * 50)


# ================================================================
# ENTRY POINT
# ================================================================
if __name__ == '__main__':
    run_pipeline(CONFIG)