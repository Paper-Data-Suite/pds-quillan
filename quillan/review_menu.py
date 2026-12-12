"""Teacher-facing review navigation menu skeleton."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, cast

from pds_core.classes import load_class_roster
from pds_core.rosters import RosterError
from pds_core.standards import StandardsValidationError
from pds_core.standards_selection import (
    load_standards_for_selection,
    resolve_standard_selection,
)
from pds_core.workspace import WorkspaceRootError, resolve_workspace_root

from quillan.assignment_picker import (
    AssignmentChoice,
    prompt_assignment_choice,
    prompt_assignment_choice_for_class,
)
from quillan.assignment_submission_assembly import assemble_assignment_submissions
from quillan.batch_feedback_export import (
    BatchFeedbackExportError,
    BatchScope,
    FeedbackFormat,
    OverwritePolicy,
    build_batch_feedback_export_plan,
    execute_batch_feedback_export,
)
from quillan.batch_feedback_assembly import (
    AssemblyOutput,
    AssemblyScope,
    BatchFeedbackAssemblyError,
    FeedbackAssemblyResult,
    build_feedback_assembly_plan,
    execute_feedback_assembly,
)
from quillan.class_review_completion import (
    ClassReviewCompletionError,
    ClassReviewCompletionFilter,
    ClassReviewCompletionItem,
    ClassReviewCompletionView,
    derive_class_review_completion_view_from_dashboard,
    filter_class_review_completion_items,
)
from quillan.class_summary_export import (
    ClassSummaryExportError,
    export_class_review_summary,
)
from quillan.assignment_reporting_packet import (
    AssignmentReportingPacketError,
    export_assignment_reporting_packet,
)
from quillan.assignment_results_manifest_export import (
    AssignmentResultsManifestExportError,
    export_assignment_results_manifest,
)
from quillan.assignment_review_report_export import (
    AssignmentReviewReportExportError,
    export_assignment_review_report,
)
from quillan.cli_app.output import (
    print_added_review_note,
    print_batch_feedback_export_plan,
    print_batch_feedback_export_result,
    print_feedback_assembly_plan,
    print_feedback_assembly_result,
    print_exported_class_summary,
    print_exported_feedback,
    print_exported_feedback_pdf,
    print_exported_student_performance_summary,
    print_exported_standards_summary,
    print_completed_overall_standard_ratings,
    print_completed_review_unit_observations,
    print_added_feedback_comment,
    print_opened_submission_review,
    print_completed_feedback_composition,
    print_assignment_submission_assembly,
    print_selected_reusable_feedback_comment,
    print_updated_standard_feedback_options,
    print_updated_overall_standard_rating,
    print_updated_review_unit_observation,
    print_updated_review_units,
    print_updated_review_workflow_state,
)
from quillan.generated_output_opening import (
    GeneratedOutputOpeningError,
    open_generated_output_file,
    open_generated_output_folder,
)
from quillan.feedback_export import (
    FeedbackExportError,
    export_student_feedback,
    export_student_feedback_pdf,
)
from quillan.focus_standard_comments import (
    FocusStandardCommentError,
    lookup_comments,
    normalize_teacher_tags,
)
from quillan.minimum_requirement_review import (
    ConfiguredRequirement,
    MinimumRequirementReviewSummary,
    allows_return_without_full_review,
    available_minimum_requirement_outcomes,
    configured_requirements,
    load_minimum_requirement_review_context,
    set_configured_minimum_requirement_outcome,
    set_configured_requirement_check,
    summarize_minimum_requirements,
)
from quillan.standards_summary_export import (
    StandardsSummaryExportError,
    export_standards_summary,
)
from quillan.student_performance_summary_export import (
    StudentPerformanceSummaryExportError,
    export_student_performance_summary,
)
from quillan.review_notes import ReviewNoteError, add_review_note
from quillan.review_observations import (
    ReviewObservationError,
    mark_observations_complete,
    set_review_unit_observation,
    set_review_units,
)
from quillan.review_ratings import (
    FocusStandardObservationSummary,
    ReviewRatingError,
    mark_overall_ratings_complete,
    set_overall_standard_rating,
    summarize_focus_standard_observations,
)
from quillan.review_feedback import (
    ReviewFeedbackError,
    add_custom_feedback_comment,
    mark_feedback_composed,
    select_reusable_feedback_comment,
    set_standard_feedback_options,
    summarize_standard_feedback,
)
from quillan.review_workflow_state import (
    REVIEW_WORKFLOW_STATES,
    ReviewWorkflowStateError,
    set_review_workflow_state,
)
from quillan.review_dashboard import (
    AssignmentReviewDashboard,
    DashboardStudentStatus,
    ReviewDashboardError,
    build_assignment_review_dashboard,
    format_assignment_review_dashboard,
)
from quillan.review_continuation import (
    ReviewContinuation,
    ReviewContinuationError,
    derive_review_continuation,
)
from quillan.review_read_context import (
    AssignmentReviewReadContext,
    ReviewReadContextError,
    build_assignment_review_read_context,
)
from quillan.resubmission_inbox import (
    AssignmentResubmissionInbox,
    ResubmissionInboxError,
    ResubmissionInboxItem,
    build_assignment_resubmission_inbox,
    format_assignment_resubmission_inbox,
)
from quillan.review_status_display import (
    review_progress_status,
    review_status_label,
)
from quillan.review_student_navigation import (
    ReviewStudentNavigation,
    ReviewStudentNavigationError,
    build_review_student_navigation,
    build_review_student_navigation_from_read_context,
)
from quillan.review_work_queue import (
    CATEGORY_LABELS,
    WORK_QUEUE_CATEGORIES,
    AssignmentReviewWorkQueue,
    ReviewWorkQueueError,
    ReviewWorkQueueItem,
    build_assignment_review_work_queue,
)
from quillan.review_snapshot import current_review_details_text
from quillan.review_targets import (
    ReviewTargetError,
    format_review_target,
    parse_paragraph_selection,
)
from quillan.review_requirements import ReviewRequirementError
from quillan.record_context import (
    MissingSubmissionError,
    QuillanRecordContextError,
    ReviewLoadingPolicy,
    load_quillan_assignment_context,
    load_quillan_student_review_context,
    mutable_json_copy,
)
from quillan.submission_review_opening import (
    SubmissionReviewOpeningError,
    list_submission_evidence_candidates,
    open_exact_verified_submission_evidence,
    open_student_submission_for_review,
)
from quillan.submission_page_management import (
    SubmissionPageManagementError,
    exclude_submission_page,
    mark_submission_page_needs_rescan,
    restore_excluded_submission_page,
)
from quillan.submission_evidence_resolution import (
    SubmissionEvidenceResolutionError,
    dismiss_submission_evidence_candidate,
    select_submission_evidence_candidate,
)
from quillan.submission_status import (
    AssignmentSubmissionStatus,
    PageStatusSummary,
    StudentSubmissionStatus,
    list_assignment_submission_status,
)
from quillan.student_display import student_display_lookup, student_review_label
from quillan.student_review_status import (
    StudentReviewStatus,
    StudentReviewStatusError,
    build_student_review_status,
    build_student_review_status_from_read_context,
    student_review_status_to_dict,
)
from quillan.menu_context import (
    MenuSessionContext,
    exact_assignment_choice,
    print_active_context,
    print_session_context,
    revalidate_menu_context,
)
from quillan.notes_handoff import (
    NotesReturn,
    handle_scoped_notes_choice,
    handle_session_notes_choice,
    interactive_notes_session,
    print_session_notes_notice,
)
from quillan.menu_navigation import (
    NavigationChoice,
    navigation_hint,
    parse_navigation_choice,
    print_navigation_options,
)
from quillan.plain_paper_submission import (
    PlainPaperSubmissionError,
    create_plain_paper_submission,
    plan_plain_paper_submission,
)
from quillan.work_paths import quillan_work_ref

class ReviewStageActionResult(Enum):
    """Explicit terminal result for teacher-facing review stage actions."""

    COMPLETED = "completed"
    CANCELED = "canceled"
    FAILED = "failed"
    NO_CHANGE = "no_change"


_BACK = object()
_CANCEL = object()


def launch_review_student_work_menu(
    session_context: MenuSessionContext | None = None,
) -> int:
    """Launch the teacher-facing review navigation workflow."""
    from quillan.menu import clear_screen, pause_for_user, print_menu_header

    context = session_context if session_context is not None else MenuSessionContext()
    try:
        while True:
            clear_screen()
            print_menu_header("Review Student Work")
            print_session_notes_notice(context)
            print_session_context(context)
            print("1. Assignment Review Actions")
            print("2. Scan Intake / Route Paper Responses")
            print("C. Manage active context")
            print("R. Resolve Scan Review Items")
            if interactive_notes_session():
                print(":notes. Notes & Tasks")
            print_navigation_options()
            print()
            choice = input("Select an option: ").strip()
            if handle_session_notes_choice(choice, context):
                continue
            navigation = parse_navigation_choice(choice)
            print()

            if choice == "" or navigation is NavigationChoice.BACK:
                return 0
            if choice == "1":
                clear_screen()
                _run_review_selection_workflow(context)
                print()
                pause_for_user()
            elif choice == "2":
                from quillan.menu import launch_scan_intake_workflow

                launch_scan_intake_workflow(context)
            elif choice.casefold() == "c":
                _manage_active_context(context)
            elif choice.casefold() == "r":
                workspace_root = _workspace_root()
                if workspace_root is not None:
                    from quillan.scan_review_menu import (
                        launch_scan_review_resolution_menu,
                    )

                    launch_scan_review_resolution_menu(workspace_root)
            else:
                print(f"Invalid selection. {navigation_hint()}")
                print()
                pause_for_user()
    except KeyboardInterrupt:
        print("\nExiting review menu.")
        return 0


def _select_review_assignment(
    workspace_root: Path,
    context: MenuSessionContext,
) -> AssignmentChoice | None:
    validation = revalidate_menu_context(context, workspace_root)
    if validation.message is not None:
        print(validation.message)
        print()
    if validation.assignment is not None:
        return validation.assignment

    assignment = (
        prompt_assignment_choice_for_class(workspace_root, context.class_id)
        if context.class_id is not None
        else prompt_assignment_choice(workspace_root)
    )
    if assignment is not None:
        context.activate_assignment(assignment.class_id, assignment.assignment_id)
    return assignment


def _run_review_selection_workflow(context: MenuSessionContext) -> int:
    from quillan.menu import print_menu_header

    print_menu_header("Review Student Work")
    workspace_root = _workspace_root()
    if workspace_root is None:
        return 1

    assignment = _select_review_assignment(workspace_root, context)
    if assignment is None:
        return 0

    return _launch_assignment_review_actions(
        workspace_root,
        assignment.class_id,
        assignment.assignment_id,
    )


def _manage_active_context(context: MenuSessionContext) -> None:
    from quillan.menu import clear_screen, pause_for_user, print_menu_header

    workspace_root = _workspace_root()
    if workspace_root is None:
        return
    validation = revalidate_menu_context(context, workspace_root)
    if validation.message is not None:
        print(validation.message)
        print()
        pause_for_user()

    while True:
        clear_screen()
        print_menu_header("Manage Active Context")
        print_session_context(context)
        if context.class_id is None:
            print("Active class: none")
            print()
        print("1. Switch assignment within current class")
        print("2. Switch class and assignment")
        print("3. Clear assignment; retain class")
        print("4. Clear class and assignment")
        print_navigation_options()
        print()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice == "1":
            if context.class_id is None:
                print("No active class. Select class and assignment first.")
                pause_for_user()
                continue
            assignment = prompt_assignment_choice_for_class(
                workspace_root, context.class_id
            )
            if assignment is not None:
                context.activate_assignment(
                    assignment.class_id, assignment.assignment_id
                )
                print("Active assignment updated.")
                pause_for_user()
        elif choice == "2":
            assignment = prompt_assignment_choice(workspace_root)
            if assignment is not None:
                context.activate_assignment(
                    assignment.class_id, assignment.assignment_id
                )
                print("Active class and assignment updated.")
                pause_for_user()
        elif choice == "3":
            if context.class_id is None:
                print("No active class or assignment to change.")
            else:
                context.clear_assignment()
                print("Active assignment cleared; active class retained.")
            pause_for_user()
        elif choice == "4":
            context.clear_selection()
            print("Active class and assignment cleared.")
            pause_for_user()
        else:
            print(f"Invalid selection. {navigation_hint()}")
            pause_for_user()


def launch_assignment_review_actions(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    *,
    session_context: MenuSessionContext | None = None,
) -> int:
    """Launch review actions for a known exact class assignment."""
    if session_context is not None:
        validation = revalidate_menu_context(session_context, workspace_root)
        if validation.message is not None:
            print(validation.message)
        choice = exact_assignment_choice(workspace_root, class_id, assignment_id)
        if choice is None:
            print(
                "Review target is not a valid canonical assignment: "
                f"{class_id}/{assignment_id}."
            )
            return 1
        session_context.activate_assignment(class_id, assignment_id)
    return _launch_assignment_review_actions(
        workspace_root,
        class_id,
        assignment_id,
    )


def _workspace_root() -> Path | None:
    try:
        return resolve_workspace_root()
    except WorkspaceRootError as error:
        print(f"Error: {error}")
        return None


def _load_selected_review_read_context(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> AssignmentReviewReadContext | None:
    try:
        return build_assignment_review_read_context(
            workspace_root,
            class_id,
            assignment_id,
        )
    except (ReviewReadContextError, OSError) as error:
        print(f"Error: could not build selected review context: {error}")
        return None


def _print_selected_review_active_context(
    read_context: AssignmentReviewReadContext,
) -> None:
    assignment = read_context.assignment_context.assignment
    print("Active context")
    print(f"Class: {read_context.class_id}")
    print(
        f"Assignment: {read_context.assignment_id} - "
        f"{assignment['title']}"
    )
    print()

def _load_submission_status(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    *,
    selected_review_status: StudentReviewStatus | None = None,
) -> AssignmentSubmissionStatus | None:
    if selected_review_status is not None:
        try:
            return _selected_submission_status_from_review_status(
                workspace_root,
                class_id,
                assignment_id,
                selected_review_status,
            )
        except (TypeError, ValueError) as error:
            print(f"Error: could not project selected submission status: {error}")
            return None
    try:
        return list_assignment_submission_status(
            workspace_root,
            class_id,
            assignment_id,
        )
    except Exception as error:
        print(f"Error: could not list submission status: {error}")
        return None


def _selected_submission_status_from_review_status(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    selected_review_status: StudentReviewStatus,
) -> AssignmentSubmissionStatus:
    """Project only the selected-root branch state without an assignment-wide read."""
    if (
        selected_review_status.class_id != class_id
        or selected_review_status.assignment_id != assignment_id
    ):
        raise ValueError("Selected review status identity does not match active context.")

    data = student_review_status_to_dict(selected_review_status)
    routed = cast(dict[str, Any], data["routed_evidence"])
    submission = cast(dict[str, Any], data["submission"])
    student_id = selected_review_status.student_id

    if submission["status"] == "missing" and routed["available"] is not True:
        raise ValueError("Routed evidence status is unavailable for the selected student.")

    routed_present = routed["present"] is True
    has_manifest = submission["status"] != "missing"
    if not has_manifest and not routed_present:
        student_statuses: tuple[StudentSubmissionStatus, ...] = ()
    else:
        manifest_path = (
            workspace_root / str(submission["path"])
            if has_manifest
            else None
        )
        submission_state = (
            str(submission["state"])
            if submission["state"] is not None
            else None
        )
        student_statuses = (
            StudentSubmissionStatus(
                student_id=student_id,
                manifest_path=manifest_path,
                submission_state=submission_state,
                pages=(),
                missing_pages=(),
                duplicate_pages=(),
                needs_rescan_pages=(),
                excluded_pages=(),
                unselected_present_pages=(),
                plain_paper=submission["plain_paper"] is True,
            ),
        )

    manifest_students = (student_id,) if has_manifest else ()
    routed_students = (student_id,) if routed_present else ()
    students_without_manifests = (
        (student_id,) if routed_present and not has_manifest else ()
    )
    return AssignmentSubmissionStatus(
        class_id=class_id,
        assignment_id=assignment_id,
        students_with_manifests=manifest_students,
        students_with_routed_evidence=routed_students,
        students_without_manifests=students_without_manifests,
        unassembled_routed_files=(),
        unused_duplicate_routed_files=(),
        student_statuses=student_statuses,
    )


def _load_review_dashboard(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> AssignmentReviewDashboard | None:
    try:
        return build_assignment_review_dashboard(
            workspace_root, class_id, assignment_id
        )
    except (ReviewDashboardError, OSError) as error:
        print(f"Error: could not build assignment review dashboard: {error}")
        return None


def _load_class_review_completion_from_dashboard(
    workspace_root: Path,
    dashboard: AssignmentReviewDashboard,
) -> tuple[ClassReviewCompletionView | None, str | None]:
    try:
        return (
            derive_class_review_completion_view_from_dashboard(
                workspace_root,
                dashboard,
            ),
            None,
        )
    except (ClassReviewCompletionError, OSError, ValueError) as error:
        return None, str(error)


def _load_review_work_queue(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> AssignmentReviewWorkQueue | None:
    try:
        return build_assignment_review_work_queue(
            workspace_root, class_id, assignment_id
        )
    except (ReviewWorkQueueError, OSError) as error:
        print(f"Error: could not build review work queue: {error}")
        return None


def _prompt_student_id(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    status: AssignmentSubmissionStatus | AssignmentReviewDashboard,
) -> str | None:
    from quillan.menu import clear_screen, print_menu_header

    student_ids = _student_choices(workspace_root, class_id, status)
    if not student_ids:
        print("No students or submissions found for this class assignment.")
        return None

    clear_screen()
    print_menu_header("Select Student/Submission")
    print_active_context(workspace_root, class_id, assignment_id)

    queue = _load_review_work_queue(workspace_root, class_id, assignment_id)
    queue_by_student = (
        {} if queue is None else {item.student_id: item for item in queue.items}
    )

    status_items = (
        status.students
        if isinstance(status, AssignmentReviewDashboard)
        else status.student_statuses
    )
    status_by_student = {item.student_id: item for item in status_items}
    student_labels = student_display_lookup(workspace_root, class_id)
    print("Select student/submission:")
    for index, student_id in enumerate(student_ids, start=1):
        queue_item = queue_by_student.get(student_id)
        if queue is None:
            work_label = "queue unavailable"
        elif queue_item is None:
            work_label = "unrostered diagnostic"
        else:
            work_label = CATEGORY_LABELS[queue_item.category]
        print(
            f"{index}. {student_labels.get(student_id, student_id)}: "
            f"{_student_status_label(status_by_student.get(student_id))}; "
            f"work={work_label}"
        )
    print_navigation_options()
    print()

    while True:
        selection = input("Select student/submission: ").strip()
        navigation = parse_navigation_choice(selection)
        if selection == "" or navigation is NavigationChoice.BACK:
            print("Student selection canceled.")
            return None
        if selection.isdigit() and 1 <= int(selection) <= len(student_ids):
            return student_ids[int(selection) - 1]
        if selection in student_ids:
            return selection
        print(
            "Invalid student selection. "
            "Please choose a listed student/submission or Back."
        )


def _student_choices(
    workspace_root: Path,
    class_id: str,
    status: AssignmentSubmissionStatus | AssignmentReviewDashboard,
) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()

    try:
        roster = load_class_roster(workspace_root, class_id)
    except RosterError:
        roster = None
    if roster is not None:
        for student in roster.students:
            ordered.append(student.student_id)
            seen.add(student.student_id)

    status_items = (
        status.students
        if isinstance(status, AssignmentReviewDashboard)
        else status.student_statuses
    )
    for student_status in status_items:
        if student_status.student_id not in seen:
            ordered.append(student_status.student_id)
            seen.add(student_status.student_id)

    return tuple(ordered)


def _student_status_label(
    status: StudentSubmissionStatus | DashboardStudentStatus | None,
) -> str:
    if status is None:
        return "no manifest; no routed evidence"
    if isinstance(status, DashboardStudentStatus):
        if status.submission_status != "valid":
            if status.submission_status == "missing" and not status.routed_evidence_present:
                return "no manifest; no routed evidence"
            return (
                "routed evidence exists; no manifest"
                if status.needs_assembly
                else status.submission_status.replace("_", " ")
            )
        if status.plain_paper:
            return "plain-paper manual submission; no digital evidence"
        return (
            f"{status.submission_state}; manifest exists; "
            f"evidence files={status.evidence_file_count}"
        )
    if status.manifest_path is None:
        return "routed evidence exists; no manifest"
    if status.plain_paper:
        return "plain-paper manual submission; no digital evidence"
    evidence_count = sum(page.evidence_count for page in status.pages)
    return (
        f"{status.submission_state}; manifest exists; evidence files={evidence_count}"
    )


def _load_review_student_navigation(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    *,
    read_context: AssignmentReviewReadContext | None = None,
) -> ReviewStudentNavigation | None:
    try:
        if read_context is not None:
            return build_review_student_navigation_from_read_context(
                read_context,
                student_id,
            )
        return build_review_student_navigation(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
        )
    except (ReviewStudentNavigationError, OSError) as error:
        print(f"Class-set navigation unavailable: {error}")
        return None


def _review_student_navigation_item_label(
    item: ReviewWorkQueueItem | None,
    *,
    none_label: str,
) -> str:
    if item is None:
        return none_label
    if item.display_name == item.student_id:
        return item.student_id
    return f"{item.display_name} ({item.student_id})"


def _print_review_student_navigation(
    navigation: ReviewStudentNavigation | None,
) -> None:
    if navigation is None:
        print("Class-set navigation: unavailable")
        return

    print(f"Position: {navigation.position} of {navigation.roster_count}")
    print(f"Work state: {CATEGORY_LABELS[navigation.current.category]}")
    print(f"Students needing work: {navigation.needs_work_count}")
    print(
        "Students needing work after this position: "
        f"{navigation.needs_work_after_current_count}"
    )
    print()
    print(
        "P. Previous student — "
        + _review_student_navigation_item_label(
            navigation.previous,
            none_label="none (first roster student)",
        )
    )
    print(
        "N. Next student — "
        + _review_student_navigation_item_label(
            navigation.next,
            none_label="none (final roster student)",
        )
    )
    print(
        "W. Next student needing review — "
        + _review_student_navigation_item_label(
            navigation.next_needing_review,
            none_label="none later in roster",
        )
    )


def _print_compact_review_student_navigation(
    navigation: ReviewStudentNavigation | None,
) -> None:
    """Render bounded class-set state without the recovery-screen controls."""
    if navigation is None:
        print("Position: unavailable")
        print("Work state: unavailable")
        print("Students needing work: unavailable")
        return

    print(f"Position: {navigation.position} of {navigation.roster_count}")
    print(f"Work state: {CATEGORY_LABELS[navigation.current.category]}")
    print(f"Students needing work: {navigation.needs_work_count}")
    if navigation.current.category == "attention_required":
        print(f"Attention: {navigation.current.reason_code}")
    for warning in navigation.current.warnings:
        print(f"Warning: {_teacher_review_warning(warning)}")


def _teacher_review_warning(code: str) -> str:
    """Translate known routine workflow codes without concealing unknown ones."""
    return {
        "missing_review": "No review record exists yet.",
        "workflow_state_ahead_of_minimum_requirements": (
            "Review progress is ahead of the recorded minimum requirements. "
            "Review minimum requirements before continuing."
        ),
    }.get(code, code)


def _print_compact_review_actions(
    navigation: ReviewStudentNavigation | None,
    continuation: ReviewContinuation | None,
) -> None:
    navigation_unavailable = navigation is None
    previous = None if navigation is None else navigation.previous
    next_student = None if navigation is None else navigation.next
    next_needing_review = (
        None if navigation is None else navigation.next_needing_review
    )

    print("O. Open Evidence")
    _print_review_continuation(continuation)
    print("E. Export Feedback")
    print(
        "N. Next Student — "
        + _review_student_navigation_item_label(
            next_student,
            none_label=(
                "unavailable"
                if navigation_unavailable
                else "none (final roster student)"
            ),
        )
    )
    print("A. Advanced Actions")
    print()
    print(
        "P. Previous Student — "
        + _review_student_navigation_item_label(
            previous,
            none_label=(
                "unavailable"
                if navigation_unavailable
                else "none (first roster student)"
            ),
        )
    )
    print(
        "W. Next Student Needing Review — "
        + _review_student_navigation_item_label(
            next_needing_review,
            none_label=(
                "unavailable" if navigation_unavailable else "none later in roster"
            ),
        )
    )
    print_navigation_options()


def _review_student_navigation_choice(
    choice: str,
    navigation: ReviewStudentNavigation | None,
) -> tuple[bool, str | None]:
    normalized = choice.strip().casefold()
    if normalized not in {"p", "n", "w"}:
        return False, None
    if navigation is None:
        return True, None

    target = {
        "p": navigation.previous,
        "n": navigation.next,
        "w": navigation.next_needing_review,
    }[normalized]
    return True, None if target is None else target.student_id


def _review_student_navigation_unavailable_message(
    choice: str,
    navigation: ReviewStudentNavigation | None,
) -> str:
    if navigation is None:
        return "Class-set navigation is unavailable for this selected student."
    normalized = choice.strip().casefold()
    if normalized == "p":
        return "No previous roster student; this is the first roster student."
    if normalized == "n":
        return "No next roster student; this is the final roster student."
    return "No later roster student currently needs review work."


def _review_continuation_for_selected_student(
    navigation: ReviewStudentNavigation | None,
    *,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> ReviewContinuation | None:
    """Project #383 state for the exact selected student without another read."""
    if navigation is None:
        return None
    try:
        continuation = derive_review_continuation(navigation.current)
    except ReviewContinuationError:
        return None
    if (
        continuation.class_id != class_id
        or continuation.assignment_id != assignment_id
        or continuation.student_id != student_id
    ):
        return None
    return continuation


def _print_review_continuation(
    continuation: ReviewContinuation | None,
) -> None:
    label = "unavailable" if continuation is None else continuation.label
    print(f"C. Continue Review — {label}")


def _review_continuation_unavailable_message(
    continuation: ReviewContinuation | None,
) -> str:
    if continuation is None:
        return (
            "Continue Review is unavailable because canonical review work state "
            "could not be resolved."
        )
    if continuation.status == "complete":
        return "No incomplete review stage remains for this student."
    return f"Continue Review is {continuation.label}."


def _run_review_continuation(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    continuation: ReviewContinuation | None,
) -> None:
    """Enter one existing child workflow or report a bounded no-write state."""
    if (
        continuation is None
        or continuation.status != "available"
        or continuation.target is None
    ):
        print(_review_continuation_unavailable_message(continuation))
        input("Press Enter to continue...")
        return

    target = continuation.target
    if target == "minimum_requirements":
        _menu_review_minimum_requirements(
            workspace_root, class_id, assignment_id, student_id
        )
    elif target == "review_unit_observations":
        _menu_review_unit_observations(
            workspace_root, class_id, assignment_id, student_id
        )
    elif target == "overall_focus_standard_ratings":
        _menu_overall_focus_standard_ratings(
            workspace_root, class_id, assignment_id, student_id
        )
    elif target == "focus_standard_feedback":
        _menu_compose_focus_standard_feedback(
            workspace_root, class_id, assignment_id, student_id
        )
    elif target == "feedback_export":
        _menu_export_student_feedback(
            workspace_root, class_id, assignment_id, student_id
        )
        input("Press Enter to continue...")
    else:
        raise AssertionError(f"Unhandled Continue Review target: {target!r}")


def _menu_advanced_review_actions(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    """Route one less-common exact-student action, then return to the fresh root."""
    while True:
        _print_review_action_header(
            "Advanced Review Actions", class_id, assignment_id, student_id
        )
        print("1. View current review details")
        print("2. Review minimum requirements")
        print("3. Review units and Focus Standard observations")
        print("4. Overall Focus Standard ratings")
        print("5. Compose Focus Standard feedback")
        print("6. Manage submission pages")
        print("7. Add teacher note")
        print("8. Update review workflow state")
        print("9. Refresh summary")
        print_navigation_options()
        print()

        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        print()
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice == "1":
            _menu_view_current_review_details(
                workspace_root, class_id, assignment_id, student_id
            )
            input("Press Enter to continue...")
            return
        if choice == "2":
            _menu_review_minimum_requirements(
                workspace_root, class_id, assignment_id, student_id
            )
            return
        if choice == "3":
            _menu_review_unit_observations(
                workspace_root, class_id, assignment_id, student_id
            )
            return
        if choice == "4":
            _menu_overall_focus_standard_ratings(
                workspace_root, class_id, assignment_id, student_id
            )
            return
        if choice == "5":
            _menu_compose_focus_standard_feedback(
                workspace_root, class_id, assignment_id, student_id
            )
            return
        if choice == "6":
            _menu_manage_submission_pages(
                workspace_root, class_id, assignment_id, student_id
            )
            input("Press Enter to continue...")
            return
        if choice == "7":
            _menu_add_review_note(
                workspace_root, class_id, assignment_id, student_id
            )
            input("Press Enter to continue...")
            return
        if choice == "8":
            _menu_update_review_workflow_state(
                workspace_root, class_id, assignment_id, student_id
            )
            input("Press Enter to continue...")
            return
        if choice == "9":
            return
        print("Invalid selection. Please choose a listed action.")
        input("Press Enter to continue...")


def _launch_selected_student_review(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> int:
    from quillan.menu import clear_screen, print_menu_header

    current_student_id = student_id
    notes_notice: str | None = None
    while True:
        clear_screen()
        print_menu_header("Selected Student Review")
        if notes_notice is not None:
            print(notes_notice)
            print()
            notes_notice = None
        read_context = _load_selected_review_read_context(
            workspace_root,
            class_id,
            assignment_id,
        )
        if read_context is None:
            return 1
        _print_selected_review_active_context(read_context)
        try:
            selected_review_status = build_student_review_status_from_read_context(
                read_context,
                current_student_id,
            )
        except StudentReviewStatusError as error:
            print(f"Status unavailable: {error}")
            return 1
        _print_review_summary(
            workspace_root,
            class_id,
            assignment_id,
            current_student_id,
            status=selected_review_status,
        )
        print()
        class_set_navigation = _load_review_student_navigation(
            workspace_root,
            class_id,
            assignment_id,
            current_student_id,
            read_context=read_context,
        )
        review_continuation = _review_continuation_for_selected_student(
            class_set_navigation,
            class_id=class_id,
            assignment_id=assignment_id,
            student_id=current_student_id,
        )
        print()

        status = _load_submission_status(
            workspace_root,
            class_id,
            assignment_id,
            selected_review_status=selected_review_status,
        )
        student_status = _student_submission_status(status, current_student_id)
        if student_status is None:
            _print_review_student_navigation(class_set_navigation)
            print()
            print("No digital submission evidence has been found for this student.")
            print()
            try:
                plan_plain_paper_submission(
                    workspace_root, class_id, assignment_id, current_student_id
                )
            except (PlainPaperSubmissionError, OSError, ValueError) as error:
                plain_paper_available = False
                print(f"Plain-paper creation is unavailable: {error}")
            else:
                plain_paper_available = True
            if plain_paper_available:
                print("1. Create plain-paper submission for this student")
                print("2. View routed evidence status")
                print("3. Refresh summary")
            else:
                print("1. View routed evidence status")
                print("2. Refresh summary")
            _print_review_continuation(review_continuation)
            if interactive_notes_session():
                print(":notes. Notes & Tasks")
            print_navigation_options()
            print()
            choice = input("Select an option: ").strip()
            visit = handle_scoped_notes_choice(
                choice, workspace_root, class_id, assignment_id, current_student_id
            )
            if visit is not None:
                if visit.disposition is NotesReturn.RESELECT:
                    print(visit.message)
                    input("Press Enter to continue...")
                    return 0
                notes_notice = visit.message
                continue
            navigation = parse_navigation_choice(choice)
            print()
            if choice == "" or navigation is NavigationChoice.BACK:
                return 0
            if choice.casefold() == "c":
                _run_review_continuation(
                    workspace_root,
                    class_id,
                    assignment_id,
                    current_student_id,
                    review_continuation,
                )
                continue
            handled, target_student_id = _review_student_navigation_choice(
                choice, class_set_navigation
            )
            if handled:
                if target_student_id is None:
                    print(
                        _review_student_navigation_unavailable_message(
                            choice, class_set_navigation
                        )
                    )
                    input("Press Enter to continue...")
                else:
                    current_student_id = target_student_id
                continue
            if choice == "1" and plain_paper_available:
                _create_plain_paper_submission_menu(
                    workspace_root, class_id, assignment_id, current_student_id
                )
                input("Press Enter to continue...")
                continue
            if choice in ({"2", "3"} if plain_paper_available else {"1", "2"}):
                continue
            print("Invalid selection. Please choose a listed action.")
            input("Press Enter to continue...")
            continue
        if student_status.manifest_path is None:
            _print_review_student_navigation(class_set_navigation)
            print()
            print(
                "This student has routed evidence, but the review-ready "
                "submission record has not been assembled yet."
            )
            print("Assemble submissions before reviewing, rating, or exporting.")
            print()
            print("1. Assemble this assignment now")
            print("2. View routed evidence status")
            print("3. Refresh summary")
            _print_review_continuation(review_continuation)
            if interactive_notes_session():
                print(":notes. Notes & Tasks")
            print_navigation_options()
            print()
            choice = input("Select an option: ").strip()
            visit = handle_scoped_notes_choice(
                choice, workspace_root, class_id, assignment_id, current_student_id
            )
            if visit is not None:
                if visit.disposition is NotesReturn.RESELECT:
                    print(visit.message)
                    input("Press Enter to continue...")
                    return 0
                notes_notice = visit.message
                continue
            navigation = parse_navigation_choice(choice)
            print()
            if choice == "" or navigation is NavigationChoice.BACK:
                return 0
            if choice.casefold() == "c":
                _run_review_continuation(
                    workspace_root,
                    class_id,
                    assignment_id,
                    current_student_id,
                    review_continuation,
                )
                continue
            handled, target_student_id = _review_student_navigation_choice(
                choice, class_set_navigation
            )
            if handled:
                if target_student_id is None:
                    print(
                        _review_student_navigation_unavailable_message(
                            choice, class_set_navigation
                        )
                    )
                    input("Press Enter to continue...")
                else:
                    current_student_id = target_student_id
                continue
            if choice == "1":
                _assemble_assignment(workspace_root, class_id, assignment_id)
                input("Press Enter to continue...")
            elif choice in {"2", "3"}:
                continue
            else:
                print("Invalid selection. Please choose a listed action.")
                input("Press Enter to continue...")
            continue
        _print_compact_review_student_navigation(class_set_navigation)
        print()
        _print_compact_review_actions(class_set_navigation, review_continuation)
        if interactive_notes_session():
            print(":notes. Notes & Tasks")
        print()

        choice = input("Select an option: ").strip()
        visit = handle_scoped_notes_choice(
            choice, workspace_root, class_id, assignment_id, current_student_id
        )
        if visit is not None:
            if visit.disposition is NotesReturn.RESELECT:
                print(visit.message)
                input("Press Enter to continue...")
                return 0
            notes_notice = visit.message
            continue
        navigation = parse_navigation_choice(choice)
        print()

        if choice == "" or navigation is NavigationChoice.BACK:
            return 0
        if choice.casefold() == "c":
            _run_review_continuation(
                workspace_root,
                class_id,
                assignment_id,
                current_student_id,
                review_continuation,
            )
            continue
        handled, target_student_id = _review_student_navigation_choice(
            choice, class_set_navigation
        )
        if handled:
            if target_student_id is None:
                print(
                    _review_student_navigation_unavailable_message(
                        choice, class_set_navigation
                    )
                )
                input("Press Enter to continue...")
            else:
                current_student_id = target_student_id
            continue
        if choice.casefold() == "o":
            _open_submission_evidence(
                workspace_root,
                class_id,
                assignment_id,
                current_student_id,
            )
            input("Press Enter to continue...")
        elif choice.casefold() == "e":
            _menu_export_student_feedback(
                workspace_root,
                class_id,
                assignment_id,
                current_student_id,
            )
            input("Press Enter to continue...")
        elif choice.casefold() == "a":
            _menu_advanced_review_actions(
                workspace_root,
                class_id,
                assignment_id,
                current_student_id,
            )
        else:
            print("Invalid selection. Please choose a listed action.")
            input("Press Enter to continue...")
def _student_submission_status(
    status: AssignmentSubmissionStatus | None, student_id: str
) -> StudentSubmissionStatus | None:
    if status is None:
        return None
    return next(
        (item for item in status.student_statuses if item.student_id == student_id),
        None,
    )


def _assemble_assignment(
    workspace_root: Path, class_id: str, assignment_id: str
) -> None:
    """Assemble routed evidence without replacing existing teacher records."""
    from quillan.cli_app.output import print_assignment_submission_assembly

    _print_assignment_action_header(
        "Assemble Routed Submissions", class_id, assignment_id
    )
    try:
        result = assemble_assignment_submissions(
            workspace_root, class_id, assignment_id
        )
    except Exception as error:
        print(f"Error: could not assemble submissions: {error}")
        return
    print_assignment_submission_assembly(result, workspace_root)


def _print_assignment_action_header(
    title: str,
    class_id: str,
    assignment_id: str,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header(title)
    try:
        active_workspace = resolve_workspace_root()
    except WorkspaceRootError:
        active_workspace = None
    print_active_context(active_workspace, class_id, assignment_id)


def _print_review_action_header(
    title: str,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header(title)
    try:
        workspace_root: Path | None = resolve_workspace_root()
    except WorkspaceRootError:
        workspace_root = None
    if workspace_root is None:
        student_label = student_id
    else:
        student_label = student_review_label(workspace_root, class_id, student_id)
    print_active_context(workspace_root, class_id, assignment_id)
    print(f"Student: {student_label}")
    print()


def _menu_view_current_review_details(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header(
        "Current Review Details", class_id, assignment_id, student_id
    )
    print(
        current_review_details_text(workspace_root, class_id, assignment_id, student_id)
    )


def _format_secondary_id(value: object) -> str:
    return f"ID: {value}"


def _menu_add_review_note(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header("Add Teacher Note", class_id, assignment_id, student_id)
    print(
        "Teacher notes are private review notes. They help you remember what "
        "you noticed while reviewing this student's work."
    )
    print()
    print("They are not automatically student-facing feedback.")
    print()
    print("Example:")
    print("Needs a conference about missing page 2.")
    print()
    text = input("Enter note text, or B to go back: ").strip()
    if text.casefold() == "b":
        print("Add note canceled.")
        return
    if not text:
        print("Add note canceled.")
        return

    try:
        added = add_review_note(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            text,
        )
    except (ReviewNoteError, OSError) as error:
        print(f"Error: could not add teacher note: {error}")
        return

    print_added_review_note(added)


def _load_assignment_for_review(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> dict[str, Any] | None:
    try:
        context = load_quillan_assignment_context(
            workspace_root, quillan_work_ref(class_id, assignment_id)
        )
        return mutable_json_copy(context.assignment)
    except (QuillanRecordContextError, OSError) as error:
        print(f"Error: could not load assignment config: {error}")
        return None


def _menu_update_review_workflow_state(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header(
        "Update Review Workflow State", class_id, assignment_id, student_id
    )
    print("Use this to update the teacher-review workflow. This is not a grade.")
    print()
    record = _current_review_record(
        workspace_root, class_id, assignment_id, student_id
    )
    current_state = "not_started" if record is None else str(record["review_state"])
    print(f"Current review workflow state: {current_state}")
    print()
    descriptions = {
        state: review_status_label({"review_state": state}).capitalize()
        for state in REVIEW_WORKFLOW_STATES
    }
    for index, state_opt in enumerate(REVIEW_WORKFLOW_STATES, start=1):
        print(f"{index}. {state_opt} - {descriptions[state_opt]}")
    print_navigation_options()
    print()

    selection = input("Select review workflow state: ").strip()
    navigation = parse_navigation_choice(selection)
    if not selection or navigation is NavigationChoice.BACK:
        print("Update review workflow state canceled.")
        return

    selected_state: str | None = None
    if selection.isdigit():
        index = int(selection) - 1
        selected_state = (
            REVIEW_WORKFLOW_STATES[index]
            if 0 <= index < len(REVIEW_WORKFLOW_STATES)
            else None
        )
    else:
        selected_state = selection

    if selected_state not in REVIEW_WORKFLOW_STATES:
        print(
            "Update review workflow state canceled. Invalid state selection. "
            f"Allowed values: {', '.join(REVIEW_WORKFLOW_STATES)}."
        )
        return

    print()
    print(f"Change review workflow state to {selected_state}?")
    print()
    print("1. Save")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Update review workflow state canceled.")
        return

    try:
        updated = set_review_workflow_state(
            workspace_root, class_id, assignment_id, student_id, selected_state
        )
    except ReviewWorkflowStateError as error:
        print(f"Error: could not update review workflow state: {error}")
        return

    print_updated_review_workflow_state(updated)


def _prompt_yes_no_default_no(prompt: str) -> bool:
    while True:
        response = input(f"{prompt} (y/N): ").strip().casefold()
        if response in {"y", "yes"}:
            return True
        if response in {"", "n", "no"}:
            return False
        print("Invalid response. Enter y or n, or press Enter for the default.")


def _prompt_yes_no_default_yes(prompt: str) -> bool:
    while True:
        response = input(f"{prompt} (Y/n): ").strip().casefold()
        if response in {"", "y", "yes"}:
            return True
        if response in {"n", "no"}:
            return False
        print("Invalid response. Enter y or n, or press Enter for the default.")


def _prompt_confirm_review_action() -> bool:
    # Return True only for explicit action 1; B/M/Q use shared navigation.
    selection = input("Select an option: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return False
    if selection == "1":
        return True
    print(f"Invalid selection. {navigation_hint()}")
    return False


def _format_yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _non_empty(value: Any) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _format_standard_display(workspace_root: Path, standard_id: str) -> str:
    try:
        library = load_standards_for_selection(workspace_root)
        item = resolve_standard_selection(library, standard_id)
    except (OSError, StandardsValidationError, ValueError):
        return f"{standard_id} - Metadata unavailable"
    return f"{item.code} - {item.short_name}"


def _print_standard_hint(workspace_root: Path, standard_id: str) -> None:
    print(f"Standard: {_format_standard_display(workspace_root, standard_id)}")
    print(f"{_format_secondary_id(standard_id)}")


def _current_submission_state(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> str:
    status = _load_submission_status(workspace_root, class_id, assignment_id)
    student_status = _student_submission_status(status, student_id)
    if student_status is None:
        return "unreviewed"
    return str(student_status.submission_state)


def _current_review_record(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> dict[str, Any] | None:
    try:
        context = load_quillan_student_review_context(
            workspace_root,
            quillan_work_ref(class_id, assignment_id),
            student_id,
            review_policy=ReviewLoadingPolicy.REVIEW_OPTIONAL,
        )
        return (
            None if context.review is None else mutable_json_copy(context.review)
        )
    except MissingSubmissionError:
        return None
    except (OSError, QuillanRecordContextError) as error:
        print(f"Error: could not load review record: {error}")
        return None


def _print_review_observation_status(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None:
        print("Review units: 0")
        print("Observations: 0")
        print("Included for feedback: 0")
        print("Review record state: not_started")
        print("Observations complete: no")
        return
    status = review_progress_status(record)
    print(f"Review units: {_count_record_items(record, 'review_units')}")
    print(f"Observations: {_count_review_unit_observations(record)}")
    print(f"Included for feedback: {_count_included_review_unit_observations(record)}")
    print(f"Review record state: {status.review_state}")
    if status.is_returned_without_full_review:
        print(f"Observations: {status.observations_status_label}")
    else:
        print(f"Observations complete: {_format_yes_no(status.observations_complete)}")


def _count_included_review_unit_observations(record: dict[str, Any]) -> int:
    units = record.get("review_units")
    if not isinstance(units, list):
        return 0
    total = 0
    for unit in units:
        observations = (
            unit.get("standard_observations") if isinstance(unit, dict) else None
        )
        if isinstance(observations, list):
            total += sum(
                1
                for observation in observations
                if isinstance(observation, dict)
                and observation.get("include_in_feedback")
            )
    return total


def _prompt_review_unit(units: list[dict[str, Any]]) -> dict[str, Any] | None:
    print("Review units:")
    for index, unit in enumerate(units, start=1):
        observation_count = len(unit.get("standard_observations", []))
        print(f"{index}. {unit['label']} ({observation_count} observations)")
    print_navigation_options()
    print()
    selection = input("Select review unit: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return None
    if selection.isdigit() and 1 <= int(selection) <= len(units):
        return units[int(selection) - 1]
    for unit in units:
        if unit["unit_id"] == selection:
            return unit
    print("Invalid review unit selection.")
    return None


def _prompt_focus_standard(
    workspace_root: Path,
    focus_standard_ids: list[str],
) -> str | None:
    print("Focus Standards:")
    for index, standard_id in enumerate(focus_standard_ids, start=1):
        print(f"{index}. {_format_standard_display(workspace_root, standard_id)}")
    print_navigation_options()
    print()
    selection = input("Select Focus Standard: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return None
    if selection.isdigit() and 1 <= int(selection) <= len(focus_standard_ids):
        return focus_standard_ids[int(selection) - 1]
    if selection in focus_standard_ids:
        return selection
    print("Invalid Focus Standard selection.")
    return None


def _print_observation_entry_header(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    *,
    step: str,
    unit: dict[str, Any] | None = None,
    standard_id: str | None = None,
    current_observation: dict[str, Any] | None = None,
) -> None:
    _print_review_action_header(
        "Record Focus Standard Observation", class_id, assignment_id, student_id
    )
    print(f"Step: {step}")
    if unit is not None:
        print(f"Review unit: {unit['label']}")
    if standard_id is not None:
        print(
            f"Focus Standard: {_format_standard_display(workspace_root, standard_id)}"
        )
    if current_observation is not None:
        status = (
            "applicable" if current_observation.get("applicable") else "not applicable"
        )
        print(f"Current observation: {status}")
        evidence_present = current_observation.get("evidence_present")
        if evidence_present is not None:
            print(f"Current evidence present: {_format_yes_no(evidence_present)}")
        print(
            "Current include in feedback: "
            f"{_format_yes_no(current_observation.get('include_in_feedback') is True)}"
        )
        if current_observation.get("rationale"):
            print("Current note: present")
    print()


def _unit_standard_observation(
    unit: dict[str, Any],
    standard_id: str,
) -> dict[str, Any] | None:
    observations = unit.get("standard_observations")
    if not isinstance(observations, list):
        return None
    for observation in observations:
        if (
            isinstance(observation, dict)
            and observation.get("standard_id") == standard_id
        ):
            return observation
    return None


def _print_rating_entry_header(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    *,
    step: str,
    standard_id: str | None = None,
    current_rating: dict[str, Any] | None = None,
) -> None:
    _print_review_action_header(
        "Record Overall Focus Standard Rating", class_id, assignment_id, student_id
    )
    print(f"Step: {step}")
    if standard_id is not None:
        print(
            f"Focus Standard: {_format_standard_display(workspace_root, standard_id)}"
        )
    if current_rating is not None:
        print(f"Current rating: {current_rating['rating']}")
        print(
            "Current include in feedback: "
            f"{_format_yes_no(current_rating.get('include_in_feedback') is True)}"
        )
        if current_rating.get("rationale"):
            print("Current rationale: present")
    print()


def _overall_rating_for_standard(
    record: dict[str, Any] | None,
    standard_id: str,
) -> dict[str, Any] | None:
    ratings = record.get("overall_standard_ratings", []) if record is not None else []
    for rating in ratings:
        if isinstance(rating, dict) and rating.get("standard_id") == standard_id:
            return rating
    return None


def _parse_optional_positive_int(value: str) -> int | None:
    if not value.strip():
        return None
    try:
        parsed = int(value.strip())
    except ValueError:
        return None
    return parsed if parsed > 0 else None


def _parse_optional_boolean(value: str) -> bool | None:
    text = value.strip().lower()
    if text in {"", "none"}:
        return None
    if text in {"y", "yes", "true", "t"}:
        return True
    if text in {"n", "no", "false", "f"}:
        return False
    return None


def _print_review_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    *,
    status: StudentReviewStatus | None = None,
) -> None:
    print("Current review summary")
    print()
    if status is None:
        try:
            status = build_student_review_status(
                workspace_root, class_id, assignment_id, student_id
            )
        except StudentReviewStatusError as error:
            print(f"Status unavailable: {error}")
            return
    data = student_review_status_to_dict(status)
    student = cast(dict[str, Any], data["student"])
    routed = cast(dict[str, Any], data["routed_evidence"])
    submission = cast(dict[str, Any], data["submission"])
    review = cast(dict[str, Any], data["review"])
    progress = cast(dict[str, Any], review["progress"])
    exports = cast(dict[str, Any], review["exports"])
    export_summary = cast(dict[str, Any], exports["summary"])
    display_name = str(student["display_name"])
    student_label = (
        student_id
        if display_name == student_id
        else f"{display_name} ({student_id})"
    )
    # The selected-review root already renders the exact active context.
    print(f"Student: {student_label}")
    print(f"Submission: {submission['status']}")
    print(f"Routed evidence files: {routed['file_count']}")
    print(f"Needs assembly: {_format_yes_no(routed['needs_assembly'] is True)}")
    print(f"Review: {review['state_label'] or 'not started'}")
    print(
        "Review progress: "
        f"observations={'complete' if progress['observations_complete'] else 'incomplete'}; "
        f"ratings={'complete' if progress['ratings_complete'] else 'incomplete'}; "
        f"feedback={'composed' if progress['feedback_composed'] else 'not composed'}"
    )
    print(
        "Feedback exports: "
        f"current={export_summary['current']}; stale={export_summary['stale']}; "
        f"missing={export_summary['missing']}"
    )
    print(f"Warnings: {len(status.warnings)}")


def _print_review_record_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    record = _current_review_record(
        workspace_root, class_id, assignment_id, student_id
    )
    if record is None:
        print("Review record: not started")
        print("Review record file: missing")
        _print_requirement_check_summary(
            workspace_root,
            class_id,
            assignment_id,
            {},
        )
        return

    print("Review record: exists")
    print(f"Private notes: {_count_record_items(record, 'private_notes')}")
    print(f"Review units: {_count_record_items(record, 'review_units')}")
    print(f"Review-unit observations: {_count_review_unit_observations(record)}")
    print(f"Feedback comments: {_count_feedback_comments(record)}")
    print(f"Overall ratings: {_count_record_items(record, 'overall_standard_ratings')}")
    _print_requirement_check_summary(
        workspace_root,
        class_id,
        assignment_id,
        _current_requirement_checks(
            workspace_root, class_id, assignment_id, student_id
        ),
        record["minimum_requirement_outcome"],
    )


def _count_record_items(record: dict[str, Any], field: str) -> int:
    value = record.get(field)
    return len(value) if isinstance(value, list) else 0


def _print_review_phase_statuses(record: dict[str, Any] | None) -> None:
    status = review_progress_status(record)
    if status.is_returned_without_full_review:
        print(f"Observations: {status.observations_status_label}")
        print(f"Ratings: {status.ratings_status_label}")
        print(f"Feedback composition: {status.feedback_status_label}")
        return
    print(f"Observations complete: {_format_yes_no(status.observations_complete)}")
    print(f"Ratings complete: {_format_yes_no(status.ratings_complete)}")
    print(f"Feedback composed: {_format_yes_no(status.feedback_composed)}")


def _count_review_unit_observations(record: dict[str, Any]) -> int:
    units = record.get("review_units")
    if not isinstance(units, list):
        return 0
    total = 0
    for unit in units:
        observations = (
            unit.get("standard_observations") if isinstance(unit, dict) else None
        )
        if isinstance(observations, list):
            total += len(observations)
    return total


def _count_feedback_comments(record: dict[str, Any]) -> int:
    feedback = record.get("feedback")
    standard_feedback = (
        feedback.get("standard_feedback") if isinstance(feedback, dict) else None
    )
    if not isinstance(standard_feedback, list):
        return 0
    total = 0
    for item in standard_feedback:
        comments = item.get("comments") if isinstance(item, dict) else None
        if isinstance(comments, list):
            total += len(comments)
    return total


def _print_requirement_check_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    checks: dict[str, dict[str, Any]],
    outcome: dict[str, Any] | None = None,
) -> None:
    assignment = _load_assignment_for_summary(workspace_root, class_id, assignment_id)
    requirements = (
        _requirement_items_from_assignment(assignment) if assignment is not None else []
    )
    if not requirements:
        print("Minimum requirements: none configured")
        return
    requirement_keys = {str(requirement["key"]) for requirement in requirements}
    relevant_checks = [
        check
        for key, check in checks.items()
        if key in requirement_keys and isinstance(check, dict)
    ]
    unmet_count = sum(1 for check in relevant_checks if check.get("met") is False)
    print(
        "Requirement checks: "
        f"{len(relevant_checks)}/{len(requirements)} complete; "
        f"{unmet_count} unmet"
    )
    if outcome is not None:
        print(f"Minimum-requirements outcome: {outcome['status']}")
        print(
            "Returned without full standards review: "
            f"{_format_yes_no(outcome['returned_without_full_review'])}"
        )
        if outcome["returned_without_full_review"]:
            print(
                "Minimum-requirements outcome: returned without full standards review"
            )
        elif _non_empty(outcome.get("teacher_note")):
            print("Minimum-requirements outcome note: present")


def _load_assignment_for_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> dict[str, Any] | None:
    try:
        context = load_quillan_assignment_context(
            workspace_root, quillan_work_ref(class_id, assignment_id)
        )
        return mutable_json_copy(context.assignment)
    except (QuillanRecordContextError, OSError):
        return None


def _open_submission_evidence(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    try:
        inventory = list_submission_evidence_candidates(
            workspace_root, class_id, assignment_id, student_id
        )
    except SubmissionReviewOpeningError as error:
        print(f"Error: could not inspect student submission: {error}")
        return
    if inventory.plain_paper:
        clear_screen()
        print_menu_header("Open Submission Evidence")
        print("This plain-paper submission has no digital evidence.")
        print("Review the physical paper and record teacher judgments in Quillan.")
        return
    clear_screen()
    print_menu_header("Select Submission Page")
    print(f"Class: {class_id}")
    print(f"Assignment: {assignment_id}")
    print(f"Student: {student_review_label(workspace_root, class_id, student_id)}")
    print()
    for index, page in enumerate(inventory.pages, start=1):
        selected = "selected" if page.selected_evidence_id is not None else "unselected"
        print(
            f"{index}. Page {page.page_number}; {page.page_state}; {selected}; "
            f"candidates={len(page.candidates)}"
        )
    print("A. Open all selected pages")
    print_navigation_options()
    print()
    choice = input("Select page: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return
    evidence_id: str | None = None
    page_number: int | None = None
    if choice.casefold() != "a":
        if not choice.isdigit() or not 1 <= int(choice) <= len(inventory.pages):
            return
        page = inventory.pages[int(choice) - 1]
        clear_screen()
        print_menu_header("Select Evidence Candidate")
        print(f"Page: {page.page_number}")
        print(f"Page state: {page.page_state}")
        print()
        if not page.candidates:
            print("This page has no evidence candidates to open.")
            return
        for index, candidate in enumerate(page.candidates, start=1):
            label = "selected" if candidate.selected else candidate.evidence_role
            print(
                f"{index}. {label}; state={candidate.evidence_state}; "
                f"evidence={candidate.evidence_id}"
            )
        print_navigation_options()
        print()
        candidate_choice = input("Select candidate: ").strip()
        navigation = parse_navigation_choice(candidate_choice)
        if candidate_choice == "" or navigation is NavigationChoice.BACK:
            return
        if (
            not candidate_choice.isdigit()
            or not 1 <= int(candidate_choice) <= len(page.candidates)
        ):
            print(f"Invalid selection. {navigation_hint()}")
            return
        candidate = page.candidates[int(candidate_choice) - 1]
        clear_screen()
        print_menu_header("Evidence Candidate Details")
        print(f"Page: {page.page_number}")
        print(f"Evidence ID: {candidate.evidence_id}")
        print(f"Role: {candidate.evidence_role}")
        print(f"State: {candidate.evidence_state}")
        print(f"Path: {candidate.relative_path}")
        print()
        if input("Open this candidate? [y/N]: ").strip().casefold() not in {
            "y",
            "yes",
        }:
            return
        page_number = page.page_number
        evidence_id = candidate.evidence_id

    try:
        if evidence_id is None:
            opened = open_student_submission_for_review(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                page_number=page_number,
            )
        else:
            opened = open_student_submission_for_review(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                page_number=page_number,
                evidence_id=evidence_id,
            )
    except SubmissionReviewOpeningError as error:
        print(f"Error: could not open student submission: {error}")
        return

    clear_screen()
    print_menu_header("Submission Evidence Opened")
    print_opened_submission_review(opened)


def _create_plain_paper_submission_menu(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header(
        "Create Plain-Paper Submission", class_id, assignment_id, student_id
    )
    print("This creates a review-ready record for physical paper.")
    print("It does not attach or create digital evidence.")
    print()
    print("This will create:")
    print("- submission.json")
    print("- review.json")
    print()
    print(
        "It will not create scan evidence, PDFs, images, OCR output, "
        "or generated feedback."
    )
    print()
    confirmation = input("Create plain-paper submission? (y/yes): ").strip().casefold()
    if confirmation not in {"y", "yes"}:
        print("Plain-paper submission creation canceled.")
        return
    try:
        created = create_plain_paper_submission(
            workspace_root, class_id, assignment_id, student_id
        )
    except Exception as error:
        if isinstance(error, PlainPaperSubmissionError):
            print(str(error))
        else:
            print(f"Error: plain-paper submission was not created: {error}")
        return
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Plain-Paper Submission Created")
    print(f"Class: {created.class_id}")
    print(f"Assignment: {created.assignment_id}")
    print(f"Student: {student_review_label(workspace_root, class_id, student_id)}")
    print(f"Submission: {created.submission_manifest_relative_path}")
    print(f"Review: {created.review_record_relative_path}")


def _menu_review_unit_observations(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    while True:
        _print_review_action_header(
            "Review Units and Focus Standard Observations",
            class_id,
            assignment_id,
            student_id,
        )
        assignment = _load_assignment_for_review(
            workspace_root, class_id, assignment_id
        )
        if assignment is None:
            input("Press Enter to continue...")
            return
        _print_review_observation_status(
            workspace_root, class_id, assignment_id, student_id
        )
        print()
        print("1. Define/replace review units")
        print("2. Record/update Focus Standard observation")
        print("3. Mark observations complete")
        print_navigation_options()
        print()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        print()
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice == "1":
            _menu_define_review_units(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            input("Press Enter to continue...")
        elif choice == "2":
            _menu_record_review_unit_observation(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
        elif choice == "3":
            result = _menu_mark_observations_complete(
                workspace_root, class_id, assignment_id, student_id
            )
            if result is ReviewStageActionResult.COMPLETED:
                return
            input("Press Enter to continue...")
        else:
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")


def _menu_define_review_units(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    review_unit = assignment["review_unit"]
    unit_type = str(review_unit["type"])
    plural_label = str(review_unit["plural_label"])
    existing = _current_review_record(
        workspace_root, class_id, assignment_id, student_id
    )
    existing_units = existing.get("review_units", []) if existing is not None else []
    print(f"Assignment review unit type: {unit_type}")
    print(f"Focus Standards: {len(assignment['focus_standard_ids'])}")
    if existing is not None and existing_units:
        existing_observations = _count_review_unit_observations(existing)
        print(
            f"Existing review units: {len(existing_units)}; "
            f"observations: {existing_observations}"
        )
        print("Replacing units keeps observations only when unit IDs still match.")
    count_text = input(f"How many {plural_label} does this submission have? ").strip()
    if not count_text:
        print("Review unit definition canceled.")
        return
    try:
        unit_count = int(count_text)
    except ValueError:
        print("Review unit definition canceled. Enter a positive whole number.")
        return
    if unit_count < 1:
        print("Review unit definition canceled. Enter at least 1.")
        return
    print()
    print(f"Create {unit_count} {plural_label}?")
    print("1. Save review units")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Review unit definition canceled.")
        return
    try:
        updated = set_review_units(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            [{"sequence": sequence} for sequence in range(1, unit_count + 1)],
        )
    except ReviewObservationError as error:
        print(f"Error: could not update review units: {error}")
        return
    print_updated_review_units(updated)


def _menu_record_review_unit_observation(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    while True:
        record = _current_review_record(
            workspace_root, class_id, assignment_id, student_id
        )
        if record is None or not record.get("review_units"):
            _print_observation_entry_header(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                step="Review unit selection",
            )
            print("Define review units before recording observations.")
            input("Press Enter to continue...")
            return
        _print_observation_entry_header(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            step="Select review unit",
        )
        unit = _prompt_review_unit(record["review_units"])
        if unit is None:
            return
        _record_review_unit_observation(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            assignment,
            unit,
        )


def _record_review_unit_observation(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
    unit: dict[str, Any],
) -> None:
    _print_observation_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Select Focus Standard",
        unit=unit,
    )
    standard_id = _prompt_focus_standard(
        workspace_root, assignment["focus_standard_ids"]
    )
    if standard_id is None:
        print("Observation entry canceled.")
        return
    current_observation = _unit_standard_observation(unit, standard_id)
    _print_observation_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Applicability",
        unit=unit,
        standard_id=standard_id,
        current_observation=current_observation,
    )
    print("Applicability")
    print("1. Applicable")
    print("2. Not applicable")
    print_navigation_options()
    print()
    applicability = input("Select applicability: ").strip().casefold()
    if applicability in {"", "b"}:
        print("Observation entry canceled.")
        return
    applicable = applicability == "1"
    if not applicable and applicability != "2":
        print("Observation entry canceled. Invalid applicability selection.")
        return
    _print_observation_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Evidence and feedback",
        unit=unit,
        standard_id=standard_id,
        current_observation=current_observation,
    )
    if applicable:
        evidence_present = _prompt_yes_no_default_yes("Evidence present?")
        include_in_feedback = _prompt_yes_no_default_yes("Include in feedback?")
    else:
        evidence_present = None
        include_in_feedback = _prompt_yes_no_default_no("Include in feedback?")
    _print_observation_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Rationale/note",
        unit=unit,
        standard_id=standard_id,
        current_observation=current_observation,
    )
    rationale = input("Rationale/note (optional): ").strip() or None
    _print_observation_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Save confirmation",
        unit=unit,
        standard_id=standard_id,
        current_observation=current_observation,
    )
    print("Save this observation?")
    print(f"Applicability: {'applicable' if applicable else 'not applicable'}")
    if evidence_present is not None:
        print(f"Evidence present: {_format_yes_no(evidence_present)}")
    print(f"Include in feedback: {_format_yes_no(include_in_feedback)}")
    print(f"Rationale/note: {rationale if rationale else 'none'}")
    print()
    print("1. Save observation")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Observation entry canceled.")
        return
    try:
        updated = set_review_unit_observation(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            unit_id=unit["unit_id"],
            standard_id=standard_id,
            applicable=applicable,
            evidence_present=evidence_present,
            rationale=rationale,
            include_in_feedback=include_in_feedback,
        )
    except ReviewObservationError as error:
        print(f"Error: could not update observation: {error}")
        input("Press Enter to continue...")
        return
    print_updated_review_unit_observation(updated)
    input("Press Enter to continue...")


def _menu_mark_observations_complete(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> ReviewStageActionResult:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None or not record.get("review_units"):
        print("Define review units before marking observations complete.")
        return ReviewStageActionResult.NO_CHANGE
    print(
        "Observations may be marked complete without observing every unit-standard pair."
    )
    print("1. Mark observations complete")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Observations were not changed.")
        return ReviewStageActionResult.CANCELED
    try:
        completed = mark_observations_complete(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewObservationError as error:
        print(f"Error: could not mark observations complete: {error}")
        return ReviewStageActionResult.FAILED
    if completed.missing_focus_standard_pairs:
        print(
            f"Unobserved unit-standard pairs: {completed.missing_focus_standard_pairs}"
        )
    print_completed_review_unit_observations(completed)
    return ReviewStageActionResult.COMPLETED


def _menu_overall_focus_standard_ratings(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    while True:
        _print_review_action_header(
            "Overall Focus Standard Ratings",
            class_id,
            assignment_id,
            student_id,
        )
        assignment = _load_assignment_for_review(
            workspace_root, class_id, assignment_id
        )
        if assignment is None:
            input("Press Enter to continue...")
            return
        record = _current_review_record(
            workspace_root, class_id, assignment_id, student_id
        )
        _print_overall_rating_status(assignment, record)
        _print_overall_rating_warnings(record)
        print()
        print("1. View Focus Standard observation summary")
        print("2. Record/update overall Focus Standard rating")
        print("3. Mark overall ratings complete")
        print_navigation_options()
        print()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        print()
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice == "1":
            _menu_view_focus_standard_observation_summary(
                workspace_root, class_id, assignment_id, student_id
            )
            input("Press Enter to continue...")
        elif choice == "2":
            _menu_record_overall_focus_standard_rating(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
        elif choice == "3":
            result = _menu_mark_overall_ratings_complete(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            if result is ReviewStageActionResult.COMPLETED:
                return
            input("Press Enter to continue...")
        else:
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")


def _menu_compose_focus_standard_feedback(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    while True:
        _print_review_action_header(
            "Compose Focus Standard Feedback",
            class_id,
            assignment_id,
            student_id,
        )
        assignment = _load_assignment_for_review(
            workspace_root, class_id, assignment_id
        )
        if assignment is None:
            input("Press Enter to continue...")
            return
        record = _current_review_record(
            workspace_root, class_id, assignment_id, student_id
        )
        _print_feedback_composer_status(
            workspace_root, class_id, assignment_id, student_id, assignment, record
        )
        print()
        print("1. Configure rating/rationale/observation inclusion")
        print("2. Add custom Focus Standard comment")
        print("3. Select reusable Focus Standard comment")
        print("4. Mark feedback composed")
        print_navigation_options()
        print()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        print()
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice == "1":
            _menu_configure_standard_feedback_options(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            input("Press Enter to continue...")
        elif choice == "2":
            _menu_add_custom_focus_standard_feedback_comment(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            input("Press Enter to continue...")
        elif choice == "3":
            _menu_select_reusable_focus_standard_feedback_comment(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            input("Press Enter to continue...")
        elif choice == "4":
            result = _menu_mark_feedback_composed(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
            if result is ReviewStageActionResult.COMPLETED:
                return
            input("Press Enter to continue...")
        else:
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")


def _print_feedback_composer_status(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
    record: dict[str, Any] | None,
) -> None:
    if record is None:
        print("Review record state: not_started")
        print("Focus Standards configured: 0")
        print("Standards with feedback records: 0")
        print("Included comments: 0")
        print("Ratings complete: no")
        return
    try:
        summaries = summarize_standard_feedback(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewFeedbackError as error:
        print(f"Error: could not summarize feedback: {error}")
        return
    included_comments = sum(summary.included_comment_count for summary in summaries)
    records = sum(1 for summary in summaries if summary.has_feedback_record)
    status = review_progress_status(record)
    print(f"Review record state: {status.review_state}")
    print(f"Focus Standards configured: {len(assignment['focus_standard_ids'])}")
    print(f"Standards with feedback records: {records}")
    print(f"Included comments: {included_comments}")
    if status.is_returned_without_full_review:
        print(f"Ratings: {status.ratings_status_label}")
        print(f"Feedback composition: {status.feedback_status_label}")
        print(
            "This submission was returned without full standards review. "
            "Change the minimum-requirements outcome before composing feedback."
        )
    else:
        print(f"Ratings complete: {_format_yes_no(status.ratings_complete)}")
        print(f"Feedback composed: {_format_yes_no(status.feedback_composed)}")


def _menu_configure_standard_feedback_options(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None:
        print("A review record must exist before composing feedback.")
        return
    if record["review_state"] == "returned_without_full_review":
        _print_returned_feedback_guard()
        return
    standard_id = _prompt_focus_standard_with_feedback_status(
        workspace_root,
        assignment["focus_standard_ids"],
        record,
        title="Configure Focus Standard Feedback",
        student_id=student_id,
    )
    if standard_id is None:
        print("Feedback options update canceled.")
        return
    _print_current_rating_and_rationale(record, standard_id)
    observations = _feedback_candidate_observations(record, standard_id)
    if observations:
        print()
        print("Review-unit observations marked for feedback:")
        for index, observation in enumerate(observations, start=1):
            print(
                f"{index}. {observation['unit_label']}: "
                f"{observation.get('rationale') or 'no rationale'}"
            )
    else:
        print()
        print("No review-unit observations are currently marked for feedback.")
    include_rating = _prompt_yes_no_default_yes("Include overall rating?")
    include_rationale = _prompt_yes_no_default_yes("Include overall rationale?")
    included_observation_ids = _prompt_observation_id_selection(observations)
    print()
    print("Save these Focus Standard feedback options?")
    print(f"Standard: {standard_id}")
    print(f"Include overall rating: {_format_yes_no(include_rating)}")
    print(f"Include overall rationale: {_format_yes_no(include_rationale)}")
    print(f"Included observations: {len(included_observation_ids)}")
    print()
    print("1. Save options")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Feedback options update canceled.")
        return
    try:
        updated = set_standard_feedback_options(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            standard_id=standard_id,
            include_overall_rating=include_rating,
            include_overall_rationale=include_rationale,
            included_observation_ids=included_observation_ids,
        )
    except ReviewFeedbackError as error:
        print(f"Error: could not update Focus Standard feedback options: {error}")
        return
    print_updated_standard_feedback_options(updated)


def _menu_add_custom_focus_standard_feedback_comment(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None:
        print("A review record must exist before composing feedback.")
        return
    if record["review_state"] == "returned_without_full_review":
        _print_returned_feedback_guard()
        return
    standard_id = _prompt_focus_standard_with_feedback_status(
        workspace_root,
        assignment["focus_standard_ids"],
        record,
        title="Add Focus Standard Feedback Comment",
        student_id=student_id,
    )
    if standard_id is None:
        print("Custom feedback comment canceled.")
        return
    _print_feedback_action_header(
        "Add Focus Standard Feedback Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    _print_feedback_comment_context(record, standard_id)
    _print_existing_standard_feedback_comments(record, standard_id)
    print()
    text = input("Feedback comment text:\n").strip()
    if not text:
        print("Custom feedback comment canceled.")
        return
    _print_feedback_action_header(
        "Add Focus Standard Feedback Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print(f"Comment: {_preview_text(text)}")
    print()
    include_in_feedback = _prompt_yes_no_default_yes(
        "Include this comment in feedback?"
    )
    _print_feedback_action_header(
        "Add Focus Standard Feedback Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print(f"Comment: {_preview_text(text)}")
    print(f"Include in feedback: {_format_yes_no(include_in_feedback)}")
    print()
    save_for_reuse = _prompt_yes_no_default_no(
        "Save a reusable Focus Standard comment from this text?"
    )
    reusable_label = None
    reusable_text = None
    purpose = "general"
    teacher_tags: list[str] = []
    rating_values: list[int | float] | None = None
    if save_for_reuse:
        _print_feedback_action_header(
            "Save Reusable Focus Standard Comment",
            student_id,
            workspace_root=workspace_root,
            standard_id=standard_id,
        )
        print(
            "Privacy reminder: remove student-specific details before saving "
            "reusable Focus Standard comments."
        )
        print()
        reusable_label = input("Reusable comment label: ").strip()
        if not reusable_label:
            print("Custom feedback comment canceled.")
            return
        _print_feedback_action_header(
            "Save Reusable Focus Standard Comment",
            student_id,
            workspace_root=workspace_root,
            standard_id=standard_id,
        )
        print(f"Reusable comment label: {reusable_label}")
        print()
        reusable_text_result = _prompt_reusable_comment_text(text)
        if reusable_text_result is _BACK:
            print("Custom feedback comment canceled.")
            return
        reusable_text = cast(str, reusable_text_result)
        _print_feedback_action_header(
            "Save Reusable Focus Standard Comment",
            student_id,
            workspace_root=workspace_root,
            standard_id=standard_id,
        )
        print(f"Reusable comment label: {reusable_label}")
        print(f"Reusable comment text: {_preview_text(reusable_text)}")
        print()
        purpose = _prompt_reusable_comment_purpose()
        teacher_tags = _prompt_reusable_comment_teacher_tags()
        rating = _current_overall_rating(record, standard_id)
        if rating is not None and _prompt_yes_no_default_yes(
            f"Tag reusable comment with current rating {rating}?"
        ):
            rating_values = [rating]
        else:
            rating_values = []
    _print_feedback_action_header(
        "Add Focus Standard Feedback Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print("Save this Focus Standard feedback comment?")
    print("Student feedback comment:")
    print(_preview_text(text))
    print(f"Include in feedback: {_format_yes_no(include_in_feedback)}")
    print(f"Save for reuse: {_format_yes_no(save_for_reuse)}")
    if reusable_label is not None:
        print(f"Reusable label: {reusable_label}")
        print("Reusable text:")
        print(_preview_text(cast(str, reusable_text)))
        print(f"Reusable purpose: {purpose}")
        if teacher_tags:
            print(f"Teacher tags: {', '.join(teacher_tags)}")
    print()
    print("1. Save comment")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Custom feedback comment canceled.")
        return
    try:
        added = add_custom_feedback_comment(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            standard_id=standard_id,
            text=text,
            include_in_feedback=include_in_feedback,
            save_for_reuse=save_for_reuse,
            reusable_label=reusable_label,
            reusable_text=reusable_text,
            purpose=purpose,
            teacher_tags=teacher_tags,
            rating_values=rating_values,
        )
    except ReviewFeedbackError as error:
        print(f"Error: could not add Focus Standard feedback comment: {error}")
        return
    print_added_feedback_comment(added)


def _menu_select_reusable_focus_standard_feedback_comment(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None:
        print("A review record must exist before composing feedback.")
        return
    if record["review_state"] == "returned_without_full_review":
        _print_returned_feedback_guard()
        return
    standard_id = _prompt_focus_standard_with_feedback_status(
        workspace_root,
        assignment["focus_standard_ids"],
        record,
        title="Select Reusable Focus Standard Comment",
        student_id=student_id,
    )
    if standard_id is None:
        print("Reusable feedback comment selection canceled.")
        return
    rating_value = _current_overall_rating(record, standard_id)
    try:
        matches = lookup_comments(
            workspace_root,
            standards_profile_id=assignment["standards_profile_id"],
            writing_type=assignment["writing_type"],
            standard_id=standard_id,
            rating_value=rating_value,
        )
    except FocusStandardCommentError as error:
        print(f"Error: could not load reusable Focus Standard comments: {error}")
        return
    if not matches:
        _print_feedback_action_header(
            "Reusable Focus Standard Comments",
            student_id,
            workspace_root=workspace_root,
            standard_id=standard_id,
        )
        print("No reusable Focus Standard comments match this assignment and standard.")
        if _prompt_yes_no_default_no("Add a custom Focus Standard comment instead?"):
            _menu_add_custom_focus_standard_feedback_comment(
                workspace_root, class_id, assignment_id, student_id, assignment
            )
        return
    _print_feedback_action_header(
        "Reusable Focus Standard Comments",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print("Reusable Focus Standard comments:")
    for index, comment in enumerate(matches, start=1):
        print(f"{index}. {comment.label}")
        print(f"   {_preview_text(comment.text)}")
    print_navigation_options()
    print()
    selection = input("Select reusable comment: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        print("Reusable feedback comment selection canceled.")
        return
    if not selection.isdigit() or not (1 <= int(selection) <= len(matches)):
        print("Invalid reusable Focus Standard comment selection.")
        return
    selected = matches[int(selection) - 1]
    _print_feedback_action_header(
        "Reusable Focus Standard Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print(f"Comment label: {selected.label}")
    print()
    print(selected.text)
    print()
    include_in_feedback = _prompt_yes_no_default_yes(
        "Include this comment in feedback?"
    )
    _print_feedback_action_header(
        "Reusable Focus Standard Comment",
        student_id,
        workspace_root=workspace_root,
        standard_id=standard_id,
    )
    print("Copy this reusable Focus Standard comment into the review record?")
    print(f"Comment label: {selected.label}")
    print(f"Include in feedback: {_format_yes_no(include_in_feedback)}")
    print()
    print("1. Copy comment")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Reusable feedback comment selection canceled.")
        return
    try:
        result = select_reusable_feedback_comment(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            standard_id=standard_id,
            comment_set_id=selected.comment_set_id,
            comment_id=selected.comment_id,
            include_in_feedback=include_in_feedback,
        )
    except ReviewFeedbackError as error:
        print(f"Error: could not select reusable Focus Standard comment: {error}")
        return
    print_selected_reusable_feedback_comment(result)


def _menu_mark_feedback_composed(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> ReviewStageActionResult:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is None:
        print("A review record must exist before marking feedback composed.")
        return ReviewStageActionResult.NO_CHANGE
    if record["review_state"] == "returned_without_full_review":
        _print_returned_feedback_guard()
        return ReviewStageActionResult.NO_CHANGE
    focus_standard_count = len(assignment["focus_standard_ids"])
    feedback_records = {
        item["standard_id"]
        for item in record["feedback"]["standard_feedback"]
        if item["standard_id"] in assignment["focus_standard_ids"]
    }
    included_comments = sum(
        1
        for item in record["feedback"]["standard_feedback"]
        for comment in item["comments"]
        if comment["include_in_feedback"]
    )
    ratings = {
        rating["standard_id"]
        for rating in record["overall_standard_ratings"]
        if rating["standard_id"] in assignment["focus_standard_ids"]
    }
    print(f"Focus Standards: {focus_standard_count}")
    print(f"Standards with feedback records: {len(feedback_records)}")
    print(f"Included comments: {included_comments}")
    if not review_progress_status(record).ratings_complete:
        print("Warning: ratings are not marked complete.")
    if len(ratings) < focus_standard_count:
        print("Warning: some Focus Standards do not have overall ratings.")
    if len(feedback_records) < focus_standard_count:
        print("Warning: some Focus Standards do not have feedback records.")
    if included_comments == 0:
        print("Warning: no feedback comments are included.")
    print()
    print("1. Mark feedback composed")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Feedback composition was not changed.")
        return ReviewStageActionResult.CANCELED
    try:
        completed = mark_feedback_composed(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewFeedbackError as error:
        print(f"Error: could not mark feedback composed: {error}")
        return ReviewStageActionResult.FAILED
    print_completed_feedback_composition(completed)
    return ReviewStageActionResult.COMPLETED


def _print_overall_rating_status(
    assignment: dict[str, Any],
    record: dict[str, Any] | None,
) -> None:
    focus_standard_ids = assignment["focus_standard_ids"]
    ratings = record.get("overall_standard_ratings", []) if record is not None else []
    rated = {
        rating.get("standard_id")
        for rating in ratings
        if isinstance(rating, dict) and rating.get("standard_id") in focus_standard_ids
    }
    print(f"Focus Standards configured: {len(focus_standard_ids)}")
    print(f"Ratings recorded: {len(rated)}")
    print(f"Missing ratings: {max(len(focus_standard_ids) - len(rated), 0)}")
    status = review_progress_status(record)
    print(f"Current review state: {status.review_state_label}")
    if status.is_returned_without_full_review:
        print(f"Observations: {status.observations_status_label}")
        print(f"Ratings: {status.ratings_status_label}")
    else:
        print(f"Observations complete: {_format_yes_no(status.observations_complete)}")
        print(f"Ratings complete: {_format_yes_no(status.ratings_complete)}")


def _print_overall_rating_warnings(record: dict[str, Any] | None) -> None:
    if record is None:
        print("Warning: no review record exists yet.")
        return
    if record["review_state"] == "returned_without_full_review":
        print(
            "This submission was returned without full standards review. "
            "Change the minimum-requirements outcome before continuing with ratings."
        )
        return
    if not record.get("review_units"):
        print("Warning: no review units defined.")
        return
    observation_count = _count_review_unit_observations(record)
    if observation_count == 0:
        print("Warning: no observations recorded.")
    if not review_progress_status(record).observations_complete:
        print("Warning: observations are not marked complete.")


def _menu_view_focus_standard_observation_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    try:
        summaries = summarize_focus_standard_observations(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewRatingError as error:
        print(f"Error: could not summarize observations: {error}")
        return
    for summary in summaries:
        _print_focus_standard_observation_summary(summary)
        print()


def _menu_record_overall_focus_standard_rating(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> None:
    while True:
        record = _current_review_record(
            workspace_root, class_id, assignment_id, student_id
        )
        if (
            record is not None
            and record["review_state"] == "returned_without_full_review"
        ):
            _print_rating_entry_header(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                step="Unavailable",
            )
            _print_overall_rating_warnings(record)
            input("Press Enter to continue...")
            return
        _print_rating_entry_header(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            step="Select Focus Standard",
        )
        standard_id = _prompt_focus_standard_with_rating_status(
            workspace_root,
            assignment["focus_standard_ids"],
            record,
        )
        if standard_id is None:
            return
        _record_overall_focus_standard_rating(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            assignment,
            standard_id,
            record,
        )


def _record_overall_focus_standard_rating(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
    standard_id: str,
    record: dict[str, Any] | None,
) -> None:
    current_rating = _overall_rating_for_standard(record, standard_id)
    try:
        summaries = summarize_focus_standard_observations(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewRatingError as error:
        print(f"Error: could not summarize observations: {error}")
        input("Press Enter to continue...")
        return
    summary = next(item for item in summaries if item.standard_id == standard_id)
    _print_rating_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Observation summary",
        standard_id=standard_id,
        current_rating=current_rating,
    )
    _print_focus_standard_observation_summary(summary)
    if summary.observation_count == 0:
        print("Warning: selected Focus Standard has no observations.")
    print()
    _print_rating_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Rating",
        standard_id=standard_id,
        current_rating=current_rating,
    )
    _print_rating_scale(assignment)
    rating = _prompt_rating_value(assignment)
    if rating is None:
        print("Overall rating entry canceled.")
        return
    _print_rating_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Rationale",
        standard_id=standard_id,
        current_rating=current_rating,
    )
    rationale = input("Rationale (optional): ").strip() or None
    _print_rating_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Feedback inclusion",
        standard_id=standard_id,
        current_rating=current_rating,
    )
    include_in_feedback = _prompt_yes_no_default_yes(
        "Include rating/rationale in feedback?"
    )
    _print_rating_entry_header(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        step="Save confirmation",
        standard_id=standard_id,
        current_rating=current_rating,
    )
    print("Save this overall Focus Standard rating?")
    print(f"Standard: {standard_id}")
    print(f"Rating: {rating}")
    print(f"Rationale: {rationale if rationale else 'none'}")
    print(f"Include in feedback: {_format_yes_no(include_in_feedback)}")
    print()
    print("1. Save rating")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Overall rating entry canceled.")
        return
    try:
        updated = set_overall_standard_rating(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            standard_id=standard_id,
            rating=rating,
            rationale=rationale,
            include_in_feedback=include_in_feedback,
        )
    except ReviewRatingError as error:
        print(f"Error: could not update overall rating: {error}")
        input("Press Enter to continue...")
        return
    print_updated_overall_standard_rating(updated)
    input("Press Enter to continue...")


def _menu_mark_overall_ratings_complete(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
) -> ReviewStageActionResult:
    record = _current_review_record(workspace_root, class_id, assignment_id, student_id)
    if record is not None and record["review_state"] == "returned_without_full_review":
        _print_overall_rating_warnings(record)
        return ReviewStageActionResult.NO_CHANGE
    focus_standard_ids = assignment["focus_standard_ids"]
    ratings = record.get("overall_standard_ratings", []) if record is not None else []
    rated = {
        rating.get("standard_id")
        for rating in ratings
        if isinstance(rating, dict) and rating.get("standard_id") in focus_standard_ids
    }
    missing = max(len(focus_standard_ids) - len(rated), 0)
    print(f"Focus Standards: {len(focus_standard_ids)}")
    print(f"Ratings recorded: {len(rated)}")
    print(f"Missing ratings: {missing}")
    if missing:
        print("Warning: some Focus Standards do not have overall ratings.")
    print()
    print("1. Mark overall ratings complete")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Overall ratings were not changed.")
        return ReviewStageActionResult.CANCELED
    try:
        completed = mark_overall_ratings_complete(
            workspace_root, class_id, assignment_id, student_id
        )
    except ReviewRatingError as error:
        print(f"Error: could not mark overall ratings complete: {error}")
        return ReviewStageActionResult.FAILED
    print_completed_overall_standard_ratings(completed)
    return ReviewStageActionResult.COMPLETED


def _prompt_focus_standard_with_rating_status(
    workspace_root: Path,
    focus_standard_ids: list[str],
    record: dict[str, Any] | None,
) -> str | None:
    ratings = record.get("overall_standard_ratings", []) if record is not None else []
    ratings_by_standard = {
        rating.get("standard_id"): rating
        for rating in ratings
        if isinstance(rating, dict)
    }
    print("Focus Standards:")
    for index, standard_id in enumerate(focus_standard_ids, start=1):
        current = ratings_by_standard.get(standard_id)
        suffix = "not rated"
        if current is not None:
            suffix = f"current rating: {current['rating']}"
        print(
            f"{index}. {_format_standard_display(workspace_root, standard_id)} "
            f"({suffix})"
        )
    print_navigation_options()
    print()
    selection = input("Select Focus Standard: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return None
    if selection.isdigit() and 1 <= int(selection) <= len(focus_standard_ids):
        return focus_standard_ids[int(selection) - 1]
    if selection in focus_standard_ids:
        return selection
    print("Invalid Focus Standard selection.")
    return None


def _prompt_focus_standard_with_feedback_status(
    workspace_root: Path,
    focus_standard_ids: list[str],
    record: dict[str, Any],
    *,
    title: str | None = None,
    student_id: str | None = None,
) -> str | None:
    if title is not None and student_id is not None:
        _print_feedback_action_header(title, student_id)
    ratings = {
        rating["standard_id"]: rating
        for rating in record["overall_standard_ratings"]
        if rating["standard_id"] in focus_standard_ids
    }
    feedback = {
        item["standard_id"]: item
        for item in record["feedback"]["standard_feedback"]
        if item["standard_id"] in focus_standard_ids
    }
    print("Focus Standards:")
    for index, standard_id in enumerate(focus_standard_ids, start=1):
        rating = ratings.get(standard_id)
        rating_status = f"rating {rating['rating']}" if rating else "no rating"
        feedback_record = feedback.get(standard_id)
        included_count = (
            sum(
                1
                for comment in feedback_record["comments"]
                if comment["include_in_feedback"]
            )
            if feedback_record
            else 0
        )
        feedback_status = (
            f"{included_count} included comment"
            if included_count == 1
            else f"{included_count} included comments"
        )
        if feedback_record is None:
            feedback_status = "no feedback yet"
        print(
            f"{index}. {_format_standard_display(workspace_root, standard_id)} "
            f"({rating_status}; {feedback_status})"
        )
    print_navigation_options()
    print()
    selection = input("Select Focus Standard: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return None
    if selection.isdigit() and 1 <= int(selection) <= len(focus_standard_ids):
        return focus_standard_ids[int(selection) - 1]
    if selection in focus_standard_ids:
        return selection
    print("Invalid Focus Standard selection.")
    return None


def _print_feedback_action_header(
    title: str,
    student_id: str,
    *,
    workspace_root: Path | None = None,
    standard_id: str | None = None,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header(title)
    print(f"Student: {student_id}")
    if workspace_root is not None and standard_id is not None:
        print(
            f"Focus Standard: {_format_standard_display(workspace_root, standard_id)}"
        )
    print()


def _feedback_record_for_standard(
    record: dict[str, Any],
    standard_id: str,
) -> dict[str, Any] | None:
    feedback = record.get("feedback", {})
    raw_standard_feedback = (
        feedback.get("standard_feedback") if isinstance(feedback, dict) else None
    )
    standard_feedback = (
        raw_standard_feedback if isinstance(raw_standard_feedback, list) else []
    )
    for item in standard_feedback:
        if isinstance(item, dict) and item.get("standard_id") == standard_id:
            return item
    return None


def _feedback_comment_counts(
    record: dict[str, Any],
    standard_id: str,
) -> tuple[int, int]:
    feedback = _feedback_record_for_standard(record, standard_id)
    comments = feedback.get("comments", []) if feedback is not None else []
    if not isinstance(comments, list):
        return 0, 0
    included = sum(
        1
        for comment in comments
        if isinstance(comment, dict) and comment.get("include_in_feedback") is True
    )
    return len(comments), included


def _print_feedback_comment_context(
    record: dict[str, Any],
    standard_id: str,
) -> None:
    rating = _overall_rating_for_standard(record, standard_id)
    if rating is None:
        print("Current rating: not recorded")
    else:
        print(f"Current rating: {rating['rating']}")
    total_comments, included_comments = _feedback_comment_counts(record, standard_id)
    print(f"Existing comments: {total_comments}")
    print(f"Included comments: {included_comments}")


def _print_current_rating_and_rationale(
    record: dict[str, Any], standard_id: str
) -> None:
    rating = next(
        (
            item
            for item in record["overall_standard_ratings"]
            if item["standard_id"] == standard_id
        ),
        None,
    )
    print()
    print(f"Selected Focus Standard: {standard_id}")
    if rating is None:
        print("Overall rating: not recorded")
        print(
            "Rating/rationale inclusion will have no effect until an overall "
            "rating exists."
        )
        return
    print(f"Overall rating: {rating['rating']}")
    print(f"Overall rationale: {rating['rationale'] or 'none'}")


def _feedback_candidate_observations(
    record: dict[str, Any], standard_id: str
) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    for unit in record["review_units"]:
        for observation in unit["standard_observations"]:
            if observation["standard_id"] != standard_id:
                continue
            if not observation["include_in_feedback"]:
                continue
            item = dict(observation)
            item["unit_id"] = unit["unit_id"]
            item["unit_label"] = unit["label"]
            observations.append(item)
    return observations


def _prompt_observation_id_selection(observations: list[dict[str, Any]]) -> list[str]:
    if not observations:
        return []
    raw = input(
        "Select observations to include by number, comma-separated (blank for none): "
    ).strip()
    if not raw:
        return []
    selected: list[str] = []
    for part in raw.split(","):
        text = part.strip()
        if not text.isdigit() or not (1 <= int(text) <= len(observations)):
            print(f"Ignoring invalid observation selection: {text}")
            continue
        observation_id = observations[int(text) - 1]["observation_id"]
        if observation_id not in selected:
            selected.append(observation_id)
    return selected


def _print_existing_standard_feedback_comments(
    record: dict[str, Any], standard_id: str
) -> None:
    feedback = next(
        (
            item
            for item in record["feedback"]["standard_feedback"]
            if item["standard_id"] == standard_id
        ),
        None,
    )
    if feedback is None or not feedback["comments"]:
        print("Existing feedback comments: none")
        return
    print("Existing feedback comments:")
    for comment in feedback["comments"]:
        print(
            f"- {comment['feedback_comment_id']}: "
            f"{_preview_text(comment['text'])} "
            f"(include: {_format_yes_no(comment['include_in_feedback'])})"
        )


def _prompt_reusable_comment_purpose() -> str:
    purposes = [
        ("praise", "identifies something the student is doing well"),
        ("next_step", "suggests what the student should do next"),
        ("clarification", "asks for clearer explanation or wording"),
        ("evidence", "addresses textual support, examples, or details"),
        ("reasoning", "addresses explanation, logic, or development"),
        ("organization", "addresses structure, sequence, or arrangement"),
        ("style", "addresses voice, tone, diction, or sentence craft"),
        ("conventions", "addresses grammar, mechanics, or formatting"),
        ("revision", "addresses broader revision work"),
        ("general", "use when no category fits"),
    ]
    purpose_names = [purpose for purpose, _description in purposes]
    print("Reusable comment purpose")
    print()
    print("Purpose is broad teacher-facing organization metadata.")
    print("It describes the feedback move, not the assignment genre.")
    print("Ratings and feedback comments remain explicit teacher choices.")
    print("It is not used for automatic scoring or automatic comment selection.")
    print('Use "general" when none of the categories fit.')
    print()
    print(
        "For creative or narrative writing, ideas such as character, dialogue, "
        "pacing, or imagery belong in optional teacher tags."
    )
    print()
    for index, (purpose, description) in enumerate(purposes, start=1):
        print(f"{index}. {purpose} - {description}")
    while True:
        selection = input("Select purpose (default general): ").strip()
        if not selection:
            return "general"
        if selection.isdigit() and 1 <= int(selection) <= len(purposes):
            return purposes[int(selection) - 1][0]
        if selection in purpose_names:
            return selection
        print(
            "Invalid purpose selection. Choose a listed number, type a listed "
            "purpose, or press Enter for general."
        )


def _prompt_reusable_comment_teacher_tags() -> list[str]:
    print()
    print("Optional teacher tags")
    print()
    print("Use tags for writing-type-specific organization.")
    print("Examples for creative writing: character, dialogue, pacing, imagery.")
    print("Leave blank for none.")
    raw_tags = input("Teacher tags, comma-separated: ").strip()
    if not raw_tags:
        return []
    return normalize_teacher_tags(
        [raw_tag for raw_tag in raw_tags.split(",") if raw_tag.strip()]
    )


def _prompt_reusable_comment_text(default_text: str) -> str | object:
    while True:
        print(
            "Privacy reminder: remove student-specific details before saving "
            "reusable Focus Standard comments."
        )
        print()
        print("Reusable comment text currently defaults to:")
        print(default_text)
        print()
        print("Use this text as the reusable comment?")
        print("1. Use as-is")
        print("2. Edit reusable text")
        print_navigation_options()
        print()
        selection = input("Select an option: ").strip()
        navigation = parse_navigation_choice(selection)
        if selection == "" or navigation is NavigationChoice.BACK:
            return _BACK
        if selection == "1":
            return default_text
        if selection == "2":
            revised_text = input(
                "Reusable comment text "
                "(press Enter to keep the current/default text):\n"
            ).strip()
            return revised_text or default_text
        print(f"Invalid selection. {navigation_hint()}")
        print()


def _current_overall_rating(record: dict[str, Any], standard_id: str) -> int | None:
    rating = next(
        (
            item
            for item in record["overall_standard_ratings"]
            if item["standard_id"] == standard_id
        ),
        None,
    )
    return rating["rating"] if rating is not None else None


def _print_returned_feedback_guard() -> None:
    print(
        "This submission was returned without full standards review. "
        "Change the minimum-requirements outcome before composing full feedback."
    )


def _preview_text(value: str, *, limit: int = 96) -> str:
    text = " ".join(value.split())
    if len(text) <= limit:
        return text
    return f"{text[: limit - 3].rstrip()}..."


def _print_focus_standard_observation_summary(
    summary: FocusStandardObservationSummary,
) -> None:
    current = "not recorded"
    if summary.current_rating is not None:
        current = str(summary.current_rating)
    print(f"Focus Standard: {summary.standard_id}")
    print(f"Current overall rating: {current}")
    if summary.current_include_in_feedback is not None:
        print(
            "Current include in feedback: "
            f"{_format_yes_no(summary.current_include_in_feedback)}"
        )
    if summary.current_rationale:
        print(f"Current rationale: {summary.current_rationale}")
    print(f"Review units: {summary.total_review_units}")
    print(f"Observations recorded: {summary.observation_count}")
    print(f"Applicable: {summary.applicable_count}")
    print(f"Not applicable: {summary.not_applicable_count}")
    print(f"Evidence present: {summary.evidence_present_count}")
    print(f"Evidence missing: {summary.evidence_missing_count}")
    print(f"Included for feedback: {summary.included_for_feedback_count}")
    print("Notes:")
    notes = [detail for detail in summary.details if detail.rationale]
    if not notes:
        print("- none")
        return
    for detail in notes:
        print(f"- {detail.unit_label}: {detail.rationale}")


def _print_rating_scale(assignment: dict[str, Any]) -> None:
    print(f"Rating scale: {assignment['rating_scale']['scale_id']}")
    for level in assignment["rating_scale"]["levels"]:
        print(f"- {level['value']}: {level['label']} - {level['description']}")


def _prompt_rating_value(assignment: dict[str, Any]) -> int | None:
    valid_values = {level["value"] for level in assignment["rating_scale"]["levels"]}
    response = input("Enter rating value: ").strip()
    if not response:
        return None
    try:
        value = int(response)
    except ValueError:
        return None
    return value if value in valid_values else None


def _menu_review_minimum_requirements(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    while True:
        _print_review_action_header(
            "Review Minimum Requirements", class_id, assignment_id, student_id
        )
        assignment = _load_assignment_for_review(
            workspace_root, class_id, assignment_id
        )
        if assignment is None:
            input("Press Enter to continue...")
            return
        requirements = _requirement_items_from_assignment(assignment)
        if not requirements:
            print("Minimum requirements: none configured.")
            print()
            print("No review record was changed.")
            input("Press Enter to continue...")
            return

        existing = _current_requirement_checks(
            workspace_root, class_id, assignment_id, student_id
        )
        outcome = _current_minimum_requirement_outcome(
            workspace_root, class_id, assignment_id, student_id
        )
        summary = _minimum_requirement_summary(requirements, existing)
        print("Minimum Requirements")
        print()
        _print_minimum_requirement_statuses(requirements, existing)
        print()
        _print_minimum_requirement_summary(summary, outcome)
        print()
        print("1. Record/update requirement check")
        print("2. Finalize minimum-requirements outcome")
        print("3. Export returned-work feedback")
        print_navigation_options()
        print()
        selection = input("Select an option: ").strip()
        navigation = parse_navigation_choice(selection)
        if selection == "" or navigation is NavigationChoice.BACK:
            return
        if selection == "1":
            _menu_record_requirement_checks(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                requirements,
            )
        elif selection == "2":
            result = _menu_finalize_minimum_requirement_outcome(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                assignment,
                requirements,
                existing,
            )
            if result is ReviewStageActionResult.COMPLETED:
                return
            input("Press Enter to continue...")
        elif selection == "3":
            _menu_export_student_feedback(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
            )
            input("Press Enter to continue...")
        else:
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")


def _menu_record_requirement_checks(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    requirements: list[dict[str, Any]],
) -> None:
    while True:
        existing = _current_requirement_checks(
            workspace_root, class_id, assignment_id, student_id
        )
        _print_review_action_header(
            "Record Requirement Check", class_id, assignment_id, student_id
        )
        print("Requirement Checks")
        print()
        for index, requirement in enumerate(requirements, start=1):
            print(
                f"{index}. {requirement['label']}: "
                f"{_requirement_status(existing.get(requirement['key']))}"
            )
        print_navigation_options()
        print()
        selection = input("Select requirement: ").strip()
        navigation = parse_navigation_choice(selection)
        if selection == "" or navigation is NavigationChoice.BACK:
            return
        if not selection.isdigit() or not (1 <= int(selection) <= len(requirements)):
            print(f"Invalid requirement selection. {navigation_hint()}")
            input("Press Enter to continue...")
            continue

        requirement = requirements[int(selection) - 1]
        result = _prompt_and_set_requirement_check(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            requirement,
            existing.get(requirement["key"]),
        )
        if result is not _BACK:
            input("Press Enter to continue...")


def _menu_finalize_minimum_requirement_outcome(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    assignment: dict[str, Any],
    requirements: list[dict[str, Any]],
    existing: dict[str, dict[str, Any]],
) -> ReviewStageActionResult:
    _print_review_action_header(
        "Finalize Minimum Requirements", class_id, assignment_id, student_id
    )
    _print_minimum_requirement_statuses(requirements, existing)
    print()
    summary = _minimum_requirement_summary(requirements, existing)
    _print_minimum_requirement_summary(
        summary,
        _current_minimum_requirement_outcome(
            workspace_root, class_id, assignment_id, student_id
        ),
    )
    print()
    if summary["unchecked"]:
        print(
            "Some configured requirements have not been checked. Missing checks "
            "will not be treated as unmet."
        )
        print()
    allow_return = _allow_return_without_full_review(assignment)
    labels = {
        "met": "Mark minimum requirements as met",
        "unmet_continue_review": (
            "Continue full standards review despite unmet requirements"
        ),
        "returned_without_full_review": "Return without full standards review",
    }
    available = available_minimum_requirement_outcomes(
        MinimumRequirementReviewSummary(**summary),
        allow_return_without_full_review=allow_return,
    )
    options = [(status, labels[status]) for status in available]
    if summary["unmet"] > 0 and not allow_return:
        print(
            "Assignment policy does not allow returning work without full "
            "standards review."
        )
        print()
    if not options:
        print("No final outcome is available yet. Record requirement checks first.")
        return ReviewStageActionResult.NO_CHANGE

    for index, (_status, label) in enumerate(options, start=1):
        print(f"{index}. {label}")
    print_navigation_options()
    print()
    selection = input("Select outcome: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        print("Minimum-requirements outcome was not changed.")
        return ReviewStageActionResult.CANCELED
    if not selection.isdigit() or not (1 <= int(selection) <= len(options)):
        print(f"Invalid outcome selection. {navigation_hint()}")
        return ReviewStageActionResult.CANCELED

    status, label = options[int(selection) - 1]
    _print_review_action_header(
        "Finalize Minimum Requirements", class_id, assignment_id, student_id
    )
    print(f"Selected outcome: {label}")
    print()
    teacher_note = None
    if status == "returned_without_full_review":
        teacher_note = input("Return note for student: ").strip()
    else:
        teacher_note = (
            input("Outcome note (leave blank if not applicable): ").strip() or None
        )
    try:
        updated = set_configured_minimum_requirement_outcome(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            status=status,
            teacher_note=teacher_note,
        )
    except (ReviewRequirementError, OSError) as error:
        print(f"Error: could not finalize minimum requirements: {error}")
        return ReviewStageActionResult.FAILED

    print()
    print("Finalized minimum-requirements outcome:")
    print(f"Status: {updated.status}")
    print(
        "Returned without full standards review: "
        f"{_format_yes_no(updated.returned_without_full_review)}"
    )
    print(f"Review state: {updated.review_state}")
    print(f"Review record: {updated.review_record_relative_path}")
    return ReviewStageActionResult.COMPLETED


def _prompt_and_set_requirement_check(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    requirement: dict[str, Any],
    current_check: dict[str, Any] | None,
) -> object | None:
    _print_review_action_header(
        "Record Requirement Check", class_id, assignment_id, student_id
    )
    print(requirement["question"])
    print()
    print(requirement["detail"])
    print(f"Current value: {_requirement_status(current_check)}")
    print()
    print("1. True / Yes / Met")
    print("2. False / No / Not met")
    print_navigation_options()
    print()
    selection = input("Select status: ").strip()
    navigation = parse_navigation_choice(selection)
    if selection == "" or navigation is NavigationChoice.BACK:
        return _BACK
    if selection == "1":
        met = True
    elif selection == "2":
        met = False
    else:
        print("Invalid status. Enter 1 for met or 2 for not met.")
        return None

    teacher_note = (
        input("Teacher note (leave blank if not applicable): ").strip() or None
    )
    try:
        result = set_configured_requirement_check(
            workspace_root,
            class_id,
            assignment_id,
            student_id,
            requirement_key=str(requirement["key"]),
            met=met,
            teacher_note=teacher_note,
        )
    except (ReviewRequirementError, OSError) as error:
        print(f"Error: could not record requirement check: {error}")
        return None

    print()
    print("Recorded requirement check:")
    updated = result.update
    print(f"Requirement: {updated.requirement_key}")
    print(f"Met: {_format_yes_no(updated.met)}")
    print(f"Action: {'created' if updated.was_created else 'updated'}")
    print(f"Review state: {updated.review_state}")
    print(f"Review record: {updated.review_record_relative_path}")
    return result


def _requirement_items_from_assignment(
    assignment: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        {
            "key": item.key,
            "label": item.label,
            "expected": item.expected,
            "question": item.question,
            "detail": item.detail,
        }
        for item in configured_requirements(assignment)
    ]


def _current_requirement_checks(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> dict[str, dict[str, Any]]:
    try:
        context = load_minimum_requirement_review_context(
            workspace_root, class_id, assignment_id, student_id
        )
    except (OSError, ReviewRequirementError):
        return {}
    return context.configured_checks


def _current_minimum_requirement_outcome(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> dict[str, Any] | None:
    try:
        context = load_minimum_requirement_review_context(
            workspace_root, class_id, assignment_id, student_id
        )
    except (OSError, ReviewRequirementError):
        return None
    if context.review is None:
        return None
    outcome = context.review.get("minimum_requirement_outcome")
    return outcome if isinstance(outcome, dict) else None


def _minimum_requirement_summary(
    requirements: list[dict[str, Any]],
    checks: dict[str, dict[str, Any]],
) -> dict[str, int]:
    configured = [
        ConfiguredRequirement(
            key=str(requirement["key"]),
            label=str(requirement["label"]),
            expected=requirement["expected"],
            question=str(requirement["question"]),
            detail=str(requirement["detail"]),
        )
        for requirement in requirements
    ]
    result = summarize_minimum_requirements(configured, list(checks.values()))
    return {
        "total": result.total,
        "checked": result.checked,
        "unchecked": result.unchecked,
        "met": result.met,
        "unmet": result.unmet,
    }


def _print_minimum_requirement_statuses(
    requirements: list[dict[str, Any]],
    checks: dict[str, dict[str, Any]],
) -> None:
    for index, requirement in enumerate(requirements, start=1):
        print(
            f"{index}. {requirement['label']}: "
            f"{_requirement_status(checks.get(requirement['key']))}"
        )


def _print_minimum_requirement_summary(
    summary: dict[str, int],
    outcome: dict[str, Any] | None,
) -> None:
    print(
        "Summary: "
        f"{summary['checked']}/{summary['total']} checked; "
        f"{summary['unchecked']} unchecked; "
        f"{summary['met']} met; "
        f"{summary['unmet']} unmet"
    )
    if outcome is None:
        print("Outcome status: not_checked")
        print("Returned without full standards review: no")
        return
    print(f"Outcome status: {outcome.get('status', 'not_checked')}")
    returned = outcome.get("returned_without_full_review") is True
    print(f"Returned without full standards review: {_format_yes_no(returned)}")
    if returned:
        print("Minimum-requirements outcome: returned without full standards review")
    if note := _non_empty(outcome.get("teacher_note")):
        print(f"Outcome teacher note: {note}")
    else:
        print("Outcome teacher note: none")


def _allow_return_without_full_review(assignment: dict[str, Any]) -> bool:
    return allows_return_without_full_review(assignment)


def _requirement_status(check: dict[str, Any] | None) -> str:
    if check is None:
        return "not checked"
    return "met" if check.get("met") is True else "not met"


def _menu_manage_submission_pages(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header(
        "Manage Submission Pages", class_id, assignment_id, student_id
    )
    print(
        "Excluded pages are preserved in the submission record but left out "
        "of active review."
    )
    print("Excluding a page does not delete the file.")
    print()
    status = _load_submission_status(workspace_root, class_id, assignment_id)
    student_status = _student_submission_status(status, student_id)
    if student_status is None or student_status.manifest_path is None:
        print("No assembled submission record was found for this student.")
        return

    _print_manageable_pages(student_status.pages)
    print_navigation_options()
    print()
    page_number = _prompt_page_number("Select page: ")
    selected_page = next(
        (page for page in student_status.pages if page.page_number == page_number),
        None,
    )
    if selected_page is None:
        print("Manage submission pages canceled.")
        return
    _print_review_action_header(
        "Submission Page Details", class_id, assignment_id, student_id
    )
    print(f"Page: {selected_page.page_number}")
    print(f"State: {_teacher_page_state_label(selected_page.page_state)}")
    print(f"Evidence records: {selected_page.evidence_count}")
    print(f"Selected evidence: {selected_page.selected_evidence_id or 'none'}")
    print(f"Evidence roles: {', '.join(selected_page.evidence_roles) or 'none'}")
    print(f"Evidence states: {', '.join(selected_page.evidence_states) or 'none'}")
    print()
    actions: tuple[tuple[str, str], ...] = (
        (("restore", "Restore page to active review"),)
        if selected_page.page_state == "excluded"
        else (("exclude", "Exclude page from active review"),)
    )
    if selected_page.page_state != "needs_rescan":
        actions += (("needs_rescan", "Mark page as needing rescan"),)
    for index, (_, label) in enumerate(actions, start=1):
        print(f"{index}. {label}")
    print_navigation_options()
    print()
    choice = input("Select an action: ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(actions):
        print("Page action canceled.")
        return
    _menu_change_submission_page(
        workspace_root,
        class_id,
        assignment_id,
        student_id,
        selected_page,
        action=actions[int(choice) - 1][0],
    )


def _print_manageable_pages(pages: tuple[PageStatusSummary, ...]) -> None:
    print("Pages:")
    for page in pages:
        state = _teacher_page_state_label(page.page_state)
        print(f"{page.page_number}. Page {page.page_number} — {state}")


def _teacher_page_state_label(page_state: str) -> str:
    labels = {
        "excluded": "excluded from active review",
        "needs_rescan": "needs rescan",
    }
    return labels.get(page_state, page_state)


def _menu_change_submission_page(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
    page: PageStatusSummary,
    *,
    action: str,
) -> None:
    titles = {
        "exclude": "Exclude Page From Review",
        "restore": "Restore Excluded Page",
        "needs_rescan": "Mark Page as Needing Rescan",
    }
    _print_review_action_header(titles[action], class_id, assignment_id, student_id)
    if action == "exclude":
        print("This keeps the evidence file but removes the page from active review.")
        print(
            "Use this for blank pages, wrong pages, accidental scans, or pages "
            "that should not be part of the active evidence review."
        )
    elif action == "restore":
        print("This returns an excluded page to active review.")
        print("It does not change teacher observations, ratings, or feedback.")
    else:
        print(
            "Use this when a page is missing, damaged, unreadable, incomplete, "
            "or the wrong page."
        )
    page_number = page.page_number

    confirm_labels = {
        "exclude": f"Exclude page {page_number} from active review?",
        "restore": f"Restore page {page_number} to active review?",
        "needs_rescan": f"Mark page {page_number} as needing rescan?",
    }
    _print_review_action_header(
        "Confirm Page Change", class_id, assignment_id, student_id
    )
    print(confirm_labels[action])
    print("The evidence record and underlying file will be preserved.")
    print()
    print("1. Save page change")
    print_navigation_options()
    print()
    if not _prompt_confirm_review_action():
        print("Page action canceled. No file was changed.")
        return

    try:
        if action == "exclude":
            result = exclude_submission_page(
                workspace_root, class_id, assignment_id, student_id, page_number
            )
        elif action == "restore":
            result = restore_excluded_submission_page(
                workspace_root, class_id, assignment_id, student_id, page_number
            )
        else:
            result = mark_submission_page_needs_rescan(
                workspace_root, class_id, assignment_id, student_id, page_number
            )
    except SubmissionPageManagementError as error:
        print(f"Error: page change was not saved: {error}")
        return

    _print_review_action_header(
        "Page Change Result", class_id, assignment_id, student_id
    )
    print("Page change saved.")
    print(f"Page: {result.page_number}")
    print(f"State: {_teacher_page_state_label(result.page_state)}")
    print(f"Evidence records preserved: {result.evidence_count}")
    print("Teacher observations, ratings, notes, and feedback were not changed.")


def _prompt_page_number(prompt: str) -> int | None:
    selection = input(prompt).strip()
    if selection == "" or selection.casefold() == "b":
        return None
    try:
        page_number = int(selection)
    except ValueError:
        return None
    return page_number if page_number > 0 else None


def _prompt_review_target(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> dict[str, Any] | object:
    while True:
        _print_review_action_header(
            "Review Target", class_id, assignment_id, student_id
        )
        print("Where does this apply?")
        print()
        print("1. Whole submission")
        print("2. Specific paragraph(s)")
        print("3. Specific page")
        print("4. Specific page and paragraph(s)")
        print("5. Skip location")
        print_navigation_options()
        print()
        selection = input("Select target: ").strip()
        navigation = parse_navigation_choice(selection)
        if selection == "" or navigation is NavigationChoice.BACK:
            return _BACK
        if selection == "1":
            return {"location_type": "whole_submission", "location_value": None}
        if selection == "2":
            paragraphs = _prompt_paragraph_numbers()
            if paragraphs is _BACK:
                return _BACK
            return {"location_type": "paragraph", "location_value": paragraphs}
        if selection == "3":
            page_number = _prompt_page_number("Page number: ")
            if page_number is None:
                return _BACK
            return {"page_number": page_number}
        if selection == "4":
            page_number = _prompt_page_number("Page number: ")
            if page_number is None:
                return _BACK
            paragraphs = _prompt_paragraph_numbers()
            if paragraphs is _BACK:
                return _BACK
            return {
                "page_number": page_number,
                "location_type": "paragraph",
                "location_value": paragraphs,
            }
        if selection == "5":
            return {}

        print(f"Invalid selection. {navigation_hint()}")


def _prompt_paragraph_numbers() -> int | list[int] | object:
    print()
    print("Paragraph number(s):")
    print("Examples: 2, 2-4, 2,4,6")
    while True:
        raw = input("Paragraph number(s): ").strip()
        if raw == "" or raw.casefold() == "b":
            return _BACK
        try:
            return parse_paragraph_selection(raw)
        except ReviewTargetError as error:
            print(f"Invalid paragraph target: {error}")


def _format_prompt_target(target: dict[str, Any]) -> str:
    item: dict[str, Any] = {}
    if "page_number" in target:
        item["page_number"] = target["page_number"]
    if "evidence_id" in target:
        item["evidence_id"] = target["evidence_id"]
    if "location_type" in target:
        item["location"] = {
            "type": target["location_type"],
            "value": target.get("location_value"),
        }
    return format_review_target(item)


def _prompt_overwrite_export() -> bool | object:
    response = input("Overwrite existing export if present? (y/N): ").strip().lower()
    if response in {"", "n", "no"}:
        return False
    if response in {"y", "yes"}:
        return True
    print("Export canceled. Please enter y or n.")
    return _CANCEL


def _menu_export_student_feedback(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    student_id: str,
) -> None:
    _print_review_action_header(
        "Export Student Feedback", class_id, assignment_id, student_id
    )
    print("This creates a student feedback export from the current review record.")
    print("It does not rescore work or generate AI feedback.")
    print()
    record = _current_review_record(
        workspace_root, class_id, assignment_id, student_id
    )
    if record is not None:
        status = review_progress_status(record)
        print(f"Current review state: {status.review_state_label}")
        if status.is_returned_without_full_review:
            print("This will export returned-work feedback.")
        elif not status.feedback_composed:
            print("Warning: feedback is not marked composed yet.")
        print()
    print("1. Export PDF feedback")
    print("2. Export Markdown feedback")
    print("3. Export both PDF and Markdown")
    print_navigation_options()
    print()
    export_choice = input("Select an option: ").strip()
    navigation = parse_navigation_choice(export_choice)
    if navigation is NavigationChoice.BACK:
        return
    if export_choice not in {"1", "2", "3"}:
        print("Export canceled.")
        return

    try:
        status_document = student_review_status_to_dict(
            build_student_review_status(
                workspace_root, class_id, assignment_id, student_id
            )
        )
    except (StudentReviewStatusError, OSError) as error:
        print(f"Error: could not load feedback export status: {error}")
        return
    review_section = cast(dict[str, Any], status_document["review"])
    export_section = cast(dict[str, Any], review_section["exports"])
    export_keys = {
        "1": ("feedback_pdf",),
        "2": ("feedback_markdown",),
        "3": ("feedback_pdf", "feedback_markdown"),
    }[export_choice]
    selected_exports = [
        cast(dict[str, Any], export_section[key]) for key in export_keys
    ]
    _print_review_action_header(
        "Export Student Feedback", class_id, assignment_id, student_id
    )
    print(f"Export type: {_student_feedback_export_choice_label(export_choice)}")
    print("Output files:")
    for export in selected_exports:
        print(f"- {Path(str(export['path'])).name}")
    overwrite: bool
    existing_exports = [
        export for export in selected_exports if export["file_present"] is True
    ]
    if existing_exports:
        print()
        print("A feedback export already exists.")
        print("Existing output files:")
        for export in existing_exports:
            print(f"- {export['path']}")
        print()
        print("1. Keep existing export and cancel")
        print("2. Overwrite existing export")
        print_navigation_options()
        print()
        selection = input("Select an option: ").strip()
        navigation = parse_navigation_choice(selection)
        if navigation is NavigationChoice.BACK:
            print("Export canceled.")
            return
        if selection == "2":
            overwrite = True
        else:
            print("Export canceled.")
            return
    else:
        overwrite = False

    try:
        if export_choice == "1":
            exported_pdf = export_student_feedback_pdf(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                overwrite=overwrite,
            )
            print_exported_feedback_pdf(exported_pdf, include_context=False)
        elif export_choice == "2":
            exported = export_student_feedback(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                overwrite=overwrite,
            )
            print_exported_feedback(exported, include_context=False)
        else:
            exported_pdf = export_student_feedback_pdf(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
                overwrite=overwrite,
                include_markdown_companion=True,
            )
            print_exported_feedback_pdf(exported_pdf, include_context=False)
    except (FeedbackExportError, OSError) as error:
        print(f"Error: could not export student feedback: {error}")
        return


def _student_feedback_export_choice_label(selection: str) -> str:
    labels = {
        "1": "PDF feedback",
        "2": "Markdown feedback",
        "3": "PDF and Markdown feedback",
    }
    return labels.get(selection, "unknown")



def _menu_export_reporting_packet(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    print(
        "This generates the three CSV reports, Assignment Review PDF, and "
        "Assignment Results JSON from one reporting snapshot."
    )
    print()
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_assignment_reporting_packet(
            workspace_root,
            class_id,
            assignment_id,
            overwrite=overwrite,
        )
    except (AssignmentReportingPacketError, OSError) as error:
        print(f"Error: could not generate reporting packet: {error}")
        completed = getattr(error, "completed_relative_paths", ())
        if completed:
            print("Derived outputs completed before the failure:")
            for path in completed:
                print(f"- {path}")
        return

    print("Generated assignment reporting packet:")
    for path in exported.relative_paths:
        print(f"- {path}")


def _menu_export_assignment_review_report(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_assignment_review_report(
            workspace_root,
            class_id,
            assignment_id,
            overwrite=overwrite,
        )
    except (AssignmentReviewReportExportError, OSError) as error:
        print(f"Error: could not export assignment review PDF: {error}")
        return
    print("Exported Assignment Review PDF:")
    print(f"File: {exported.report_relative_path}")


def _menu_export_assignment_results_manifest(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_assignment_results_manifest(
            workspace_root,
            class_id,
            assignment_id,
            overwrite=overwrite,
        )
    except (AssignmentResultsManifestExportError, OSError) as error:
        print(f"Error: could not export assignment results JSON: {error}")
        return
    print("Exported Assignment Results JSON:")
    print(f"File: {exported.manifest_relative_path}")


def _menu_export_class_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_class_review_summary(
            workspace_root,
            class_id,
            assignment_id,
            overwrite=overwrite,
        )
    except (ClassSummaryExportError, OSError) as error:
        print(f"Error: could not export class review summary: {error}")
        return
    print_exported_class_summary(exported)


def _menu_export_standards_summary(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_standards_summary(
            workspace_root,
            class_id,
            assignment_id,
            overwrite=overwrite,
        )
    except (StandardsSummaryExportError, OSError) as error:
        print(f"Error: could not export standards summary: {error}")
        return
    print_exported_standards_summary(exported)


def _menu_export_student_performance_summary(
    workspace_root: Path, class_id: str, assignment_id: str
) -> None:
    overwrite = _prompt_overwrite_export()
    if overwrite is _CANCEL:
        return
    assert isinstance(overwrite, bool)
    try:
        exported = export_student_performance_summary(
            workspace_root, class_id, assignment_id, overwrite=overwrite
        )
    except (StudentPerformanceSummaryExportError, OSError) as error:
        print(f"Error: could not export student performance summary: {error}")
        return
    print_exported_student_performance_summary(exported)


def _launch_assignment_review_actions(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> int:
    from quillan.menu import clear_screen, print_menu_header

    notes_notice: str | None = None
    while True:
        clear_screen()
        print_menu_header("Assignment Review Actions")
        if notes_notice is not None:
            print(notes_notice)
            print()
            notes_notice = None
        print_active_context(workspace_root, class_id, assignment_id)

        dashboard = _load_review_dashboard(
            workspace_root,
            class_id,
            assignment_id,
        )
        if dashboard is None:
            input("Press Enter to continue...")
            return 1
        completion, completion_error = (
            _load_class_review_completion_from_dashboard(
                workspace_root,
                dashboard,
            )
        )

        _print_compact_assignment_dashboard(
            dashboard,
            completion,
            completion_error=completion_error,
        )
        print()

        print("1. Select student/submission")
        print("2. View submission status")
        print("3. Review scan problems")
        print("4. Export reports")
        print("Technical Details (local):")
        print("5. View full diagnostic dashboard")
        print("6. Refresh")
        print("7. Review class progress")
        print("8. Review resubmissions / rescans")
        print("S. Share Results with Meridian")
        print("F. Batch Feedback Export")
        print("G. Prepare Feedback for Printing / Sharing")
        if interactive_notes_session():
            print(":notes. Notes & Tasks")
        print_navigation_options()
        print()

        choice = input("Select an option: ").strip()
        visit = handle_scoped_notes_choice(choice, workspace_root, class_id, assignment_id)
        if visit is not None:
            notes_notice = visit.message
            continue
        navigation = parse_navigation_choice(choice)
        print()

        if choice == "" or navigation is NavigationChoice.BACK:
            return 0
        elif choice == "1":
            student_id = _prompt_student_id(
                workspace_root, class_id, assignment_id, dashboard
            )
            if student_id is not None:
                _launch_selected_student_review(
                    workspace_root,
                    class_id,
                    assignment_id,
                    student_id,
                )
        elif choice == "2":
            clear_screen()
            print_menu_header("Assignment Submission Status")
            print_active_context(workspace_root, class_id, assignment_id)
            status = _load_submission_status(
                workspace_root, class_id, assignment_id
            )
            if status is not None:
                from quillan.cli_app.output import print_assignment_submission_status

                print_assignment_submission_status(status, workspace_root)
            input("Press Enter to continue...")
        elif choice == "3":
            from quillan.scan_review_menu import launch_scan_review_resolution_menu

            launch_scan_review_resolution_menu(
                workspace_root, class_id, assignment_id
            )
        elif choice == "4":
            _menu_export_assignment_reports(
                workspace_root, class_id, assignment_id
            )
        elif choice == "5":
            _show_full_assignment_diagnostic_dashboard(
                workspace_root,
                dashboard,
            )
        elif choice == "6":
            continue
        elif choice == "7":
            _menu_class_review_progress(
                workspace_root,
                class_id,
                assignment_id,
            )
        elif choice == "8":
            _launch_resubmission_inbox(
                workspace_root,
                class_id,
                assignment_id,
            )
        elif choice.casefold() == "s":
            from quillan.share_results_menu import (
                launch_share_results_with_meridian_menu,
            )

            launch_share_results_with_meridian_menu(
                workspace_root,
                class_id,
                assignment_id,
            )
        elif choice.casefold() == "f":
            _menu_batch_feedback_export(workspace_root, class_id, assignment_id)
        elif choice.casefold() == "g":
            _menu_feedback_assembly(workspace_root, class_id, assignment_id)
        else:
            print("Invalid selection. Please choose a listed action.")
            input("Press Enter to continue...")


def _launch_resubmission_inbox(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    """Run the fresh-per-redraw assignment resubmission workflow."""
    from quillan.menu import clear_screen, print_menu_header

    while True:
        clear_screen()
        print_menu_header("Resubmission / Rescan Review")
        try:
            inbox = build_assignment_resubmission_inbox(
                workspace_root, class_id, assignment_id
            )
        except (ResubmissionInboxError, OSError, ValueError) as error:
            print(f"Error: could not build resubmission inbox: {error}")
            input("Press Enter to continue...")
            return
        rendered = format_assignment_resubmission_inbox(inbox).splitlines()
        print("\n".join(rendered[2:]))
        print()
        print("R. Refresh")
        if any(item.assembly_state == "awaiting_assembly" for item in inbox.items):
            print("A. Assemble pending routed evidence")
        print_navigation_options()
        print()
        choice = input("Select an item or action: ").strip()
        navigation = parse_navigation_choice(choice, allow_all=False)
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice.casefold() == "r":
            continue
        if choice.casefold() == "a" and any(
            item.assembly_state == "awaiting_assembly" for item in inbox.items
        ):
            _assemble_pending_resubmission_evidence(
                workspace_root, class_id, assignment_id
            )
            continue
        if not choice.isdigit() or not 1 <= int(choice) <= len(inbox.items):
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")
            continue
        _review_resubmission_item(
            workspace_root,
            class_id,
            assignment_id,
            inbox,
            inbox.items[int(choice) - 1],
        )


def _assemble_pending_resubmission_evidence(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    confirmation = input(
        "Assemble pending routed evidence for this assignment? (y/yes): "
    ).strip()
    parse_navigation_choice(confirmation)
    if confirmation.casefold() not in {"y", "yes"}:
        print("Assembly canceled; no files were written.")
        input("Press Enter to continue...")
        return
    try:
        result = assemble_assignment_submissions(
            workspace_root, class_id, assignment_id
        )
    except (OSError, ValueError) as error:
        print(f"Error: could not assemble pending evidence: {error}")
    else:
        print_assignment_submission_assembly(result, workspace_root)
    input("Press Enter to continue...")


def _review_resubmission_item(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    inbox: AssignmentResubmissionInbox,
    item: ResubmissionInboxItem,
) -> None:
    """Rebuild canonical state before every resubmission detail redraw."""
    del inbox
    candidate_id = (
        None if item.candidate_evidence is None else item.candidate_evidence.evidence_id
    )
    item_key = (
        item.student_id,
        item.page_number,
        candidate_id,
        item.attention_code,
        item.assembly_state,
    )
    while True:
        try:
            current_inbox = build_assignment_resubmission_inbox(
                workspace_root, class_id, assignment_id
            )
        except (ResubmissionInboxError, OSError, ValueError) as error:
            print(f"Error: could not refresh resubmission detail: {error}")
            input("Press Enter to continue...")
            return
        current_item = next(
            (
                candidate
                for candidate in current_inbox.items
                if (
                    candidate.student_id,
                    candidate.page_number,
                    None
                    if candidate.candidate_evidence is None
                    else candidate.candidate_evidence.evidence_id,
                    candidate.attention_code,
                    candidate.assembly_state,
                )
                == item_key
            ),
            None,
        )
        if current_item is None:
            return
        if not _review_resubmission_item_prompt(
            workspace_root,
            class_id,
            assignment_id,
            current_inbox,
            current_item,
        ):
            return


def _review_resubmission_item_prompt(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    inbox: AssignmentResubmissionInbox,
    item: ResubmissionInboxItem,
) -> bool:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Review Resubmitted Evidence")
    identity = (
        item.display_name
        if item.display_name == item.student_id
        else f"{item.display_name} ({item.student_id})"
    )
    print(f"Student: {identity}")
    print(
        "Page: unknown" if item.page_number is None else f"Page: {item.page_number}"
    )
    print()
    if item.attention_code is not None:
        print("Status: attention required")
        print(f"Reason: {item.attention_code.replace('_', ' ')}")
        print("No evidence resolution is available until this condition is fixed.")
        input("Press Enter to continue...")
        return False
    if item.assembly_state == "awaiting_assembly":
        assert item.candidate_evidence is not None
        print("Status: awaiting assembly")
        print(f"Scanned: {item.candidate_evidence.created_at}")
        print("Use A from the inbox to explicitly assemble pending routed evidence.")
        input("Press Enter to continue...")
        return False
    assert item.page_number is not None
    assert item.candidate_evidence is not None
    print("Current selected evidence")
    if item.selected_evidence is None:
        print("Status: no current selection")
    else:
        print(f"Scanned: {item.selected_evidence.created_at}")
        print("Status: selected")
    print()
    print("New candidate evidence")
    print(f"Scanned: {item.candidate_evidence.created_at}")
    print("Status: active candidate")
    relationship = {
        "new_after_feedback": "arrived after feedback export",
        "new_after_review_activity": "arrived after recorded review activity",
        "additional_scanned_evidence": "additional scanned evidence",
    }.get(item.temporal_classification, item.temporal_classification)
    print(f"Relationship: {relationship}")
    print()
    if item.selected_evidence is not None:
        print("1. Open current selected evidence")
    print("2. Open new candidate evidence")
    print("3. Use new scan as selected evidence")
    if item.selected_evidence is not None:
        print("4. Keep current evidence and dismiss new candidate")
    print("5. Open this student's review")
    print_navigation_options()
    print()
    choice = input("Select an option: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return False
    if choice == "1" and item.selected_evidence is not None:
        _open_exact_resubmission_evidence(
            workspace_root,
            class_id,
            assignment_id,
            item,
            item.selected_evidence.evidence_id,
        )
        return True
    if choice == "2":
        _open_exact_resubmission_evidence(
            workspace_root,
            class_id,
            assignment_id,
            item,
            item.candidate_evidence.evidence_id,
        )
        return True
    if choice == "3" or (choice == "4" and item.selected_evidence is not None):
        action = "use the new scan" if choice == "3" else "dismiss the new candidate"
        confirmation = input(f"Confirm: {action}? (y/yes): ").strip()
        parse_navigation_choice(confirmation)
        if confirmation.casefold() not in {"y", "yes"}:
            print("Evidence decision canceled; no files were written.")
            input("Press Enter to continue...")
            return False
        try:
            if choice == "3":
                select_submission_evidence_candidate(
                    workspace_root,
                    class_id,
                    assignment_id,
                    item.student_id,
                    item.page_number,
                    item.candidate_evidence.evidence_id,
                )
                print("The new scan is now selected; prior evidence remains retained.")
            else:
                dismiss_submission_evidence_candidate(
                    workspace_root,
                    class_id,
                    assignment_id,
                    item.student_id,
                    item.page_number,
                    item.candidate_evidence.evidence_id,
                )
                print("The candidate was dismissed; its evidence remains retained.")
        except SubmissionEvidenceResolutionError as error:
            print(f"Error: evidence decision was not saved: {error}")
        input("Press Enter to continue...")
        return False
    if choice == "5":
        _launch_selected_student_review(
            workspace_root,
            class_id,
            assignment_id,
            item.student_id,
        )
        return False
    print(f"Invalid selection. {navigation_hint()}")
    input("Press Enter to continue...")
    return True


def _open_exact_resubmission_evidence(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    item: ResubmissionInboxItem,
    evidence_id: str,
) -> None:
    assert item.page_number is not None
    try:
        opened = open_exact_verified_submission_evidence(
            workspace_root,
            class_id,
            assignment_id,
            item.student_id,
            page_number=item.page_number,
            evidence_id=evidence_id,
        )
    except SubmissionReviewOpeningError as error:
        print(f"Error: could not open evidence: {error}")
    else:
        print_opened_submission_review(opened)
    input("Press Enter to continue...")


def _menu_batch_feedback_export(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    """Guide one explicit assignment-level batch preview and execution."""
    _print_assignment_action_header("Batch Feedback Export", class_id, assignment_id)
    print("Choose the exact batch scope.")
    print("1. All export-capable completed reviews")
    print("2. Select roster students")
    print_navigation_options()
    print()
    scope_choice = input("Select scope: ").strip()
    navigation = parse_navigation_choice(scope_choice)
    if scope_choice == "" or navigation is NavigationChoice.BACK:
        return
    scope: BatchScope
    student_ids: tuple[str, ...] = ()
    if scope_choice == "1":
        scope = "completed"
    elif scope_choice == "2":
        scope = "selected"
        queue = _load_review_work_queue(workspace_root, class_id, assignment_id)
        if queue is None:
            input("Press Enter to continue...")
            return
        selected = _prompt_batch_feedback_student_ids(queue)
        if selected is None:
            return
        student_ids = selected
    else:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return

    feedback_format = _prompt_batch_feedback_format(class_id, assignment_id)
    if feedback_format is None:
        return
    overwrite_policy = _prompt_batch_feedback_overwrite_policy(
        class_id, assignment_id
    )
    if overwrite_policy is None:
        return

    try:
        plan = build_batch_feedback_export_plan(
            workspace_root,
            class_id,
            assignment_id,
            scope=scope,
            student_ids=student_ids,
            feedback_format=feedback_format,
            overwrite_policy=overwrite_policy,
        )
    except (BatchFeedbackExportError, OSError, ValueError) as error:
        print(f"Error: could not plan batch feedback export: {error}")
        input("Press Enter to continue...")
        return

    _print_assignment_action_header(
        "Batch Feedback Export Preview", class_id, assignment_id
    )
    print_batch_feedback_export_plan(plan)
    if plan.writable_count == 0:
        print()
        print("No authorized batch writes are planned.")
        input("Press Enter to continue...")
        return
    print()
    confirmation = input("Execute this batch? (y/yes): ").strip()
    confirmation_navigation = parse_navigation_choice(confirmation)
    if confirmation_navigation is NavigationChoice.BACK:
        print("Batch feedback export canceled; no batch write was started.")
        return
    if confirmation.casefold() not in {"y", "yes"}:
        print("Batch feedback export canceled; no batch write was started.")
        return

    try:
        result = execute_batch_feedback_export(workspace_root, plan)
    except BatchFeedbackExportError as error:
        print(f"Error: could not start batch feedback export: {error}")
        input("Press Enter to continue...")
        return
    _print_assignment_action_header(
        "Batch Feedback Export Result", class_id, assignment_id
    )
    print_batch_feedback_export_result(result)
    input("Press Enter to continue...")


def _prompt_batch_feedback_student_ids(
    queue: AssignmentReviewWorkQueue,
) -> tuple[str, ...] | None:
    """Collect an exact roster-only multi-selection without name matching."""
    while True:
        print()
        print("Roster students:")
        for index, item in enumerate(queue.items, start=1):
            identity = (
                f"{item.display_name} ({item.student_id})"
                if item.display_name != item.student_id
                else item.student_id
            )
            print(f"{index}. {identity} — {CATEGORY_LABELS[item.category]}")
        print_navigation_options()
        print()
        raw = input(
            "Select students by comma-separated number or exact student ID: "
        ).strip()
        navigation = parse_navigation_choice(raw)
        if raw == "" or navigation is NavigationChoice.BACK:
            return None
        selected: list[str] = []
        invalid: list[str] = []
        by_id = {item.student_id: item.student_id for item in queue.items}
        for part in raw.split(","):
            token = part.strip()
            if token.isdigit() and 1 <= int(token) <= len(queue.items):
                student_id = queue.items[int(token) - 1].student_id
            elif token in by_id:
                student_id = token
            else:
                invalid.append(token)
                continue
            if student_id in selected:
                invalid.append(token)
                continue
            selected.append(student_id)
        if invalid:
            print(
                "Invalid or duplicate roster selection: " + ", ".join(invalid)
            )
            continue
        if not selected:
            print("Select at least one roster student.")
            continue
        return tuple(selected)


def _prompt_batch_feedback_format(
    class_id: str, assignment_id: str
) -> FeedbackFormat | None:
    _print_assignment_action_header(
        "Batch Feedback Export Format", class_id, assignment_id
    )
    print("1. PDF")
    print("2. Markdown")
    print("3. PDF + Markdown")
    print_navigation_options()
    print()
    choice = input("Select format: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return None
    formats: dict[str, FeedbackFormat] = {
        "1": "pdf",
        "2": "markdown",
        "3": "both",
    }
    if choice not in formats:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return None
    return formats[choice]


def _prompt_batch_feedback_overwrite_policy(
    class_id: str, assignment_id: str
) -> OverwritePolicy | None:
    _print_assignment_action_header(
        "Batch Feedback Export Overwrite Policy", class_id, assignment_id
    )
    print("1. None — create missing output only; replace nothing")
    print("2. Stale — replace stale requested output sets")
    print("3. All — replace any existing requested output set")
    print_navigation_options()
    print()
    choice = input("Select overwrite policy: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return None
    policies: dict[str, OverwritePolicy] = {
        "1": "none",
        "2": "stale",
        "3": "all",
    }
    if choice not in policies:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return None
    return policies[choice]


def _menu_feedback_assembly(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    """Preview and explicitly assemble current canonical feedback PDFs."""
    _print_assignment_action_header(
        "Prepare Feedback for Printing / Sharing", class_id, assignment_id
    )
    print("1. Whole class")
    print("2. Select roster students")
    print_navigation_options()
    print()
    choice = input("Select scope: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return
    scope: AssemblyScope
    student_ids: tuple[str, ...] = ()
    if choice == "1":
        scope = "whole_class"
    elif choice == "2":
        scope = "selected"
        queue = _load_review_work_queue(workspace_root, class_id, assignment_id)
        if queue is None:
            input("Press Enter to continue...")
            return
        selection = _prompt_batch_feedback_student_ids(queue)
        if selection is None:
            return
        student_ids = selection
    else:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return

    output = _prompt_feedback_assembly_output(class_id, assignment_id)
    if output is None:
        return
    duplex_safe = False
    if output in {"print", "both"}:
        answer = input(
            "Keep each student's feedback on a separate physical sheet "
            "when duplex printing? (y/N): "
        ).strip()
        if parse_navigation_choice(answer) is NavigationChoice.BACK:
            return
        duplex_safe = answer.casefold() in {"y", "yes"}

    try:
        plan = build_feedback_assembly_plan(
            workspace_root,
            class_id,
            assignment_id,
            scope=scope,
            output=output,
            duplex_safe=duplex_safe,
            student_ids=student_ids,
        )
    except (BatchFeedbackAssemblyError, OSError, ValueError) as error:
        print(f"Error: could not plan feedback batch assembly: {error}")
        input("Press Enter to continue...")
        return

    _print_assignment_action_header(
        "Feedback Batch Assembly Preview", class_id, assignment_id
    )
    print_feedback_assembly_plan(plan)
    if plan.included_count == 0:
        print()
        print(
            "No current feedback PDFs are ready. Use Batch Feedback Export for "
            "missing or stale students."
        )
        input("Press Enter to continue...")
        return
    print()
    confirmation = input("Assemble these feedback artifacts? (y/yes): ").strip()
    if confirmation.casefold() not in {"y", "yes"}:
        print("Feedback batch assembly canceled; no files were written.")
        return

    try:
        result = execute_feedback_assembly(workspace_root, plan)
    except BatchFeedbackAssemblyError as error:
        print(f"Error: could not assemble feedback batch: {error}")
        input("Press Enter to continue...")
        return
    _print_assignment_action_header(
        "Feedback Batch Assembly Result", class_id, assignment_id
    )
    print_feedback_assembly_result(result)
    _prompt_open_feedback_assembly(workspace_root, result)


def _prompt_feedback_assembly_output(
    class_id: str,
    assignment_id: str,
) -> AssemblyOutput | None:
    _print_assignment_action_header(
        "Feedback Distribution Output", class_id, assignment_id
    )
    print("1. Print packet")
    print("2. Sharing bundle")
    print("3. Both")
    print_navigation_options()
    print()
    choice = input("Select output: ").strip()
    if choice == "" or parse_navigation_choice(choice) is NavigationChoice.BACK:
        return None
    outputs: dict[str, AssemblyOutput] = {
        "1": "print",
        "2": "bundle",
        "3": "both",
    }
    if choice not in outputs:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return None
    return outputs[choice]


def _prompt_open_feedback_assembly(
    workspace_root: Path,
    result: FeedbackAssemblyResult,
) -> None:
    primary = (
        result.print_packet_relative_path
        or result.sharing_bundle_relative_path
    )
    if primary is None:
        return
    label = "print packet" if result.print_packet_relative_path else "sharing bundle"
    print()
    print(f"1. Open {label}")
    print("2. Open output folder")
    print_navigation_options()
    choice = input("Select an option: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return
    try:
        if choice == "1":
            opened = open_generated_output_file(workspace_root, primary)
            print(f"Opened {label}: {opened.relative_path}")
        elif choice == "2":
            opened = open_generated_output_folder(workspace_root, primary)
            print(f"Opened output folder: {opened.relative_path}")
        else:
            print(f"Invalid selection. {navigation_hint()}")
    except GeneratedOutputOpeningError as error:
        print(f"Error: could not open generated output: {error}")


def _menu_class_review_progress(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    """Show focused roster completion, filtering, and exact-student drill-down."""
    from quillan.menu import clear_screen, print_menu_header

    current_filter = ClassReviewCompletionFilter("all")
    while True:
        dashboard = _load_review_dashboard(
            workspace_root,
            class_id,
            assignment_id,
        )
        if dashboard is None:
            input("Press Enter to continue...")
            return
        completion, completion_error = (
            _load_class_review_completion_from_dashboard(
                workspace_root,
                dashboard,
            )
        )

        clear_screen()
        print_menu_header("Class Review Progress")
        print_active_context(workspace_root, class_id, assignment_id)

        if completion is None:
            print("Review completion: unavailable")
            if completion_error:
                print(f"Reason: {completion_error}")
            print(
                "Canonical roster-backed progress could not be derived safely. "
                "Use the full diagnostic dashboard for assignment-local details."
            )
            print()
            print("D. Full diagnostic dashboard")
            print("R. Refresh")
            print_navigation_options()
            print()
            choice = input("Select an option: ").strip()
            navigation = parse_navigation_choice(choice)
            if choice == "" or navigation is NavigationChoice.BACK:
                return
            if choice.casefold() == "d":
                _show_full_assignment_diagnostic_dashboard(
                    workspace_root,
                    dashboard,
                )
                continue
            if choice.casefold() == "r":
                continue
            print(f"Invalid selection. {navigation_hint()}")
            input("Press Enter to continue...")
            continue

        filtered = filter_class_review_completion_items(
            completion,
            current_filter,
        )
        _print_class_review_completion_summary(completion)
        print()
        _print_class_review_export_summary(completion)
        print()
        print(f"Filter: {_class_review_filter_label(current_filter)}")
        print(f"Showing: {len(filtered)} of {completion.roster_count}")
        print()
        print("Students:")
        if not filtered:
            print("- No roster students match this filter.")
        for index, item in enumerate(filtered, start=1):
            print(f"{index}. {_class_review_completion_item_label(item)}")
        if completion.unrostered_student_ids:
            print()
            print(
                "Unrostered diagnostic records excluded: "
                f"{len(completion.unrostered_student_ids)}"
            )
        if completion.warnings:
            print(f"Progress warnings: {len(completion.warnings)}")

        print()
        print("F. Filter")
        print("D. Full diagnostic dashboard")
        print("R. Refresh")
        print_navigation_options()
        print()

        choice = input("Select an option or student: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice.casefold() == "f":
            selected_filter = _prompt_class_review_completion_filter(
                workspace_root,
                class_id,
                assignment_id,
            )
            if selected_filter is not None:
                current_filter = selected_filter
            continue
        if choice.casefold() == "d":
            _show_full_assignment_diagnostic_dashboard(
                workspace_root,
                dashboard,
            )
            continue
        if choice.casefold() == "r":
            continue

        student_id: str | None = None
        if choice.isdigit() and 1 <= int(choice) <= len(filtered):
            student_id = filtered[int(choice) - 1].student_id
        else:
            exact_match = next(
                (item for item in filtered if item.student_id == choice),
                None,
            )
            if exact_match is not None:
                student_id = exact_match.student_id
        if student_id is not None:
            _launch_selected_student_review(
                workspace_root,
                class_id,
                assignment_id,
                student_id,
            )
            continue

        print(
            "Invalid selection. Choose a displayed student, Filter, "
            "Diagnostics, Refresh, or navigation option."
        )
        input("Press Enter to continue...")


def _prompt_class_review_completion_filter(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> ClassReviewCompletionFilter | None:
    from quillan.menu import clear_screen, print_menu_header

    while True:
        clear_screen()
        print_menu_header("Class Review Progress Filter")
        print_active_context(workspace_root, class_id, assignment_id)
        print("1. All students")
        print("2. Needs work")
        print("3. Complete")
        print("4. By review-work stage")
        print("5. By PDF export state")
        print("6. By Markdown export state")
        print_navigation_options()
        print()

        choice = input("Select filter: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return None
        if choice == "1":
            return ClassReviewCompletionFilter("all")
        if choice == "2":
            return ClassReviewCompletionFilter("needs_work")
        if choice == "3":
            return ClassReviewCompletionFilter("category", "complete")
        if choice == "4":
            return _prompt_class_review_category_filter(
                workspace_root,
                class_id,
                assignment_id,
            )
        if choice == "5":
            return _prompt_class_review_export_filter(
                workspace_root,
                class_id,
                assignment_id,
                kind="pdf",
            )
        if choice == "6":
            return _prompt_class_review_export_filter(
                workspace_root,
                class_id,
                assignment_id,
                kind="markdown",
            )
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")


def _prompt_class_review_category_filter(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> ClassReviewCompletionFilter | None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Class Review Progress — Review Stage")
    print_active_context(workspace_root, class_id, assignment_id)
    for index, category in enumerate(WORK_QUEUE_CATEGORIES, start=1):
        print(f"{index}. {CATEGORY_LABELS[category].capitalize()}")
    print_navigation_options()
    print()
    choice = input("Select review-work stage: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return None
    if choice.isdigit() and 1 <= int(choice) <= len(WORK_QUEUE_CATEGORIES):
        return ClassReviewCompletionFilter(
            "category",
            WORK_QUEUE_CATEGORIES[int(choice) - 1],
        )
    if choice in WORK_QUEUE_CATEGORIES:
        return ClassReviewCompletionFilter("category", choice)
    print(f"Invalid selection. {navigation_hint()}")
    input("Press Enter to continue...")
    return None


def _prompt_class_review_export_filter(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
    *,
    kind: str,
) -> ClassReviewCompletionFilter | None:
    from quillan.menu import clear_screen, print_menu_header

    label = "PDF" if kind == "pdf" else "Markdown"
    clear_screen()
    print_menu_header(f"Class Review Progress — {label} Export State")
    print_active_context(workspace_root, class_id, assignment_id)
    print("Only export-capable reviews are considered by export-state filters.")
    print()
    print("1. Current")
    print("2. Stale")
    print("3. Missing")
    print("4. Unknown")
    print_navigation_options()
    print()
    choice = input("Select export state: ").strip()
    navigation = parse_navigation_choice(choice)
    if choice == "" or navigation is NavigationChoice.BACK:
        return None
    states = {
        "1": "present",
        "2": "stale",
        "3": "missing",
        "4": "unknown",
    }
    if choice not in states:
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")
        return None
    return ClassReviewCompletionFilter(kind, states[choice])


def _class_review_filter_label(
    filter_spec: ClassReviewCompletionFilter,
) -> str:
    if filter_spec.kind == "all":
        return "All students"
    if filter_spec.kind == "needs_work":
        return "Needs work"
    if filter_spec.kind == "category":
        assert filter_spec.value is not None
        return CATEGORY_LABELS[filter_spec.value].capitalize()
    assert filter_spec.value is not None
    prefix = "PDF" if filter_spec.kind == "pdf" else "Markdown"
    return f"{prefix} {_class_review_export_status_label(filter_spec.value)}"


def _class_review_export_status_label(status: str) -> str:
    return "current" if status == "present" else status


def _class_review_completion_item_label(
    item: ClassReviewCompletionItem,
) -> str:
    identity = (
        f"{item.display_name} ({item.student_id})"
        if item.display_name != item.student_id
        else item.student_id
    )
    label = f"{identity} — {CATEGORY_LABELS[item.category]}"
    if item.export_capable:
        return (
            f"{label} — "
            f"PDF {_class_review_export_status_label(item.feedback_pdf_status)}; "
            "Markdown "
            f"{_class_review_export_status_label(item.feedback_markdown_status)}"
        )
    if item.category == "attention_required":
        return f"{label} — {item.reason_code.replace('_', ' ')}"
    return label


def _print_class_review_completion_summary(
    completion: ClassReviewCompletionView,
) -> None:
    print(f"Complete: {completion.complete_count} / {completion.roster_count}")
    print(f"Needs work: {completion.needs_work_count}")
    print(f"Export-capable reviews: {completion.export_capable_count}")
    print(f"Export pending: {completion.export_pending_count}")
    print(f"Attention required: {completion.attention_count}")


def _print_class_review_export_summary(
    completion: ClassReviewCompletionView,
) -> None:
    print("Export-capable feedback:")
    print(
        "PDF: "
        + "; ".join(
            f"{_class_review_export_status_label(state)}={count}"
            for state, count in completion.feedback_pdf_counts
        )
    )
    print(
        "Markdown: "
        + "; ".join(
            f"{_class_review_export_status_label(state)}={count}"
            for state, count in completion.feedback_markdown_counts
        )
    )


def _show_full_assignment_diagnostic_dashboard(
    workspace_root: Path,
    dashboard: AssignmentReviewDashboard,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Full Assignment Diagnostic Dashboard")
    print("Local diagnostics may include student identifiers and workspace paths.")
    print("Do not share without redaction.")
    print()
    print_active_context(
        workspace_root,
        dashboard.class_id,
        dashboard.assignment_id,
    )
    print(
        format_assignment_review_dashboard(
            dashboard,
            show_unused_duplicate_files=False,
        )
    )
    input("Press Enter to continue...")


def _menu_review_work_queue(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    from quillan.menu import clear_screen, print_menu_header

    while True:
        clear_screen()
        print_menu_header("Review Work Queue")
        print_active_context(workspace_root, class_id, assignment_id)

        queue = _load_review_work_queue(workspace_root, class_id, assignment_id)
        if queue is not None:
            print(f"Complete: {queue.complete_count} / {queue.roster_count}")
            print(f"Needs work: {queue.needs_work_count}")
            print()
            print("Students:")
            if not queue.items:
                print("- none")
            for index, item in enumerate(queue.items, start=1):
                identity = (
                    f"{item.display_name} ({item.student_id})"
                    if item.display_name != item.student_id
                    else item.student_id
                )
                print(
                    f"{index}. {identity} — {CATEGORY_LABELS[item.category]} "
                    f"[{item.reason_code}]"
                )
            if queue.unrostered_student_ids:
                print()
                print(
                    "Unrostered diagnostic records excluded: "
                    f"{len(queue.unrostered_student_ids)}"
                )
            if queue.warnings:
                print(f"Queue warnings: {len(queue.warnings)}")

        print()
        print("R. Refresh")
        print_navigation_options()
        print()
        choice = input("Select an option: ").strip()
        navigation = parse_navigation_choice(choice)
        if choice == "" or navigation is NavigationChoice.BACK:
            return
        if choice.casefold() == "r":
            continue
        print(f"Invalid selection. {navigation_hint()}")
        input("Press Enter to continue...")


def _print_compact_assignment_dashboard(
    dashboard: AssignmentReviewDashboard,
    completion: ClassReviewCompletionView | None = None,
    *,
    completion_error: str | None = None,
) -> None:
    routed = dict(dashboard.routed_counts)
    pages = dict(dashboard.page_counts)
    scan_review = dict(dashboard.scan_review_counts)
    page_problem_count = sum(
        pages.get(state, 0)
        for state in ("missing", "duplicate", "needs_rescan", "present_unselected")
    )
    # The assignment dashboard's caller already displays the active context.
    if completion is None:
        print(f"Students discovered: {len(dashboard.students)}")
        print("Review completion: unavailable")
        if completion_error:
            print("Use Review class progress or full diagnostics for details.")
    else:
        print(f"Students: {completion.roster_count}")
        print(f"Complete: {completion.complete_count} / {completion.roster_count}")
        print(f"Needs work: {completion.needs_work_count}")
        print(f"Export pending: {completion.export_pending_count}")
        print(f"Attention required: {completion.attention_count}")
    print(f"Assembly needed: {routed['students_needing_assembly']}")
    print(f"Page problems: {page_problem_count}")
    if dashboard.scan_review_available:
        print(f"Outstanding scan-recovery attention: {scan_review['attention_items']}")
    else:
        print("Scan-recovery attention: unavailable or incomplete")
    print(f"Warnings: {len(dashboard.warnings)}")


def _menu_export_assignment_reports(
    workspace_root: Path,
    class_id: str,
    assignment_id: str,
) -> None:
    from quillan.menu import clear_screen, print_menu_header
    from quillan.menu_navigation import NavigationChoice, parse_navigation_choice

    invalid_selection = False
    while True:
        clear_screen()
        print_menu_header("Assignment Reports")
        print_active_context(workspace_root, class_id, assignment_id)
        if invalid_selection:
            print("Invalid selection. Please choose a listed report or B, M, or Q.")
            print()
            invalid_selection = False
        print("1. Generate reporting packet")
        print("2. Comprehensive Class Summary")
        print("3. Focus Standard Summary")
        print("4. Student Performance Summary")
        print("5. Assignment Review PDF")
        print("6. Assignment Results JSON")
        print_navigation_options()
        print()
        choice = input("Select report: ").strip()
        if choice == "" or parse_navigation_choice(choice) is NavigationChoice.BACK:
            return
        if choice not in {"1", "2", "3", "4", "5", "6"}:
            invalid_selection = True
            continue
        clear_screen()
        if choice == "1":
            print_menu_header("Generate Reporting Packet")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_reporting_packet(workspace_root, class_id, assignment_id)
        elif choice == "2":
            print_menu_header("Export Comprehensive Class Summary")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_class_summary(workspace_root, class_id, assignment_id)
        elif choice == "3":
            print_menu_header("Export Focus Standard Summary")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_standards_summary(workspace_root, class_id, assignment_id)
        elif choice == "4":
            print_menu_header("Export Student Performance Summary")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_student_performance_summary(
                workspace_root, class_id, assignment_id
            )
        elif choice == "5":
            print_menu_header("Export Assignment Review PDF")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_assignment_review_report(
                workspace_root, class_id, assignment_id
            )
        elif choice == "6":
            print_menu_header("Export Assignment Results JSON")
            print_active_context(workspace_root, class_id, assignment_id)
            _menu_export_assignment_results_manifest(
                workspace_root, class_id, assignment_id
            )
        print()
        input("Press Enter to return to reports...")
