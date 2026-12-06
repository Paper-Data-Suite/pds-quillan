"""Issue #423: foreign resolutions are not orphaned Quillan decisions."""

from __future__ import annotations

from pathlib import Path

import pytest
from pds_core.scan_failure_metadata import load_routing_failure_metadata
from pds_core.scan_resolution_metadata import (
    create_scan_resolution_metadata,
    write_scan_resolution_metadata,
)

from quillan.scan_review_resolution import (
    ScanReviewResolutionError,
    discover_scan_review_items,
    resolve_scan_review_item,
)
from tests.test_scan_review_resolution import FAILURE_ID, _write_failure

FOREIGN_ID = "failure_20260711T120001000000Z_b1b2c3d4e5f6"


def _foreign_resolution(root: Path) -> tuple[Path, Path]:
    failure_path = _write_failure(
        root, failure_id=FOREIGN_ID, module_id="scoreform",
        stage="scoreform_route_review",
    )
    failure = load_routing_failure_metadata(root, FOREIGN_ID)
    resolution = create_scan_resolution_metadata(
        failure,
        resolution_id="resolution_foreign",
        resolution_status="resolved",
        resolution_action="dismissed_duplicate",
        resolved_at="2026-07-11T13:00:00+00:00",
        resolution_message="Synthetic teacher decision.",
    )
    return failure_path, write_scan_resolution_metadata(root, resolution)


def test_valid_foreign_resolution_is_not_a_quillan_warning(tmp_path: Path) -> None:
    _write_failure(tmp_path, scoped=False)
    failure_path, resolution_path = _foreign_resolution(tmp_path)
    before = failure_path.read_bytes(), resolution_path.read_bytes()

    discovery = discover_scan_review_items(tmp_path, include_resolved=True)

    assert tuple(item.failure_id for item in discovery.items) == (FAILURE_ID,)
    assert discovery.warnings == ()
    assert (failure_path.read_bytes(), resolution_path.read_bytes()) == before
    with pytest.raises(ScanReviewResolutionError, match="No valid Quillan"):
        resolve_scan_review_item(tmp_path, FOREIGN_ID, action="dismissed_duplicate")


def test_genuinely_absent_failure_still_warns(tmp_path: Path) -> None:
    failure_path, resolution_path = _foreign_resolution(tmp_path)
    failure_path.unlink()
    before = resolution_path.read_bytes()

    discovery = discover_scan_review_items(tmp_path, include_resolved=True)

    assert not discovery.items
    assert len(discovery.warnings) == 1
    assert "resolution references an absent valid failure" in discovery.warnings[0]
    assert resolution_path.read_bytes() == before


def test_invalid_linked_failure_is_not_silently_ignored(tmp_path: Path) -> None:
    failure_path, resolution_path = _foreign_resolution(tmp_path)
    failure_path.write_text("{broken", encoding="utf-8")
    before = resolution_path.read_bytes()

    discovery = discover_scan_review_items(tmp_path, include_resolved=True)

    assert not discovery.items
    assert len(discovery.warnings) == 2
    assert any("Skipped unreadable review record" in w for w in discovery.warnings)
    assert any("resolution references an absent valid failure" in w
               for w in discovery.warnings)
    assert resolution_path.read_bytes() == before
