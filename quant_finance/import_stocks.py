"""Import one CSV per transaction, preserving the original text schema."""

import argparse
import os
from contextlib import closing
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values

from .config import ROOT, load_settings


def text_value(value):
    if pd.isna(value) or value == "" or value == float("inf"):
        return "None"
    return str(value)


def import_file(connection, path):
    data = pd.read_csv(path)
    data["ticker"] = path.name.split("_")[0]
    columns = [sql.Identifier(name.lower().replace(" ", "_")) for name in data.columns]
    definitions = [sql.SQL("{} TEXT").format(column) for column in columns]
    create = sql.SQL("CREATE TABLE IF NOT EXISTS indian_stocks_2 ({})").format(
        sql.SQL(", ").join(definitions)
    )
    insert = sql.SQL("INSERT INTO indian_stocks_2 ({}) VALUES %s").format(
        sql.SQL(", ").join(columns)
    )
    rows = (tuple(map(text_value, row)) for row in data.itertuples(index=False, name=None))
    with connection, connection.cursor() as cursor:
        cursor.execute(create)
        execute_values(cursor, insert, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "data" / "Indian_stocks")
    parser.add_argument("--after", default="MINDACORP_minute.csv", help="Exclusive filename cutoff")
    args = parser.parse_args()
    load_settings()
    if not args.directory.is_dir():
        parser.error(f"Missing directory: {args.directory}")
    paths = sorted(p for p in args.directory.glob("*.csv") if p.name > args.after)
    if not paths:
        return
    failed = False
    with closing(psycopg2.connect(os.environ["DATABASE_URL"])) as connection:
        for path in paths:
            try:
                import_file(connection, path)
                print(f"Imported {path.name}")
            except (OSError, ValueError, psycopg2.Error) as error:
                failed = True
                print(f"Failed to import {path.name}: {error}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
