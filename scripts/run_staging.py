
import getpass
from pathlib import Path
import mysql.connector

root = Path(__file__).resolve().parents[1]
sql_file = root / "src" / "database" / "staging.sql"

password = getpass.getpass("MySQL root password: ")

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=password,
    database="carepoint_healthcare"
)

cursor = connection.cursor()

try:
    sql = sql_file.read_text(encoding="utf-8")

    statements = [
        statement.strip()
        for statement in sql.split(";")
        if statement.strip()
    ]

    for statement in statements:
        cursor.execute(statement)

    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]

    print("\nSTAGING IMPLEMENTATION SUCCESSFUL")
    for name in tables:
        if name in (
            "staging_records",
            "etl_run_control",
            "etl_watermark",
            "data_load_audit"
        ):
            print(" -", name)

finally:
    cursor.close()
    connection.close()
