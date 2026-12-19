import os, psycopg
from pathlib import Path

with psycopg.connect(os.environ["DATABASE_URL"]) as db, db.cursor() as c:
    with (
        c.copy(
            "copy ("
            + Path("warehouse/periods.sql").read_text()
            + ") to stdout(format csv,header)"
        ) as rows,
        open("reports/periods.csv", "wb") as f,
    ):
        for b in rows:
            f.write(b)
