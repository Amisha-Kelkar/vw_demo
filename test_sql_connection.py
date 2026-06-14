from getpass import getpass
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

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

with engine.connect() as conn:
    result = conn.execute(text("SELECT DATABASE();"))
    print("Connected to database:", result.fetchone()[0])