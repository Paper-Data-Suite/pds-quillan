"""#432 Quillan boundaries with real, disposable active-year classrooms."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pds_core
import pytest
from pds_core.classes import load_class_roster

from quillan import roster_review, roster_workflows
from quillan.cli import main
from tests.synthetic_classroom import CLASS, SEED, YEAR, Scenario, classroom

needs_review = pytest.mark.skipif(
    pds_core.__version__ == "0.6.7", reason="Core v1 writer requires 0.6.8"
)
REMOVE = ["roster", "remove-student", CLASS, "01002", "--yes"]


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        p.relative_to(root): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


def enable(monkeypatch: pytest.MonkeyPatch, answer: str = "CONFIRM") -> None:
    monkeypatch.setattr(roster_review, "WRITES_ENABLED", True)
    monkeypatch.setattr("builtins.input", lambda _: answer)


@pytest.mark.parametrize(
    "scenario",
    [Scenario.EMPTY, Scenario.METADATA_ONLY, Scenario.ROSTER_ONLY, Scenario.UNTRACKED],
)
def test_pair_refused_even_with_overwrite(scenario: Scenario) -> None:
    with classroom(scenario) as root:
        before = snapshot(root)
        assert (
            main(
                [
                    "roster",
                    "create",
                    CLASS,
                    "--input",
                    str(SEED),
                    "--overwrite",
                    "--yes",
                ]
            )
            == 1
        )
        assert snapshot(root) == before


def test_disabled_writer_and_unavailable_api(monkeypatch: pytest.MonkeyPatch) -> None:
    with classroom(Scenario.UNTRACKED) as root:
        before = snapshot(root)
        assert main(REMOVE) == 1
        enable(monkeypatch)
        if pds_core.__version__ != "0.6.7":
            from pds_core import reviewed_roster

            monkeypatch.setattr(reviewed_roster, "REVIEWED_ROSTER_VERSION", 2)
        assert main(REMOVE) == 1
        assert snapshot(root) == before


@needs_review
@pytest.mark.parametrize("scenario", [Scenario.TRACKED, Scenario.UNTRACKED])
def test_cli_review_cancel_noop_and_history(
    scenario: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from pds_core.enrollment_history import query_enrollment_membership

    with classroom(scenario) as root:
        before = snapshot(root)
        enable(monkeypatch, "no")
        assert main(REMOVE) == 1
        output = capsys.readouterr().err
        assert "Current roster" in output and "Proposed roster" in output
        assert "Would write: True" in output and "01002" in output
        assert snapshot(root) == before
        enable(monkeypatch)
        assert (
            main(["roster", "update-student", CLASS, "01002", "--period", "3", "--yes"])
            == 0
        )
        assert "Would write: False" in capsys.readouterr().err
        assert snapshot(root) == before
        assert main(REMOVE) == 0
        member = query_enrollment_membership(root, CLASS, YEAR, "01002")
        if scenario is Scenario.TRACKED:
            assert (member.status, member.history_integrity) == (
                "historically_verified",
                "coherent",
            )
        else:
            assert (member.status, member.history_integrity) == (
                "unknown",
                "not_established",
            )


@needs_review
@pytest.mark.parametrize("case", ["metadata", "raw", "workspace", "history", "year"])
def test_drift_at_confirmation(case: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from pds_core.enrollment_history import (
        commit_enrollment_baseline,
        plan_enrollment_baseline,
    )

    with classroom(Scenario.UNTRACKED) as other, classroom(Scenario.UNTRACKED) as root:
        enable(monkeypatch)
        other_before = snapshot(other)
        changed: dict[Path, bytes | None] = {}

        def interfere(_: str) -> str:
            if case == "workspace":
                monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(other))
            elif case == "year":
                from datetime import datetime, timezone
                from pds_core.school_years import close_school_year

                close_school_year(
                    root, closed_at=datetime(2027, 6, 1, tzinfo=timezone.utc)
                )
            elif case == "history":
                commit_enrollment_baseline(
                    plan_enrollment_baseline(root, CLASS, YEAR),
                    confirmed=True,
                    verified_local_admin=True,
                )
            else:
                folder = root / "classes" / CLASS
                if case == "raw":
                    path = folder / "roster.csv"
                    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
                else:
                    path = folder / "class.json"
                    path.write_bytes(path.read_bytes() + b" ")
            changed.update(snapshot(root))
            return "CONFIRM"

        monkeypatch.setattr("builtins.input", interfere)
        assert main(REMOVE) == 1
        assert snapshot(root) == changed
        assert snapshot(other) == other_before


@needs_review
@pytest.mark.parametrize("stale", [False, True])
def test_staged_save_respects_opening_state(
    stale: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pds_core.enrollment_history import query_enrollment_membership

    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)
        answers = iter(["1", "3", "2", "REMOVE", "5", "SAVE"])
        changed: dict[Path, bytes | None] = {}

        def reply(_: str) -> str:
            answer = next(answers)
            if answer == "5" and stale:
                path = root / "classes" / CLASS / "class.json"
                path.write_bytes(path.read_bytes() + b" ")
                changed.update(snapshot(root))
            return answer

        monkeypatch.setattr("builtins.input", reply)
        assert roster_workflows.prompt_edit_class_roster() == int(stale)
        if stale:
            assert snapshot(root) == changed
        else:
            assert (
                query_enrollment_membership(root, CLASS, YEAR, "01002").status
                == "historically_verified"
            )


@needs_review
def test_reordered_rows_and_columns(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)
        current = load_class_roster(root, CLASS)
        proposal = replace(
            current, students=current.students[::-1], columns=current.columns[::-1]
        )
        review = roster_review.review_change(root, current, proposal)
        assert (
            review.would_write and review.columns_changed and review.row_order_changed
        )
        assert (
            roster_review.confirm_change(review, proposal, lambda: root, word="CONFIRM")
            == "committed"
        )
        assert "Row order changed: True" in capsys.readouterr().err
        saved = load_class_roster(root, CLASS)
        assert saved.columns == proposal.columns and saved.students == proposal.students


@needs_review
def test_conflict_and_mixed_identity_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    with classroom(Scenario.CONFLICT) as root:
        enable(monkeypatch)
        before = snapshot(root)
        assert main(REMOVE) == 1
        assert snapshot(root) == before
    with classroom(Scenario.TRACKED) as root:
        before = snapshot(root)
        current = load_class_roster(root, CLASS)
        new = replace(current.students[0], student_id="00999")
        proposal = replace(current, students=(new, *current.students[1:]))
        with pytest.raises(ValueError, match="separately"):
            roster_review.review_change(root, current, proposal)
        assert snapshot(root) == before


@needs_review
def test_uncertain_commit_never_retries(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pds_core import reviewed_roster
    from pds_core.enrollment_history import EnrollmentCommitError

    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)
        before = snapshot(root)
        calls = 0

        def uncertain(*args: object, **kwargs: object) -> None:
            nonlocal calls
            calls += 1
            raise EnrollmentCommitError(
                "interrupted", "roster_committed_history_uncertain"
            )

        monkeypatch.setattr(reviewed_roster, "commit_reviewed_roster", uncertain)
        assert main(REMOVE) == 1
        assert "roster_committed_history_uncertain" in capsys.readouterr().err
        assert calls == 1
        assert snapshot(root) == before


@needs_review
def test_interrupted_finalization_preserves_pending_state(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pds_core import enrollment_history as history

    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)

        def interrupt(*args: object) -> None:
            raise OSError("synthetic interruption")

        with monkeypatch.context() as fault:
            fault.setattr(history, "finalize_live_transition_locked", interrupt)
            assert main(REMOVE) == 1
        assert "roster_committed_history_uncertain" in capsys.readouterr().err
        pending = history.plan_enrollment_recovery(root, CLASS, YEAR)
        assert pending.pending_digest is not None
        assert [row.student_id for row in load_class_roster(root, CLASS).students] == [
            "01001",
            "01003",
        ]
        before = snapshot(root)
        assert main(["roster", "remove-student", CLASS, "01001", "--yes"]) == 1
        assert "pending" in capsys.readouterr().err
        assert snapshot(root) == before


@needs_review
def test_tracked_batch_update_and_removal(monkeypatch: pytest.MonkeyPatch) -> None:
    from pds_core.enrollment_history import query_enrollment_membership

    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)
        answers = iter(["1", "2", "1", "", "", "5", "3", "2", "REMOVE", "5", "SAVE"])
        monkeypatch.setattr("builtins.input", lambda _: next(answers))
        assert roster_workflows.prompt_edit_class_roster() == 0
        roster = load_class_roster(root, CLASS)
        assert [(r.student_id, r.period) for r in roster.students] == [
            ("01001", "5"),
            ("01003", "3"),
        ]
        assert (
            query_enrollment_membership(root, CLASS, YEAR, "01002").status
            == "historically_verified"
        )


@needs_review
def test_tracked_add_update_and_eof(monkeypatch: pytest.MonkeyPatch) -> None:
    from pds_core.enrollment_history import query_enrollment_membership

    with classroom(Scenario.TRACKED) as root:
        enable(monkeypatch)
        assert (
            main(
                [
                    "roster",
                    "add-student",
                    CLASS,
                    "--student-id",
                    "01004",
                    "--last-name",
                    "Example",
                    "--first-name",
                    "Chris",
                    "--period",
                    "3",
                    "--yes",
                ]
            )
            == 0
        )
        assert (
            main(["roster", "update-student", CLASS, "01004", "--period", "4", "--yes"])
            == 0
        )
        assert load_class_roster(root, CLASS).students[-1].period == "4"
        member = query_enrollment_membership(root, CLASS, YEAR, "01004")
        assert (member.status, member.history_integrity) == ("current", "coherent")
        before = snapshot(root)

        def eof(_: str) -> str:
            raise EOFError

        monkeypatch.setattr("builtins.input", eof)
        assert main(REMOVE) == 1
        assert snapshot(root) == before
