"""Read-budget and fail-closed regression coverage for one inventory call."""

from __future__ import annotations

from pathlib import Path
from typing import Any, NoReturn

import pytest

import quillan.scan_recovery_inventory as inventory_module
import quillan.scan_recovery_preflight as preflight
from quillan.retained_scan_pages import retained_source_page_count
from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_recovery_historical import HistoricalEvidenceState, _read_evidence_state
from quillan.scan_recovery_inventory import discover_scan_recovery_inventory
from quillan.scan_recovery_preflight import prepare_scan_review_recovery
from quillan.scan_review_resolution import QuillanReviewDiscovery, discover_scan_review_items
from tests.review_test_support import _write_assignment
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files, _fixture


def test_inventory_does_not_repeat_global_discovery_per_item(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    before = _files(root)
    real_discover = discover_scan_review_items
    calls = 0

    def counted(*args: Any, **kwargs: Any) -> QuillanReviewDiscovery:
        nonlocal calls
        calls += 1
        return real_discover(*args, **kwargs)

    def unexpected(*_args: Any, **_kwargs: Any) -> NoReturn:
        pytest.fail("Inventory repeated public action preflight discovery")

    monkeypatch.setattr(inventory_module, "discover_scan_review_items", counted)
    monkeypatch.setattr(preflight, "discover_scan_review_items", unexpected)
    found = discover_scan_recovery_inventory(root)
    assert found.complete
    assert found.items[0].state == "ready_for_review"
    assert calls == 2
    assert _files(root) == before


def test_source_proof_shared_within_call_but_not_public_preflight(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, retained, locator, target = _fixture(tmp_path)
    hashes = 0
    counts = 0
    real_hash = preflight._sha256_file
    real_count = retained_source_page_count

    def counted_hash(path: Path) -> str:
        nonlocal hashes
        hashes += 1
        return real_hash(path)

    def counted_pages(*args: Any, **kwargs: Any) -> int:
        nonlocal counts
        counts += 1
        return real_count(*args, **kwargs)

    monkeypatch.setattr(preflight, "_sha256_file", counted_hash)
    monkeypatch.setattr(preflight, "retained_source_page_count", counted_pages)
    checks = preflight._InventorySourceChecks()
    assert checks.check(root, retained) == 1
    assert checks.check(root, retained) == 1
    assert checks.unchanged()
    assert (hashes, counts) == (1, 1)
    # A new inventory session and a public action preview both read afresh.
    assert preflight._InventorySourceChecks().check(root, retained) == 1
    prepare_scan_review_recovery(root, FAILURE_ID, route_locator=locator, target=target)
    assert (hashes, counts) == (3, 3)


def test_source_change_before_inventory_return_blocks_ready_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, retained, locator, target = _fixture(tmp_path)
    _write_assignment(root, class_id=locator.class_id, assignment_id=locator.work_id)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    original = _read_evidence_state

    def changed(*args: Any, **kwargs: Any) -> tuple[HistoricalEvidenceState, str | None]:
        state = original(*args, **kwargs)
        retained.retained_source_path.write_bytes(b"changed source")
        return state

    monkeypatch.setattr(inventory_module, "_read_evidence_state", changed)
    inventory = discover_scan_recovery_inventory(root)
    assert not inventory.complete
    assert inventory.items[0].state == "blocked"
    assert inventory.items[0].actionable
    assert not inventory.items[0].recovery_required
    assert any("Retained source changed" in warning for warning in inventory.warnings)


def test_source_change_between_reuses_refuses_stale_proof(tmp_path: Path) -> None:
    root, retained, _, _ = _fixture(tmp_path)
    checks = preflight._InventorySourceChecks()
    assert checks.check(root, retained) == 1
    retained.retained_source_path.write_bytes(b"changed source")
    with pytest.raises(preflight.ScanRecoveryPreflightError, match="changed"):
        checks.check(root, retained)
    assert not checks.unchanged()
