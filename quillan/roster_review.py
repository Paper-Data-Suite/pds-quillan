"""Quillan read-only preview for Core v1, existing classes only."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from pds_core.rosters import Roster
from pds_core.school_years import get_active_school_year

if TYPE_CHECKING:
    from pds_core.reviewed_roster import RosterReview

SAVE_REFUSAL = "Roster edits are preview only. Use Home option 3 to save changes."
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
        raise ValueError("Roster previews require Core 0.6.9.") from error
    if (
        getattr(api, "REVIEWED_ROSTER_VERSION", None) != 1
        or not callable(getattr(api, "plan_reviewed_roster", None))
    ):
        raise ValueError("Core reviewed roster API v1 is unavailable.")
    review = api.plan_reviewed_roster(root, original.class_id, _year(root), proposal)
    if review.current != original:
        raise ValueError("Roster changed. Reopen the class and review again.")
    return review


def print_preview(review: RosterReview) -> None:
    """Describe a plan without exposing an action to commit it."""
    scope = review.baseline.scope
    print(
        f"Workspace {review.baseline.workspace_root!s} | Class {scope.class_id} | "
        f"Year {scope.school_year}",
        file=sys.stderr,
    )
    history = "established" if review.baseline.history_head else "not established"
    print(f"Enrollment history: {history}", file=sys.stderr)
    print(
        f"Row order changed: {review.row_order_changed} | "
        f"Columns changed: {review.columns_changed} | Would write: {review.would_write}",
        file=sys.stderr,
    )
