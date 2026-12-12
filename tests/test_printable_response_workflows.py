"""Tests for teacher-facing printable response packet workflows."""

from __future__ import annotations

from collections.abc import Iterator
import json
from pathlib import Path

from pds_core.classes import write_class_roster
from pds_core.rosters import create_roster
from pypdf import PdfReader
import pytest

from tests.menu_screen_recorder import MenuScreenRecorder, assert_focused_child_screen

from quillan.generated_output_opening import (
    GeneratedOutputOpeningError,
    OpenedGeneratedOutput,
)
import quillan.printable_response_workflows as workflows
from quillan.printable_response_generation import PrintableResponseGenerationError


CLASS_ID = "synthetic_english_p3"
ASSIGNMENT_ID = "synthetic_response"


def _inputs(
    monkeypatch: pytest.MonkeyPatch,
    responses: list[str],
) -> list[str]:
    response_iterator: Iterator[str] = iter(responses)
    prompts: list[str] = []

    def fake_input(prompt: str = "") -> str:
        prompts.append(prompt)
        try:
            return next(response_iterator)
        except StopIteration as error:
            raise AssertionError("Workflow requested unexpected input.") from error

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


def _write_roster(workspace_root: Path, class_id: str = CLASS_ID) -> Path:
    roster = create_roster(
        class_id,
        [
            {
                "student_id": "0001",
                "last_name": "Example",
                "first_name": "Avery",
                "period": "3",
            },
            {
                "student_id": "0002",
                "last_name": "Sample",
                "first_name": "Morgan",
                "period": "3",
            },
        ],
    )
    return write_class_roster(workspace_root, roster)


def _assignment(class_ids: list[str] | None = None) -> dict[str, object]:
    return {
        "schema_version": "2",
        "module": "quillan",
        "record_type": "assignment",
        "assignment_id": ASSIGNMENT_ID,
        "title": "Synthetic Writing Response",
        "class_ids": class_ids or [CLASS_ID],
        "writing_type": "synthetic_response",
        "student_prompt": "Write a synthetic response.",
        "standards_profile_id": "synthetic_ela",
        "focus_standard_ids": ["synthetic:W.SYN.1"],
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
                },
                {
                    "value": 2,
                    "label": "Meeting",
                    "description": "Clear evidence.",
                },
            ],
        },
        "basic_requirements": {"paragraphs_min": 1},
        "minimum_requirement_policy": {
            "allow_return_without_full_review": True,
        },
        "created_at": "2026-07-13T00:00:00+00:00",
        "updated_at": "2026-07-13T00:00:00+00:00",
        "module_details": {},
    }


def _write_assignment(
    workspace_root: Path,
    assignment: dict[str, object] | None = None,
) -> Path:
    path = (
        workspace_root
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "assignment.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(assignment or _assignment()),
        encoding="utf-8",
    )
    return path


def _write_discovered_assignment(
    workspace_root: Path,
    assignment_id: str,
    assignment: dict[str, object] | None = None,
) -> Path:
    value = dict(assignment or _assignment())
    if assignment is None:
        value["assignment_id"] = assignment_id
    path = (
        workspace_root
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / assignment_id
        / "assignment.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_discovery_is_direct_deterministic_and_module_isolated(
    tmp_path: Path,
) -> None:
    _write_discovered_assignment(tmp_path, "z_assignment")
    _write_discovered_assignment(tmp_path, "A_assignment")
    nested = (
        tmp_path
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / "nested"
        / "extra"
        / "assignment.json"
    )
    nested.parent.mkdir(parents=True)
    nested.write_text(json.dumps(_assignment()), encoding="utf-8")
    sibling = (
        tmp_path
        / "classes"
        / CLASS_ID
        / "modules"
        / "scoreform"
        / "work"
        / ASSIGNMENT_ID
        / "assignment.json"
    )
    sibling.parent.mkdir(parents=True)
    sibling.write_text(json.dumps(_assignment()), encoding="utf-8")
    legacy = (
        tmp_path
        / "classes"
        / CLASS_ID
        / "assignments"
        / ASSIGNMENT_ID
        / "assignment.json"
    )
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps(_assignment()), encoding="utf-8")

    choices = workflows.discover_assignment_configs(tmp_path, CLASS_ID)

    assert [choice.assignment_id for choice in choices] == [
        "A_assignment",
        "nested",
        "z_assignment",
    ]
    assert choices[1].title is None
    assert choices[1].class_ids == ()
    assert choices[1].error is not None
    assert legacy.is_file()


def test_discovery_reports_malformed_and_identity_mismatch(tmp_path: Path) -> None:
    malformed = _write_discovered_assignment(tmp_path, "bad_json")
    malformed.write_text("{", encoding="utf-8")
    _write_discovered_assignment(
        tmp_path,
        "folder_id",
        {**_assignment(), "assignment_id": "record_id"},
    )

    choices = workflows.discover_assignment_configs(tmp_path, CLASS_ID)

    assert [choice.assignment_id for choice in choices] == ["bad_json", "folder_id"]
    assert choices[0].error is not None
    assert "not valid JSON" in choices[0].error
    assert choices[1].error is not None
    assert "does not match" in choices[1].error
    assert malformed.read_text(encoding="utf-8") == "{"


def test_discovery_absent_collection_is_pure(tmp_path: Path) -> None:
    workspace = tmp_path / "absent"
    assert workflows.discover_assignment_configs(workspace, CLASS_ID) == ()
    assert not workspace.exists()


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5"])
def test_parse_pages_per_student_rejects_invalid_values(value: str) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        workflows.parse_pages_per_student(value)


def test_parse_pages_per_student_defaults_blank_and_accepts_integer() -> None:
    assert workflows.parse_pages_per_student("") == 1
    assert workflows.parse_pages_per_student(" 2 ") == 2


def test_generate_class_packet_happy_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    roster_path = _write_roster(tmp_path)
    assignment_path = _write_assignment(tmp_path)
    roster_bytes = roster_path.read_bytes()
    assignment_bytes = assignment_path.read_bytes()
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "2", "b"])

    assert workflows.prompt_generate_class_packet() == 0

    output_path = (
        tmp_path
        / "classes"
        / CLASS_ID
        / "modules"
        / "quillan"
        / "work"
        / ASSIGNMENT_ID
        / "templates"
        / "printable_response_pages.pdf"
    )
    assert output_path.is_file()
    assert output_path.read_bytes().startswith(b"%PDF")
    assert len(PdfReader(str(output_path)).pages) == 4
    assert roster_path.read_bytes() == roster_bytes
    assert assignment_path.read_bytes() == assignment_bytes

    output = capsys.readouterr().out
    assert "Generated printable response packet:" in output
    assert output_path.relative_to(tmp_path).as_posix() in output
    assert f"Class: {CLASS_ID}" in output
    assert f"Assignment: {ASSIGNMENT_ID}" in output
    assert "Pages per student: 2" in output
    assert "Printable Response Result" in output


def test_generate_class_packet_accepts_exact_ids_and_blank_page_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, [CLASS_ID, ASSIGNMENT_ID, "", ""])

    assert workflows.prompt_generate_class_packet() == 0
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    assert len(PdfReader(str(output_path)).pages) == 2


def test_generate_class_packet_can_open_generated_packet(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", "1"])
    calls: list[tuple[Path, Path]] = []

    def open_file(
        workspace_root: str | Path,
        output_path: str | Path,
    ) -> OpenedGeneratedOutput:
        calls.append((Path(workspace_root), Path(output_path)))
        return OpenedGeneratedOutput(Path(output_path), "synthetic.pdf")

    monkeypatch.setattr(workflows, "open_generated_output_file", open_file)

    assert workflows.prompt_generate_class_packet() == 0
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    assert calls == [(tmp_path, output_path)]
    output = capsys.readouterr().out
    assert "Opened generated packet:" in output
    assert "synthetic.pdf" in output


def test_generate_class_packet_can_open_containing_folder(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", "2"])
    calls: list[tuple[Path, Path]] = []

    def open_folder(
        workspace_root: str | Path,
        output_path: str | Path,
    ) -> OpenedGeneratedOutput:
        calls.append((Path(workspace_root), Path(output_path)))
        return OpenedGeneratedOutput(Path(output_path).parent, "templates")

    monkeypatch.setattr(workflows, "open_generated_output_folder", open_folder)

    assert workflows.prompt_generate_class_packet() == 0
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    assert calls == [(tmp_path, output_path)]
    output = capsys.readouterr().out
    assert "Opened containing folder:" in output
    assert "templates" in output


@pytest.mark.parametrize("selection", ["b", ""])
def test_generate_class_packet_declines_opening(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    selection: str,
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", selection])
    calls: list[Path] = []

    def open_file(
        _workspace_root: str | Path,
        output_path: str | Path,
    ) -> OpenedGeneratedOutput:
        calls.append(Path(output_path))
        return OpenedGeneratedOutput(Path(output_path), "synthetic.pdf")

    monkeypatch.setattr(workflows, "open_generated_output_file", open_file)

    assert workflows.prompt_generate_class_packet() == 0
    assert calls == []
    assert workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    ).is_file()


def test_generate_class_packet_opening_failure_preserves_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", "1"])

    def fail_to_open(
        _workspace_root: str | Path,
        _output_path: str | Path,
    ) -> OpenedGeneratedOutput:
        raise GeneratedOutputOpeningError("viewer failed")

    monkeypatch.setattr(workflows, "open_generated_output_file", fail_to_open)

    assert workflows.prompt_generate_class_packet() == 0
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    assert output_path.is_file()
    output = capsys.readouterr().out
    assert "Error: could not open generated packet: viewer failed" in output
    assert "Generated packet remains saved at:" in output
    assert output_path.relative_to(tmp_path).as_posix() in output
    assert "Traceback" not in output


def test_generate_class_packet_requires_roster(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)

    assert workflows.prompt_generate_class_packet() == 1
    assert "No class rosters found. Create a class roster first." in (
        capsys.readouterr().out
    )
    assert not list(tmp_path.rglob("*.pdf"))


def test_generate_class_packet_requires_assignment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1"])

    assert workflows.prompt_generate_class_packet() == 1
    assert "No assignment configs found for this class" in capsys.readouterr().out
    assert not list(tmp_path.rglob("*.pdf"))


def test_generate_class_packet_rejects_invalid_assignment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path, {"assignment_id": ASSIGNMENT_ID})
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1"])

    assert workflows.prompt_generate_class_packet() == 1
    output = capsys.readouterr().out
    assert "[INVALID:" in output
    assert "Assignment config is invalid" in output
    assert not list(tmp_path.rglob("*.pdf"))


def test_generate_class_packet_rejects_assignment_class_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path, _assignment(["different_synthetic_class"]))
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1"])

    assert workflows.prompt_generate_class_packet() == 1
    output = capsys.readouterr().out
    assert "does not include" in output
    assert CLASS_ID in output
    assert not list(tmp_path.rglob("*.pdf"))


def test_generate_class_packet_reports_invalid_pages_without_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "0"])

    assert workflows.prompt_generate_class_packet() == 1
    output = capsys.readouterr().out
    assert "Pages per student must be a positive integer" in output
    assert "Traceback" not in output
    assert not list(tmp_path.rglob("*.pdf"))


def test_menu_governed_packet_error_is_clean_and_never_opens(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(
        workflows,
        "plan_printable_response_packet",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            PrintableResponseGenerationError("synthetic governed planning failure")
        ),
        raising=False,
    )
    # The workflow imports the function locally; replace the source module binding.
    monkeypatch.setattr(
        "quillan.printable_response_packet.plan_printable_response_packet",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            PrintableResponseGenerationError("synthetic governed planning failure")
        ),
    )
    monkeypatch.setattr(
        workflows,
        "open_generated_output_file",
        lambda *_args: (_ for _ in ()).throw(AssertionError("opened output")),
    )
    _inputs(monkeypatch, ["1", "1", "1"])
    assert workflows.prompt_generate_class_packet() == 1
    output = capsys.readouterr().out
    assert "Error: synthetic governed planning failure" in output
    assert "Traceback" not in output
    assert not list(tmp_path.rglob("*.pdf"))


@pytest.mark.parametrize("confirmation", ["", "overwrite", "no"])
def test_generate_class_packet_does_not_overwrite_without_exact_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    confirmation: str,
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    output_path.parent.mkdir(parents=True)
    original_bytes = b"existing synthetic PDF bytes"
    output_path.write_bytes(original_bytes)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", confirmation])

    assert workflows.prompt_generate_class_packet() == 1
    assert output_path.read_bytes() == original_bytes


def test_generate_class_packet_overwrites_after_exact_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    output_path = workflows.expected_printable_packet_path(
        tmp_path,
        CLASS_ID,
        ASSIGNMENT_ID,
    )
    output_path.parent.mkdir(parents=True)
    output_path.write_bytes(b"old")
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    _inputs(monkeypatch, ["1", "1", "1", "OVERWRITE", "3"])

    assert workflows.prompt_generate_class_packet() == 0
    assert output_path.read_bytes().startswith(b"%PDF")


def test_printable_response_menu_displays_options_and_dispatches(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def generate() -> int:
        nonlocal calls
        calls += 1
        return 0

    monkeypatch.setattr(workflows, "prompt_generate_class_packet", generate)
    _inputs(monkeypatch, ["1", "", "b"])

    assert workflows.launch_printable_response_menu() == 0
    output = capsys.readouterr().out
    assert calls == 1
    assert "Generate class packet" in output
    assert "Back" in output


def test_printable_response_menu_invalid_selection_and_keyboard_interrupt(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _inputs(monkeypatch, ["bad", "", "b"])
    assert workflows.launch_printable_response_menu() == 0
    assert "Invalid selection" in capsys.readouterr().out

    def interrupt(_prompt: str = "") -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupt)
    assert workflows.launch_printable_response_menu() == 0
    assert "Exiting printable response menu." in capsys.readouterr().out


@pytest.mark.menu_density_workflow("printable-response generation")
def test_printable_response_density_uses_real_workflow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_roster(tmp_path)
    _write_assignment(tmp_path)
    monkeypatch.setattr(workflows, "resolve_workspace_root", lambda: tmp_path)
    recorder = MenuScreenRecorder(["1", "1", "1", "2", "b", "", "b"])
    recorder.install(
        monkeypatch,
        clear_aliases=("quillan.printable_response_workflows._clear_screen",),
    )

    assert workflows.launch_printable_response_menu() == 0

    screens = recorder.screens(capsys.readouterr().out)
    assert all(screen.output.startswith("Quillan\n") for screen in screens)
    assert len(screens) == 7
    assert_focused_child_screen(
        screens,
        heading="Select Class for Printable Responses",
        required_text=f"1. {CLASS_ID}",
        forbidden_parent_text="1. Generate class packet",
        parent_heading="Printable Response Pages",
        result_heading="Printable Response Result",
        unrelated_previous_text="Back to Assignment Management",
    )
    recorder.print_transcript(screens, label="PRINTABLE RESPONSE GENERATION")
