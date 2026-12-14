"""Create (or reset) journal.db with the tables and sample data.
WARNING: running this again erases any trades you have saved."""
import sqlite3
from pathlib import Path

BASE = Path(__file__).parent


def init_db(path=BASE / "journal.db"):
    db = sqlite3.connect(path)
    db.executescript((BASE / "schema.sql").read_text())
    db.executescript((BASE / "seed.sql").read_text())
    db.commit()
    db.close()


if __name__ == "__main__":
    init_db()
    print("journal.db created.")
