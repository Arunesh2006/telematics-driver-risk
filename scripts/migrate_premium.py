import os
import sys

from sqlalchemy import inspect, text

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from database import engine


def column_exists(table_name: str, column_name: str) -> bool:
    inspector = inspect(engine)
    return any(column["name"] == column_name for column in inspector.get_columns(table_name))


def main() -> None:
    if column_exists("drivers", "base_premium"):
        print("base_premium column already exists; skipping migration.")
        return

    dialect = engine.dialect.name
    if dialect == "postgresql":
        statement = "ALTER TABLE drivers ADD COLUMN IF NOT EXISTS base_premium FLOAT DEFAULT 100.0"
    else:
        statement = "ALTER TABLE drivers ADD COLUMN base_premium FLOAT DEFAULT 100.0"

    with engine.begin() as connection:
        connection.execute(text(statement))

    print("base_premium column added successfully.")


if __name__ == "__main__":
    main()
