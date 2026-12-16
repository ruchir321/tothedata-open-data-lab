"""Scan the full Toronto Open Data CKAN catalog and identify fresh civic-interest datasets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import requests

BASE_URL = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "data" / "partial" / "catalog_deep_dive"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_SLUGS = [
    # Transit & Mobility
    "ttc-subway-delay-data",
    "ttc-streetcar-delay-data",
    "ttc-bus-delay-data",
    "bike-share-toronto-ridership-data",
    "toronto-island-ferry-ticket-counts",
    # Everyday Neighbourhood Life
    "licensed-dogs-and-cats",
    "licensed-dog-and-cat-names",
    "street-tree-data",
    "toronto-beaches-water-quality",
    "marriage-licence-statistics",
    # Housing & Built Environment
    "short-term-rentals-registration",
    "building-permits-active-permits",
    "building-permits-cleared-permits",
    "apartment-building-evaluation",
    # Civic Money, Influence & Culture
    "lobbyist-registry",
    "pcard-expenditures",
    "library-visits",
    "library-circulation",
    "public-art",
    "festivals-events",
    "dinesafe",
    # Extra hidden gem probes
    "solid-waste-management-services-diversion-rates",
    "parking-tickets",
    "parking-lot-facilities",
    "green-p-parking-2019",
    "tennis-courts-facilities",
    "outdoor-ice-rinks",
    "splash-pads",
    "water-consumption",
    "election-results",
    "traffic-volumes-midblock-vehicle-speed-volume-and-classification-daily-counts",
    "red-light-cameras",
    "automated-speed-enforcement-locations",
]

EXCLUDE_KEYWORDS = [
    "homeless", "shelter", "overdose", "opioid", "death", "fatal", "murder",
    "homicide", "shooting", "assault", "crime", "sexual", "suicide", "covid",
    "mortality", "killed", "injury", "injuries", "collision", "ksi", "trauma",
    "hate-crime", "mental-health", "police-calls", "tps-", "arrest", "victim",
]


def fetch_all_packages() -> list[dict[str, Any]]:
    all_pkgs: list[dict[str, Any]] = []
    start = 0
    rows = 200
    while True:
        resp = requests.get(
            f"{BASE_URL}/package_search",
            params={"rows": rows, "start": start},
            timeout=60,
        )
        resp.raise_for_status()
        result = resp.json()["result"]
        batch = result["results"]
        all_pkgs.extend(batch)
        total = result["count"]
        if len(all_pkgs) >= total or not batch:
            break
        start += rows
    return all_pkgs


def is_excluded(pkg: dict[str, Any]) -> bool:
    text = f"{pkg.get('name', '')} {pkg.get('title', '')} {pkg.get('topics', '')}".lower()
    return any(kw in text for kw in EXCLUDE_KEYWORDS)


def summarize_pkg(pkg: dict[str, Any]) -> dict[str, Any]:
    resources = []
    for r in pkg.get("resources", []):
        resources.append({
            "id": r.get("id"),
            "name": r.get("name"),
            "format": r.get("format"),
            "datastore_active": r.get("datastore_active"),
            "last_modified": r.get("last_modified") or r.get("created"),
            "size": r.get("size"),
            "url": r.get("url"),
        })
    return {
        "name": pkg.get("name"),
        "title": pkg.get("title"),
        "refresh_rate": pkg.get("refresh_rate"),
        "last_refreshed": pkg.get("last_refreshed"),
        "metadata_modified": pkg.get("metadata_modified"),
        "topics": pkg.get("topics"),
        "civic_issues": pkg.get("civic_issues"),
        "owner_division": pkg.get("owner_division"),
        "num_resources": len(resources),
        "resources": resources,
    }


def main() -> None:
    pkgs = fetch_all_packages()
    print(f"Total CKAN packages fetched: {len(pkgs)}")

    summaries = [summarize_pkg(p) for p in pkgs]
    by_slug = {s["name"]: s for s in summaries}

    fresh_2025_2026 = [
        s for s in summaries
        if (s.get("last_refreshed") or s.get("metadata_modified") or "") >= "2025-01-01"
    ]
    print(f"Packages refreshed/modified in 2025-2026: {len(fresh_2025_2026)}")

    # Check targets
    print("\n=== TARGET SLUG MATCHES ===")
    for slug in TARGET_SLUGS:
        if slug in by_slug:
            s = by_slug[slug]
            lr = s.get("last_refreshed") or s.get("metadata_modified")
            fmts = sorted({(r.get("format") or "").upper() for r in s["resources"]})
            ds = any(r.get("datastore_active") for r in s["resources"])
            print(f"  [FOUND] {slug:45s} | refreshed={str(lr)[:10]} | res={s['num_resources']:2d} | ds={ds} | fmts={fmts}")
        else:
            # Fuzzy search
            part = slug.split("-")[0]
            matches = [k for k in by_slug if part in k][:4]
            print(f"  [MISS ] {slug:45s} | similar: {matches}")

    # Find fresh 2025/2026 non-excluded hidden gems
    print("\n=== FRESH 2026 HIDDEN GEMS (non-excluded, excluding targets) ===")
    target_set = set(TARGET_SLUGS)
    gems = []
    for p, s in zip(pkgs, summaries):
        if s["name"] in target_set or is_excluded(p):
            continue
        lr = str(s.get("last_refreshed") or s.get("metadata_modified") or "")
        if lr >= "2026-01-01":
            # Prefer datasets with CSV/XLSX/JSON/datastore
            good_res = [
                r for r in s["resources"]
                if (r.get("format") or "").upper() in {"CSV", "XLSX", "XLS", "JSON", "ZIP"}
                or r.get("datastore_active")
            ]
            if good_res:
                gems.append((lr, s["name"], s["title"], s.get("refresh_rate"), len(good_res)))

    gems.sort(reverse=True)
    for lr, slug, title, rr, nres in gems[:60]:
        print(f"  {lr[:10]} | {slug:50s} | rr={str(rr):12s} | res={nres:2d} | {title}")

    out_path = OUT_DIR / "catalog_scan.json"
    out_path.write_text(json.dumps({
        "total_packages": len(summaries),
        "fresh_2025_2026_count": len(fresh_2025_2026),
        "packages": summaries,
    }, indent=2))
    print(f"\nSaved full catalog scan to {out_path}")


if __name__ == "__main__":
    main()
