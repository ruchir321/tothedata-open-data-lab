"""Unit tests for catalog_deep_dive/03_download_datasets.py manifest and CKAN resolution (D-02)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DEEP_DIVE_DIR = REPO_ROOT / "pipelines" / "catalog_deep_dive"


def _load_module(script_name: str, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, DEEP_DIVE_DIR / script_name)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dl = _load_module("03_download_datasets.py", "catalog_deep_dive_03_download")


def test_manifest_includes_all_three_previously_missing_csvs() -> None:
    by_fname = {fname: (slug, res_id) for slug, res_id, fname in dl.DOWNLOADS}

    assert by_fname["ttc_streetcar_code_descriptions.csv"] == (
        "ttc-streetcar-delay-data",
        "06d13be4-a8b7-4365-ac68-2169de8e0630",
    )
    assert by_fname["ttc_bus_code_descriptions.csv"] == (
        "ttc-bus-delay-data",
        "874ae66c-9f6f-443f-91e0-1d37d416e0d8",
    )
    assert by_fname["library_branches.csv"] == (
        "library-branch-general-information",
        "e69b6ebb-8688-4533-8fd9-b63bff1cacdd",
    )


def test_manifest_covers_every_raw_file_read_by_steps_05_to_08() -> None:
    manifest_fnames = [fname for _, _, fname in dl.DOWNLOADS]
    assert len(manifest_fnames) == len(set(manifest_fnames)), "Duplicate filenames in DOWNLOADS manifest"
    manifest_set = set(manifest_fnames)

    # Extract all direct RAW_DIR / "filename" reads and helper CSV filename arguments across steps 05-08.
    expected_from_scripts: set[str] = set()
    raw_dir_re = re.compile(r'RAW_DIR\s*/\s*"([^"]+)"')
    csv_arg_re = re.compile(r'"([a-z0-9_]+\.(?:csv|zip))"')

    for script_name in (
        "05_analyze_transit.py",
        "06_analyze_neighbourhood.py",
        "07_analyze_housing.py",
        "08_analyze_civic_culture.py",
    ):
        text = (DEEP_DIVE_DIR / script_name).read_text(encoding="utf-8")
        expected_from_scripts.update(raw_dir_re.findall(text))
        expected_from_scripts.update(csv_arg_re.findall(text))

    missing = sorted(expected_from_scripts - manifest_set)
    assert missing == [], f"Files read by steps 05-08 missing from 03_download_datasets.DOWNLOADS: {missing}"


def test_resolve_download_urls_uses_scan_without_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sample_downloads = [
        ("ttc-streetcar-delay-data", "06d13be4-a8b7-4365-ac68-2169de8e0630", "ttc_streetcar_code_descriptions.csv"),
        ("ttc-bus-delay-data", "874ae66c-9f6f-443f-91e0-1d37d416e0d8", "ttc_bus_code_descriptions.csv"),
        ("library-branch-general-information", "e69b6ebb-8688-4533-8fd9-b63bff1cacdd", "library_branches.csv"),
    ]
    scan_file = tmp_path / "catalog_scan.json"
    scan_file.write_text(
        json.dumps(
            {
                "packages": [
                    {
                        "name": slug,
                        "resources": [{"id": res_id, "url": f"https://example.invalid/{fname}"}],
                    }
                    for slug, res_id, fname in sample_downloads
                ]
            }
        ),
        encoding="utf-8",
    )

    def fail_network(*args, **kwargs):
        raise AssertionError("Should not call CKAN when all URLs exist in catalog_scan.json")

    monkeypatch.setattr(dl, "fetch_package_resources", fail_network)

    resolved = dl.resolve_download_urls(sample_downloads, scan_path=scan_file)
    assert resolved[("ttc-streetcar-delay-data", "06d13be4-a8b7-4365-ac68-2169de8e0630")] == (
        "https://example.invalid/ttc_streetcar_code_descriptions.csv"
    )
    assert resolved[("ttc-bus-delay-data", "874ae66c-9f6f-443f-91e0-1d37d416e0d8")] == (
        "https://example.invalid/ttc_bus_code_descriptions.csv"
    )
    assert resolved[("library-branch-general-information", "e69b6ebb-8688-4533-8fd9-b63bff1cacdd")] == (
        "https://example.invalid/library_branches.csv"
    )


def test_resolve_download_urls_falls_back_to_ckan_when_scan_missing_or_partial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample_downloads = [
        ("ttc-streetcar-delay-data", "cf2fdd12-6f0e-4644-aae7-0bbfc31df031", "ttc_streetcar_delays_since_2025.csv"),
        ("ttc-streetcar-delay-data", "06d13be4-a8b7-4365-ac68-2169de8e0630", "ttc_streetcar_code_descriptions.csv"),
        ("library-branch-general-information", "e69b6ebb-8688-4533-8fd9-b63bff1cacdd", "library_branches.csv"),
    ]
    missing_scan = tmp_path / "does_not_exist.json"
    calls: list[str] = []

    def fake_fetch(slug: str, ckan_base: str = dl.CKAN_BASE, timeout: int = 60) -> dict[str, str]:
        calls.append(slug)
        if slug == "ttc-streetcar-delay-data":
            return {
                "cf2fdd12-6f0e-4644-aae7-0bbfc31df031": "https://ckan.test/streetcar-delays.csv",
                "06d13be4-a8b7-4365-ac68-2169de8e0630": "https://ckan.test/streetcar-codes.csv",
            }
        if slug == "library-branch-general-information":
            return {
                "e69b6ebb-8688-4533-8fd9-b63bff1cacdd": "https://ckan.test/library-branches.csv",
            }
        return {}

    monkeypatch.setattr(dl, "fetch_package_resources", fake_fetch)

    resolved = dl.resolve_download_urls(sample_downloads, scan_path=missing_scan)
    assert calls == ["ttc-streetcar-delay-data", "library-branch-general-information"]
    assert resolved[("ttc-streetcar-delay-data", "06d13be4-a8b7-4365-ac68-2169de8e0630")] == (
        "https://ckan.test/streetcar-codes.csv"
    )
    assert resolved[("library-branch-general-information", "e69b6ebb-8688-4533-8fd9-b63bff1cacdd")] == (
        "https://ckan.test/library-branches.csv"
    )


def test_resolve_download_urls_raises_keyerror_on_unresolvable_resource(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dl, "fetch_package_resources", lambda slug, ckan_base=dl.CKAN_BASE: {})

    with pytest.raises(KeyError, match="missing-pkg/bad-id"):
        dl.resolve_download_urls(
            [("missing-pkg", "bad-id", "missing.csv")],
            scan_path=tmp_path / "missing_scan.json",
        )


def test_download_one_writes_atomically_skips_cached_and_rejects_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    csv_bytes = b"_id,CODE,DESCRIPTION\n1,ETAC,HVAC\n2,ETAR,ARTICULATION\n" + (b"3,ETAX,POWER\n" * 10)

    def make_resp(chunks: list[bytes]) -> MagicMock:
        resp = MagicMock()
        resp.__enter__.return_value = resp
        resp.__exit__.return_value = False
        resp.raise_for_status.return_value = None
        resp.iter_content.return_value = iter(chunks)
        return resp

    monkeypatch.setattr(dl.requests, "get", lambda *a, **kw: make_resp([csv_bytes]))

    msg = dl.download_one(
        "ttc-streetcar-delay-data",
        "06d13be4-a8b7-4365-ac68-2169de8e0630",
        "ttc_streetcar_code_descriptions.csv",
        "https://ckan.test/code-descriptions.csv",
        raw_dir=tmp_path,
    )
    assert msg.startswith("[ OK ]")
    dest = tmp_path / "ttc_streetcar_code_descriptions.csv"
    assert dest.read_bytes() == csv_bytes
    assert not (tmp_path / "ttc_streetcar_code_descriptions.csv.part").exists()

    # Second call should skip cached file without hitting network.
    monkeypatch.setattr(dl.requests, "get", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("should skip")))
    skip_msg = dl.download_one(
        "ttc-streetcar-delay-data",
        "06d13be4-a8b7-4365-ac68-2169de8e0630",
        "ttc_streetcar_code_descriptions.csv",
        "https://ckan.test/code-descriptions.csv",
        raw_dir=tmp_path,
    )
    assert skip_msg.startswith("[SKIP]")

    # Empty response should raise RuntimeError and remove .part temp file.
    monkeypatch.setattr(dl.requests, "get", lambda *a, **kw: make_resp([b""]))
    with pytest.raises(RuntimeError, match="empty file"):
        dl.download_one(
            "ttc-bus-delay-data",
            "874ae66c-9f6f-443f-91e0-1d37d416e0d8",
            "ttc_bus_code_descriptions.csv",
            "https://ckan.test/empty.csv",
            raw_dir=tmp_path,
        )
    assert not (tmp_path / "ttc_bus_code_descriptions.csv.part").exists()


def test_downstream_loaders_parse_ckan_schemas_for_three_csvs(tmp_path: Path) -> None:
    # Verify exact column compatibility with 05_analyze_transit.load_code_map and 08_analyze_civic_culture.load_tpl_branches.
    streetcar_csv = tmp_path / "ttc_streetcar_code_descriptions.csv"
    streetcar_csv.write_text("_id,CODE,DESCRIPTION\n1,ETAC,HVAC\n2,ETAR,ARTICULATION (ALRV)\n", encoding="utf-8")

    bus_csv = tmp_path / "ttc_bus_code_descriptions.csv"
    bus_csv.write_text("_id,CODE,DESCRIPTION\n1,EFB,BODY\n2,EFD,DOORS\n", encoding="utf-8")

    branches_csv = tmp_path / "library_branches.csv"
    branches_csv.write_text(
        "_id,BranchCode,PhysicalBranch,BranchName,WardNo,WardName\n"
        "1,AB,1,Albion,1,Etobicoke North\n"
        "2,TRL,1,Toronto Reference Library,11,University-Rosedale\n",
        encoding="utf-8",
    )

    # Parse with the same logic as 05_analyze_transit.load_code_map
    for csv_path, expected in [
        (streetcar_csv, {"ETAC": "HVAC", "ETAR": "ARTICULATION (ALRV)"}),
        (bus_csv, {"EFB": "BODY", "EFD": "DOORS"}),
    ]:
        df = pd.read_csv(csv_path)
        cols = {c.lower().strip(): c for c in df.columns}
        code_col = cols.get("code") or df.columns[1]
        desc_col = cols.get("description") or df.columns[2]
        code_map = dict(zip(df[code_col].astype(str).str.strip(), df[desc_col].astype(str).str.strip()))
        assert code_map == expected

    # Parse with the same logic as 08_analyze_civic_culture.load_tpl_branches
    bdf = pd.read_csv(branches_csv, low_memory=False)
    bcols = {c.lower(): c for c in bdf.columns}
    code_c = bcols.get("branchcode") or bcols.get("branch_code")
    name_c = bcols.get("branchname") or bcols.get("branch_name")
    assert code_c == "BranchCode" and name_c == "BranchName"
    branch_map = dict(zip(bdf[code_c].astype(str).str.strip(), bdf[name_c].astype(str).str.strip()))
    assert branch_map == {"AB": "Albion", "TRL": "Toronto Reference Library"}
