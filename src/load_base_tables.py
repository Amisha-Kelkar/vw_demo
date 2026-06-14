from getpass import getpass
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from datetime import datetime
import uuid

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



def load_csv_to_table(file_path: str, table_name: str, source_system: str = "CSV") -> None:
    df = pd.read_csv(file_path)

    batch_id = str(uuid.uuid4())
    load_time = datetime.now()

    df["source_system"] = source_system
    df["source_file"] = file_path
    df["batch_id"] = batch_id

    print(f"Loading {file_path} into {table_name}")
    print("Rows:", len(df))
    print("Batch ID:", batch_id)

    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="append",
        index=False,
    )

    print(f"Loaded {table_name} successfully.\n")


with engine.begin() as conn:
    conn.execute(text("DELETE FROM vehicles;"))
    conn.execute(text("DELETE FROM dealers;"))
    conn.execute(text("DELETE FROM customers;"))

load_csv_to_table("data/customers.csv", "customers")
load_csv_to_table("data/dealers.csv", "dealers")
load_csv_to_table("data/vehicles.csv", "vehicles")

with engine.connect() as conn:
    for table in ["customers", "dealers", "vehicles"]:
        count = conn.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
        print(f"{table}: {count} rows")
