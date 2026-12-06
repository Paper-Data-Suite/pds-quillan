"""Verify recovery-menu reconciliation and read-only navigation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, NoReturn

import pytest

import quillan.scan_recovery_menu as menu
from quillan.scan_recovery_completion import recover_scan_review_page
from quillan.scan_recovery_inventory import RecoveryInventory, discover_scan_recovery_inventory
from tests.test_scan_recovery_assembly_issue419 import _prior_selected, _setup
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_menu_issue419 import _inputs, _ready
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID, _files


def test_completion_disappears_after_attempt_and_on_reentry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, retained, _, _ = _ready(tmp_path)
    _inputs(monkeypatch, ["1", "1", "y", "y", "", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    first = capsys.readouterr().out
    assert "Pages needing recovery: 1" in first
    assert "Pages needing recovery: 0" in first
    assert "View completed and closed records (1)" in first
    assert first.count("Choose registered route") == 1
    before = _files(root)
    _inputs(monkeypatch, ["v", "", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    output = capsys.readouterr().out
    assert "Completed and Closed Scan Records" in output
    assert f"{retained.source_filename}; physical page 1" in output
    assert "Recovered; ready for review" in output
    assert "Choose registered route" not in output
    assert _files(root) == before


def test_selection_needed_offers_details_not_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _, locator, target = _ready(tmp_path)
    _prior_selected(root, locator)
    recover_scan_review_page(
        root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
    )
    before = _files(root)
    prompts = _inputs(monkeypatch, ["1", "", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    output = capsys.readouterr().out
    assert "Pages needing recovery: 0" in output
    assert "Other outstanding attention: 1" in output
    assert "Evidence selection needed (not recovery)" in output
    assert "Open Evidence" in output
    assert "Recover this exact retained page? [y/N]: " not in prompts
    assert _files(root) == before


def test_pending_assembly_uses_exact_observed_route(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _, _, _, _ = _setup(tmp_path)
    prompts = _inputs(monkeypatch, ["1", "y", "", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    output = capsys.readouterr().out
    assert "Evidence saved; assembly pending" in output
    assert "Pages needing recovery: 0" in output
    assert "Use this registered route? [y/N]: " not in prompts
    assert prompts.count("Recover this exact retained page? [y/N]: ") == 1


def test_navigation_only_reuses_inventory_until_explicit_refresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, _, _, _ = _ready(tmp_path)
    real = discover_scan_recovery_inventory
    calls = 0

    def counted(workspace_root: Path) -> RecoveryInventory:
        nonlocal calls
        calls += 1
        return real(workspace_root)

    monkeypatch.setattr(menu, "discover_scan_recovery_inventory", counted)
    before = _files(root)
    _inputs(monkeypatch, ["x", "", "v", "", "1", "b", "r", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    assert calls == 2
    assert _files(root) == before


def test_new_evidence_after_confirmation_prevents_stale_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _, locator, target = _ready(tmp_path)

    def external_recovery(_prepared: object, **_kwargs: Any) -> bool:
        recover_scan_review_page(
            root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
        )
        return True

    def unexpected(*_args: Any, **_kwargs: Any) -> NoReturn:
        pytest.fail("Stale row must not trigger another recovery")

    monkeypatch.setattr(menu, "_confirm_recovery", external_recovery)
    monkeypatch.setattr(menu, "execute_prepared_scan_recovery", unexpected)
    _inputs(monkeypatch, ["1", "1", "y", "", "b"])
    assert menu.launch_scan_recovery_menu(root) == 0
    output = capsys.readouterr().out
    assert "Scan Recovery Changed" in output
    assert "No recovery has been attempted." in output
    assert "Pages needing recovery: 0" in output
