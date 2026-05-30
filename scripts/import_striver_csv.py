from __future__ import annotations

import csv
import sys

from prepbits import db


def main(path: str) -> None:
    db.init_db()
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            db.add_problem(
                {
                    "title": row.get("title") or row.get("Problem") or row.get("problem"),
                    "topic": row.get("topic") or row.get("Topic") or "Imported",
                    "difficulty": row.get("difficulty") or row.get("Difficulty") or "Medium",
                    "url": row.get("url") or row.get("URL") or row.get("Link") or "",
                    "pattern": row.get("pattern") or row.get("Pattern") or "",
                    "hint": row.get("hint") or row.get("Hint") or "",
                    "source": "CSV import",
                }
            )
    print("Import complete.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/import_striver_csv.py path/to/sheet.csv")
    main(sys.argv[1])

