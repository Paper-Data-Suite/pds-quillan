"""#432 Quillan boundaries with real, disposable active-year classrooms."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import NoReturn

import pds_core
import pytest
from pds_core.classes import load_class_roster

from quillan import roster_review
from quillan.cli import main
from tests.synthetic_classroom import CLASS, SEED, Scenario, classroom

needs_review = pytest.mark.skipif(
    pds_core.__version__ == "0.6.7", reason="Core v1 writer requires 0.6.8"
)
REMOVE = ["roster", "remove-student", CLASS, "01002", "--yes"]


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        p.relative_to(root): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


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
        if pds_core.__version__ != "0.6.7":
            from pds_core import reviewed_roster

            monkeypatch.setattr(reviewed_roster, "REVIEWED_ROSTER_VERSION", 2)
        assert main(REMOVE) == 1
        assert snapshot(root) == before


@pytest.mark.parametrize("scenario", [Scenario.TRACKED, Scenario.UNTRACKED])
def test_preview_only(
    scenario: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from pds_core import reviewed_roster

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("Quillan must never confirm or commit a roster")

    monkeypatch.setattr(reviewed_roster, "commit_reviewed_roster", forbidden)
    monkeypatch.setattr("builtins.input", forbidden)
    with classroom(scenario) as root:
        before = snapshot(root)
        assert main([*REMOVE[:-1], "--dry-run"]) == 0
        assert "Would write: True" in capsys.readouterr().err
        assert main(REMOVE) == 1
        assert "Home option 3" in capsys.readouterr().err
        assert snapshot(root) == before


@needs_review
def test_reordered_rows_and_columns(capsys: pytest.CaptureFixture[str]) -> None:
    with classroom(Scenario.TRACKED) as root:
        current = load_class_roster(root, CLASS)
        proposal = replace(
            current, students=current.students[::-1], columns=current.columns[::-1]
        )
        review = roster_review.review_change(root, current, proposal)
        assert (
            review.would_write and review.columns_changed and review.row_order_changed
        )
        roster_review.print_preview(review)
        assert "Row order changed: True" in capsys.readouterr().err
        saved = load_class_roster(root, CLASS)
        assert saved == current


@needs_review
def test_conflict_and_mixed_identity_refused() -> None:
    with classroom(Scenario.CONFLICT) as root:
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
