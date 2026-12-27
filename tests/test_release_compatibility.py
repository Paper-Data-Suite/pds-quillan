from __future__ import annotations

import ast
from pathlib import Path

import pytest

import scripts.verify_release_compatibility as compatibility


def test_release_compatibility_passes_current_tree() -> None:
    compatibility.validate_release_compatibility()


def test_release_version_and_historical_boundaries_are_exact() -> None:
    assert compatibility.RELEASE_VERSION == "0.11.0"
    assert compatibility.PREVIOUS_RELEASE_VERSION == "0.10.5"
    assert compatibility.PRIOR_RELEASE_VERSION == "0.10.4"
    assert compatibility.SECOND_PRIOR_RELEASE_VERSION == "0.10.3"
    assert compatibility.THIRD_PRIOR_RELEASE_VERSION == "0.10.2"
    assert compatibility.FOURTH_PRIOR_RELEASE_VERSION == "0.10.1"
    assert compatibility.BASE_RELEASE_VERSION == "0.10.0"
    assert compatibility.HISTORICAL_PREVIOUS_RELEASE_FILES == (Path("docs/v0.10.5_installed_reporting_review_acceptance.md"),)
    assert compatibility.HISTORICAL_PRIOR_RELEASE_FILES == (Path("docs/v0.10.4_installed_scan_path_acceptance.md"),)
    assert compatibility.HISTORICAL_SECOND_PRIOR_RELEASE_FILES == (Path("docs/v0.10.3_installed_resubmission_inbox_acceptance.md"),)
    assert compatibility.HISTORICAL_THIRD_PRIOR_RELEASE_FILES == (Path("docs/v0.10.2_installed_selected_review_read_acceptance.md"),)
    assert compatibility.HISTORICAL_FOURTH_PRIOR_RELEASE_FILES == (Path("docs/v0.10.1_installed_batch_feedback_acceptance.md"),)
    assert compatibility.HISTORICAL_BASE_RELEASE_FILES == (
        Path("docs/v0.10.0_installed_class_set_acceptance.md"),
        Path("docs/physical_acceptance_v0.10.0.md"),
    )

def test_active_release_surfaces_name_v0110() -> None:
    for relative in compatibility.ACTIVE_VERSION_FILES:
        assert compatibility.RELEASE_VERSION in compatibility._read(relative)


def test_historical_release_files_remain_identified() -> None:
    groups = (
        (
            compatibility.HISTORICAL_PREVIOUS_RELEASE_FILES,
            compatibility.PREVIOUS_RELEASE_VERSION,
        ),
        (
            compatibility.HISTORICAL_PRIOR_RELEASE_FILES,
            compatibility.PRIOR_RELEASE_VERSION,
        ),
        (
            compatibility.HISTORICAL_SECOND_PRIOR_RELEASE_FILES,
            compatibility.SECOND_PRIOR_RELEASE_VERSION,
        ),
        (
            compatibility.HISTORICAL_THIRD_PRIOR_RELEASE_FILES,
            compatibility.THIRD_PRIOR_RELEASE_VERSION,
        ),
        (compatibility.HISTORICAL_FOURTH_PRIOR_RELEASE_FILES, compatibility.FOURTH_PRIOR_RELEASE_VERSION),
        (
            compatibility.HISTORICAL_BASE_RELEASE_FILES,
            compatibility.BASE_RELEASE_VERSION,
        ),
    )
    for files, version in groups:
        for relative in files:
            assert version in compatibility._read(relative)


def test_core_floor_and_upper_bound_are_exact() -> None:
    specifier = compatibility.EXPECTED_CORE_SPECIFIER
    assert "0.6.9" in specifier
    assert "0.6.7" not in specifier
    assert "0.6.6" not in specifier
    assert "0.6.5" not in specifier
    assert "0.6.4" not in specifier
    assert "0.6.2" not in specifier
    assert "0.7.0" not in specifier

def test_import_root_extracts_imports() -> None:
    tree = ast.parse(
        "import meridian.adapters\nfrom vitrine.models import Candidate\n"
    )
    assert [
        root
        for node in ast.walk(tree)
        for root in compatibility._import_root(node)
    ] == ["meridian", "vitrine"]


def test_sibling_import_audit_rejects_runtime_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = tmp_path / "quillan"
    package.mkdir()
    (package / "bad.py").write_text("import meridian\n", encoding="utf-8")
    monkeypatch.setattr(compatibility, "PROJECT_ROOT", tmp_path)
    with pytest.raises(compatibility.ReleaseCompatibilityError, match="sibling"):
        compatibility.validate_sibling_import_isolation()


def test_operations_profile_is_part_of_release_boundary() -> None:
    compatibility.validate_routing_publication_and_operations_profiles()


@pytest.mark.parametrize("source", [
    "from pds_core.reviewed_roster import commit_reviewed_roster as save",
    "classes.write_class_roster()",
    "WRITES_ENABLED = True",
])
def test_candidate_rejects_native_roster_writes(tmp_path: Path, source: str) -> None:
    (tmp_path / "writer.py").write_text(source, encoding="utf-8")
    with pytest.raises(compatibility.ReleaseCompatibilityError, match="#432"):
        compatibility.validate_roster_delegation(tmp_path)
