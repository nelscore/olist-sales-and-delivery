"""Transactional full-file CDC. Rebuild dependent marts only for new content."""

from pathlib import Path
import logging, hashlib, json, sys, os, csv
import psycopg
from psycopg import sql

root = Path(__file__).resolve().parents[1]
log = logging.getLogger("olist")
files = {
    "orders": "orders",
    "lines": "order_items",
    "responses": "order_reviews",
    "buyers": "customers",
    "products": "products",
    "sellers": "sellers",
    "places": "geolocation",
    "tenders": "order_payments",
    "translation": "",
}


def load(db, raw):
    db.execute("select pg_advisory_xact_lock(902631)")
    db.execute(
        "create schema if not exists ob_stage;create table if not exists ob_stage.batch(source text, sha text, rows bigint, loaded_at timestamptz default clock_timestamp())"
    )
    current = dict(
        db.execute(
            "select distinct on(source) source,sha from ob_stage.batch order by source,loaded_at desc"
        ).fetchall()
    )
    changed = []
    manifest = {}
    for key, stem in files.items():
        f = raw / (
            f"olist_{stem}_dataset.csv"
            if stem
            else "product_category_name_translation.csv"
        )
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        tab = sql.Identifier("ob_stage", key)
        if current.get(key) != sha:
            with f.open(encoding="utf-8-sig") as h:
                fields = next(csv.reader(h))
            db.execute(
                sql.SQL("drop table if exists {};create table {} ({})").format(
                    tab,
                    tab,
                    sql.SQL(",").join(
                        sql.Identifier(k) + sql.SQL(" text") for k in fields
                    ),
                )
            )
            with (
                db.cursor().copy(
                    sql.SQL("copy {} from stdin (format csv, header true)").format(tab)
                ) as w,
                f.open("rb") as h,
            ):
                while b := h.read(1024 * 256):
                    w.write(b)
            changed.append(key)
        n = db.execute(sql.SQL("select count(*) from {}").format(tab)).fetchone()[0]
        if key in changed:
            db.execute(
                "insert into ob_stage.batch(source,sha,rows) values (%s,%s,%s)",
                (key, sha, n),
            )
        log.info("%s %d %s", key, n, "replace" if key in changed else "skip")
        manifest[f.name] = {"rows": n, "sha256": sha}
    if (
        changed
        or "--rebuild" in sys.argv
        or not db.execute("select to_regclass('ob_mart.months')").fetchone()[0]
    ):
        db.execute((root / "warehouse/model.sql").read_text())
    db.execute((root / "warehouse/tests.sql").read_text())
    return manifest, changed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        manifest, changed = load(db, Path(sys.argv[1]))
    (root / "proof/inputs.json").write_text(json.dumps(manifest, indent=2))
    log.info("committed • %s changed sources", len(changed))
