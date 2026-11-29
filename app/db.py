import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def connect():
    # libpq reads PGHOST, PGUSER, PGPASSWORD, PGPORT and PGDATABASE.
    options = {}
    if os.environ.get("LIBRARY_TEST_SCHEMA"):
        from psycopg import sql
        options["options"] = "-c search_path=" + sql.Identifier(
            os.environ["LIBRARY_TEST_SCHEMA"]
        ).as_string()
    return psycopg.connect(row_factory=dict_row, **options)


def initialize():
    with connect() as db:
        db.execute(Path(__file__).with_name("schema.sql").read_text())
