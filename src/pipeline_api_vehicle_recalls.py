from getpass import getpass
from datetime import datetime
import uuid

import requests
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
import hashlib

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
# 2. Extract from API
# --------------------------------------------------

api_url = "https://api.nhtsa.gov/recalls/recallsByVehicle"

params = {
    "make": "FORD",
    "model": "F-150",
    "modelYear": "2020",
}

response = requests.get(api_url, params=params, timeout=20)
response.raise_for_status()

payload = response.json()

if "results" not in payload:
    raise ValueError("API response does not contain 'results' field.")

records = payload["results"]

df = pd.json_normalize(records)

print("API extraction successful.")
print("Raw rows:", len(df))
print("Columns:", list(df.columns))


# --------------------------------------------------
# 3. Light cleaning and validation
# --------------------------------------------------

# Rename API columns into cleaner database-style names.
rename_map = {
    "Manufacturer": "manufacturer",
    "NHTSACampaignNumber": "nhtsa_campaign_number",
    "ReportReceivedDate": "report_received_date",
    "Component": "component",
    "Summary": "summary",
    "Consequence": "consequence",
    "Remedy": "remedy",
    "Notes": "notes",
}

df = df.rename(columns=rename_map)

expected_columns = [
    "manufacturer",
    "nhtsa_campaign_number",
    "report_received_date",
    "component",
    "summary",
    "consequence",
    "remedy",
    "notes",
]

missing_columns = [col for col in expected_columns if col not in df.columns]

if missing_columns:
    raise ValueError(f"Missing expected API columns: {missing_columns}")

df = df[expected_columns].copy()

# Clean data types
df["report_received_date"] = pd.to_datetime(
    df["report_received_date"],
    errors="coerce"
).dt.date

for col in ["manufacturer", "nhtsa_campaign_number", "component", "summary", "consequence", "remedy", "notes"]:
    df[col] = df[col].fillna("Unknown").astype(str).str.strip()

# Create a recall_id.
# In real production, use a stable natural/business key if available.
df["recall_id"] = df["nhtsa_campaign_number"]

# Remove rows without campaign number/date
df = df.dropna(subset=["recall_id", "report_received_date"])

# Remove duplicate recalls
df = df.drop_duplicates(subset=["recall_id"], keep="last")


hash_columns = [
    "manufacturer",
    "nhtsa_campaign_number",
    "report_received_date",
    "component",
    "summary",
    "consequence",
    "remedy",
    "notes",
]

df["row_hash"] = (
    df[hash_columns]
    .astype(str)
    .agg("|".join, axis=1)
    .apply(lambda x: __import__("hashlib").sha256(x.encode("utf-8")).hexdigest())
)

print("After cleaning rows:", len(df))


# --------------------------------------------------
# 4. Add metadata
# --------------------------------------------------

batch_id = str(uuid.uuid4())
load_time = datetime.now()

df["source_system"] = "NHTSA_API"
df["source_api"] = response.url
df["batch_id"] = batch_id
df["loaded_at_pipeline"] = load_time

stage_columns = [
    "recall_id",
    "manufacturer",
    "nhtsa_campaign_number",
    "report_received_date",
    "component",
    "summary",
    "consequence",
    "remedy",
    "notes",
    "row_hash",
    "source_system",
    "source_api",
    "batch_id",
    "loaded_at_pipeline",
]

df = df[stage_columns]

print("Batch ID:", batch_id)


# --------------------------------------------------
# 5. Load to staging
# --------------------------------------------------

with engine.begin() as conn:
    conn.execute(text("TRUNCATE TABLE stg_vehicle_recalls;"))

df.to_sql(
    name="stg_vehicle_recalls",
    con=engine,
    if_exists="append",
    index=False,
)

print("Loaded data into stg_vehicle_recalls.")


# --------------------------------------------------
# 6. Load from staging to final
# --------------------------------------------------
#changes are updated using the row_hash column
# New recall_id values are inserted.
# Existing recall_id values are left unchanged.
update_sql = """
UPDATE vehicle_recalls final
JOIN stg_vehicle_recalls stg
    ON final.recall_id = stg.recall_id
SET
    final.manufacturer = stg.manufacturer,
    final.nhtsa_campaign_number = stg.nhtsa_campaign_number,
    final.report_received_date = stg.report_received_date,
    final.component = stg.component,
    final.summary = stg.summary,
    final.consequence = stg.consequence,
    final.remedy = stg.remedy,
    final.notes = stg.notes,
    final.source_system = stg.source_system,
    final.source_api = stg.source_api,
    final.batch_id = stg.batch_id,
    final.row_hash = stg.row_hash,
    final.updated_at_pipeline = CURRENT_TIMESTAMP
WHERE stg.row_hash <> final.row_hash;
"""
insert_sql = """
INSERT INTO vehicle_recalls (
    recall_id,
    manufacturer,
    nhtsa_campaign_number,
    report_received_date,
    component,
    summary,
    consequence,
    remedy,
    notes,
    source_system,
    source_api,
    batch_id,
    row_hash,
    created_at_pipeline,
    updated_at_pipeline
)
SELECT
    stg.recall_id,
    stg.manufacturer,
    stg.nhtsa_campaign_number,
    stg.report_received_date,
    stg.component,
    stg.summary,
    stg.consequence,
    stg.remedy,
    stg.notes,
    stg.source_system,
    stg.source_api,
    stg.batch_id,
    stg.row_hash,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
FROM stg_vehicle_recalls stg
LEFT JOIN vehicle_recalls final
    ON stg.recall_id = final.recall_id
WHERE final.recall_id IS NULL;
"""
with engine.begin() as conn:
    stage_count = conn.execute(text("SELECT COUNT(*) FROM stg_vehicle_recalls;")).scalar()

    update_result = conn.execute(text(update_sql))
    insert_result = conn.execute(text(insert_sql))

    final_count = conn.execute(text("SELECT COUNT(*) FROM vehicle_recalls;")).scalar()

    conn.execute(text("TRUNCATE TABLE stg_vehicle_recalls;"))

    stage_after_truncate = conn.execute(
        text("SELECT COUNT(*) FROM stg_vehicle_recalls;")
    ).scalar()


print("Stage row count:", stage_count)
print("Inserted rows:", insert_result.rowcount)
print("Final row count:", final_count)
print("Stage row count after truncate:", stage_after_truncate)
print("API pipeline completed successfully.")