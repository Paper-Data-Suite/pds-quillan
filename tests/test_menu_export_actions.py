"""Tests for guided export actions in the Review Student Work menu."""

from __future__ import annotations

from collections.abc import Iterator
import csv
import json
from pathlib import Path
from typing import Any

import pytest

from tests.menu_screen_recorder import MenuScreenRecorder, assert_focused_child_screen

from quillan.cli import main
import quillan.review_menu as review_menu
from quillan.review_record import build_empty_review_record
from quillan.review_record_paths import review_record_path, write_review_record
from quillan.submission_manifest_paths import (
    submission_manifest_path,
    write_submission_manifest,
)

CLASS_ID = "english12_p3_synthetic"
ASSIGNMENT_ID = "essay_01_synthetic"
STUDENT_ID = "stu_0001"
SECOND_STUDENT_ID = "stu_0002"
TIMESTAMP = "2026-06-22T12:00:00+00:00"


def _menu_input(monkeypatch: pytest.MonkeyPatch, responses: list[str]) -> None:
    response_iterator: Iterator[str] = iter(responses)

    def fake_input(_prompt: str = "") -> str:
        try:
            return next(response_iterator)
        except StopIteration as error:
            raise AssertionError(
                "Menu requested more input than the test provided."
            ) from error

    monkeypatch.setattr("builtins.input", fake_input)


def _enter_assignment_review_actions() -> list[str]:
    return ["2", "1", "1", "1"]


def _exit_assignment_review_actions_to_main() -> list[str]:
    return ["b", "", "b", "q"]


def _exit_after_assignment_action_to_main() -> list[str]:
    return ["", "b", "", "b", "q"]


def _exit_after_report_action_to_main() -> list[str]:
    return ["", "b", "b", "", "b", "q"]


def _enter_selected_student(student_choice: str = "1") -> list[str]:
    return _enter_assignment_review_actions() + ["1", student_choice]


def _exit_selected_student_to_main() -> list[str]:
    return ["b"] + _exit_assignment_review_actions_to_main()


def _exit_after_selected_student_action_to_main() -> list[str]:
    return ["", "b"] + _exit_assignment_review_actions_to_main()


def _write_workspace(root: Path) -> None:
    class_dir = root / "classes" / CLASS_ID
    assignment_dir = class_dir / "modules" / "quillan" / "work" / ASSIGNMENT_ID
    assignment_dir.mkdir(parents=True)

    with (class_dir / "roster.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as roster_file:
        writer = csv.DictWriter(
            roster_file,
            fieldnames=(
                "class_id",
                "student_id",
                "last_name",
                "first_name",
                "period",
            ),
        )
        writer.writeheader()
        writer.writerow(
            {
                "class_id": CLASS_ID,
                "student_id": STUDENT_ID,
                "last_name": "Rivera",
                "first_name": "Avery",
                "period": "3",
            }
        )
        writer.writerow(
            {
                "class_id": CLASS_ID,
                "student_id": SECOND_STUDENT_ID,
                "last_name": "Patel",
                "first_name": "Mina",
                "period": "3",
            }
        )

    assignment = {
        "schema_version": "2",
        "module": "quillan",
        "record_type": "assignment",
        "assignment_id": ASSIGNMENT_ID,
        "title": "Synthetic Essay",
        "class_ids": [CLASS_ID],
        "writing_type": "argument",
        "student_prompt": "Write a synthetic argument.",
        "standards_profile_id": "synthetic_profile",
        "focus_standard_ids": ["njsls-ela:W.1"],
        "review_unit": {
            "type": "paragraph",
            "singular_label": "paragraph",
            "plural_label": "paragraphs",
        },
        "rating_scale": {
            "scale_id": "standards_2_level",
            "levels": [
                {
                    "value": 1,
                    "label": "Developing",
                    "description": "Limited evidence.",
                }
            ],
        },
        "basic_requirements": {"paragraphs_min": 1},
        "minimum_requirement_policy": {
            "allow_return_without_full_review": True,
        },
        "created_at": TIMESTAMP,
        "updated_at": TIMESTAMP,
        "module_details": {},
    }
    (assignment_dir / "assignment.json").write_text(
        json.dumps(assignment), encoding="utf-8"
    )

    evidence_path = (
        root
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "scans"
        / "response_stu_0001_pg_001.pdf"
    )
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_bytes(b"synthetic evidence")

    _write_manifest(root)


def _write_manifest(root: Path) -> Path:
    manifest = {
        "schema_version": "1",
        "module": "quillan",
        "record_type": "submission_manifest",
        "class_id": CLASS_ID,
        "assignment_id": ASSIGNMENT_ID,
        "student_id": STUDENT_ID,
        "expected_pages": 1,
        "submission_state": "unreviewed",
        "pages": [
            {
                "page_number": 1,
                "page_state": "present",
                "selected_evidence_id": "evidence_001",
                "evidence": [
                    {
                        "evidence_id": "evidence_001",
                        "routed_evidence_path": (
                            f"classes/{CLASS_ID}/modules/quillan/work/"
                            f"{ASSIGNMENT_ID}/scans/"
                            "response_stu_0001_pg_001.pdf"
                        ),
                        "evidence_role": "selected",
                        "evidence_state": "active",
                        "duplicate_number": None,
                        "created_at": TIMESTAMP,
                        "retained_source": None,
                        "module_details": {},
                    }
                ],
            }
        ],
        "created_at": TIMESTAMP,
        "updated_at": TIMESTAMP,
        "module_details": {},
    }
    path = submission_manifest_path(
        root,
        CLASS_ID,
        ASSIGNMENT_ID,
        STUDENT_ID,
    )
    return write_submission_manifest(path, manifest)


def _review_record() -> dict[str, Any]:
    record = build_empty_review_record(
        class_id=CLASS_ID,
        assignment_id=ASSIGNMENT_ID,
        student_id=STUDENT_ID,
        created_at=TIMESTAMP,
    )
    record["review_state"] = "ready_for_export"
    record["review_units"] = [
        {
            "unit_id": "unit_0001",
            "sequence": 1,
            "label": "Paragraph 1",
            "unit_type": "paragraph",
            "standard_observations": [
                {
                    "observation_id": "observation_0001",
                    "standard_id": "njsls-ela:W.1",
                    "applicable": True,
                    "evidence_present": True,
                    "rating": 3,
                    "rationale": "Good claim.",
                    "include_in_feedback": True,
                    "updated_at": TIMESTAMP,
                    "module_details": {"legacy_polarity": "positive"},
                }
            ],
            "module_details": {},
        }
    ]
    record["overall_standard_ratings"] = [
        {
            "standard_id": "njsls-ela:W.1",
            "rating": 3,
            "rationale": "Good work.",
            "include_in_feedback": True,
            "updated_at": TIMESTAMP,
            "module_details": {},
        }
    ]
    record["feedback"]["standard_feedback"] = [
        {
            "standard_id": "njsls-ela:W.1",
            "include_overall_rating": True,
            "include_overall_rationale": True,
            "included_observation_ids": ["observation_0001"],
            "comments": [
            {
                "feedback_comment_id": "feedback_comment_0001",
                "source": "custom",
                "text": "Good work.",
                "reusable_comment_id": None,
                "save_for_reuse": False,
                "include_in_feedback": True,
                "created_at": TIMESTAMP,
                "module_details": {},
            },
            {
                "feedback_comment_id": "feedback_comment_0002",
                "source": "custom",
                "text": "This should not appear in student feedback.",
                "reusable_comment_id": None,
                "save_for_reuse": False,
                "include_in_feedback": False,
                "created_at": TIMESTAMP,
                "module_details": {},
            },
            ],
            "module_details": {},
        }
    ]
    return record


def _write_review_record(root: Path, review: dict[str, Any]) -> Path:
    path = review_record_path(root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID)
    return write_review_record(path, review)


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _write_workspace(tmp_path)
    monkeypatch.setattr(review_menu, "resolve_workspace_root", lambda: tmp_path)
    return tmp_path


@pytest.mark.menu_density_workflow("assignment dashboard")
def test_assignment_review_actions_menu_includes_export_choices(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = MenuScreenRecorder(
        _enter_assignment_review_actions()
        + _exit_assignment_review_actions_to_main(),
    )
    recorder.install(monkeypatch)

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    screens = recorder.screens(output)
    assert_focused_child_screen(
        screens,
        heading="Assignment Review Actions",
        required_text=(
            f"Class: {CLASS_ID}",
            f"Assignment: {ASSIGNMENT_ID} - Synthetic Essay",
        ),
        forbidden_parent_text="2. Scan Intake / Route Paper Responses",
        parent_heading="Review Student Work",
        result_heading="Assembly needed:",
        unrelated_previous_text="R. Resolve Scan Review Items",
    )
    assert "Assignment Review Actions" in output
    assert "2. View submission status" in output
    assert "3. Review scan problems" in output
    assert "4. Export reports" in output
    assert "5. View full diagnostic dashboard" in output


@pytest.mark.menu_density_workflow("full diagnostic dashboard")
def test_assignment_review_dashboard_hides_unused_duplicate_files(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    duplicate = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "scans"
        / "response_stu_0001_pg_001__dup_001.pdf"
    )
    duplicate.write_bytes(b"duplicate synthetic evidence")
    recorder = MenuScreenRecorder(["5", "", "b"])
    recorder.install(monkeypatch)

    assert (
        review_menu._launch_assignment_review_actions(
            workspace, CLASS_ID, ASSIGNMENT_ID
        )
        == 0
    )

    output = capsys.readouterr().out
    screens = recorder.screens(output)
    assert_focused_child_screen(
        screens,
        heading="Full Assignment Diagnostic Dashboard",
        required_text=(
            f"Class: {CLASS_ID}",
            f"Assignment: Synthetic Essay ({ASSIGNMENT_ID})",
        ),
        forbidden_parent_text="4. Export reports",
        parent_heading="Assignment Review Actions",
        result_heading="Full Assignment Diagnostic Dashboard",
        unrelated_previous_text="1. Select student/submission",
    )
    assert "Assembly needed: 0" in output
    assert "Duplicate routed files not used" not in output
    assert duplicate.name not in output


def test_assignment_assembly_action_clears_and_prints_focused_header(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("quillan.menu.clear_screen", lambda: print("<clear>"))

    review_menu._assemble_assignment(workspace, CLASS_ID, ASSIGNMENT_ID)

    output = capsys.readouterr().out
    assert output.startswith("<clear>\n")
    assert "Quillan\nAssemble Routed Submissions" in output
    assert f"Class: {CLASS_ID}" in output
    assert f"Assignment: {ASSIGNMENT_ID}" in output
    assert "Unchanged manifests: 0" in output


def test_selected_student_review_menu_includes_feedback_export(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _menu_input(
        monkeypatch,
        _enter_selected_student() + _exit_selected_student_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Selected Student Review" in output
    assert "C. Continue Review — Review minimum requirements" in output
    assert "E. Export Feedback" in output
    assert "A. Advanced Actions" in output


@pytest.mark.menu_density_workflow("feedback export")
def test_menu_export_student_feedback_creates_feedback_file(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    feedback_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.md"
    )
    assert not feedback_path.exists()

    manifest_path = submission_manifest_path(
        workspace,
        CLASS_ID,
        ASSIGNMENT_ID,
        STUDENT_ID,
    )
    manifest_before = manifest_path.read_bytes()
    review_path = review_record_path(
        workspace,
        CLASS_ID,
        ASSIGNMENT_ID,
        STUDENT_ID,
    )

    recorder = MenuScreenRecorder(
        _enter_selected_student()
        + ["e", "2"]
        + _exit_after_selected_student_action_to_main(),
    )
    recorder.install(monkeypatch)

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    screens = recorder.screens(output)
    assert_focused_child_screen(
        screens,
        heading="Export Student Feedback",
        required_text=(f"Student: Avery Rivera ({STUDENT_ID})", "Exported student feedback:"),
        forbidden_parent_text="11. Refresh summary",
        parent_heading="Selected Student Review",
        result_heading="Exported student feedback:",
        unrelated_previous_text="Current review summary",
    )
    result_screen = next(
        screen.output for screen in screens
        if "Exported student feedback:" in screen.output
    )
    assert result_screen.count(f"Class: {CLASS_ID}") == 1
    assert result_screen.count("Assignment: ") == 1
    assert result_screen.count("Student: ") == 1
    assert result_screen.count(feedback_path.relative_to(workspace).as_posix()) == 1
    recorder.print_transcript(screens, label="FEEDBACK EXPORT")
    assert "Exported student feedback:" in output
    assert "Overwrote existing: no" in output
    assert feedback_path.is_file()

    feedback_text = feedback_path.read_text(encoding="utf-8")
    assert "### njsls-ela:W.1" in feedback_text
    assert "Rating: 3" in feedback_text
    assert "Rationale:\nGood work." in feedback_text
    assert "- Good work." in feedback_text
    assert "This should not appear in student feedback." not in feedback_text
    assert manifest_path.read_bytes() == manifest_before
    review_after = json.loads(review_path.read_text(encoding="utf-8"))
    assert review_after["review_state"] == "exported"
    metadata = review_after["exports"]["feedback_markdown"]
    assert metadata["path"] == feedback_path.relative_to(workspace).as_posix()
    assert metadata["generated_at"] == review_after["updated_at"]
    assert metadata["source_review_updated_at"] == review_after["updated_at"]


def test_menu_export_student_feedback_pdf_creates_pdf_and_updates_metadata(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    pdf_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.pdf"
    )
    assert not pdf_path.exists()

    _menu_input(
        monkeypatch,
        _enter_selected_student()
        + ["e", "1"]
        + _exit_after_selected_student_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Exported student feedback PDF:" in output
    assert "Focus Standard ratings: 1" in output
    assert pdf_path.is_file()
    review = json.loads(
        review_record_path(workspace, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID).read_text(
            encoding="utf-8"
        )
    )
    assert review["exports"]["feedback_pdf"]["path"].endswith(
        "/submissions/stu_0001/exports/feedback.pdf"
    )


@pytest.mark.menu_density_workflow("assignment-report export")
def test_menu_export_class_summary_creates_summary_file(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    summary_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
        / "class_summary.csv"
    )
    assert not summary_path.exists()

    recorder = MenuScreenRecorder(
        _enter_assignment_review_actions()
        + ["4", "2", ""]
        + _exit_after_report_action_to_main(),
    )
    recorder.install(monkeypatch)

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    screens = recorder.screens(output)
    assert_focused_child_screen(
        screens,
        heading="Export Comprehensive Class Summary",
        required_text=(f"Class: {CLASS_ID}", "Exported assignment-local class summary:"),
        forbidden_parent_text="3. Focus Standard Summary",
        parent_heading="Assignment Reports",
        result_heading="Exported assignment-local class summary:",
        unrelated_previous_text="4. Student Performance Summary",
    )
    assert "Exported assignment-local class summary:" in output
    assert "Overwrote existing: no" in output
    assert summary_path.is_file()


def test_menu_export_standards_summary_creates_summary_file(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    summary_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
        / "standards_summary.csv"
    )
    assert not summary_path.exists()

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "3", ""]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Exported assignment-local Focus Standard summary:" in output
    assert "Overwrote existing: no" in output
    assert summary_path.is_file()


def test_menu_export_feedback_invalid_overwrite_cancels_without_writing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    feedback_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.md"
    )
    assert not feedback_path.exists()

    _menu_input(
        monkeypatch,
        _enter_selected_student()
        + ["e", "4"]
        + _exit_after_selected_student_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Export canceled." in output
    assert not feedback_path.exists()


def test_menu_export_feedback_reports_missing_review_record(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    feedback_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.md"
    )
    assert not feedback_path.exists()

    _menu_input(
        monkeypatch,
        _enter_selected_student()
        + ["e", "1"]
        + _exit_after_selected_student_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Error: could not export student feedback:" in output
    assert "Review record does not exist" in output
    assert not feedback_path.exists()


def test_menu_export_feedback_requires_overwrite_when_existing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    feedback_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.md"
    )
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    feedback_path.write_text("old feedback", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_selected_student()
        + ["e", "2", "1"]
        + _exit_after_selected_student_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Export type: Markdown feedback" in output
    assert "A feedback export already exists." in output
    assert "Existing output files:" in output
    assert "Export canceled." in output
    assert feedback_path.read_text(encoding="utf-8") == "old feedback"


def test_menu_export_feedback_overwrites_existing_export(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    feedback_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "submissions"
        / STUDENT_ID
        / "exports"
        / "feedback.md"
    )
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    feedback_path.write_text("old feedback", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_selected_student()
        + ["e", "2", "2"]
        + _exit_after_selected_student_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Exported student feedback:" in output
    assert "Overwrote existing: yes" in output
    assert feedback_path.read_text(encoding="utf-8") != "old feedback"


def test_menu_export_class_summary_requires_overwrite_when_existing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    exports_dir = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
    )
    exports_dir.mkdir(parents=True, exist_ok=True)
    summary_path = exports_dir / "class_summary.csv"
    summary_path.write_text("old content", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "2", ""]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Error: could not export class review summary:" in output
    assert "Use --overwrite to replace it." in output
    assert summary_path.read_text(encoding="utf-8") == "old content"


def test_menu_export_class_summary_overwrites_existing_export(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    exports_dir = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
    )
    exports_dir.mkdir(parents=True, exist_ok=True)
    summary_path = exports_dir / "class_summary.csv"
    summary_path.write_text("old content", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "2", "y"]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Exported assignment-local class summary:" in output
    assert "Overwrote existing: yes" in output
    assert summary_path.read_text(encoding="utf-8") != "old content"


def test_menu_export_class_summary_invalid_overwrite_cancels_without_writing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    summary_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
        / "class_summary.csv"
    )
    assert not summary_path.exists()

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "2", "maybe"]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Export canceled. Please enter y or n." in output
    assert not summary_path.exists()

def test_menu_export_standards_summary_overwrites_existing_export(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    exports_dir = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
    )
    exports_dir.mkdir(parents=True, exist_ok=True)
    summary_path = exports_dir / "standards_summary.csv"
    summary_path.write_text("old summary", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "3", "y"]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Exported assignment-local Focus Standard summary:" in output
    assert "Overwrote existing: yes" in output
    assert summary_path.read_text(encoding="utf-8") != "old summary"


def test_menu_export_standards_summary_requires_overwrite_when_existing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_review_record(workspace, _review_record())
    exports_dir = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
    )
    exports_dir.mkdir(parents=True, exist_ok=True)
    summary_path = exports_dir / "standards_summary.csv"
    summary_path.write_text("old summary", encoding="utf-8")

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "3", ""]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Error: could not export standards summary:" in output
    assert "Use --overwrite to replace it." in output
    assert summary_path.read_text(encoding="utf-8") == "old summary"


def test_menu_export_standards_summary_invalid_overwrite_cancels_without_writing(
    workspace: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    summary_path = (
        workspace
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "exports"
        / "standards_summary.csv"
    )
    assert not summary_path.exists()

    _menu_input(
        monkeypatch,
        _enter_assignment_review_actions()
        + ["4", "3", "maybe"]
        + _exit_after_report_action_to_main(),
    )

    assert main(["menu"]) == 0
    output = capsys.readouterr().out
    assert "Export canceled. Please enter y or n." in output
    assert not summary_path.exists()


def test_invalid_report_selection_redraws_with_visible_notice(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = {path: path.read_bytes() for path in workspace.rglob("*") if path.is_file()}
    recorder = MenuScreenRecorder(["invalid", "b"])
    recorder.install(monkeypatch)
    review_menu._menu_export_assignment_reports(workspace, CLASS_ID, ASSIGNMENT_ID)
    screens = recorder.screens(capsys.readouterr().out)
    assert len(screens) == 2
    assert all(screen.output.startswith("Quillan\nAssignment Reports\n") for screen in screens)
    assert "Invalid selection." not in screens[0].output
    assert "Invalid selection. Please choose a listed report" in screens[1].output
    assert len(recorder.prompts) == 2
    assert {path: path.read_bytes() for path in workspace.rglob("*") if path.is_file()} == before


def test_assignment_dashboard_renders_context_once(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    recorder = MenuScreenRecorder(
        _enter_assignment_review_actions() + _exit_assignment_review_actions_to_main()
    )
    recorder.install(monkeypatch)
    assert main(["menu"]) == 0
    screens = recorder.screens(capsys.readouterr().out)
    roots = [screen.output for screen in screens
             if screen.output.startswith("Quillan\nAssignment Review Actions\n")]
    assert roots
    for root in roots:
        assert root.count(f"Class: {CLASS_ID}") == 1
        assert root.count("Assignment: ") == 1
        assert "Students: " in root
        assert "Outstanding scan-recovery attention:" in root
