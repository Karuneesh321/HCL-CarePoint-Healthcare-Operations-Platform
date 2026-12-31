
import getpass
from pathlib import Path

import mysql.connector


ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "src" / "database" / "indexes.sql"
DATABASE = "carepoint_healthcare"


def load_sql_statements():
    """Read SQL file and remove comment lines."""
    sql = SQL_FILE.read_text(encoding="utf-8")

    clean_sql = "\n".join(
        line
        for line in sql.splitlines()
        if not line.strip().startswith("--")
    )

    return [
        statement.strip()
        for statement in clean_sql.split(";")
        if statement.strip()
    ]


def main():
    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    password = getpass.getpass("MySQL root password: ")

    connection = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password=password,
        database=DATABASE
    )

    cursor = connection.cursor()

    created = 0
    skipped = 0

    try:
        statements = load_sql_statements()

        for statement in statements:
            if statement.upper().startswith("USE "):
                continue

            parts = statement.split()

            if len(parts) < 5 or parts[0].upper() != "CREATE":
                raise ValueError(f"Unexpected SQL statement: {statement}")

            index_name = parts[2]
            table_name = parts[4].split("(")[0]

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM information_schema.statistics
                WHERE table_schema = %s
                  AND table_name = %s
                  AND index_name = %s
                """,
                (DATABASE, table_name, index_name)
            )

            exists = cursor.fetchone()[0] > 0

            if exists:
                print(f"SKIPPED: {index_name} already exists")
                skipped += 1
            else:
                cursor.execute(statement)
                print(f"CREATED: {index_name}")
                created += 1

        connection.commit()

        print("\nINDEX IMPLEMENTATION SUCCESSFUL")
        print(f"Created: {created}")
        print(f"Skipped: {skipped}")
        print(f"Total processed: {created + skipped}")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
