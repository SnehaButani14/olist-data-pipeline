import pandas as pd
import sqlite3
import os
import warnings
from datetime import datetime

warnings.filterwarnings("ignore")

# ================================================================
# CONFIG
# ================================================================
CONFIG = {
    "data_path": os.path.join("..", "data"),
    "db_name": os.path.join("..", "output", "olist.db")
}

# ================================================================
# EXTRACT
# ================================================================
def extract(data_path):
    """
    Loads all raw CSV files from the data folder.
    Returns a dictionary of DataFrames.
    """

    print("=" * 50)
    print("EXTRACT PHASE STARTED")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    data = {}

    files_to_load = [
        ("orders", "olist_orders_dataset.csv"),
        ("customers", "olist_customers_dataset.csv"),
        ("order_items", "olist_order_items_dataset.csv"),
        ("payments", "olist_order_payments_dataset.csv"),
        ("reviews", "olist_order_reviews_dataset.csv"),
        ("products", "olist_products_dataset.csv"),
        ("sellers", "olist_sellers_dataset.csv"),
        ("category_translation", "product_category_name_translation.csv"),
    ]

    for key, filename in files_to_load:
        filepath = os.path.join(data_path, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        data[key] = pd.read_csv(filepath)
        print(f"Loaded '{key}' -> {data[key].shape[0]:,} rows")

    print(f"\nEXTRACT COMPLETE -> {len(data)} tables loaded")
    return data


# ================================================================
# TRANSFORM FUNCTIONS
# ================================================================
def transform_orders(orders_df):
    """Clean and enrich orders table."""

    print("\nTransforming orders...")
    df = orders_df.copy()

    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]

    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    df["purchase_year"] = df["order_purchase_timestamp"].dt.year
    df["purchase_month"] = df["order_purchase_timestamp"].dt.month
    df["purchase_dayofweek"] = df["order_purchase_timestamp"].dt.dayofweek
    df["purchase_hour"] = df["order_purchase_timestamp"].dt.hour

    df["delivery_days"] = (
        df["order_delivered_customer_date"] - df["order_purchase_timestamp"]
    ).dt.days

    df["is_late_delivery"] = (
        df["order_delivered_customer_date"] > df["order_estimated_delivery_date"]
    ).fillna(False).astype(int)

    print(f"Orders transformed -> {len(df):,} rows")
    return df


def transform_order_items(items_df):
    """Clean order_items and create aggregated revenue table."""

    print("Transforming order_items...")
    df = items_df.copy()

    df["total_item_value"] = df["price"] + df["freight_value"]

    aggregated = (
        df.groupby("order_id")
        .agg(
            total_revenue=("total_item_value", "sum"),
            total_items=("order_item_id", "count"),
            avg_item_price=("price", "mean"),
            total_freight=("freight_value", "sum")
        )
        .reset_index()
    )

    print(f"Order items transformed -> {len(aggregated):,} aggregated rows")
    return aggregated


def transform_payments(payments_df):
    """Aggregate payments to one row per order."""

    print("Transforming payments...")
    df = payments_df.copy()

    aggregated = (
        df.groupby("order_id")
        .agg(
            total_payment=("payment_value", "sum"),
            payment_type=("payment_type", "first"),
            num_installments=("payment_installments", "max")
        )
        .reset_index()
    )

    print(f"Payments transformed -> {len(aggregated):,} rows")
    return aggregated


def transform_reviews(reviews_df):
    """Clean review text columns."""

    print("Transforming reviews...")
    df = reviews_df.copy()

    df["review_comment_title"] = df["review_comment_title"].fillna("")
    df["review_comment_message"] = df["review_comment_message"].fillna("")

    print(f"Reviews transformed -> {len(df):,} rows")
    return df


def transform_products(products_df, translation_df):
    """Add English category names to products."""

    print("Transforming products...")
    df = products_df.copy()

    df = df.merge(translation_df, on="product_category_name", how="left")

    print(f"Products transformed -> {len(df):,} rows")
    return df


def build_master_table(orders, customers, order_revenue, payment_summary, reviews):
    """Build final master table."""

    print("Building master table...")

    master = (
        orders
        .merge(customers, on="customer_id", how="left")
        .merge(order_revenue, on="order_id", how="left")
        .merge(payment_summary, on="order_id", how="left")
    )

    avg_review = (
        reviews.groupby("order_id")["review_score"]
        .mean()
        .reset_index()
        .rename(columns={"review_score": "avg_review_score"})
    )

    master = master.merge(avg_review, on="order_id", how="left")

    print(f"Master table created -> {master.shape}")
    return master


def transform(raw_data):
    """
    Main transform function.
    Returns dictionary of cleaned tables.
    """

    print("\n" + "=" * 50)
    print("TRANSFORM PHASE STARTED")
    print("=" * 50)

    clean = {}

    clean["orders"] = transform_orders(raw_data["orders"])
    clean["order_items"] = transform_order_items(raw_data["order_items"])
    clean["payments"] = transform_payments(raw_data["payments"])
    clean["reviews"] = transform_reviews(raw_data["reviews"])
    clean["products"] = transform_products(
        raw_data["products"],
        raw_data["category_translation"]
    )
    clean["customers"] = raw_data["customers"].copy()
    clean["sellers"] = raw_data["sellers"].copy()

    clean["master"] = build_master_table(
        clean["orders"],
        clean["customers"],
        clean["order_items"],
        clean["payments"],
        clean["reviews"]
    )

    print(f"\nTRANSFORM COMPLETE -> {len(clean)} tables ready")
    return clean


# ================================================================
# LOAD
# ================================================================
def load(clean_data, db_path):
    """
    Save cleaned data into SQLite database.
    """

    print("\n" + "=" * 50)
    print("LOAD PHASE STARTED")
    print(f"Database: {db_path}")
    print("=" * 50)

    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)

    tables_to_load = {
        "orders": clean_data["orders"],
        "customers": clean_data["customers"],
        "order_items": clean_data["order_items"],
        "payments": clean_data["payments"],
        "reviews": clean_data["reviews"],
        "products": clean_data["products"],
        "sellers": clean_data["sellers"],
        "master_orders": clean_data["master"]
    }

    for table_name, df in tables_to_load.items():
        df_to_save = df.copy()

        for col in df_to_save.select_dtypes(include=["datetime64[ns]"]).columns:
            df_to_save[col] = df_to_save[col].astype(str)
            df_to_save[col] = df_to_save[col].replace("NaT", None)

        df_to_save.to_sql(
            name=table_name,
            con=conn,
            if_exists="replace",
            index=False
        )

        print(f"Loaded '{table_name}' -> {len(df):,} rows")

    conn.close()

    print(f"\nLOAD COMPLETE -> Database saved at: {db_path}")

    size_mb = os.path.getsize(db_path) / (1024 * 1024)
    print(f"Database size: {size_mb:.2f} MB")


# ================================================================
# VERIFY DATABASE
# ================================================================
def verify_database(db_path):
    """
    Verify that database was created successfully.
    """

    print("\n" + "=" * 50)
    print("DATABASE VERIFICATION")
    print("=" * 50)

    conn = sqlite3.connect(db_path)

    tables_query = """
    SELECT name
    FROM sqlite_master
    WHERE type='table'
    ORDER BY name;
    """

    tables_in_db = pd.read_sql(tables_query, conn)

    print("Tables in database:")
    print(tables_in_db.to_string(index=False))

    print("\nRow counts:")
    for table in tables_in_db["name"]:
        count = pd.read_sql(f"SELECT COUNT(*) AS rows FROM {table}", conn)
        print(f"{table:<20} : {count['rows'][0]:,} rows")

    conn.close()
    print("\nDatabase verified successfully.")


# ================================================================
# RUN COMPLETE PIPELINE
# ================================================================
def run_pipeline(config):
    """
    Run the complete ETL pipeline.
    """

    start_time = datetime.now()

    print("OLIST ETL PIPELINE STARTED")
    print(f"Start time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    raw_data = extract(config["data_path"])
    clean_data = transform(raw_data)
    load(clean_data, config["db_name"])
    verify_database(config["db_name"])

    end_time = datetime.now()
    duration = (end_time - start_time).seconds

    print("\n" + "=" * 50)
    print("PIPELINE COMPLETED SUCCESSFULLY")
    print(f"End time : {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Duration : {duration} seconds")
    print(f"Database : {config['db_name']}")
    print("=" * 50)


# ================================================================
# EXECUTE PIPELINE
# ================================================================
run_pipeline(CONFIG)