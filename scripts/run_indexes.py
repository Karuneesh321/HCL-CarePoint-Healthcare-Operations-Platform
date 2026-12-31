
import getpass
from pathlib import Path
import mysql.connector

root = Path(__file__).resolve().parents[1]
sql_file = root / "src" / "database" / "indexes.sql"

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

    print("\nINDEX IMPLEMENTATION SUCCESSFUL")

    cursor.execute("""
        SELECT TABLE_NAME, INDEX_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = 'carepoint_healthcare'
        ORDER BY TABLE_NAME, INDEX_NAME
    """)

    indexes = cursor.fetchall()

    print("Total indexes:", len(indexes))

    for table, index in indexes:
        print(f"{table}: {index}")

finally:
    cursor.close()
    connection.close()
