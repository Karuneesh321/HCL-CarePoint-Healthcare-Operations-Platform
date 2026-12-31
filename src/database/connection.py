
from pathlib import Path
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def get_database_url():
    return URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "carepoint_healthcare"),
        query={"charset": "utf8mb4"},
    )


engine = create_engine(
    get_database_url(),
    pool_pre_ping=True,
)


def get_connection():
    return engine.connect()


def test_connection():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT VERSION(), DATABASE()")
        ).one()

        return {
            "mysql_version": result[0],
            "database": result[1],
            "status": "CONNECTED",
        }


if __name__ == "__main__":
    print(test_connection())
