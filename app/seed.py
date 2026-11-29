"""Load the unchanged course CSV and add optional fictional demo inventory."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from app.db import connect, initialize

DATASET_HASH = "4d21d0e0433128657c752e3a3d0405ac0ec11675d6c70c64cb0abf4ab1acb76a"


def seed(path=Path("books.csv")):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DATASET_HASH:
        raise ValueError("books.csv differs from the original course dataset.")
    initialize()
    with connect() as db:
        # Keep two simultaneous seed commands from competing.
        db.execute("SELECT pg_advisory_xact_lock(605523)")
        loaded = 0
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                result = db.execute(
                    """INSERT INTO books
                    (source_book_id,title,authors,isbn,isbn13,publication_year,
                     language_code,average_rating,image_url)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (source_book_id) DO NOTHING RETURNING id""",
                    (int(row["book_id"]), row["title"], row["authors"],
                     row["isbn"] or None, row["isbn13"] or None,
                     row["original_publication_year"] or None,
                     row["language_code"] or None, row["average_rating"] or None,
                     row["image_url"] or None),
                ).fetchone()
                loaded += result is not None
        locations = [
            ("Main Library", "branch", "Demo town center"),
            ("Community Book Van", "mobile", "Traveling collection"),
            ("Riverside Community Center", "community", "Demo riverside"),
        ]
        for location in locations:
            db.execute(
                "INSERT INTO locations(name,kind,address) VALUES (%s,%s,%s) "
                "ON CONFLICT (name) DO NOTHING", location,
            )
        for name, email in [
            ("Alex Rivera", "alex@example.test"),
            ("Sam Chen", "sam@example.test"),
            ("Jordan Brooks", "jordan@example.test"),
            ("Taylor Reed", "taylor@example.test"),
            ("Morgan Ellis", "morgan@example.test"),
        ]:
            db.execute(
                "INSERT INTO members(name,email) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                (name, email),
            )
        places = {r["name"]: r["id"] for r in db.execute("SELECT id,name FROM locations")}
        for book in db.execute("SELECT id,source_book_id FROM books WHERE source_book_id <= 50").fetchall():
            source_id = book["source_book_id"]
            location = places["Community Book Van" if source_id <= 15 else "Main Library"]
            db.execute(
                "INSERT INTO copies(book_id,barcode,location_id) VALUES (%s,%s,%s) "
                "ON CONFLICT (barcode) DO NOTHING",
                (book["id"], f"DEMO-{source_id:05d}", location),
            )
        total = db.execute("SELECT count(*) AS n FROM books").fetchone()["n"]
    return {"books_added": loaded, "books_total": total, "dataset_sha256": DATASET_HASH}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default="books.csv")
    args = parser.parse_args()
    print(json.dumps(seed(args.csv), indent=2))
