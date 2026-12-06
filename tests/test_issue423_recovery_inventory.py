"""Synthetic verification of the canonical recovery-state projection."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image
from pds_core.route_registrations import load_route_registration, write_route_registration
from pds_core.routing_models import RouteLocator, route_locator_to_dict
from pds_core.scan_failure_metadata import (
    load_routing_failure_metadata,
    routing_failure_metadata_from_dict,
    routing_failure_metadata_path,
    routing_failure_metadata_to_dict,
    write_routing_failure_metadata,
)
from pds_core.scan_retention import retain_source_scan

from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_recovery_inventory import (
    RecoveryInventoryItem,
    discover_scan_recovery_inventory,
)
from quillan.scan_review_resolution import resolve_scan_review_item
from quillan.submission_page_management import mark_submission_page_needs_rescan
from tests.review_test_support import _write_assignment
from tests.test_scan_recovery_assembly_issue419 import _prior_selected, _setup
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files, _fixture


def _only(root: Path) -> RecoveryInventoryItem:
    before = _files(root)
    inventory = discover_scan_recovery_inventory(root)
    assert len(inventory.items) == 1
    assert _files(root) == before
    return inventory.items[0]


@pytest.mark.parametrize("scoped", [False, True])
def test_existing_explicit_recovery_reconciles_without_core_resolution(
    tmp_path: Path, scoped: bool
) -> None:
    root, _, locator, target = _fixture(tmp_path, scoped=scoped)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    assert _only(root).state == "route_selection_required"
    recovered = recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    assert recovered.reviewable
    for _ in range(2):
        item = _only(root)
        assert item.failure.display_status == "unresolved"
        assert item.state == "ready_for_review"
        assert item.association == "unique_physical_observation"
        assert item.observation_id == recovered.evidence_id
        assert item.route_locator == locator
        assert not item.actionable
        assert not item.recovery_required
    assert not (root / "scans" / "review" / "resolutions").exists()


def test_existing_candidate_is_not_a_recovery_attempt(tmp_path: Path) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    prior = _prior_selected(root, locator)
    result = recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    item = _only(root)
    assert item.state == "selection_needed"
    assert item.observation_id == result.evidence_id
    assert item.selected_evidence_id == prior
    assert item.actionable
    assert not item.recovery_required


def test_later_teacher_state_and_damaged_evidence_remain_visible(
    tmp_path: Path,
) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    result = recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    assert _only(root).state == "ready_for_review"
    mark_submission_page_needs_rescan(
        root, locator.class_id, locator.work_id,
        result.persisted.persisted.observation.student_id, 1,
    )
    assert _only(root).state == "teacher_action_needed"
    result.persisted.persisted.evidence_path.write_bytes(b"damaged")
    item = _only(root)
    assert item.state == "blocked"
    assert item.actionable
    assert not item.recovery_required


def test_historical_route_keeps_explicit_authority(tmp_path: Path) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    decision = resolve_scan_review_item(
        root, FAILURE_ID, action="route_selected", route_locator=locator, target=target
    )
    item = _only(root)
    assert item.state == "evidence_missing"
    assert item.recovery_required
    assert item.resolution_id == decision.resolution_id
    recovered = recover_scan_review_page(
        root, FAILURE_ID, use_recorded_route=True, registry=_registry()
    )
    item = _only(root)
    assert item.association == "recorded_route"
    assert item.state == "ready_for_review"
    assert item.observation_id == recovered.evidence_id
    assert not item.actionable
    resolve_scan_review_item(root, FAILURE_ID, action="deferred")
    assert _only(root).state == "deferred"


def test_duplicate_physical_failure_prevents_legacy_inference(tmp_path: Path) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    data = routing_failure_metadata_to_dict(
        load_routing_failure_metadata(root, FAILURE_ID)
    )
    data["failure_id"] = "failure_20260711T120001000000Z_b1b2c3d4e5f6"
    write_routing_failure_metadata(root, routing_failure_metadata_from_dict(data))
    before = _files(root)
    inventory = discover_scan_recovery_inventory(root)
    assert len(inventory.items) == 2
    assert all(item.state == "ambiguous" for item in inventory.items)
    assert all(item.actionable and not item.recovery_required for item in inventory.items)
    assert _files(root) == before


def test_unreadable_observation_prevents_automatic_suppression(tmp_path: Path) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    result = recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    result.persisted.persisted.observation_path.write_text("{broken", encoding="utf-8")
    before = _files(root)
    inventory = discover_scan_recovery_inventory(root)
    assert not inventory.complete
    assert not inventory.observation_coverage_complete
    assert inventory.warnings
    assert inventory.items[0].state == "blocked"
    assert _files(root) == before


def test_nonroute_resolution_remains_historical(tmp_path: Path) -> None:
    root, _, _, _ = _fixture(tmp_path)
    resolve_scan_review_item(root, FAILURE_ID, action="dismissed_duplicate")
    item = _only(root)
    assert item.state == "resolved_non_route"
    assert not item.actionable


def test_persisted_but_unassembled_observation_is_actionable(tmp_path: Path) -> None:
    root, _, _, _, persisted = _setup(tmp_path)
    item = _only(root)
    assert item.state == "assembly_pending"
    assert item.association == "unique_physical_observation"
    assert item.observation_id == persisted.persisted.observation.observation_id
    assert item.actionable and item.recovery_required


def test_missing_evidence_does_not_hide_failure(tmp_path: Path) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    result = recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    result.persisted.persisted.evidence_path.unlink()
    item = _only(root)
    assert item.state == "blocked"
    assert item.actionable and not item.recovery_required


def test_same_filename_and_page_distinct_retained_scans_are_not_duplicates(
    tmp_path: Path,
) -> None:
    root, retained, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    other = tmp_path / "second_scan" / retained.source_filename
    other.parent.mkdir()
    Image.new("RGB", (30, 20), "black").save(other)
    second = retain_source_scan(root, other)
    assert second.source_filename == retained.source_filename
    assert second.source_scan_id != retained.source_scan_id
    data = routing_failure_metadata_to_dict(
        load_routing_failure_metadata(root, FAILURE_ID)
    )
    second_id = "failure_20260711T120001000000Z_b1b2c3d4e5f6"
    data.update(
        failure_id=second_id,
        source_scan_id=second.source_scan_id,
        source_sha256=second.source_sha256,
        retained_source_path=second.retained_source_relative_path,
    )
    write_routing_failure_metadata(root, routing_failure_metadata_from_dict(data))
    before = _files(root)
    inventory = discover_scan_recovery_inventory(root)
    assert inventory.complete
    assert {item.failure.failure_id: item.state for item in inventory.items} == {
        FAILURE_ID: "ready_for_review",
        second_id: "route_selection_required",
    }
    assert _files(root) == before


def test_original_registered_route_conflict_does_not_hide_recovered_candidate(
    tmp_path: Path,
) -> None:
    root, _, locator, target = _fixture(tmp_path, scoped=True)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    data = routing_failure_metadata_to_dict(
        load_routing_failure_metadata(root, FAILURE_ID)
    )
    other = RouteLocator("PDS2", locator.work, "rt_ffffffffffffffffffffffffffffffff")
    registration = load_route_registration(root, locator)
    write_route_registration(root, replace(registration, locator=other))
    # Synthetic historical inconsistency: the original failure names a
    # different valid registration, even though the physical page matches.
    data["route_locator"] = route_locator_to_dict(other)
    replacement = routing_failure_metadata_from_dict(data)
    routing_failure_metadata_path(root, FAILURE_ID).unlink()
    write_routing_failure_metadata(root, replacement)
    item = _only(root)
    assert item.state == "ambiguous"
    assert item.actionable and not item.recovery_required
