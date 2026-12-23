"""Unit tests for the 45-day Cold-Storage TTL freshness check in scripts/refresh_lab_dashboard.py."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_lab_dashboard as rld  # noqa: E402


def _write_receipt(tmp_path: Path, filename: str, payload: dict) -> Path:
    path = tmp_path / filename
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def test_fresh_receipt_passes_ttl(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    _write_receipt(
        tmp_path,
        "ep05_fresh.json",
        {
            "episode": {
                "id": "EP05",
                "generated_at_utc": "2026-12-20T10:00:00Z",
            },
            "sources": {
                "pets": {
                    "dataset_slug": "licensed-dogs-and-cats",
                    "package_refresh_rate": "Daily",
                }
            },
        },
    )
    ckan_freshness = {
        "licensed-dogs-and-cats": {
            "last_modified": "2026-12-19T15:00:00",
            "refresh_rate": "Daily",
        }
    }

    report = rld.check_cold_storage_ttl(tmp_path, ckan_freshness, ttl_days=45, now_utc=now)
    assert report["total_receipts"] == 1
    assert report["fresh_count"] == 1
    assert report["stale_ttl_count"] == 0
    assert report["ckan_newer_count"] == 0
    rec = report["receipts"][0]
    assert rec["file"] == "ep05_fresh.json"
    assert rec["stale_ttl"] is False
    assert rec["ckan_newer"] is False
    assert rec["needs_refresh"] is False
    assert rec["status"] == "fresh"
    assert rec["age_days"] == pytest.approx(3.08, abs=0.05)


def test_stale_daily_and_monthly_receipts_flagged(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    # 50 days old daily receipt using pulled_at
    _write_receipt(
        tmp_path,
        "daily_stale.json",
        {
            "pulled_at": "2026-11-03T12:00:00Z",
            "sources": {
                "dinesafe": {
                    "dataset_slug": "dinesafe",
                    "package_refresh_rate": "Daily",
                }
            },
        },
    )
    # 60 days old monthly receipt using retrieved_at_utc
    _write_receipt(
        tmp_path,
        "monthly_stale.json",
        {
            "retrieved_at_utc": "2026-10-24T12:00:00Z",
            "sources": {
                "pcard": {
                    "dataset_slug": "pcard-expenditures",
                    "package_refresh_rate": "Monthly",
                }
            },
        },
    )
    # 70 days old annual receipt where CKAN has NOT updated -> exempt unless CKAN newer
    _write_receipt(
        tmp_path,
        "annual_current.json",
        {
            "generated_at": "2026-10-14T12:00:00Z",
            "sources": {
                "parking": {
                    "dataset_slug": "parking-tickets",
                    "package_refresh_rate": "Annually",
                }
            },
        },
    )
    ckan_freshness = {
        "dinesafe": {"last_modified": "2026-11-01T08:00:00", "refresh_rate": "Daily"},
        "pcard-expenditures": {"last_modified": "2026-10-20T08:00:00", "refresh_rate": "Monthly"},
        "parking-tickets": {"last_modified": "2026-05-13T12:25:56", "refresh_rate": "Annually"},
    }

    report = rld.check_cold_storage_ttl(tmp_path, ckan_freshness, ttl_days=45, now_utc=now)
    by_file = {r["file"]: r for r in report["receipts"]}

    assert by_file["daily_stale.json"]["stale_ttl"] is True
    assert by_file["daily_stale.json"]["status"] == "stale_ttl"
    assert by_file["daily_stale.json"]["age_days"] == pytest.approx(50.0, abs=0.01)

    assert by_file["monthly_stale.json"]["stale_ttl"] is True
    assert by_file["monthly_stale.json"]["status"] == "stale_ttl"
    assert by_file["monthly_stale.json"]["age_days"] == pytest.approx(60.0, abs=0.01)

    assert by_file["annual_current.json"]["stale_ttl"] is False
    assert by_file["annual_current.json"]["ttl_enforced"] is False
    assert by_file["annual_current.json"]["status"] == "fresh"

    assert report["stale_ttl_count"] == 2
    assert set(report["stale_files"]) == {"daily_stale.json", "monthly_stale.json"}


def test_ckan_newer_than_receipt_flagged_even_within_ttl(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    # 5-day-old receipt (within 45-day TTL), but CKAN was modified 1 day ago
    _write_receipt(
        tmp_path,
        "ep08_behind_ckan.json",
        {
            "episode": {
                "id": "EP08",
                "generated_at_utc": "2026-12-18T00:00:00Z",
            },
            "sources": {
                "bikeshare": {
                    "dataset_slug": "bike-share-toronto-ridership-data",
                    "package_refresh_rate": "Monthly",
                }
            },
        },
    )
    # Accepts core_freshness list format as well as dict format
    ckan_freshness_list = [
        {
            "slug": "bike-share-toronto-ridership-data",
            "liveLastModified": "2026-12-22T11:02:21",
            "refreshRate": "Monthly",
        }
    ]

    report = rld.check_cold_storage_ttl(tmp_path, ckan_freshness_list, ttl_days=45, now_utc=now)
    assert report["stale_ttl_count"] == 0
    assert report["ckan_newer_count"] == 1
    assert report["ckan_newer_files"] == ["ep08_behind_ckan.json"]
    rec = report["receipts"][0]
    assert rec["stale_ttl"] is False
    assert rec["ckan_newer"] is True
    assert rec["needs_refresh"] is True
    assert rec["status"] == "ckan_newer"
    assert rec["newest_ckan_slug"] == "bike-share-toronto-ridership-data"
    assert rec["latest_ckan_last_modified"] == "2026-12-22T11:02:21Z"


def test_annual_receipt_over_ttl_flagged_when_ckan_newer(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    _write_receipt(
        tmp_path,
        "annual_outdated.json",
        {
            "generated_at": "2026-09-01",
            "sources": {
                "library": {
                    "dataset_slug": "library-visits",
                    "package_refresh_rate": "Annually",
                }
            },
        },
    )
    ckan_freshness = {"library-visits": "2026-11-20T17:23:54"}

    report = rld.check_cold_storage_ttl(tmp_path, ckan_freshness, ttl_days=45, now_utc=now)
    rec = report["receipts"][0]
    assert rec["ckan_newer"] is True
    assert rec["stale_ttl"] is True
    assert rec["status"] == "stale_ttl"


def test_missing_timestamp_flagged_as_stale(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    _write_receipt(tmp_path, "no_ts.json", {"headline_metrics": {"count": 10}})

    report = rld.check_cold_storage_ttl(tmp_path, {}, ttl_days=45, now_utc=now)
    rec = report["receipts"][0]
    assert rec["receipt_timestamp"] is None
    assert rec["stale_ttl"] is True
    assert rec["status"] == "stale_ttl"
