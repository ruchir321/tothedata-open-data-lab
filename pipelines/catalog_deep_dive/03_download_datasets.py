"""Download selected Toronto Open Data resources concurrently into raw/."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from typing import Iterable
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
PARTIAL_DIR = REPO_ROOT / "data" / "partial" / "catalog_deep_dive"
SCAN_PATH = PARTIAL_DIR / "catalog_scan.json"
RAW_DIR = REPO_ROOT / "data" / "raw" / "catalog_deep_dive"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"

# (slug, resource_id, local_filename)
DOWNLOADS = [
    ("ttc-subway-delay-data", "0b6e5c52-e993-46d6-8d74-8602ee224457", "ttc_subway_delays_since_2025.csv"),
    ("ttc-subway-delay-data", "b2d8f5e0-0997-46b5-8abd-caa685a0290b", "ttc_subway_code_descriptions.csv"),
    ("ttc-streetcar-delay-data", "cf2fdd12-6f0e-4644-aae7-0bbfc31df031", "ttc_streetcar_delays_since_2025.csv"),
    ("ttc-streetcar-delay-data", "06d13be4-a8b7-4365-ac68-2169de8e0630", "ttc_streetcar_code_descriptions.csv"),
    ("ttc-bus-delay-data", "b5725365-9252-4bfe-b6f4-cda7ddf74341", "ttc_bus_delays_since_2025.csv"),
    ("ttc-bus-delay-data", "874ae66c-9f6f-443f-91e0-1d37d416e0d8", "ttc_bus_code_descriptions.csv"),
    ("bike-share-toronto-ridership-data", "6124836d-a7ce-4f95-82ea-105fecaecd1a", "bikeshare_2026.zip"),
    ("toronto-island-ferry-ticket-counts", "6c8e7ce0-1961-4c11-ba89-9db5deda88c0", "ferry_tickets.csv"),
    ("licensed-dogs-and-cats", "1a273925-a7b3-4311-a8ed-6f67168a1393", "licensed_dogs_and_cats.csv"),
    ("licensed-dog-and-cat-names", "cad71142-964a-4b2d-a86c-d34b5d2a5369", "licensed_pet_names_since_2020.csv"),
    ("street-tree-data", "118ffec0-92f6-4f12-9158-b9df2e16395a", "street_trees_current.csv"),
    ("toronto-beaches-water-quality", "fa96223e-ccf8-4c0a-817b-6f5039311287", "beaches_water_quality.csv"),
    ("marriage-licence-statistics", "61cb68b6-2085-4d7f-a044-7da8ea935b18", "marriage_licences.csv"),
    ("short-term-rentals-registration", "9c235257-b09f-441e-bcad-1495607f9a82", "short_term_rentals.csv"),
    ("building-permits-active-permits", "dfce3b7b-4f17-4a9d-9155-5e390a5ffa97", "building_permits_active.csv"),
    ("apartment-building-evaluation", "7fa98ab2-7412-43cd-9270-cb44dd75b573", "apartment_evaluations_2023_current.csv"),
    ("lobbyist-registry", "94c1fe59-7247-4b92-b213-950f71e04aff", "lobbyist_registry.zip"),
    ("pcard-expenditures", "24b9c441-e6e6-4f81-aea0-315f613c1e6e", "pcard_expenses.csv"),
    ("library-branch-general-information", "e69b6ebb-8688-4533-8fd9-b63bff1cacdd", "library_branches.csv"),
    ("library-visits", "9800b615-d7da-46cf-bb41-d26521e09853", "library_visits.csv"),
    ("library-circulation", "d27bb12b-2575-442f-a410-a720e1de09bf", "library_circulation.csv"),
    ("dinesafe", "af0f5b8a-4b73-4a50-8781-65e949792b40", "dinesafe.csv"),
    ("parking-tickets", "0c4aa89c-ec26-45f7-86a1-eee89e9e3fb1", "parking_tickets_2025.zip"),
    ("members-of-toronto-city-council-meeting-attendance", "073189ce-951e-4a18-a466-705abf3802d1", "council_attendance_2022_2026.csv"),
]


def fetch_package_resources(
    slug: str,
    ckan_base: str = CKAN_BASE,
    timeout: int = 60,
) -> dict[str, str]:
    resp = requests.get(
        f"{ckan_base}/package_show",
        params={"id": slug},
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success"):
        raise RuntimeError(f"CKAN package_show failed for {slug}")
    resources = payload["result"].get("resources", [])
    return {
        r["id"]: r["url"]
        for r in resources
        if r.get("id") and r.get("url")
    }


def resolve_download_urls(
    downloads: Iterable[tuple[str, str, str]] = DOWNLOADS,
    scan_path: Path = SCAN_PATH,
    ckan_base: str = CKAN_BASE,
) -> dict[tuple[str, str], str]:
    url_map: dict[tuple[str, str], str] = {}
    if scan_path.exists():
        scan = json.loads(scan_path.read_text(encoding="utf-8"))
        for pkg in scan.get("packages", []):
            pkg_name = pkg.get("name")
            for res in pkg.get("resources", []):
                if pkg_name and res.get("id") and res.get("url"):
                    url_map[(pkg_name, res["id"])] = res["url"]

    fetched_slugs: set[str] = set()
    missing: list[tuple[str, str, str]] = []
    for slug, res_id, fname in downloads:
        if (slug, res_id) in url_map:
            continue
        if slug not in fetched_slugs:
            fetched_slugs.add(slug)
            for rid, rurl in fetch_package_resources(slug, ckan_base=ckan_base).items():
                url_map[(slug, rid)] = rurl
        if (slug, res_id) not in url_map:
            missing.append((slug, res_id, fname))

    if missing:
        details = ", ".join(f"{slug}/{res_id} ({fname})" for slug, res_id, fname in missing)
        raise KeyError(f"Could not resolve CKAN download URLs for: {details}")

    return url_map


def download_one(
    slug: str,
    res_id: str,
    fname: str,
    url: str,
    raw_dir: Path | None = None,
) -> str:
    target_dir = raw_dir if raw_dir is not None else RAW_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / fname
    if dest.exists() and dest.stat().st_size > 100:
        return f"[SKIP] {fname:42s} ({dest.stat().st_size / 1e6:6.2f} MB)"
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=180, headers={"User-Agent": USER_AGENT}) as r:
            r.raise_for_status()
            with tmp.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 512):
                    if chunk:
                        f.write(chunk)
        if tmp.stat().st_size == 0:
            raise RuntimeError(f"Downloaded empty file for {fname} from {url}")
        tmp.rename(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return f"[ OK ] {fname:42s} ({dest.stat().st_size / 1e6:6.2f} MB)"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    url_map = resolve_download_urls(DOWNLOADS, SCAN_PATH)

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = []
        for slug, res_id, fname in DOWNLOADS:
            url = url_map[(slug, res_id)]
            futs.append(ex.submit(download_one, slug, res_id, fname, url))
        for fut in as_completed(futs):
            print(fut.result())


if __name__ == "__main__":
    main()
