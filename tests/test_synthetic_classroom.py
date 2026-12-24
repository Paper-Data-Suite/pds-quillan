"""Quillan fixture contracts, runnable with stdlib unittest or pytest."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

import pds_core
from pds_core.classes import class_folder
from pds_core.school_years import get_active_school_year

from quillan.roster_management import load_canonical_roster, plan_remove_student
from tests.synthetic_classroom import CLASS, YEAR, Scenario, classroom


class ClassroomTests(unittest.TestCase):
    def test_partial_pairs_and_empty_class(self) -> None:
        for scenario, roster, metadata in (
            (Scenario.EMPTY, False, False),
            (Scenario.ROSTER_ONLY, True, False),
            (Scenario.METADATA_ONLY, False, True),
        ):
            with self.subTest(case=scenario), classroom(scenario) as root:
                self.assertEqual(get_active_school_year(root), YEAR)
                folder = class_folder(root, CLASS)
                self.assertEqual(folder.roster_path.exists(), roster)
                self.assertEqual(folder.metadata_path.exists(), metadata)

    def test_plan_is_read_only_and_repeatable(self) -> None:
        with classroom(Scenario.UNTRACKED) as first:
            original = load_canonical_roster(first, CLASS)
            self.assertEqual(
                [s.student_id for s in original.roster.students],
                ["01001", "01002", "01003"],
            )
            plan = plan_remove_student(first, CLASS, "01002")
            self.assertEqual(
                [s.student_id for s in plan.roster.students], ["01001", "01003"]
            )
            self.assertEqual(load_canonical_roster(first, CLASS), original)
            with classroom(Scenario.UNTRACKED) as second:
                self.assertNotEqual(first, second)
                self.assertEqual(
                    load_canonical_roster(second, CLASS).roster_path.read_bytes(),
                    original.roster_path.read_bytes(),
                )
                self.assertEqual(Path(os.environ["PDS_WORKSPACE_ROOT"]), second)
            self.assertEqual(Path(os.environ["PDS_WORKSPACE_ROOT"]), first)
        self.assertFalse(first.parent.exists())
        self.assertFalse(second.parent.exists())

    def test_redirected_parent_refused_before_seeding(self) -> None:
        from tempfile import TemporaryDirectory

        with classroom(Scenario.EMPTY) as outer:
            with TemporaryDirectory(dir=outer) as temp:
                fake = Path(temp)
                other = fake / "other"
                other.mkdir()
                try:
                    (fake / ".pytest-tmp").symlink_to(other, target_is_directory=True)
                except OSError as error:
                    self.skipTest(f"Directory symlinks unavailable: {error}")
                with patch("tests.synthetic_classroom.REPO", fake):
                    with self.assertRaisesRegex(ValueError, "Redirected"):
                        with classroom(Scenario.UNTRACKED):
                            self.fail("unexpected workspace")
                self.assertFalse(any(other.iterdir()))

    def test_profile_restored_after_failure(self) -> None:
        with patch.dict(os.environ, {"PDS_WORKSPACE_ROOT": "unused-sentinel"}):
            with self.assertRaisesRegex(RuntimeError, "intentional"):
                with classroom(Scenario.EMPTY) as root:
                    self.assertEqual(Path(os.environ["HOME"]).parent, root.parent)
                    raise RuntimeError("intentional")
            self.assertEqual(os.environ["PDS_WORKSPACE_ROOT"], "unused-sentinel")
            self.assertFalse(root.parent.exists())

    @unittest.skipIf(pds_core.__version__ == "0.6.7", "requires Core 0.6.8")
    def test_legacy_overwrite_refused(self) -> None:
        from pds_core.classes import write_class_roster
        from pds_core.rosters import RosterWriteError

        with classroom(Scenario.TRACKED) as root:
            plan = plan_remove_student(root, CLASS, "01002")
            before = plan.roster_path.read_bytes()
            with self.assertRaises(RosterWriteError):
                write_class_roster(root, plan.roster, overwrite=True)
            self.assertEqual(plan.roster_path.read_bytes(), before)

    @unittest.skipIf(pds_core.__version__ == "0.6.7", "requires Core 0.6.8")
    def test_membership_and_conflict_are_distinct(self) -> None:
        from pds_core.enrollment_history import query_enrollment_membership
        from pds_core.reviewed_roster import RosterReviewError, plan_reviewed_roster

        for case, status, integrity in (
            (Scenario.UNTRACKED, "current", "not_established"),
            (Scenario.TRACKED, "current", "coherent"),
            (Scenario.DEPARTED, "historically_verified", "coherent"),
            (Scenario.CONFLICT, "conflicted", "conflicted"),
        ):
            with self.subTest(case=case), classroom(case) as root:
                member = query_enrollment_membership(root, CLASS, YEAR, "01002")
                self.assertEqual(
                    (member.status, member.history_integrity), (status, integrity)
                )
                roster = load_canonical_roster(root, CLASS).roster
                if case is Scenario.CONFLICT:
                    with self.assertRaises(RosterReviewError) as refusal:
                        plan_reviewed_roster(root, CLASS, YEAR, roster)
                    self.assertEqual(refusal.exception.reason, "conflict")
                else:
                    review = plan_reviewed_roster(root, CLASS, YEAR, roster)
                    self.assertFalse(review.would_write)
