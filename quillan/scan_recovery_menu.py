"""Teacher-confirmed recovery using the reconciled evidence inventory.

The displayed snapshot is read-only. Before an attempted write, compare a
fresh inventory item, then delegate to the reauthorizing recovery pipeline.
Core routing history is never rewritten by recovery.
"""

from __future__ import annotations

import json
from pathlib import Path

from quillan.notes_handoff import (
    handle_scoped_notes_choice,
    interactive_notes_session,
)
from quillan.scan_recovery_completion import (
    CompletedScanRecovery,
    ScanRecoveryExecutionError,
    execute_prepared_scan_recovery,
)
from quillan.scan_recovery_inventory import (
    RecoveryInventory,
    RecoveryInventoryItem,
    discover_scan_recovery_inventory,
)
from quillan.scan_recovery_preflight import (
    PreparedScanRecovery,
    ScanRecoveryPreflightError,
    prepare_scan_review_recovery,
)


def _in_scope(
    item: RecoveryInventoryItem,
    class_id: str | None,
    assignment_id: str | None,
    *,
    unscoped_only: bool,
) -> bool:
    if unscoped_only:
        return item.class_id is None or item.assignment_id is None
    if class_id is None:
        return True
    return (item.class_id, item.assignment_id) == (class_id, assignment_id)


def _state_label(item: RecoveryInventoryItem) -> str:
    labels = {
        "route_selection_required": "Choose registered route",
        "evidence_missing": "Recorded route; evidence missing",
        "assembly_pending": "Evidence saved; assembly pending",
        "selection_needed": "Evidence selection needed (not recovery)",
        "teacher_action_needed": "Evidence-management action needed (not recovery)",
        "ambiguous": "Conflicting associations; investigate",
        "blocked": "Verification blocked; investigate",
        "deferred": "Deferred Core decision",
        "ready_for_review": "Recovered; ready for review",
        "resolved_non_route": "Closed by Core decision",
    }
    return labels[item.state]


def core_problem_label(category: str) -> str:
    """Fixed, teacher-facing labels; never render an untrusted failure message."""
    return {
        "source_missing": "Source file missing",
        "source_unreadable": "Source file unreadable",
        "source_type_unsupported": "Unsupported source file type",
        "source_retention_failed": "Source retention failed",
        "payload_missing": "No QR payload was found.",
        "payload_unreadable": "QR payload unreadable",
        "payload_invalid": "Invalid QR payload",
        "payload_schema_unsupported": "Unsupported QR format",
        "payload_too_large": "QR payload too large",
        "identifier_invalid": "Invalid record identifier",
        "module_unsupported": "Unsupported application",
        "module_profile_incompatible": "Incompatible application profile",
        "class_unknown": "Class not found",
        "work_unknown": "Assignment not found",
        "route_unknown": "Registered route not found",
        "route_inactive": "Registered route inactive",
        "route_ambiguous": "Multiple possible routes",
        "route_mismatch": "Teacher routing decision required.",
        "route_registration_invalid": "Invalid route registration",
        "target_unknown": "Target not found",
        "target_incompatible": "Incompatible target",
        "page_conflict": "Page conflict",
        "processing_error": "Scan processing failed",
        "evidence_write_failed": "Evidence could not be saved",
    }.get(category, "Scan routing problem needs review")


def _describe(item: RecoveryInventoryItem) -> str:
    failure = item.failure
    physical = (
        "page unknown"
        if failure.source_page_number is None
        else f"physical page {failure.source_page_number}"
    )
    return (
        f"{failure.source_filename}; {physical}; "
        f"{core_problem_label(failure.failure_category)}; {_state_label(item)}"
    )


def _show_item_details(item: RecoveryInventoryItem) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Scan Recovery Details")
    print(_describe(item))
    print(f"Core decision: {item.failure.display_status}")
    if item.route_locator is not None:
        print(f"Class: {item.route_locator.class_id}")
        print(f"Assignment: {item.route_locator.work_id}")
    if item.student_id is not None:
        print(f"Student: {item.student_id}; logical page: {item.logical_page}")
    if item.reason is not None:
        print(item.reason)
    if item.state in {"selection_needed", "teacher_action_needed"}:
        print("Return to assignment review and Open Evidence for this student/page.")
        print("Use evidence management to inspect or select the existing evidence.")
    elif item.recovery_required:
        print("Use Recover Retained Scan Pages to complete this recovery.")
    elif item.state == "deferred":
        print("Review the deferred decision in Core routing review before proceeding.")
    elif item.state in {"blocked", "ambiguous"}:
        print("Inspect the original failure and evidence; do not repeat recovery blindly.")
    print("No recovery has been attempted.")
    print("T. Technical Details (local diagnostic information)")
    while input("Press Enter to return...").strip().casefold() == "t":
        clear_screen()
        print_menu_header("Technical Details")
        print("Local diagnostic identifiers; do not share without redaction.")
        print(f"Failure ID: {item.failure.failure_id}")
        print(f"Category: {item.failure.failure_category}")
        if item.observation_id is not None:
            print(f"Evidence ID: {item.observation_id}")


def _show_history(items: tuple[RecoveryInventoryItem, ...]) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Completed and Closed Scan Records")
    print("Read-only history; no recovery actions are offered here.")
    for item in items:
        print(_describe(item))
    if not items:
        print("No verified completed or closed records in this scope.")
    input("Press Enter to return...")


def launch_scan_recovery_menu(
    workspace_root: Path,
    class_id: str | None = None,
    assignment_id: str | None = None,
    *,
    unscoped_only: bool = False,
) -> int:
    """List outstanding recovery work separately from completed history."""
    from quillan.menu import clear_screen, print_menu_header
    from quillan.menu_navigation import NavigationChoice, parse_navigation_choice

    if (class_id is None) != (assignment_id is None):
        raise ValueError("Class and assignment must be supplied together.")
    if unscoped_only and class_id is not None:
        raise ValueError("Unscoped selection cannot specify a class or assignment.")
    inventory: RecoveryInventory | None = None
    notes_notice: str | None = None
    while True:
        clear_screen()
        print_menu_header("Recover Retained Scan Pages")
        if notes_notice is not None:
            print(notes_notice)
            print()
            notes_notice = None
        if class_id is not None:
            print(f"Class: {class_id}; Assignment: {assignment_id}")
        print("Core 'resolved' means a routing decision, not recovered evidence.")
        if inventory is None:
            print("Checking retained pages and current evidence...", flush=True)
            try:
                inventory = discover_scan_recovery_inventory(workspace_root)
            except (OSError, TypeError, ValueError, RuntimeError) as error:
                print(f"Could not load recoverable scan records: {error}")
                input("Press Enter to return...")
                return 1
        scoped = tuple(
            item for item in inventory.items
            if _in_scope(item, class_id, assignment_id, unscoped_only=unscoped_only)
        )
        recovery = tuple(item for item in scoped if item.recovery_required)
        attention = tuple(
            item for item in scoped if item.actionable and not item.recovery_required
        )
        history = tuple(item for item in scoped if not item.actionable)
        choices = recovery + attention
        print()
        print(f"Pages needing recovery: {len(recovery)}")
        for index, item in enumerate(recovery, start=1):
            print(f"{index}. {_describe(item)}")
        print()
        print(f"Other outstanding attention: {len(attention)}")
        for index, item in enumerate(attention, start=len(recovery) + 1):
            print(f"{index}. {_describe(item)}")
        if not choices and inventory.complete:
            print("No eligible retained Core scan-review pages need attention.")
        if not inventory.complete:
            print("Discovery incomplete; absence of an item is not an all-clear.")
        if inventory.warnings:
            print(f"Review discovery reported {len(inventory.warnings)} warning(s).")
        print()
        print(f"V. View completed and closed records ({len(history)})")
        print("R. Refresh recovery inventory")
        if interactive_notes_session():
            print(":notes. Notes & Tasks")
        print("B. Back")
        print()
        choice = input("Select a recovery or attention item: ").strip()
        visit = handle_scoped_notes_choice(choice, workspace_root, class_id, assignment_id)
        if visit is not None:
            notes_notice = visit.message
            inventory = None
            continue
        if not choice or parse_navigation_choice(choice) is NavigationChoice.BACK:
            return 0
        if choice.casefold() == "v":
            _show_history(history)
            continue
        if choice.casefold() == "r":
            inventory = None
            continue
        if not choice.isdecimal() or not 1 <= int(choice) <= len(choices):
            print("Invalid selection.")
            input("Press Enter to continue...")
            continue
        selected = choices[int(choice) - 1]
        if not selected.recovery_required:
            _show_item_details(selected)
            continue
        if _attempt_recovery(workspace_root, selected):
            # Even a failed attempt may have persisted an observation.
            inventory = None


def _attempt_recovery(workspace_root: Path, item: RecoveryInventoryItem) -> bool:
    """Return whether the displayed inventory must be refreshed."""
    from quillan.menu import clear_screen, print_menu_header
    from quillan.scan_review_menu import _prompt_route_option

    if not item.recovery_required:
        return False
    recorded = item.association == "recorded_route"
    locator, target = item.route_locator, item.target
    if item.state == "route_selection_required":
        route = _prompt_route_option(workspace_root, item.failure)
        if route is None:
            return False
        locator, target = route.locator, route.target
    try:
        if recorded:
            prepared = prepare_scan_review_recovery(
                workspace_root, item.failure.failure_id, use_recorded_route=True
            )
            if prepared.historical_resolution_id != item.resolution_id:
                raise ScanRecoveryPreflightError("The recorded route decision changed.")
        else:
            if locator is None or target is None:
                raise ScanRecoveryPreflightError("No verified exact route is available.")
            prepared = prepare_scan_review_recovery(
                workspace_root, item.failure.failure_id,
                route_locator=locator, target=target,
            )
    except ScanRecoveryPreflightError as error:
        clear_screen()
        print_menu_header("Scan Recovery Preflight Failed")
        print(f"No evidence was recovered: {error}")
        input("Press Enter to return...")
        return True
    if not _confirm_recovery(
        prepared, recorded_state=item.state if item.association != "none" else None
    ):
        return False

    # A cached menu row is not permission to write. Reconcile again after
    # confirmation, including newly observed competing routes/evidence.
    print("Rechecking current recovery state...", flush=True)
    try:
        current = discover_scan_recovery_inventory(workspace_root)
        matches = tuple(
            candidate for candidate in current.items
            if candidate.failure.failure_id == item.failure.failure_id
        )
        if not current.complete or matches != (item,):
            raise ScanRecoveryPreflightError(
                "Recovery state changed or is incomplete. Refresh and inspect the page."
            )
    except (OSError, TypeError, ValueError, RuntimeError) as error:
        clear_screen()
        print_menu_header("Scan Recovery Changed")
        print(str(error))
        print("No recovery has been attempted.")
        input("Press Enter to return...")
        return True
    try:
        result = execute_prepared_scan_recovery(workspace_root, prepared)
    except ScanRecoveryExecutionError as error:
        _show_execution_failure(error)
        return True
    _show_completion(result)
    return True


def _confirm_recovery(
    prepared: PreparedScanRecovery,
    *,
    recorded_state: str | None = None,
) -> bool:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Confirm Retained Scan Recovery")
    print(f"Failure ID: {prepared.failure_id}")
    print(f"Original file: {prepared.source_filename}")
    print(
        f"Original physical page: {prepared.source_page_number} "
        f"of {prepared.source_page_count}"
    )
    print(f"Class: {prepared.class_id}; Assignment: {prepared.assignment_id}")
    print(f"Student: {prepared.student_id}")
    print(f"Target logical page: {prepared.logical_page} of {prepared.total_pages}")
    print(f"Registered route: {prepared.route_locator.route_id}")
    print(f"Immutable page ID: {prepared.page_id}")
    if prepared.historical_resolution_id is not None:
        print(f"Recorded decision: {prepared.historical_resolution_id}")
    if recorded_state is not None:
        print(f"Previously verified evidence: {recorded_state}")
    print("This will write verified evidence/submission records if needed.")
    print("Existing teacher selections and Core decisions will not be overwritten.")
    print("B. Back")
    print()
    return input("Recover this exact retained page? [y/N]: ").strip().casefold() in {
        "y", "yes"
    }


def _show_execution_failure(error: ScanRecoveryExecutionError) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Scan Recovery Incomplete")
    stage_label = {
        "preflight": "Verification before recovery",
        "dispatch": "Routing retained page",
        "persistence": "Saving recovered evidence",
        "assembly": "Submission assembly",
    }[error.stage]
    print(f"Failed stage: {stage_label}")
    if error.verified_observation_id is not None:
        print("A durable observation was verified before the failure.")
        print("Evidence may already be saved; refresh and inspect before retrying.")
    else:
        print("No complete recovered observation was verified by this attempt.")
        print("Partial writes are possible; refresh and inspect before retrying.")
    print("Core resolution status alone does not establish recovery.")
    print("T. Technical Details (local diagnostic information)")
    while input("Press Enter to return...").strip().casefold() == "t":
        clear_screen()
        print_menu_header("Technical Details")
        print("Local diagnostics may contain student identifiers and paths.")
        print("Do not share without redaction.")
        print(f"Failed stage: {error.stage}")
        print(json.dumps(str(error), ensure_ascii=True))
        if error.failure_id is not None:
            print(f"Failure ID: {error.failure_id}")
        if error.verified_observation_id is not None:
            print(f"Verified durable observation: {error.verified_observation_id}")


def _show_completion(result: CompletedScanRecovery) -> None:
    from quillan.menu import clear_screen, print_menu_header

    clear_screen()
    print_menu_header("Scan Recovery Result")
    observation = {"created": "New observation saved", "existing": "Existing observation verified"}
    assembly = {"created": "Submission created", "updated": "Submission updated",
                "unchanged": "Existing submission verified"}
    states = {
        "ready_for_review": "Recovered; ready for review",
        "selection_needed": "Evidence selection needed",
        "teacher_action_needed": "Evidence-management action needed",
    }
    print(f"Observation: {observation[result.observation_status]}")
    print(f"Submission assembly: {assembly[result.submission_status]}")
    print(f"Verified page state: {states[result.completion_state]}")
    if result.completion_state == "ready_for_review":
        print("The recovered page is selected and available in Open Evidence.")
    elif result.completion_state == "selection_needed":
        print("The recovered page is a candidate; select it in evidence review.")
    else:
        print("A teacher-controlled page state still requires a separate decision.")
    print("The Core routing resolution history was not changed.")
    print("T. Technical Details (local diagnostic information)")
    while input("Press Enter to return...").strip().casefold() == "t":
        clear_screen()
        print_menu_header("Technical Details")
        print("Local diagnostic identifiers; do not share without redaction.")
        print(f"Failure ID: {result.failure_id}")
        print(f"Verified evidence ID: {result.evidence_id}")
        print(f"Observation: {result.observation_status}")
        print(f"Submission assembly: {result.submission_status}")
        print(f"Verified page state: {result.completion_state}")


__all__ = ["launch_scan_recovery_menu"]
