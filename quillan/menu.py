"""Teacher-facing interactive menu for Quillan."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from pds_core.scan_routes import scans_inbox_dir
from pds_core.teacher_ui import TeacherScreenHeader, print_teacher_header
from quillan.assignment_submission_assembly import assemble_assignment_submissions
from quillan.classroom_handoff import visit_classroom
from quillan.cli_app.output import (
    print_assignment_submission_assembly,
    print_assignment_submission_status,
)
from quillan.intake_assembly import (
    IntakeAssemblyTarget,
    QuillanPostDispatchPersistenceResult,
)
from quillan.menu_context import MenuSessionContext, print_session_context
from quillan.menu_navigation import (
    NavigationChoice,
    QuitQuillan,
    ReturnToMainMenu,
    navigation_hint,
    parse_navigation_choice,
    print_navigation_options,
)
from quillan.notes_handoff import (
    ScopedNotesMainMenu,
    handle_session_notes_choice,
    interactive_notes_session,
    print_session_notes_notice,
)
from quillan.submission_status import list_assignment_submission_status

WorkspaceShowHandler = Callable[[], int]
WorkspaceSetHandler = Callable[[str], int]
WorkspaceActionHandler = Callable[[], int]


@dataclass(frozen=True, slots=True)
class PostRouteTargetStatus:
    """Status summary used to render scan post-route actions."""

    class_id: str
    assignment_id: str
    has_manifests: bool
    has_routed_evidence: bool
    has_unassembled_routed_files: bool
    students_with_manifests: int
    students_with_routed_evidence: int
    unassembled_routed_file_count: int
    status_error: str | None = None

    @property
    def ready_for_review(self) -> bool:
        return self.has_manifests and not self.has_unassembled_routed_files

    @property
    def needs_assembly(self) -> bool:
        return self.has_routed_evidence and (
            not self.has_manifests or self.has_unassembled_routed_files
        )


def _interactive_terminal() -> bool:
    """A real input/output terminal is required for screen effects."""
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except Exception:
        # Closed, redirected and unsupported streams must not cause effects.
        return False


def clear_screen() -> None:
    """Clear by default at interactive boundaries; never clear a stream."""
    if _interactive_terminal():
        os.system("cls" if os.name == "nt" else "clear")


def pause_for_user() -> None:
    """Wait for the teacher before returning to a menu."""
    input("Press Enter to continue...")


def _pause_for_post_route_menu() -> None:
    """Wait after a post-route action before redrawing the action menu."""
    print("Press Enter to return to the post-route menu...")
    input()


def print_menu_header(
    title: str | None = None, *, context_line: str | None = None
) -> None:
    """Use Core's validated identity renderer at Quillan screen boundaries.

    Context is optional, already validated teacher-safe presentation text.
    Do not infer workspace/class/student identity here.
    """
    header = TeacherScreenHeader(
        "Quillan", "Teacher Home" if title is None else title, context_line
    )
    print_teacher_header(
        header, output=sys.stdout,
        color="auto" if _interactive_terminal() else "never",
    )
    print()


def print_menu_help() -> None:
    """Print concise teacher-facing purpose, safety, and CLI help."""
    print_menu_header("Help")
    print("Quillan is a local-first, teacher-controlled writing-evidence tool.")
    print("Teacher judgment remains primary; Quillan is not automated grading software.")
    print("Use synthetic data only in repository examples and tests.")
    print("Do not commit or post real student data.")
    print()
    print("Assignment setup:")
    print("  Create, copy, show, or validate an assignment from Assignment Management.")
    print()
    print("Academic Work Registration:")
    print("  Explicitly register eligible managed assignments through Core.")
    print()
    print("Academic Result Publications:")
    print("  Explicitly publish, supersede, withdraw, or reconcile immutable results.")
    print()
    print("Printable response pages:")
    print("  Generate managed PDS2 response packets from Assignment Management.")
    print()
    print("Scan intake and review:")
    print("  Route retained scans and resolve Core or Quillan review problems.")
    print()
    print("Student review:")
    print("  Assemble submissions, inspect page evidence, and record teacher judgments.")
    print()
    print("Feedback and reports:")
    print("  Export teacher-authored feedback and assignment CSV reports.")
    print()
    print("Workspace & Classroom Management:")
    print("  Home option 3 opens shared Core workspace, year, class, roster and Standards management.")
    print("  Administrative changes require Core review and confirmation.")
    print("  Direct workspace and roster commands remain available; see quillan --help.")
    print("  Use pds-core workspace --help for shared administration.")
    print()
    print("Notes & Tasks:")
    print("  Enter :notes in Home, Review Student Work, assignment review,")
    print("  or the selected-student review summary (interactive sessions).")
    print("  Shared workspace Notes are separate from student review notes.")
    print("  Direct Notes commands: pds-core notes --help")
    print()
    print("Complete direct help:")
    print("  quillan --help")


def launch_assignment_menu() -> None:
    """Launch writing-assignment config workflows."""
    from quillan.assignment_workflows import launch_assignment_menu as launch

    launch()


def launch_roster_menu() -> None:
    """Launch shared-roster teacher workflows."""
    from quillan.roster_workflows import launch_roster_menu as launch

    launch()


def launch_printable_response_menu() -> None:
    """Launch printable response packet workflows."""
    from quillan.printable_response_workflows import (
        launch_printable_response_menu as launch,
    )

    launch()


def _normalize_menu_path(raw_path: str) -> Path | None:
    stripped = raw_path.strip()
    if not stripped:
        return None
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in {
        '"',
        "'",
    }:
        stripped = stripped[1:-1].strip()
    if not stripped:
        return None
    return Path(stripped)


def _post_route_target_status(
    workspace_root: Path,
    target: IntakeAssemblyTarget,
) -> PostRouteTargetStatus:
    try:
        status = list_assignment_submission_status(
            workspace_root,
            target.class_id,
            target.assignment_id,
        )
    except Exception as error:
        return PostRouteTargetStatus(
            class_id=target.class_id,
            assignment_id=target.assignment_id,
            has_manifests=False,
            has_routed_evidence=False,
            has_unassembled_routed_files=False,
            students_with_manifests=0,
            students_with_routed_evidence=0,
            unassembled_routed_file_count=0,
            status_error=str(error),
        )
    return PostRouteTargetStatus(
        class_id=target.class_id,
        assignment_id=target.assignment_id,
        has_manifests=bool(status.students_with_manifests),
        has_routed_evidence=bool(status.students_with_routed_evidence),
        has_unassembled_routed_files=bool(status.unassembled_routed_files),
        students_with_manifests=len(status.students_with_manifests),
        students_with_routed_evidence=len(status.students_with_routed_evidence),
        unassembled_routed_file_count=len(status.unassembled_routed_files),
    )


def _post_route_status_label(status: PostRouteTargetStatus) -> str:
    if status.status_error is not None:
        return "status unavailable"
    if status.ready_for_review:
        return "ready for review"
    if status.has_manifests and status.has_unassembled_routed_files:
        return "partly assembled"
    if status.needs_assembly:
        return "needs assembly"
    if status.has_manifests:
        return "assembled"
    return "no routed evidence found"


def _assemble_post_route_target(
    workspace_root: Path,
    target: IntakeAssemblyTarget,
) -> None:
    result = assemble_assignment_submissions(
        workspace_root,
        target.class_id,
        target.assignment_id,
    )
    print_assignment_submission_assembly(result, workspace_root)


def _view_post_route_submission_status(
    workspace_root: Path,
    target: IntakeAssemblyTarget,
) -> None:
    try:
        status = list_assignment_submission_status(
            workspace_root,
            target.class_id,
            target.assignment_id,
        )
    except Exception as error:
        print("Submission status could not be loaded.")
        print(f"Error: {error}")
        return
    print_assignment_submission_status(status, workspace_root)


def _print_post_route_action_header(
    title: str,
    target: IntakeAssemblyTarget | PostRouteTargetStatus,
) -> None:
    clear_screen()
    print_menu_header(title)
    print(f"Class: {target.class_id}")
    print(f"Assignment: {target.assignment_id}")
    print()


def _launch_post_route_review(
    workspace_root: Path,
    target: IntakeAssemblyTarget,
    session_context: MenuSessionContext | None = None,
) -> None:
    from quillan.review_menu import launch_assignment_review_actions

    launch_assignment_review_actions(
        workspace_root,
        target.class_id,
        target.assignment_id,
        session_context=session_context,
    )


def _handle_single_post_route_target(
    workspace_root: Path,
    target: IntakeAssemblyTarget,
    status: PostRouteTargetStatus,
    session_context: MenuSessionContext | None = None,
) -> bool:
    if status.status_error is not None:
        print("Submission status could not be loaded.")
        print(f"Error: {status.status_error}")
        print()
        print("1. Try assembling submissions")
        print("2. Return to Scan Intake")
        print_navigation_options()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or choice == "2" or navigation is NavigationChoice.BACK:
            return False
        if choice == "1":
            _print_post_route_action_header("Assemble Submissions", target)
            _assemble_post_route_target(workspace_root, target)
            print()
            _pause_for_post_route_menu()
            return True
        print(f"Invalid selection. {navigation_hint()}")
        return True

    if status.has_manifests and status.has_unassembled_routed_files:
        print(
            "Some submission records have been assembled, but routed evidence "
            "still needs assembly."
        )
        print()
        print("1. Assemble remaining submissions")
        print("2. View submission status")
        print("3. Review student work")
        print_navigation_options()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return False
        if choice == "1":
            _print_post_route_action_header("Assemble Submissions", target)
            _assemble_post_route_target(workspace_root, target)
            print()
            _pause_for_post_route_menu()
            return True
        if choice == "2":
            _print_post_route_action_header("Submission Status", target)
            _view_post_route_submission_status(workspace_root, target)
            print()
            _pause_for_post_route_menu()
            return True
        if choice == "3":
            _print_post_route_action_header("Review Student Work", target)
            _launch_post_route_review(workspace_root, target, session_context)
            return True
        print(f"Invalid selection. {navigation_hint()}")
        return True

    if status.ready_for_review:
        print("Submission records have been assembled for this assignment.")
        print("The assignment is ready for review.")
        print()
        print("1. View submission status")
        print("2. Review student work")
        print("3. Reassemble submissions")
        print_navigation_options()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return False
        if choice == "1":
            _print_post_route_action_header("Submission Status", target)
            _view_post_route_submission_status(workspace_root, target)
            print()
            _pause_for_post_route_menu()
            return True
        if choice == "2":
            _print_post_route_action_header("Review Student Work", target)
            _launch_post_route_review(workspace_root, target, session_context)
            return True
        if choice == "3":
            _print_post_route_action_header("Assemble Submissions", target)
            _assemble_post_route_target(workspace_root, target)
            print()
            _pause_for_post_route_menu()
            return True
        print(f"Invalid selection. {navigation_hint()}")
        return True

    print("Submission records are required before review.")
    print()
    print("1. Assemble submissions now")
    print("2. View submission status")
    print_navigation_options()
    choice = input("Select an option: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return False
    if choice == "1":
        _print_post_route_action_header("Assemble Submissions", target)
        _assemble_post_route_target(workspace_root, target)
        print()
        _pause_for_post_route_menu()
        return True
    if choice == "2":
        _print_post_route_action_header("Submission Status", target)
        _view_post_route_submission_status(workspace_root, target)
        print()
        _pause_for_post_route_menu()
        return True
    print(f"Invalid selection. {navigation_hint()}")
    return True


def handle_scan_post_route_menu(
    workspace_root: Path,
    workflow: QuillanPostDispatchPersistenceResult | Sequence[IntakeAssemblyTarget],
    session_context: MenuSessionContext | None = None,
) -> None:
    """Show status-aware follow-up actions after scan intake routes evidence."""
    if isinstance(workflow, QuillanPostDispatchPersistenceResult):
        result = workflow
        targets = result.affected_targets
    else:
        result = None
        targets = tuple(workflow)

    while True:
        clear_screen()
        print_menu_header("Scan Intake Result")
        if result is not None:
            summary = result.intake_summary
            print(f"Outcome: {result.overall_status.replace('_', ' ')}")
            print(f"Sources: {summary.source_count}")
            print(f"Physical pages: {summary.total_source_pages}")
            print(f"Dispatch successes: {summary.dispatch_success_count}")
            print(f"Core dispatch failures: {summary.core_dispatch_failure_count}")
            print(f"Pre-dispatch failures: {summary.pre_dispatch_failure_count}")
            print(
                "Quillan integration failures: "
                f"{summary.quillan_integration_failure_count}"
            )
            print(
                "Observation persistence failures: "
                f"{result.observation_persistence.observation_persistence_failure_count}"
            )
            print(
                "Routed-evidence persistence failures: "
                f"{result.observation_persistence.routed_evidence_persistence_failure_count}"
            )
            print(
                "Submission assembly failures: "
                f"{len(result.submission_assembly.failures)}"
            )
            print(
                "Post-dispatch problems preserved: "
                f"{len(result.review_preservation.persisted)}"
            )
            print(
                "Review-preservation failures: "
                f"{len(result.review_preservation.failures)}"
            )
            print(f"Affected work targets: {len(targets)}")
            print()
        if not targets:
            print("No Quillan assignment work was affected.")
            if result is not None and (
                result.intake_summary.core_dispatch_failure_count
                or result.intake_summary.pre_dispatch_failure_count
                or result.intake_summary.quillan_integration_failure_count
                or result.observation_persistence.failures
                or result.submission_assembly.failures
                or result.review_preservation.persisted
                or result.review_preservation.failures
            ):
                print()
                print("1. Review scan problems")
                print_navigation_options()
                print()
                choice = input("Select an option: ").strip()
                if choice == "1":
                    from quillan.scan_review_menu import (
                        launch_scan_review_resolution_menu,
                    )

                    launch_scan_review_resolution_menu(workspace_root)
                    continue
                if choice == "" or parse_navigation_choice(choice) is NavigationChoice.BACK:
                    return
                print(f"Invalid selection. {navigation_hint()}")
                pause_for_user()
                continue
            print()
            pause_for_user()
            return
        statuses = [
            _post_route_target_status(workspace_root, target)
            for target in targets
        ]
        print("Affected Quillan assignments:")
        for index, (target, status) in enumerate(
            zip(targets, statuses, strict=True),
            start=1,
        ):
            label = ""
            if len(targets) > 1:
                label = f" - {_post_route_status_label(status)}"
            print(
                f"{index}. Class: {target.class_id}; "
                f"Assignment: {target.assignment_id}{label}"
            )
        print()

        if len(targets) == 1:
            should_redraw = _handle_single_post_route_target(
                workspace_root,
                targets[0],
                statuses[0],
                session_context,
            )
            if not should_redraw:
                return
            continue

        print("Select a target to view status-aware actions.")
        print_navigation_options()
        choice = input("Select target: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice.isdigit() and 1 <= int(choice) <= len(targets):
            index = int(choice) - 1
            _ = _handle_single_post_route_target(
                workspace_root,
                targets[index],
                statuses[index],
                session_context,
            )
            continue
        print(f"Invalid selection. {navigation_hint()}")


def launch_scan_intake_workflow(
    session_context: MenuSessionContext | None = None,
) -> None:
    """Route scans from the shared inbox, with a power-user path fallback."""
    from quillan.cli_app.handlers import routing

    try:
        workspace_root = routing.resolve_workspace_root()
    except Exception as error:
        clear_screen()
        print_menu_header("Scan Intake / Route Paper Responses")
        print(f"Error: could not resolve the PDS workspace: {error}")
        print()
        pause_for_user()
        return
    inbox = scans_inbox_dir(workspace_root)
    inbox.mkdir(parents=True, exist_ok=True)

    while True:
        clear_screen()
        print_menu_header("Scan Intake / Route Paper Responses")
        print(f"Scan inbox:\n{inbox}\n")
        scans = sorted(
            (
                path
                for path in inbox.iterdir()
                if path.is_file()
                and path.suffix.casefold() in routing.SUPPORTED_SCAN_EXTENSIONS
            ),
            key=lambda path: path.name.casefold(),
        )
        if scans:
            print("Available scans:")
            for index, scan in enumerate(scans, start=1):
                print(f"{index}. {scan.name}")
        else:
            print("No supported scans found in scans_inbox.")
            print(f"\nPlace scanned PDFs or images in:\n{inbox}")
        print("C. Choose custom file/folder path")
        print("R. Refresh")
        print_navigation_options()
        print()
        selection = input("Select scan: ").strip()
        navigation = parse_navigation_choice(selection)
        if navigation is NavigationChoice.BACK:
            return
        if selection == "":
            print("Scan intake canceled. No scan files were routed.")
            print()
            pause_for_user()
            return
        if selection.casefold() == "r":
            continue
        if selection.casefold() == "c":
            source_path = _normalize_menu_path(
                input("Scan file or folder path (leave blank to cancel): ")
            )
            if source_path is None:
                print("Scan intake canceled. No scan files were routed.")
                pause_for_user()
                continue
        elif selection.isdigit() and 1 <= int(selection) <= len(scans):
            source_path = scans[int(selection) - 1]
        else:
            # Preserve pasted-path convenience for experienced users of earlier menus.
            source_path = _normalize_menu_path(selection)
            if source_path is None:
                print(f"Invalid selection. {navigation_hint()}")
                pause_for_user()
                continue
        clear_screen()
        print_menu_header("Processing Scan Intake")
        print(f"Source: {source_path}")
        print()
        try:
            result = routing.run_scan_intake_workflow(source_path, workspace_root)
        except Exception as error:
            clear_screen()
            print_menu_header("Scan Intake Failed")
            print(f"Could not process the selected source: {error}")
            print()
            pause_for_user()
            continue
        if session_context is None:
            handle_scan_post_route_menu(workspace_root, result)
        else:
            handle_scan_post_route_menu(
                workspace_root, result, session_context
            )


def launch_review_student_work_menu(
    session_context: MenuSessionContext | None = None,
) -> None:
    """Launch the teacher-facing review navigation workflow."""
    from quillan.review_menu import launch_review_student_work_menu as launch

    launch(session_context)


def launch_workspace_menu(
    workspace_show: WorkspaceShowHandler,
    workspace_set: WorkspaceSetHandler,
    workspace_validate: WorkspaceActionHandler,
    workspace_reset: WorkspaceActionHandler,
    session_context: MenuSessionContext | None = None,
) -> None:
    """Launch the shared Paper Data Suite workspace settings submenu."""
    while True:
        clear_screen()
        print_menu_header("Workspace Settings")
        print("1. Show current workspace")
        print("2. Set workspace folder")
        print("3. Validate/create current workspace")
        print("4. Reset saved workspace preference")
        print_navigation_options()
        print()

        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        print()

        if choice == "1":
            clear_screen()
            print_menu_header("Current Workspace")
            workspace_show()
            print()
            pause_for_user()
        elif choice == "2":
            clear_screen()
            print_menu_header("Set Workspace Folder")
            path = input(
                "Workspace folder (leave blank to cancel): "
            ).strip()
            print()
            if path:
                result = workspace_set(path)
                if result == 0:
                    _rebind_session_workspace(session_context)
            else:
                print("Workspace selection canceled. No preference was changed.")
            print()
            pause_for_user()
        elif choice == "3":
            clear_screen()
            print_menu_header("Validate Current Workspace")
            workspace_validate()
            print()
            pause_for_user()
        elif choice == "4":
            clear_screen()
            print_menu_header("Reset Workspace Preference")
            result = workspace_reset()
            if result == 0:
                _rebind_session_workspace(session_context)
            print()
            pause_for_user()
        elif navigation is NavigationChoice.BACK:
            return
        else:
            print(f"Invalid selection. {navigation_hint()}")
            print()
            pause_for_user()



def _rebind_session_workspace(
    session_context: MenuSessionContext | None,
) -> None:
    if session_context is None:
        return
    from pds_core.workspace import WorkspaceRootError, resolve_workspace_root

    had_active_context = session_context.class_id is not None
    try:
        workspace_root = resolve_workspace_root()
    except WorkspaceRootError:
        return
    if session_context.bind_workspace(workspace_root) and had_active_context:
        print()
        print(
            "Active class/assignment context was cleared because the "
            "resolved workspace changed."
        )


def launch_menu(
    workspace_show: WorkspaceShowHandler,
    workspace_set: WorkspaceSetHandler,
    workspace_validate: WorkspaceActionHandler,
    workspace_reset: WorkspaceActionHandler,
    session_context: MenuSessionContext | None = None,
) -> int:
    """Launch the Quillan teacher-facing menu skeleton."""
    context = session_context if session_context is not None else MenuSessionContext()
    try:
        while True:
            clear_screen()
            print_menu_header()
            _rebind_session_workspace(context)
            print_session_notes_notice(context)
            if context.classroom_notice is not None:
                print(context.classroom_notice)
                print()
                context.classroom_notice = None
            print_session_context(context)
            print("1. Assignment Management")
            print("2. Review Student Work")
            print("3. Workspace & Classroom Management")
            print("5. Help")
            if interactive_notes_session():
                print("6. Notes & Tasks (:notes)")
            print("Q. Quit")
            print()

            choice = input("Select an option: ").strip()
            if handle_session_notes_choice(choice, context, at_home=True):
                continue
            navigation = parse_navigation_choice(
                choice, allow_back=False, allow_main_menu=False
            )
            print()

            if choice == "1":
                launch_assignment_menu()
            elif choice == "2":
                launch_review_student_work_menu(context)
            elif choice == "3":
                visit = visit_classroom(
                    context, interactive=_interactive_terminal(),
                    read_line=sys.stdin.readline, output=sys.stdout,
                    error_output=sys.stderr,
                )
                if visit.quit_requested:
                    print(visit.message)
                    raise QuitQuillan
                context.classroom_notice = visit.message
                continue
            elif choice == "4":
                context.classroom_notice = (
                    "Workspace Settings moved to option 3, "
                    "Workspace & Classroom Management."
                )
                continue
            elif choice == "5":
                clear_screen()
                print_menu_help()
                print()
                pause_for_user()
            elif navigation is NavigationChoice.QUIT:
                print("Goodbye.")
                return 0
            else:
                print("Invalid selection. Please choose a listed option or Q.")
                print()
                pause_for_user()
    except ReturnToMainMenu as request:
        if isinstance(request, ScopedNotesMainMenu):
            if request.clear_selection:
                context.clear_selection()
            context.notes_notice = request.notice
        return launch_menu(
            workspace_show,
            workspace_set,
            workspace_validate,
            workspace_reset,
            context,
        )
    except QuitQuillan:
        print("Goodbye.")
        return 0
    except KeyboardInterrupt:
        print("\nExiting Quillan.")
        return 0
