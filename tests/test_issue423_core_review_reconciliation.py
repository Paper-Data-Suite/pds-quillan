"""Remaining Core-linked teacher workflows share recovery-state truth."""

from __future__ import annotations

from pathlib import Path

import pytest

import quillan.scan_review_menu as menu
from quillan.post_dispatch_review import (
    QuillanReviewSource,
    discover_quillan_owned_review_items,
)
from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_recovery_menu import launch_scan_recovery_menu
from quillan.scan_review_resolution import (
    discover_scan_review_items,
    resolve_scan_review_item,
)
from tests.review_test_support import _write_assignment
from tests.test_scan_recovery_assembly_issue419 import _prior_selected
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_menu_issue419 import _inputs, _ready
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files, _fixture


def test_completed_core_record_is_history_not_active_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, retained, locator, target = _ready(tmp_path)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    before = _files(root)
    _inputs(monkeypatch, ["b"])
    assert menu._launch_core_review_menu(root) == 0
    output = capsys.readouterr().out
    assert "There are no actionable scan review items" in output
    assert retained.source_filename not in output
    _inputs(monkeypatch, ["b"])
    assert menu._launch_combined_review_menu(
        root, locator.class_id, locator.work_id
    ) == 0
    output = capsys.readouterr().out
    assert "There are no active scan problems" in output
    assert retained.source_filename not in output
    active = discover_quillan_owned_review_items(
        root, locator.work, source=QuillanReviewSource.CORE_ROUTING
    )
    assert active.items == ()
    raw = discover_quillan_owned_review_items(
        root, locator.work, source=QuillanReviewSource.CORE_ROUTING,
        include_resolved_core=True,
    )
    assert raw.items == discover_scan_review_items(root).items
    assert len(raw.items) == 1
    assert _files(root) == before


def test_unscoped_selection_is_visible_in_verified_assignment_not_unscoped_queue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, retained, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    _prior_selected(root, locator)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    before = _files(root)
    prompts = _inputs(monkeypatch, ["1", "", "b"])
    assert menu._launch_combined_review_menu(
        root, locator.class_id, locator.work_id
    ) == 0
    output = capsys.readouterr().out
    assert "Evidence selection needed (not recovery)" in output
    assert "Open Evidence" in output
    assert "Select an action: " not in prompts
    assert "Save this decision? [y/N]: " not in prompts

    _inputs(monkeypatch, ["b"])
    assert launch_scan_recovery_menu(root, unscoped_only=True) == 0
    assert retained.source_filename not in capsys.readouterr().out
    _inputs(monkeypatch, ["b"])
    assert menu._launch_core_review_menu(root, unscoped_only=True) == 0
    assert retained.source_filename not in capsys.readouterr().out

    active = discover_quillan_owned_review_items(
        root, locator.work, source=QuillanReviewSource.CORE_ROUTING
    )
    assert len(active.items) == 1
    assert active.items[0] == discover_scan_review_items(root).items[0]
    assert _files(root) == before


def test_recorded_route_gap_is_attention_but_not_a_new_core_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _, locator, target = _ready(tmp_path)
    resolve_scan_review_item(
        root, FAILURE_ID, action="route_selected", route_locator=locator, target=target
    )
    before = _files(root)
    prompts = _inputs(monkeypatch, ["1", "", "b"])
    assert menu._launch_core_review_menu(root) == 0
    output = capsys.readouterr().out
    assert "Recorded route; evidence missing" in output
    assert "Use Recover Retained Scan Pages to complete this recovery." in output
    assert "Save this decision? [y/N]: " not in prompts
    assert _files(root) == before


def test_new_evidence_invalidates_pending_core_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _, locator, target = _ready(tmp_path)

    def external_recovery(*_args: object, **_kwargs: object) -> bool:
        recover_scan_review_page(
            root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
        )
        return True

    monkeypatch.setattr(menu, "_confirm_core_resolution", external_recovery)
    _inputs(monkeypatch, ["1", "", "3", "", "", "b"])
    assert menu._launch_core_review_menu(root) == 0
    output = capsys.readouterr().out
    assert "Current recovery state changed or is incomplete" in output
    assert "There are no actionable scan review items" in output
    assert not (root / "scans" / "review" / "resolutions").exists()
