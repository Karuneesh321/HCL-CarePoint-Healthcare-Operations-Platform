
import getpass
from pathlib import Path
import mysql.connector

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = PROJECT_ROOT / "src" / "database" / "schema.sql"

password = getpass.getpass("Enter MySQL root password: ")

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=password
)

cursor = connection.cursor()

try:
    sql = SCHEMA_FILE.read_text(encoding="utf-8")

    # Remove SQL comment lines
    lines = [
        line for line in sql.splitlines()
        if not line.strip().startswith("--")
    ]

    statements = "\n".join(lines).split(";")

    for statement in statements:
        statement = statement.strip()
        if statement:
            cursor.execute(statement)

    cursor.execute("SHOW TABLES FROM carepoint_healthcare")
    tables = cursor.fetchall()

    print("\nCAREPOINT DATABASE CREATED")
    print("Total tables:", len(tables))

    for table in tables:
        print(" -", table[0])

finally:
    cursor.close()
    connection.close()
