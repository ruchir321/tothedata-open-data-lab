"""Inspect column headers, sample rows, and zip archive contents for all downloaded raw files."""

from __future__ import annotations

import csv
from pathlib import Path
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "catalog_deep_dive"


def inspect_csv(path: Path) -> None:
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            with path.open("r", encoding=enc, errors="strict") as f:
                reader = csv.reader(f)
                header = next(reader, [])
                row1 = next(reader, [])
                row2 = next(reader, [])
            print(f"\n[CSV] {path.name} (enc={enc})")
            print(f"  cols ({len(header)}): {header}")
            print(f"  row1: {row1[:10]}")
            print(f"  row2: {row2[:10]}")
            return
        except UnicodeDecodeError:
            continue


def inspect_zip(path: Path) -> None:
    print(f"\n[ZIP] {path.name}")
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        print(f"  files ({len(names)}): {names[:15]}")
        # Peek first csv/xml/txt file inside
        for n in names:
            if n.lower().endswith((".csv", ".txt", ".xml")) and not n.startswith("__MACOSX"):
                with zf.open(n) as f:
                    lines = [f.readline().decode("utf-8-sig", errors="replace").strip() for _ in range(3)]
                print(f"  sample from {n}:")
                for line in lines:
                    print(f"    {line[:200]}")
                break


def main() -> None:
    for p in sorted(RAW_DIR.iterdir()):
        if p.suffix == ".csv":
            inspect_csv(p)
        elif p.suffix == ".zip":
            inspect_zip(p)


if __name__ == "__main__":
    main()
