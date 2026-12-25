"""Independent J3 negative cases and J7-style readback for #426 B1.

Only invoke from the authenticated controller with an exact JourneyScope.
Negative cases use separate fresh marked clones and the existing installed
#419 boundary fixture; they are not the native positive 21-page journey.
"""

from __future__ import annotations

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
from typing import Any
from unittest.mock import patch


def require(condition: object, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def negative(scope: Any, case: str, helper_path: Path) -> dict[str, Any]:
    scope.check()
    root = scope.workspace
    require(
        dict(scope.inventory(root)) == {}, "Negative case requires fresh marked clone"
    )
    require(case in {"ambiguous", "historical", "integrity"}, "Unknown negative case")
    from pds_core.scan_failure_metadata import (
        load_routing_failure_metadata,
        routing_failure_metadata_from_dict,
        routing_failure_metadata_to_dict,
        write_routing_failure_metadata,
    )
    from quillan.scan_recovery_completion import (
        ScanRecoveryExecutionError,
        recover_scan_review_page,
    )
    from quillan.scan_recovery_historical import (
        HistoricalScanRecoveryError,
        replay_historical_scan_recovery,
    )
    from quillan.scan_recovery_inventory import discover_scan_recovery_inventory
    from quillan.scan_review_resolution import resolve_scan_review_item

    helper = runpy.run_path(str(helper_path))
    failure = helper["FAILURE_ID"]
    locator, target, retained = helper["_fixture"](
        root, prepared_root=True, source_directory=scope.profile
    )
    scope.digest(retained)

    def snapshot() -> dict[str, str]:
        scope.check()
        return dict(scope.inventory(root))

    def states(expected: dict[str, str]) -> None:
        before = snapshot()
        inventory = discover_scan_recovery_inventory(root)
        require(inventory.complete, "Incomplete negative-case inventory")
        require(
            {r.failure.failure_id: r.state for r in inventory.items} == expected,
            "Negative-case state mismatch",
        )
        require(snapshot() == before, "Inventory mutated negative clone")

    def recover() -> Any:
        scope.check()
        return recover_scan_review_page(
            root, failure, route_locator=locator, target=target
        )

    states({failure: "route_selection_required"})
    if case == "ambiguous":
        result = recover()
        require(result.reviewable, "Initial recovery not reviewable")
        data = routing_failure_metadata_to_dict(
            load_routing_failure_metadata(root, failure)
        )
        second = "failure_20260711T120001000000Z_b1b2c3d4e5f6"
        data["failure_id"] = second
        write_routing_failure_metadata(root, routing_failure_metadata_from_dict(data))
        states({failure: "ambiguous", second: "ambiguous"})
        before = snapshot()
        inventory = discover_scan_recovery_inventory(root)
        require(
            all(r.actionable and not r.recovery_required for r in inventory.items),
            "Ambiguous occurrences incorrectly offered for recovery",
        )
        require(snapshot() == before, "Ambiguity discovery changed evidence")
        # No explicit teacher route is supplied; inference is not authorization.
        try:
            recover_scan_review_page(root, failure)
        except ScanRecoveryExecutionError as error:
            require(error.stage == "preflight", "Unexpected refusal stage")
        else:
            raise RuntimeError("Ambiguous automatic recovery falsely succeeded")
        require(snapshot() == before, "Ambiguous no-route refusal changed bytes")
        return {
            "case": case,
            "duplicate_physical_identity": True,
            "actionable": 2,
            "automatic_inference_refused": True,
            "refusal_bytes_unchanged": True,
        }

    if case == "historical":
        decision = resolve_scan_review_item(
            root, failure, action="route_selected", route_locator=locator, target=target
        )
        states({failure: "evidence_missing"})
        before = snapshot()
        try:
            replay_historical_scan_recovery(
                root, failure, expected_resolution_id="res_stale"
            )
        except HistoricalScanRecoveryError:
            pass
        else:
            raise RuntimeError("Stale decision accepted")
        require(snapshot() == before, "Stale decision changed bytes")
        result = replay_historical_scan_recovery(
            root, failure, expected_resolution_id=decision.resolution_id
        )
        require(
            result.reviewable and result.historical_route_reused,
            "Exact decision replay failed",
        )
        states({failure: "ready_for_review"})
        after = snapshot()
        retry = replay_historical_scan_recovery(
            root, failure, expected_resolution_id=decision.resolution_id
        )
        require(
            retry.evidence_id == result.evidence_id and snapshot() == after,
            "Historical retry not idempotent",
        )
        resolve_scan_review_item(root, failure, action="deferred")
        before = snapshot()
        try:
            replay_historical_scan_recovery(
                root, failure, expected_resolution_id=decision.resolution_id
            )
        except HistoricalScanRecoveryError:
            pass
        else:
            raise RuntimeError("Superseded decision accepted")
        require(snapshot() == before, "Superseded decision changed bytes")
        states({failure: "deferred"})
        return {
            "case": case,
            "stale_refused": True,
            "exact_replay": True,
            "retry_idempotent": True,
            "superseded_refused": True,
        }

    # Injection at the assembly boundary only; native observation persistence
    # and real retry remain untouched. This is not an OS-crash simulation.
    def interrupt(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("synthetic assembly interruption")

    with patch(
        "quillan.scan_recovery_completion.assemble_persisted_scan_recovery",
        side_effect=interrupt,
    ):
        try:
            recover()
        except ScanRecoveryExecutionError as error:
            require(
                error.stage == "assembly" and error.verified_observation_id,
                "Expected verified persisted observation",
            )
            evidence = error.verified_observation_id
        else:
            raise RuntimeError("Interrupted assembly falsely completed")
    require(
        not tuple(root.rglob("submission.json")), "Interrupted submission was published"
    )
    states({failure: "assembly_pending"})
    result = recover()
    require(
        result.evidence_id == evidence
        and result.observation_status == "existing"
        and result.submission_status == "created",
        "Interruption retry identity changed",
    )
    states({failure: "ready_for_review"})
    damaged = result.persisted.persisted.evidence_path
    scope.digest(damaged)
    damaged.write_bytes(b"fictional deliberately damaged evidence")
    before = snapshot()
    states({failure: "blocked"})
    try:
        recover()
    except ScanRecoveryExecutionError as error:
        require(
            error.stage in {"persistence", "assembly"},
            "Wrong damaged-evidence refusal stage",
        )
    else:
        raise RuntimeError("Damaged evidence accepted")
    require(snapshot() == before, "Damaged evidence refusal changed bytes")
    retained.write_bytes(b"fictional deliberately damaged retained source")
    before = snapshot()
    try:
        recover()
    except ScanRecoveryExecutionError as error:
        require(error.stage == "preflight", "Wrong retained-source refusal stage")
    else:
        raise RuntimeError("Damaged retained source accepted")
    require(snapshot() == before, "Damaged source refusal changed bytes")
    return {
        "case": case,
        "interrupted_assembly": True,
        "same_observation_retry": True,
        "damaged_evidence_refused": True,
        "damaged_source_refused": True,
        "refusal_bytes_unchanged": True,
    }


def finish_work(scope: Any, journey: dict[str, Any]) -> None:
    """Carry one recovered selection through Notes, classroom, export and publication."""
    from pds_core.notes_storage import search_notes
    from pds_core.teacher_context import TeacherDurability, TeacherMenuExit
    from quillan.academic_result_manifest_generation import (
        generate_academic_result_manifest,
    )
    from quillan.academic_result_publication import publish_quillan_academic_results
    from quillan.academic_work_registration import register_quillan_academic_work
    from quillan.classroom_handoff import visit_classroom
    from quillan.cli import main
    from quillan.menu_context import MenuSessionContext
    from quillan.notes_handoff import NotesReturn, visit_notes
    from quillan.work_paths import quillan_work_ref, review_record_path

    scope.check()
    root = scope.workspace
    cid, aid, sid = (
        journey["class_id"],
        journey["assignment_id"],
        journey["scored_student"],
    )
    before = scope.inventory(root)
    for text in (
        "1\n2\nPrivate426 reminder\n:save\nb\n",
        "4\nPrivate426 reminder\n1\n1\nPrivate426 updated\n:save\n2\n3\ny\nb\nb\nb\n",
    ):
        errors = StringIO()
        visit = visit_notes(
            ":notes",
            workspace_root=root,
            interactive=True,
            allow_notes=True,
            read_line=StringIO(text).readline,
            output=StringIO(),
            error_output=errors,
        )
        require(
            visit is not None
            and visit.disposition == NotesReturn.RESUME
            and visit.result is not None
            and visit.result.durability == TeacherDurability.COMMITTED
            and visit.result.exit == TeacherMenuExit.BACK
            and not errors.getvalue(),
            "Notes failed to save and resume",
        )
    (task,) = search_notes("Private426 updated", root, include_archived=True)
    require(
        task.completed and task.archived and task.revision == 4, "Notes task mismatch"
    )
    journey["task_id"] = task.note_id
    after = scope.inventory(root)
    require(
        {k: v for k, v in after.items() if not k.startswith(".pds/notes/")} == before,
        "Notes changed academic state",
    )
    context = MenuSessionContext(root, cid, aid)
    classroom = visit_classroom(
        context,
        interactive=True,
        read_line=StringIO("b\n").readline,
        output=StringIO(),
        error_output=StringIO(),
    )
    require(
        classroom.result is not None
        and classroom.result.exit == TeacherMenuExit.BACK
        and context.class_id == cid
        and context.assignment_id == aid
        and scope.inventory(root) == after,
        "Classroom return changed context or data",
    )
    path = review_record_path(root, quillan_work_ref(cid, aid), sid)
    require(
        scope.digest(path) == journey["review_sha256"], "Scoring changed before export"
    )
    with redirect_stdout(StringIO()):
        require(
            main(["export-feedback", cid, aid, sid, "--format", "both"]) == 0,
            "Feedback export failed",
        )
    review = json.loads(path.read_bytes())
    require(review["review_state"] == "exported", "Export did not complete")
    journey["exported_review"] = scope.digest(path)
    journey["exports"] = {
        k: scope.digest(root / review["exports"][k]["path"])
        for k in ("feedback_markdown", "feedback_pdf")
    }
    register_quillan_academic_work(
        root, cid, aid, academic_intent="summative", lifecycle="active"
    )
    manifest = generate_academic_result_manifest(root, cid, aid)
    published = publish_quillan_academic_results(
        root, cid, aid, manifest_revision=manifest.revision
    )
    require(
        published.disposition == "created"
        and published.catalog.publication.is_current_selectable
        and published.publication.manifest_digest == manifest.sha256,
        "Publication mismatch",
    )
    journey["manifest"] = manifest.relative_path
    journey["manifest_sha"] = manifest.sha256
    journey["publication_id"] = published.publication.publication_id
    verify_work(scope, journey)


def verify_work(scope: Any, journey: dict[str, Any]) -> None:
    from pds_core.notes_storage import get_note
    from quillan.academic_result_publication import (
        load_quillan_publication_series_status,
    )
    from quillan.academic_result_reader import read_academic_result_manifest
    from quillan.work_paths import (
        quillan_work_ref,
        submission_manifest_path,
        review_record_path,
    )

    scope.check()
    root = scope.workspace
    cid, aid, sid = (
        journey["class_id"],
        journey["assignment_id"],
        journey["scored_student"],
    )
    work = quillan_work_ref(cid, aid)
    note = get_note(journey["task_id"], root)
    require(note.revision == 4 and note.archived and note.completed, "Task lost")
    state = load_quillan_publication_series_status(root, cid, aid)
    head = state.current_selectable_publication
    require(
        head is not None
        and head.publication_id == journey["publication_id"]
        and head.manifest_digest == journey["manifest_sha"]
        and state.derived_catalog_available,
        "Core catalog publication missing",
    )
    path = root / journey["manifest"]
    require(scope.digest(path) == journey["manifest_sha"], "Manifest drift")
    content = path.read_bytes()
    require(
        b"Private426" not in content and b"retained_source_path" not in content,
        "Private fields in public result",
    )
    (student,) = read_academic_result_manifest(content).students
    (rating,) = student.review.overall_standard_ratings
    require(
        student.student_id == sid
        and rating.rating == 2
        and rating.standard_id == "synthetic:ELA.1"
        and student.source_snapshot.submission.sha256
        == scope.digest(submission_manifest_path(root, work, sid))
        and student.source_snapshot.review.sha256
        == scope.digest(review_record_path(root, work, sid)),
        "Result does not match recovered work",
    )
    review = json.loads(review_record_path(root, work, sid).read_bytes())
    for key, digest in journey["exports"].items():
        artifact = root / review["exports"][key]["path"]
        require(
            scope.digest(artifact) == digest
            and b"Private426" not in artifact.read_bytes(),
            "Export drift or private content",
        )


def restart_readback(scope: Any, journey: dict[str, Any], point: Any) -> dict[str, Any]:
    """Fresh-process readback; no workspace writes or viewer/clear subprocess."""
    scope.check()
    from pds_core.module_operations import (
        ModuleAttentionReport,
        ModuleOperationsRequest,
        invoke_module_attention,
    )
    from quillan.response_page_observations import (
        load_contextual_response_page_observation,
    )
    from quillan.review_dashboard import build_assignment_review_dashboard
    from quillan.scan_recovery_inventory import discover_scan_recovery_inventory
    from quillan.scan_recovery_menu import launch_scan_recovery_menu
    from quillan.submission_manifest import load_submission_manifest
    from quillan.work_paths import (
        quillan_work_paths,
        review_record_path,
        submission_manifest_path,
    )

    root = scope.workspace
    before = dict(scope.inventory(root))
    require(
        journey["status"] == "RECOVERY_THROUGH_PUBLICATION_PASS",
        "Positive journey not accepted",
    )
    cid, aid = journey["class_id"], journey["assignment_id"]
    records = journey["records"]
    require(
        len(records) == 21 and len({r["failure_id"] for r in records}) == 21,
        "Frozen ledger coverage mismatch",
    )
    inv = discover_scan_recovery_inventory(root)
    rows = {r.failure.failure_id: r for r in inv.items}
    require(
        inv.complete
        and inv.work_scopes_inspected == 1
        and len(rows) == 21
        and set(rows) == {r["failure_id"] for r in records},
        "Restart inventory mismatch",
    )
    expected = {
        "ready_for_review": 19,
        "selection_needed": 1,
        "route_selection_required": 1,
    }
    require(
        dict(Counter(r.state for r in inv.items)) == expected == journey["counts"],
        "Restart counts mismatch",
    )
    work = quillan_work_paths(root, cid, aid).work_ref
    for row in records:
        item = rows[row["failure_id"]]
        require(item.state == row["expected_state"], "Restart failure state mismatch")
        if "evidence_id" not in row:
            require(
                item.class_id is None
                and item.assignment_id is None
                and item.observation_id is None,
                "Unresolved route acquired invented scope",
            )
            require(
                not submission_manifest_path(root, work, row["student_id"]).exists(),
                "Unresolved route acquired submission",
            )
            continue
        require(
            item.observation_id == row["evidence_id"]
            and (item.class_id, item.assignment_id, item.student_id)
            == (cid, aid, row["student_id"]),
            "Restart observation target mismatch",
        )
        obs = load_contextual_response_page_observation(root, work, row["evidence_id"])
        rel = Path(obs.routed_evidence_path)
        require(
            not rel.is_absolute() and ".." not in rel.parts, "Unsafe observation path"
        )
        require(
            scope.digest(root / rel)
            == row["routed_sha256"]
            == obs.routed_evidence_sha256
            and obs.source_scan_id == journey["source_scan_id"]
            and obs.source_sha256 == journey["source_sha256"]
            and obs.source_page_number == row["physical_page"],
            "Restart physical identity mismatch",
        )
        page = load_submission_manifest(
            submission_manifest_path(root, work, row["student_id"])
        )["pages"][0]
        require(
            page["selected_evidence_id"] == item.selected_evidence_id,
            "Selection readback mismatch",
        )
        if item.state == "ready_for_review":
            require(
                page["selected_evidence_id"] == row["evidence_id"],
                "Recovered selection lost",
            )
        else:
            require(
                page["selected_evidence_id"] != row["evidence_id"]
                and len(page["evidence"]) == 2,
                "Competing selection was overwritten",
            )
    review = review_record_path(root, work, journey["scored_student"])
    require(scope.digest(review) == journey["exported_review"], "Review bytes changed")
    scored = json.loads(review.read_text(encoding="utf-8"))
    require(scored["review_state"] == "exported", "Scored state changed")
    dashboard = build_assignment_review_dashboard(root, cid, aid)
    # The unassigned failure is deliberately absent from this assignment.
    require(
        dashboard.scan_review_available
        and dict(dashboard.scan_review_counts)["attention_items"] == 1
        and {r.failure_id: r.recovery_state for r in dashboard.scan_review_items}
        == {records[19]["failure_id"]: "selection_needed"},
        "Assignment dashboard scope mismatch",
    )
    menu_results: dict[str, bool] = {}
    for label, args, kwargs, recovery, attention in (
        ("global", (root,), {}, 1, 1),
        ("assignment", (root, cid, aid), {}, 0, 1),
        ("unscoped", (root,), {"unscoped_only": True}, 1, 0),
    ):
        output = StringIO()
        with (
            patch("quillan.menu.clear_screen", return_value=None),
            patch("builtins.input", return_value="b"),
        ):
            with redirect_stdout(output):
                status = launch_scan_recovery_menu(
                    *args, unscoped_only=kwargs.get("unscoped_only", False)
                )
        value = output.getvalue()
        require(
            status == 0
            and f"Pages needing recovery: {recovery}" in value
            and f"Other outstanding attention: {attention}" in value,
            "Menu scope mismatch: " + label,
        )
        menu_results[label] = True
    ops = point.load()()
    attention_counts: dict[str, int] = {}
    for label, request, count in (
        ("global", ModuleOperationsRequest(workspace_root=root), 2),
        ("class", ModuleOperationsRequest(workspace_root=root, class_id=cid), 1),
    ):
        result = invoke_module_attention(ops, request)
        require(
            result.code == "module_operations.evaluated"
            and result.result_validation == "passed"
            and result.report is not None,
            "Core attention invocation failed",
        )
        report = result.report
        if not isinstance(report, ModuleAttentionReport):
            raise RuntimeError("Expected an attention report")
        require(
            report.evaluation == "evaluated" and not report.notices,
            "Incomplete attention report",
        )
        summaries = {s.code: s.count for s in report.summaries}
        require(
            summaries.get("quillan_scan_review") == count, "Attention scope mismatch"
        )
        attention_counts[label] = count
    verify_work(scope, journey)
    require(dict(scope.inventory(root)) == before, "Readback changed workspace bytes")
    return {
        "status": "RESTART_READBACK_PASS",
        "counts": expected,
        "menu": menu_results,
        "assignment_dashboard_attention": 1,
        "attention": attention_counts,
        "review_sha256": journey["exported_review"],
        "workspace_unchanged": True,
    }


if __name__ == "__main__":
    raise SystemExit("Not standalone: use the authenticated #426 controller.")
