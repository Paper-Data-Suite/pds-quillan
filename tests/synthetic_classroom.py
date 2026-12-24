"""Disposable fictional classrooms for Quillan tests. No caller-selected paths."""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import write_class_roster
from pds_core.rosters import load_roster, remove_student_record
from pds_core.school_years import open_school_year

REPO = Path(__file__).resolve().parents[1]
SEED = REPO / "examples" / "rosters" / "english12_p3_synthetic.csv"
CLASS = "english12_p3"
YEAR = "2026-2027"
START = datetime(2026, 9, 1, tzinfo=timezone.utc)


class Scenario(Enum):
    EMPTY = "empty"
    ROSTER_ONLY = "roster_only"
    METADATA_ONLY = "metadata_only"
    UNTRACKED = "untracked"
    TRACKED = "tracked"
    DEPARTED = "departed"
    CONFLICT = "conflict"


def _ordinary(path: Path) -> None:
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("Redirected synthetic path")


def _seed(root: Path, scenario: Scenario) -> None:
    open_school_year(root, YEAR, opened_at=START)
    if scenario is Scenario.EMPTY:
        return
    if scenario is not Scenario.ROSTER_ONLY:
        metadata = create_class_metadata(CLASS, YEAR, created_at=START)
        write_class_metadata_for_class(root, metadata, overwrite=False)
    if scenario is Scenario.METADATA_ONLY:
        return
    for part in (SEED.parent.parent, SEED.parent, SEED):
        _ordinary(part)
    roster = load_roster(SEED)
    ids = [s.student_id for s in roster.students]
    if roster.class_id != CLASS or ids != ["01001", "01002", "01003"]:
        raise ValueError("Unexpected fictional seed")
    target = write_class_roster(root, roster, overwrite=False)
    if scenario in (Scenario.ROSTER_ONLY, Scenario.UNTRACKED):
        return

    # Optional at the 0.6.7 floor. Never silently downgrade a history scenario.
    from pds_core.enrollment_history import (
        commit_enrollment_baseline,
        plan_enrollment_baseline,
    )

    commit_enrollment_baseline(
        plan_enrollment_baseline(root, CLASS, YEAR),
        confirmed=True,
        verified_local_admin=True,
    )
    if scenario is Scenario.TRACKED:
        return
    reduced = remove_student_record(roster, "01002")
    original = target.read_bytes()
    from pds_core.reviewed_roster import commit_reviewed_roster, plan_reviewed_roster

    review = plan_reviewed_roster(root, CLASS, YEAR, reduced)
    receipt = commit_reviewed_roster(review, root, CLASS, YEAR, reduced, confirmed=True)
    if receipt.outcome != "committed":
        raise RuntimeError("Synthetic departure was not committed")
    if scenario is Scenario.CONFLICT:
        # Fault injection only. Restore the exact initial CSV after a verified
        # departure to simulate an external restore without touching history.
        target.write_bytes(original)


@contextmanager
def classroom(scenario: Scenario) -> Iterator[Path]:
    """Create an independent case and restore the process profile on exit."""
    if not isinstance(scenario, Scenario):
        raise ValueError("Select a known synthetic scenario")
    parent = REPO / ".pytest-tmp"
    parent.mkdir(exist_ok=True)
    _ordinary(parent)
    with TemporaryDirectory(prefix="q431-", dir=parent) as temp:
        stage = Path(temp)
        _ordinary(stage)
        marker = stage / ".synthetic-only"
        token = uuid4().hex
        marker.write_text(token, encoding="ascii")
        root = stage / "workspace"
        root.mkdir()
        profile = {
            "HOME": "home",
            "USERPROFILE": "home",
            "APPDATA": "app",
            "LOCALAPPDATA": "local",
            "XDG_CONFIG_HOME": "config",
            "TMP": "tmp",
            "TEMP": "tmp",
            "TMPDIR": "tmp",
        }
        env = {
            key: value
            for key, value in os.environ.items()
            if key.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC"}
        }
        env["PDS_WORKSPACE_ROOT"] = str(root)
        for key, name in profile.items():
            path = stage / name
            path.mkdir(exist_ok=True)
            env[key] = str(path)
        _ordinary(root)
        _ordinary(marker)
        if marker.read_text(encoding="ascii") != token or any(root.iterdir()):
            raise ValueError("Invalid synthetic workspace")
        with patch.dict(os.environ, env, clear=True):
            _seed(root, scenario)
            yield root
