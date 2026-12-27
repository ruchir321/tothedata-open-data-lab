"""Unit tests for EP04 live-drift validation, archival comparison, and dynamic caveats (D-01)."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EP04_DIR = REPO_ROOT / "pipelines" / "ep04_zombie_permits"
if str(EP04_DIR) not in sys.path:
    sys.path.insert(0, str(EP04_DIR))

import build_permit_findings as bpf  # noqa: E402

LOCKED_RECEIPT_PATH = REPO_ROOT / "findings" / "ep04_zombie_permits.json"


def _load_locked_receipt() -> dict:
    return json.loads(LOCKED_RECEIPT_PATH.read_text(encoding="utf-8"))


def _render_pair(findings: dict) -> tuple[str, str]:
    return json.dumps(findings, indent=2) + "\n", bpf.render_markdown(findings)


def test_locked_receipt_passes_without_drift() -> None:
    archival = _load_locked_receipt()
    current = copy.deepcopy(archival)
    json_text, md_text = _render_pair(current)

    drift = bpf.verify_findings(current, json_text, md_text, [], archival_receipt=archival)
    assert drift["has_archival_receipt"] is True
    assert drift["drifted"] is False
    assert drift["oldest_permit_changed"] is False
    assert drift["oldest_permit_drift"] is None
    assert drift["notes"] == []


def test_live_drift_when_1987_permit_closes_passes_and_reports_structured_drift() -> None:
    archival = _load_locked_receipt()
    current = copy.deepcopy(archival)

    # Simulate live CKAN feed on 2026-12-26 where 1987-04-08 and 1989-01-10 permits closed,
    # leaving 1989-04-20 (Ward 14, Toronto-Danforth) as the oldest active permit.
    current["episode"]["pull_date"] = "2026-12-26"
    current["episode"]["generated_at_utc"] = "2026-12-26T12:00:00Z"

    shifted_oldest = [
        item
        for item in current["oldest_10_active_permits_anonymized"]
        if item["application_date"] >= "1989-04-20"
    ]
    for item in shifted_oldest:
        item["age_days"] = item["age_days"] + 11
        item["age_years"] = round(item["age_days"] / 365.25, 2)

    current["oldest_10_active_permits_anonymized"] = shifted_oldest
    current["oldest_active_permit_anonymized"] = shifted_oldest[0]
    current["sources"]["active_permits"]["application_date_window"]["min"] = "1989-04-20"
    current["headline_metrics"]["active_permits_total"] -= 2
    current["headline_metrics"]["active_pre_2020_count"] -= 2
    current["headline_metrics"]["active_pre_2000_count"] -= 2
    current["active_backlog_breakdown"]["by_application_cohort"][0]["cohort"] = "Pre-2000 (1989-1999)"
    current["active_backlog_breakdown"]["by_application_cohort"][0]["active_permits"] -= 2

    json_text, md_text = _render_pair(current)
    drift = bpf.verify_findings(current, json_text, md_text, [], archival_receipt=archival)

    assert drift["has_archival_receipt"] is True
    assert drift["drifted"] is True
    assert drift["oldest_permit_changed"] is True
    assert drift["oldest_permit_drift"]["previous_permit_num"] == "87 251012 BLD"
    assert drift["oldest_permit_drift"]["current_permit_num"] == "89 017264 BLD"
    assert drift["oldest_permit_drift"]["previous_application_date"] == "1987-04-08"
    assert drift["oldest_permit_drift"]["current_application_date"] == "1989-04-20"
    assert drift["oldest_permit_drift"]["application_date_shift_days"] == 743
    assert drift["metric_deltas"]["active_permits_total"] == -2
    assert drift["metric_deltas"]["active_pre_2000_count"] == -2
    assert any("1989-04-20" in note for note in drift["notes"])


def test_clean_room_without_archival_receipt_passes() -> None:
    current = _load_locked_receipt()
    json_text, md_text = _render_pair(current)

    drift = bpf.verify_findings(current, json_text, md_text, [], archival_receipt=None)
    assert drift["has_archival_receipt"] is False
    assert drift["drifted"] is False
    assert drift["oldest_permit_changed"] is False


def test_legacy_unmapped_ward_on_oldest_permit_is_allowed() -> None:
    current = _load_locked_receipt()
    current["oldest_active_permit_anonymized"]["ward_number"] = None
    current["oldest_active_permit_anonymized"]["ward_name"] = None
    current["oldest_10_active_permits_anonymized"][0]["ward_number"] = None
    current["oldest_10_active_permits_anonymized"][0]["ward_name"] = None
    json_text, md_text = _render_pair(current)

    drift = bpf.verify_findings(current, json_text, md_text, [], archival_receipt=None)
    assert drift["has_archival_receipt"] is False


@pytest.mark.parametrize(
    "mutator, match",
    [
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("application_date", "1989/04/20"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("application_date", "1989/04/20"),
            ),
            "Invalid ISO date format",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("application_date", "1989-02-30"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("application_date", "1989-02-30"),
            ),
            "Invalid calendar date",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("application_date", "1900-01-01"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("application_date", "1900-01-01"),
                f["sources"]["active_permits"]["application_date_window"].__setitem__("min", "1900-01-01"),
            ),
            "predates Toronto archive floor",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("application_date", "2027-01-15"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("application_date", "2027-01-15"),
                f["sources"]["active_permits"]["application_date_window"].__setitem__("min", "2027-01-15"),
            ),
            "is after pull_date",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("application_date", "2022-01-01"),
                f["oldest_active_permit_anonymized"].__setitem__("age_days", 1809),
                f["oldest_active_permit_anonymized"].__setitem__("age_years", 4.95),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("application_date", "2022-01-01"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("age_days", 1809),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("age_years", 4.95),
                f["sources"]["active_permits"]["application_date_window"].__setitem__("min", "2022-01-01"),
            ),
            "multi-decade zombie bounds",
        ),
        (
            lambda f: f["sources"]["active_permits"]["application_date_window"].__setitem__("min", "1988-01-01"),
            "active_permits min",
        ),
        (
            lambda f: f["oldest_active_permit_anonymized"].__setitem__("age_days", 100),
            "oldest_active_permit_anonymized must equal",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("age_days", 100),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("age_days", 100),
            ),
            "age_days mismatch",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("ward_number", 26),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("ward_number", 26),
            ),
            "invalid ward_number",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("ward_number", None),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("ward_number", None),
            ),
            "ward_name without ward_number",
        ),
        (
            lambda f: (
                f["oldest_active_permit_anonymized"].__setitem__("postal_fsa", "M3A 1A1"),
                f["oldest_10_active_permits_anonymized"][0].__setitem__("postal_fsa", "M3A 1A1"),
            ),
            "invalid postal_fsa",
        ),
        (
            lambda f: f["oldest_10_active_permits_anonymized"].__setitem__(
                slice(1, 3),
                list(reversed(f["oldest_10_active_permits_anonymized"][1:3])),
            ),
            "not sorted",
        ),
    ],
)
def test_verify_findings_rejects_genuine_anomalies(mutator, match: str) -> None:
    current = _load_locked_receipt()
    mutator(current)
    json_text, md_text = _render_pair(current)

    with pytest.raises(AssertionError, match=match):
        bpf.verify_findings(current, json_text, md_text, [], archival_receipt=None)


def test_pii_check_handles_ward_name_collision_and_catches_real_leaks() -> None:
    current = _load_locked_receipt()
    json_text, md_text = _render_pair(current)

    # A street named DANFORTH appears inside official ward name "Toronto-Danforth",
    # so it must not false-fail when no street address or street field leaks.
    blocklist = [
        {"permit_num": "89 017264 BLD", "street_address": "999 DANFORTH", "street_name": "DANFORTH"},
    ]
    bpf.verify_findings(current, json_text, md_text, blocklist, archival_receipt=None)

    # An actual address leak must still fail immediately.
    leaked_json = json_text.replace("FSA M4J", "999 DANFORTH AVE, FSA M4J")
    with pytest.raises(AssertionError, match="PII leak detected in JSON"):
        bpf.verify_findings(current, leaked_json, md_text, blocklist, archival_receipt=None)

    # A non-ward street name leak must still fail immediately.
    non_ward_blocklist = [
        {"permit_num": "87 251012 BLD", "street_address": "123 MAPLEWOOD", "street_name": "MAPLEWOOD"},
    ]
    leaked_street = json_text.replace("Addition(s)", "Addition(s) on MAPLEWOOD")
    with pytest.raises(AssertionError, match="Street name leak detected in JSON"):
        bpf.verify_findings(current, leaked_street, md_text, non_ward_blocklist, archival_receipt=None)


def test_dynamic_caveats_reflect_live_metrics_without_stale_pins() -> None:
    act = pd.DataFrame(
        {
            "app_year": [1989, 1992, 2025],
            "iss_dt": pd.to_datetime(["1989-04-20", "1992-12-25", "2025-05-10"]),
            "STATUS": ["Inspection", "Permit Issued", "Inspection"],
        }
    )
    pre20_df = act[act["app_year"] < 2020]
    oldest = {
        "application_date": "1989-04-20",
        "ward_number": 14,
        "ward_name": "Toronto-Danforth",
        "postal_fsa": "M4J",
    }

    caveats = bpf._build_dynamic_caveats(
        pre20_df=pre20_df,
        pre_2020=2,
        iss_act_stats={"median_days": 35.0, "p90_days": 220.0},
        iss_comb_stats={"median_days": 29.0, "p90_days": 170.0},
        units_created_raw=300_000,
        units_created_proj_dedup=290_000,
        units_created_pre2020_proj=145_000,
        units_created_addr_floor=250_000,
        units_created_geoid_floor=240_000,
        oldest_active_permit=oldest,
        act=act,
        legacy_ward_rows=280,
    )

    joined = "\n".join(caveats)
    assert "50.00% of pre-2020 active permits sit in Inspection status" in joined
    assert "35.0-day median (220.0-day p90)" in joined
    assert "29.0 days (170.0-day p90)" in joined
    assert "300,000 dwelling units created; project-stem deduplication yields 290,000 (of which 50.00%" in joined
    assert "The 1989 oldest active permit" in joined
    assert "Ward 14 (Toronto-Danforth), and 3-character postal FSA (M4J)" in joined
    assert "1992-12-25" in joined
    assert "280 active rows" in joined
    assert "1987" not in joined
    assert "293" not in joined
