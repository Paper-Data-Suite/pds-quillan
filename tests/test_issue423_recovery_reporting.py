"""Cross-surface qualification of the canonical recovery projection."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pds_core.module_operations import ModuleOperationsRequest

import quillan.attention_provider as attention
import quillan.cli_app.handlers.scan_recovery as cli_recovery
from quillan.cli import main
from quillan.review_dashboard import (
    build_assignment_review_dashboard,
    format_assignment_review_dashboard,
)
from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_review_resolution import resolve_scan_review_item
from tests.review_test_support import _write_assignment
from tests.test_scan_recovery_assembly_issue419 import _prior_selected
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files, _fixture


@pytest.mark.parametrize(
    ("state", "expected_recovery", "expected_attention"),
    [
        ("ready_for_review", 0, 0),
        ("selection_needed", 0, 1),
        ("evidence_missing", 1, 1),
        ("resolved_non_route", 0, 0),
    ],
)
def test_reporting_surfaces_share_recovery_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    state: str,
    expected_recovery: int,
    expected_attention: int,
) -> None:
    # Deliberately unscoped original failure: verified destination must supply
    # assignment context without rewriting the original Core record.
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    if state == "selection_needed":
        _prior_selected(root, locator)
    if state in {"ready_for_review", "selection_needed"}:
        recover_scan_review_page(
            root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
        )
    elif state == "evidence_missing":
        resolve_scan_review_item(
            root, FAILURE_ID, action="route_selected", route_locator=locator, target=target
        )
    else:
        resolve_scan_review_item(root, FAILURE_ID, action="dismissed_duplicate")

    before = _files(root)
    monkeypatch.setattr(cli_recovery, "resolve_workspace_root", lambda: root)
    assert main(["list-scan-recoveries", "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["complete"] is True
    assert report["warnings"] == []
    assert report["counts"] == {
        "recovery_required": expected_recovery,
        "other_attention": expected_attention - expected_recovery,
        "completed_or_closed": 1 - expected_attention,
    }
    item = report["items"][0]
    assert item["recovery_state"] == state
    assert item["actionable"] is bool(expected_attention)
    assert item["recovery_required"] is bool(expected_recovery)
    assert item["class_id"] is None
    if state != "resolved_non_route":
        assert item["effective_class_id"] == locator.class_id
        assert item["effective_assignment_id"] == locator.work_id

    dashboard = build_assignment_review_dashboard(
        root, locator.class_id, locator.work_id
    )
    assert dashboard.scan_review_available
    counts = dict(dashboard.scan_review_counts)
    assert counts["attention_items"] == expected_attention
    assert counts["recovery_required"] == expected_recovery
    assert counts["other_attention"] == expected_attention - expected_recovery
    assert len(dashboard.scan_review_items) == expected_attention
    if expected_attention:
        assert dashboard.scan_review_items[0].recovery_state == state
        assert state in format_assignment_review_dashboard(dashboard)

    # Isolate scan attention from other independently evaluated work queues.
    monkeypatch.setattr(attention, "_assignment_entries", lambda *_args: ())
    for scope in (None, locator.class_id, "other_class"):
        result = attention.evaluate_quillan_attention(
            ModuleOperationsRequest(workspace_root=root, class_id=scope)
        )
        summaries = [
            entry for entry in result.summaries if entry.code == "quillan_scan_review"
        ]
        expected = expected_attention if scope != "other_class" else 0
        counts_by_scope: list[int] = []
        for entry in summaries:
            assert entry.count is not None, "Scan attention must have an exact count."
            counts_by_scope.append(entry.count)
        assert sum(counts_by_scope) == expected
        if expected:
            assert summaries[0].class_id == locator.class_id
            assert summaries[0].work_ref == locator.work
        assert not result.notices
        assert FAILURE_ID not in repr(result)
    assert _files(root) == before


def test_incomplete_inventory_is_not_an_all_clear(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from quillan.scan_recovery_inventory import RecoveryInventory

    incomplete = RecoveryInventory((), ("Synthetic warning",), 0, False)
    monkeypatch.setattr(cli_recovery, "resolve_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(
        cli_recovery, "discover_scan_recovery_inventory", lambda *_args: incomplete
    )
    assert main(["list-scan-recoveries", "--format", "json"]) == 0
    document = json.loads(capsys.readouterr().out)
    assert document["complete"] is False
    assert document["warnings"] == ["Synthetic warning"]
    monkeypatch.setattr(
        attention, "discover_scan_recovery_inventory", lambda *_args: incomplete
    )
    result = attention.evaluate_quillan_attention(
        ModuleOperationsRequest(workspace_root=tmp_path)
    )
    assert result.evaluation == "evaluated"
    assert result.summaries == ()
    assert tuple(notice.code for notice in result.notices) == ("quillan_attention_partial",)
