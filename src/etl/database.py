"""Database connection for CarePoint ETL."""

from pathlib import Path
from dotenv import dotenv_values
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_engine():
    config = dotenv_values(
        PROJECT_ROOT / ".env",
        interpolate=False,
    )

    url = URL.create(
        "mysql+pymysql",
        username=config.get("DB_USER", "root"),
        password=config.get("DB_PASSWORD", ""),
        host=config.get("DB_HOST", "127.0.0.1"),
        port=int(config.get("DB_PORT", "3306")),
        database=config.get(
            "DB_NAME", "carepoint_healthcare"
        ),
        query={"charset": "utf8mb4"},
    )

    return create_engine(
        url,
        pool_pre_ping=True,
    )
