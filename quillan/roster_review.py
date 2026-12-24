"""Quillan confirmation boundary for Core v1, existing classes only."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from pds_core.rosters import Roster
from pds_core.school_years import get_active_school_year

if TYPE_CHECKING:
    from pds_core.reviewed_roster import RosterReview

# #432: only synthetic tests opt in until installed and mixed-version acceptance.
WRITES_ENABLED = False
PAIR_REFUSAL = (
    "Quillan cannot safely create or overwrite a roster and class metadata together. "
    "Use Home option 3 (Workspace & Classroom Management) for class setup and "
    "roster import. Inspect any partial class before continuing."
)


def _year(root: Path) -> str:
    year = get_active_school_year(root)
    if year is None:
        raise ValueError("Select an active school year before editing a roster.")
    return year


def review_change(root: Path, original: Roster, proposal: Roster) -> RosterReview:
    """Check that the new review still starts from the roster the user edited."""
    try:
        from pds_core import reviewed_roster as api
    except ImportError as error:
        raise ValueError("Reviewed roster edits require Core 0.6.8.") from error
    if (
        getattr(api, "REVIEWED_ROSTER_VERSION", None) != 1
        or not callable(getattr(api, "plan_reviewed_roster", None))
        or not callable(getattr(api, "commit_reviewed_roster", None))
    ):
        raise ValueError("Core reviewed roster API v1 is unavailable.")
    review = api.plan_reviewed_roster(root, original.class_id, _year(root), proposal)
    if review.current != original:
        raise ValueError("Roster changed. Reopen the class and review again.")
    return review


def _rows(roster: Roster) -> None:
    print("Columns", roster.columns, file=sys.stderr)
    for student in roster.students:
        values = {
            **student.extra_fields,
            "class_id": student.class_id,
            "student_id": student.student_id,
            "first_name": student.first_name,
            "last_name": student.last_name,
            "period": student.period,
        }
        print(tuple(values[key] for key in roster.columns), file=sys.stderr)


def confirm_change(
    review: RosterReview,
    proposal: Roster,
    resolve: Callable[[], Path],
    *,
    word: str,
    dry_run: bool = False,
) -> str:
    """Keep the frozen proposal in process and recheck scope after input."""
    if not dry_run and not WRITES_ENABLED:
        raise ValueError(
            "Native roster saves are pending qualification. Use Home option 3."
        )
    if not word or word not in ("SAVE", "CONFIRM"):
        raise ValueError("Invalid confirmation prompt.")
    scope = review.baseline.scope
    print(
        f"Workspace {review.baseline.workspace_root!s} | Class {scope.class_id} | "
        f"Year {scope.school_year}",
        file=sys.stderr,
    )
    history = "established" if review.baseline.history_head else "not established"
    print(f"Enrollment history: {history}", file=sys.stderr)
    if not dry_run:
        print("Current roster", file=sys.stderr)
        _rows(review.current)
        print("Proposed roster", file=sys.stderr)
        _rows(review.preview.candidate)
    print(
        f"Row order changed: {review.row_order_changed} | "
        f"Columns changed: {review.columns_changed} | Would write: {review.would_write}",
        file=sys.stderr,
    )
    if dry_run:
        return "preview"
    print(
        f"Type {word} to confirm this exact roster: ",
        end="",
        file=sys.stderr,
        flush=True,
    )
    try:
        if input("").strip() != word:
            return "cancelled"
    except (EOFError, KeyboardInterrupt):
        return "cancelled"
    from pds_core.enrollment_history import EnrollmentCommitError
    from pds_core.reviewed_roster import commit_reviewed_roster

    root = resolve()
    try:
        receipt = commit_reviewed_roster(
            review, root, proposal.class_id, _year(root), proposal, confirmed=True
        )
    except EnrollmentCommitError as error:
        raise ValueError(
            f"Save outcome: {error.outcome}. Inspect the roster and enrollment "
            "history in a fresh session. Do not retry automatically."
        ) from error
    return receipt.outcome
