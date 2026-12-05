"""Issue #423 A: reproduce the defect before changing production behavior."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_recovery_menu import launch_scan_recovery_menu
from quillan.scan_review_resolution import discover_scan_review_items
from scripts.audit_issue423_recovery import _warning_category, audit
from tests.review_test_support import _write_assignment
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files, _fixture


def test_baseline_unresolved_recovery_is_reviewable_and_not_listed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, retained, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    before = _files(root)
    initial = audit(
        root, source_filename=retained.source_filename, work_refs=(locator.work,)
    )
    assert initial["matching_evidence_candidates"] == {
        "no_candidate_in_inspected_work": 1
    }
    assert _files(root) == before

    recovered = recover_scan_review_page(
        root,
        FAILURE_ID,
        route_locator=locator,
        target=target,
        registry=_registry(),
    )
    assert recovered.reviewable
    assert recovered.completion_state == "ready_for_review"
    assert recovered.persisted.persisted.observation.module_details == {}
    assert discover_scan_review_items(root).items[0].display_status == "unresolved"
    after = _files(root)
    report = audit(
        root, source_filename=retained.source_filename, work_refs=(locator.work,)
    )
    assert report["matching_evidence_candidates"] == {
        "unique_candidate_ready_for_review": 1
    }
    assert report["matching_core_states"] == {"unresolved": 1}
    assert _files(root) == after

    # The original Core failure remains, but the recovery menu excludes it.
    monkeypatch.setattr("builtins.input", lambda _prompt: "b")
    assert launch_scan_recovery_menu(root) == 0
    output = capsys.readouterr().out
    assert "Pages needing recovery: 0" in output
    assert "Other outstanding attention: 0" in output
    assert retained.source_filename not in output
    assert _files(root) == after

    serialized = json.dumps(report)
    for private_value in (
        retained.source_filename,
        retained.source_scan_id,
        retained.source_sha256,
        retained.retained_source_relative_path,
        FAILURE_ID,
        recovered.evidence_id,
        str(root),
    ):
        assert private_value not in serialized


@pytest.mark.parametrize(
    ("warning", "expected"),
    [
        ("Skipped unreadable review record private.json: private", "unreadable_failure"),
        (
            "Skipped unreadable resolution record private.json: "
            "resolution references an absent valid failure",
            "resolution_without_discovered_failure",
        ),
        ("Skipped duplicate failure ID private.", "duplicate_failure_id"),
        ("Could not enrich failure private from its exact target", "failure_target_enrichment"),
        ("unknown sensitive diagnostic", "other_discovery_warning"),
    ],
)
def test_warning_categories_are_privacy_minimal(warning: str, expected: str) -> None:
    assert _warning_category(warning) == expected
