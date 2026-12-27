import os
import shutil
from collections.abc import Callable
from importlib import metadata
from io import StringIO
from pathlib import Path
from typing import NoReturn

import pds_core
import pytest
from pds_core import teacher_menus
from pds_core.classes import load_class_roster
from pds_core.enrollment_history import query_enrollment_membership

from quillan.classroom_handoff import visit_classroom
from quillan.cli import main
from quillan.menu_context import MenuSessionContext
from tests.synthetic_classroom import CLASS, SEED, YEAR, Scenario, classroom


def snap(root: Path) -> dict[Path, bytes | None]:
    return {
        p.relative_to(root): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


def call(root: Path, keys: list[str], hook: Callable[[], object] | None = None) -> str:
    answers = iter(keys)
    out = StringIO()
    err = StringIO()

    def read() -> str:
        a = next(answers, "")
        if a == "C" and hook:
            assert "C. Confirm exact" in out.getvalue()[-150:]
            hook()
        return a + "\n" if a else ""

    v = visit_classroom(
        MenuSessionContext(root),
        interactive=True,
        read_line=read,
        output=out,
        error_output=err,
    )
    assert v.result is not None, (v.message, out.getvalue(), err.getvalue())
    return v.result.durability.name


remove = ["2", "1", "3", "R", "C"]


@pytest.mark.parametrize("scenario", [Scenario.TRACKED, Scenario.UNTRACKED])
def test_lifecycle(scenario: Scenario) -> None:
    with classroom(scenario) as root:
        before = snap(root)
        for keys in [
            remove[:-1] + ["M"],
            ["2", "1", "2", "E", "period", "3", "DONE", "C"],
            ["2", "1", "I", str(SEED), "C"],
        ]:
            assert call(root, keys) == "NO_CHANGE"
            assert before == snap(root)
        assert call(root, remove) == "COMMITTED"
        m = query_enrollment_membership(root, CLASS, YEAR, "01002")
        assert (m.status, m.history_integrity) == (
            ("historically_verified", "coherent")
            if scenario == Scenario.TRACKED
            else ("unknown", "not_established")
        )
        assert call(root, ["2", "1", "I", str(SEED), "C"]) == "COMMITTED"
        assert len(load_class_roster(root, CLASS).students) == 3


@pytest.mark.parametrize("scenario", list(Scenario))
def test_denial(scenario: Scenario) -> None:
    with classroom(scenario) as root:
        before = snap(root)
        for args in [
            [
                "add-student",
                CLASS,
                "--student-id",
                "0044",
                "--last-name",
                "Sample",
                "--first-name",
                "Test",
                "--period",
                "3",
            ],
            ["update-student", CLASS, "01002", "--period", "5"],
            ["create", CLASS, "--input", str(SEED)],
        ]:
            assert main(["roster", *args, "--yes"]) == 1
            assert snap(root) == before


@pytest.mark.parametrize(
    "kind", ["workspace", "saved", "roster", "metadata", "year", "conflict"]
)
def test_scope(kind: str) -> None:
    with classroom(
        Scenario.CONFLICT if kind == "conflict" else Scenario.TRACKED
    ) as root:
        alt = root.parent / "other"
        shutil.copytree(root, alt)
        before = snap(root)

        def change() -> None:
            if kind == "year":
                from datetime import datetime, timezone

                from pds_core.school_years import close_school_year

                close_school_year(
                    root, closed_at=datetime(2027, 6, 1, tzinfo=timezone.utc)
                )
                before.clear()
                before.update(snap(root))
            if kind == "workspace":
                os.environ["PDS_WORKSPACE_ROOT"] = str(alt)
            if kind == "saved":
                save_workspace_root(alt)
            if kind in ["metadata", "roster"]:
                file = (
                    root
                    / "classes"
                    / CLASS
                    / ("class.json" if kind == "metadata" else "roster.csv")
                )
                file.write_bytes(file.read_bytes() + b"\n")
                before[file.relative_to(root)] = file.read_bytes()

        if kind == "saved":
            from pds_core.workspace import (
                get_workspace_config_path,
                save_workspace_root,
            )

            assert get_workspace_config_path().is_relative_to(root.parent)
            del os.environ["PDS_WORKSPACE_ROOT"]
            save_workspace_root(root)
        old = snap(alt)
        result = call(root, remove, change)
        assert snap(alt) == old
        if kind in ("workspace", "saved"):
            from pds_core.workspace import resolve_workspace_root

            assert resolve_workspace_root() == alt
        assert result == "NO_CHANGE" and before == snap(root)


@pytest.mark.parametrize(
    "action", ["first_import", "first_add", "create", "edit", "add", "replace"]
)
def test_saved(action: str) -> None:
    from pds_core.workspace import (
        get_workspace_config_path,
        resolve_workspace_root,
        save_workspace_root,
    )

    scenario = {
        "create": Scenario.EMPTY,
        "first_add": Scenario.METADATA_ONLY,
        "first_import": Scenario.METADATA_ONLY,
    }.get(action, Scenario.TRACKED)
    with classroom(scenario) as root:
        assert get_workspace_config_path().is_relative_to(root.parent)
        del os.environ["PDS_WORKSPACE_ROOT"]
        save_workspace_root(root)
        alt = root.parent / "second"
        shutil.copytree(root, alt)
        src = root.parent / "input.csv"
        rows = SEED.read_text().splitlines()
        src.write_text("\n".join([rows[0], *reversed(rows[1:])]) + "\n")
        keys = {
            "create": ["6", CLASS, "2026-09-08T08:00:00-04:00", "C"],
            "edit": ["2", "1", "3", "E", "period", "5", "DONE", "C"],
            "add": ["2", "1", "A", "0025", "Robin", "Stone", "3", "DONE", "C"],
        }.get(action, ["2", "1", "I", str(src), "C"])
        if action == "first_add":
            keys = ["2", "1", "A", "0025", "Robin", "Stone", "3", "DONE", "C"]
        if action == "first_import":
            keys.insert(-1, "N")
        a, b = snap(root), snap(alt)
        result = call(root, keys, lambda: save_workspace_root(alt))
        assert resolve_workspace_root() == alt and snap(alt) == b
        assert result == "NO_CHANGE" and a == snap(root)


def test_interrupted_then_restore(monkeypatch: pytest.MonkeyPatch) -> None:
    from pds_core import enrollment_history as history

    with classroom(Scenario.TRACKED) as root:
        backup = root.parent / "backup"
        shutil.copytree(root, backup)
        before = snap(root)

        def stop(*args: object) -> NoReturn:
            raise OSError("synthetic interruption")

        with monkeypatch.context() as fault:
            fault.setattr(history, "finalize_live_transition_locked", stop)
            status = call(root, remove)
            assert status in ("PARTIAL", "INDETERMINATE")
        assert (
            history.plan_enrollment_recovery(root, CLASS, YEAR).pending_digest
            is not None
        )
        pending = snap(root)
        recovery = history.plan_enrollment_recovery(root, CLASS, YEAR)
        with pytest.raises(ValueError, match="Unresolved preparation"):
            history.cleanup_enrollment_recovery(recovery, confirmed=True)
        assert snap(root) == pending
        assert (
            call(root, ["2", "1", "1", "R", "C"]) == "NO_CHANGE"
            and snap(root) == pending
        )
        restored = root.parent / "restored"
        shutil.copytree(backup, restored)
        assert before == snap(restored)
        m = query_enrollment_membership(restored, CLASS, YEAR, "01002")
        assert (m.status, m.history_integrity) == ("current", "coherent")
        assert pending == snap(root)


def test_no_auto_baseline() -> None:
    with classroom(Scenario.UNTRACKED) as root:
        before = snap(root)
        assert call(root, ["2", "1", "H", "C"]) == "NO_CHANGE" and snap(root) == before


@pytest.mark.parametrize(
    "runtime,installed",
    [
        ("0.6.8", "0.6.8"),
        ("0.6.9", "0.6.8"),
        ("0.6.8", "0.6.9"),
        ("0.6.9rc1", "0.6.9rc1"),
        ("0.7.0", "0.7.0"),
        (None, None),
    ],
)
def test_unsupported_core_stops_before_workspace(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    runtime: str | None,
    installed: str | None,
) -> None:
    from quillan import classroom_handoff as adapter

    monkeypatch.setattr(pds_core, "__version__", runtime)
    monkeypatch.setattr(metadata, "version", lambda name: installed)

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("Unverified Core reached classroom operations")

    monkeypatch.setattr(adapter, "_read_selection", forbidden)
    monkeypatch.setattr(teacher_menus, "run_workspace_classroom_menu", forbidden)
    visit = visit_classroom(
        MenuSessionContext(tmp_path),
        interactive=True,
        read_line=forbidden,
        output=StringIO(),
        error_output=StringIO(),
    )
    assert visit.result is None and "0.6.9" in visit.message
