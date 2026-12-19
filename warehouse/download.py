"""Acquire the exact Olist snapshot. Alternative: put the nine verified CSVs in raw/."""

from pathlib import Path
import hashlib, zipfile, json, subprocess

root = Path("raw")
root.mkdir(exist_ok=True)
manifest = json.loads(Path("proof/inputs.json").read_text())


def good(p, v):
    return p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == v["sha256"]


if not all(good(root / k, v) for k, v in manifest.items()):
    path = root / "olist.zip"
    subprocess.run(
        [
            "curl",
            "--fail",
            "--retry",
            "3",
            "--max-time",
            "180",
            "-L",
            "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce",
            "-o",
            str(path),
        ],
        check=True,
    )
    with zipfile.ZipFile(path) as z:
        for k, v in manifest.items():
            b = z.read(k)
            if hashlib.sha256(b).hexdigest() != v["sha256"]:
                raise ValueError(f"Review upstream change in {k}")
            (root / k).write_bytes(b)
