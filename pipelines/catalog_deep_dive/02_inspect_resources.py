"""Inspect resources of our selected 20 datasets from catalog_scan.json."""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCAN_PATH = REPO_ROOT / "data" / "partial" / "catalog_deep_dive" / "catalog_scan.json"

SELECTED = [
    "ttc-subway-delay-data",
    "ttc-streetcar-delay-data",
    "ttc-bus-delay-data",
    "bike-share-toronto-ridership-data",
    "toronto-island-ferry-ticket-counts",
    "private-transportation-companies-vehicle-operating-data",
    "licensed-dogs-and-cats",
    "licensed-dog-and-cat-names",
    "street-tree-data",
    "toronto-beaches-water-quality",
    "marriage-licence-statistics",
    "short-term-rentals-registration",
    "building-permits-active-permits",
    "apartment-building-evaluation",
    "lobbyist-registry",
    "pcard-expenditures",
    "library-visits",
    "library-circulation",
    "dinesafe",
    "parking-tickets",
    "members-of-toronto-city-council-meeting-attendance",
]


def main() -> None:
    data = json.loads(SCAN_PATH.read_text())
    by_slug = {p["name"]: p for p in data["packages"]}

    for slug in SELECTED:
        p = by_slug.get(slug)
        if not p:
            print(f"MISSING: {slug}")
            continue
        print(f"\n=== {slug} (refreshed: {p.get('last_refreshed')}) ===")
        for r in p["resources"]:
            fmt = (r.get("format") or "").upper()
            if fmt in {"XML", "GPKG", "SHP", "GEOJSON"}:
                continue
            size_mb = (r.get("size") or 0) / (1024 * 1024)
            print(
                f"  id={r['id']} | fmt={fmt:4s} | ds={str(r['datastore_active']):5s} | "
                f"mod={str(r.get('last_modified'))[:10]} | {size_mb:6.2f}MB | {r['name']}"
            )


if __name__ == "__main__":
    main()
