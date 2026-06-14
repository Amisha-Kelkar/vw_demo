from getpass import getpass
from datetime import datetime
import uuid

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# --------------------------------------------------
# 1. Database connection
# --------------------------------------------------

DB_USER = "root"
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "vw_demo"

DB_PASSWORD = getpass("Enter MySQL password: ")

db_url = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
)

engine = create_engine(db_url)


# --------------------------------------------------
# 2. Extract from CSV
# --------------------------------------------------

file_path = "data/service_orders.csv"

df = pd.read_csv(file_path)

print("Extracted CSV successfully.")
print("Raw rows:", len(df))


# --------------------------------------------------
# 3. Light cleaning and validation
# --------------------------------------------------

expected_columns = [
    "service_order_id",
    "vehicle_id",
    "dealer_id",
    "service_date",
    "service_type",
    "status",
    "amount",
    "updated_at",
]

missing_columns = [col for col in expected_columns if col not in df.columns]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

df = df[expected_columns].copy()

# Convert data types
df["service_order_id"] = pd.to_numeric(df["service_order_id"], errors="coerce")
df["vehicle_id"] = pd.to_numeric(df["vehicle_id"], errors="coerce")
df["dealer_id"] = pd.to_numeric(df["dealer_id"], errors="coerce")
df["service_date"] = pd.to_datetime(df["service_date"], errors="coerce").dt.date
df["updated_at"] = pd.to_datetime(df["updated_at"], errors="coerce")
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

# Remove rows missing critical fields
df = df.dropna(
    subset=[
        "service_order_id",
        "vehicle_id",
        "dealer_id",
        "service_date",
        "updated_at",
    ]
)

# Convert IDs back to integer after null removal
df["service_order_id"] = df["service_order_id"].astype(int)
df["vehicle_id"] = df["vehicle_id"].astype(int)
df["dealer_id"] = df["dealer_id"].astype(int)

# Standardize text fields
df["status"] = df["status"].fillna("Unknown").astype(str).str.strip().str.title()
df["service_type"] = df["service_type"].fillna("Unknown").astype(str).str.strip()

# Business validation
df = df[df["amount"] >= 0]

# Deduplicate: keep latest source record per service_order_id
df = df.sort_values("updated_at")
df = df.drop_duplicates(subset=["service_order_id"], keep="last")


# --------------------------------------------------
# 4. Add metadata columns
# --------------------------------------------------

batch_id = str(uuid.uuid4())
load_time = datetime.now()

df["source_system"] = "CSV"
df["source_file"] = file_path
df["batch_id"] = batch_id
df["loaded_at_pipeline"] = load_time

print("After cleaning rows:", len(df))
print("Batch ID:", batch_id)


# --------------------------------------------------
# 5. Load into staging table
# --------------------------------------------------

with engine.begin() as conn:
    conn.execute(text("TRUNCATE TABLE stg_service_orders;"))

df.to_sql(
    name="stg_service_orders",
    con=engine,
    if_exists="append",
    index=False,
)

print("Loaded data into staging table.")


# --------------------------------------------------
# 6. SQL transform from staging to final
# --------------------------------------------------
# Step 1: update existing records if source record is newer
# Step 2: insert brand-new records

update_sql = """
UPDATE service_orders final
JOIN stg_service_orders stg
    ON final.service_order_id = stg.service_order_id
SET
    final.vehicle_id = stg.vehicle_id,
    final.dealer_id = stg.dealer_id,
    final.service_date = stg.service_date,
    final.service_type = stg.service_type,
    final.status = stg.status,
    final.amount = stg.amount,
    final.updated_at = stg.updated_at,
    final.source_system = stg.source_system,
    final.source_file = stg.source_file,
    final.batch_id = stg.batch_id,
    final.updated_at_pipeline = CURRENT_TIMESTAMP
WHERE stg.updated_at > final.updated_at;
"""

insert_sql = """
INSERT INTO service_orders (
    service_order_id,
    vehicle_id,
    dealer_id,
    service_date,
    service_type,
    status,
    amount,
    updated_at,
    source_system,
    source_file,
    batch_id
)
SELECT
    stg.service_order_id,
    stg.vehicle_id,
    stg.dealer_id,
    stg.service_date,
    stg.service_type,
    stg.status,
    stg.amount,
    stg.updated_at,
    stg.source_system,
    stg.source_file,
    stg.batch_id,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
FROM stg_service_orders stg
LEFT JOIN service_orders final
    ON stg.service_order_id = final.service_order_id
WHERE final.service_order_id IS NULL;
"""

with engine.begin() as conn:
    stage_count = conn.execute(text("SELECT COUNT(*) FROM stg_service_orders;")).scalar()

    update_result = conn.execute(text(update_sql))
    insert_result = conn.execute(text(insert_sql))

    final_count = conn.execute(text("SELECT COUNT(*) FROM service_orders;")).scalar()

    conn.execute(text("TRUNCATE TABLE stg_service_orders;"))

    stage_after_truncate = conn.execute(text("SELECT COUNT(*) FROM stg_service_orders;")).scalar()

print("Stage row count:", stage_count)
print("Updated rows:", update_result.rowcount)
print("Inserted rows:", insert_result.rowcount)
print("Final row count:", final_count)
print("Stage row count after truncate:", stage_after_truncate)
print("CSV pipeline completed successfully.")