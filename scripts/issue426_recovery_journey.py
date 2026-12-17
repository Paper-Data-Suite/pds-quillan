"""Candidate-native #426 J1/J2/J4 adapter.

Not a standalone runner. An authenticated lab controller must bind a fresh
marked run, installed wheel provenance, explicit profile and runtime, and
mutation-capable synthetic guard before calling run_journey. This module
does not provision a runtime, resolve a default workspace or launch viewers.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import date, datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import sys
import sysconfig
from typing import Any
from unittest.mock import patch

LAB = Path("C:/Dev/PDS-Synthetic-Lab")
CLASS_ID = "release426_class"
ASSIGNMENT_ID = "release426_writing"
STANDARD = "synthetic:ELA.1"
PROFILE = "release426_profile"
YEAR = "2026-2027"
EXPECTED = {"ready_for_review": 19, "selection_needed": 1, "route_selection_required": 1}


class JourneyBlocked(RuntimeError):
    """A qualification assertion or custody condition failed."""


def require(condition: object, message: str) -> None:
    if not condition:
        raise JourneyBlocked(message)


@dataclass(frozen=True)
class JourneyScope:
    run: str
    workspace: Path
    profile: Path
    runtime: Path
    check_guard: Callable[[], None]
    inventory: Callable[[Path], Mapping[str, str]]
    plain_file: Callable[[Path], None]

    def check(self) -> None:
        require(os.name == "nt" and sysconfig.get_platform() == "win-amd64",
                "Initial journey requires native Windows x64")
        require(sys.flags.isolated and sys.flags.dont_write_bytecode,
                "Use isolated no-bytecode interpreter")
        require(re.fullmatch(r"labrun-[0-9a-f]{16}", self.run), "Invalid lab run")
        require(self.workspace == LAB / "workspaces" / self.run
                and self.profile == LAB / "profiles" / self.run,
                "Workspace/profile must match marked run")
        require(Path.cwd() == self.profile and
                os.environ.get("PDS_WORKSPACE_ROOT") == str(self.workspace),
                "Explicit workspace/profile required")
        require(Path(sys.prefix).resolve() == self.runtime and sys.prefix != sys.base_prefix
                and self.runtime.is_relative_to(LAB / "artifacts"),
                "Dedicated installed candidate runtime required")
        require(not any(k in os.environ for k in ("PYTHONPATH", "PYTHONHOME")),
                "Inherited import authority")
        # Controller checks the authenticated prepare receipt, lab marker, plain
        # ancestry, isolated profile variables and wheel/source provenance.
        self.check_guard()

    def digest(self, path: Path) -> str:
        require(path.is_absolute() and path.is_relative_to(self.workspace)
                and ".." not in path.parts, "Evidence path outside synthetic run")
        self.plain_file(path)
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    def write_plan(self, value: object) -> None:
        self.check()
        with (self.profile / "issue426-journey-plan.json").open("x", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=True, sort_keys=True, indent=2)
            stream.write("\n")


def _cli(scope: JourneyScope, args: list[str], *, expected: int = 0,
         json_result: bool = False) -> dict[str, Any]:
    scope.check()
    from quillan.cli import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        status = main(args + (["--format", "json"] if json_result else []))
    require(status == expected, f"CLI {args[0]} returned {status}, expected {expected}")
    if not json_result:
        return {}
    payload = json.loads(out.getvalue() if expected == 0 else err.getvalue())
    require(isinstance(payload, dict), "Expected JSON result object")
    return dict(payload)


def _rows(scope: JourneyScope) -> dict[str, Any]:
    from quillan.scan_recovery_inventory import discover_scan_recovery_inventory

    scope.check()
    before = dict(scope.inventory(scope.workspace))
    result = discover_scan_recovery_inventory(scope.workspace)
    require(result.complete and not result.warnings, "Incomplete recovery inventory")
    require(result.work_scopes_inspected == 1, "Unexpected work-scope coverage")
    require(dict(scope.inventory(scope.workspace)) == before, "Inventory changed bytes")
    rows = {row.failure.failure_id: row for row in result.items}
    require(len(rows) == len(result.items) == 21, "Expected 21 distinct failure identities")
    return rows


def _score(scope: JourneyScope, student: str) -> None:
    identity = [CLASS_ID, ASSIGNMENT_ID, student]
    commands = (
        ["requirements", "set-check", *identity, "--requirement-key", "paragraphs_min", "--met", "true"],
        ["requirements", "set-outcome", *identity, "--outcome", "met"],
        ["review-units", "set", *identity, "--count", "1"],
        ["observations", "set", *identity, "--unit-id", "paragraph_1", "--standard-id", STANDARD,
         "--applicable", "true", "--evidence-present", "true", "--rating", "2",
         "--rationale", "Synthetic response gives a reason.", "--include-in-feedback", "true"],
        ["observations", "mark-complete", *identity, "--yes"],
        ["ratings", "set", *identity, "--standard-id", STANDARD, "--rating", "2",
         "--rationale", "Synthetic overall rating.", "--include-in-feedback", "true"],
        ["ratings", "mark-complete", *identity, "--yes"],
        ["feedback", "set-options", *identity, "--standard-id", STANDARD,
         "--include-overall-rating", "true", "--include-overall-rationale", "true",
         "--observation-ids", "observation_0001"],
        ["feedback", "add-comment", *identity, "--standard-id", STANDARD,
         "--text", "Synthetic feedback: connect the reason to the proposal.", "--include-in-feedback", "true"],
        ["feedback", "mark-composed", *identity, "--yes"],
        ["review-workflow", "set-state", *identity, "--state", "ready_for_export", "--yes"],
    )
    for command in commands:
        _cli(scope, command)


def run_journey(scope: JourneyScope) -> dict[str, Any]:
    """Exercise one marked empty run; return local identity ledger, not a release receipt."""
    scope.check()
    require(dict(scope.inventory(scope.workspace)) == {}, "Fresh empty recipe target required")
    # No PDS import before scope/provenance validation.
    from pds_core.academic_periods import AcademicPeriod, AcademicPeriodCalendar
    from pds_core.academic_period_storage import write_academic_period_calendar
    from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
    from pds_core.classes import write_class_roster
    from pds_core.module_dispatch import RouteDispatchRequest, dispatch_route
    from pds_core.module_profiles import ModuleRegistry
    from pds_core.rosters import create_roster
    from pds_core.scan_failure_metadata import RoutingFailureMetadata, write_routing_failure_metadata
    from pds_core.scan_retention import retain_source_scan
    from pds_core.school_years import open_school_year
    from pds_core.standards import (
        StandardDefinition, StandardsLibrary, StandardsProfile, write_workspace_standards_library,
    )
    from pds_core.workspace import ensure_workspace_root, resolve_workspace_root
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import FreeText
    from quillan.assignment_workflows import build_assignment_config, write_assignment_config
    from quillan.evidence_opening import OpenedEvidence
    from quillan.pds_module import get_module_profile
    from quillan.printable_response_packet import generate_printable_response_packet, plan_printable_response_packet
    from quillan.response_page_observation_persistence import persist_quillan_dispatch_success
    from quillan.response_page_observations import load_contextual_response_page_observation
    from quillan.scan_review_resolution import discover_scan_review_route_options
    from quillan.submission_manifest import load_submission_manifest
    from quillan.submission_observation_assembly import assemble_quillan_submission_manifests
    from quillan.submission_review_opening import open_student_submission_for_review
    from quillan.work_paths import quillan_work_paths, review_record_path, submission_manifest_path

    root = scope.workspace
    require(resolve_workspace_root() == root, "Core effective workspace mismatch")
    ensure_workspace_root(root)
    now = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    open_school_year(root, YEAR, opened_at=now)
    write_academic_period_calendar(root, AcademicPeriodCalendar(
        "1", "academic_period_calendar", YEAR, 1, now, now, (
            AcademicPeriod("mp1", "marking_period", "Synthetic Period", date(2026, 9, 1),
                           date(2026, 12, 31), None, 1, "active"),)), expected_current_revision=None)
    students = tuple({"student_id": f"lab426{i:02}", "first_name": "Fictional",
                      "last_name": f"Learner{i:02}", "period": "1"} for i in range(1, 22))
    write_class_roster(root, create_roster(CLASS_ID, students))
    write_class_metadata_for_class(root, create_class_metadata(CLASS_ID, YEAR, created_at=now))
    write_workspace_standards_library(root, StandardsLibrary(
        standards=(StandardDefinition(standard_id=STANDARD, code="LAB.ELA.1", source="SYNTHETIC",
            short_name="Evidence", description="Evaluate fictional evidence.",
            subject="English Language Arts", course="Synthetic", domain="Writing",
            available_modules=("quillan",)),),
        profiles=(StandardsProfile(profile_id=PROFILE, standards=(STANDARD,),
            title="Synthetic release", subject="English Language Arts", course="Synthetic",
            source="SYNTHETIC"),)))
    assignment = build_assignment_config(
        assignment_id=ASSIGNMENT_ID, title="Synthetic library proposal", class_id=CLASS_ID,
        writing_type="argument", student_prompt="Explain a fictional community library proposal.",
        standards_profile_id=PROFILE, focus_standard_ids=[STANDARD],
        review_unit={"type":"paragraph","singular_label":"paragraph","plural_label":"paragraphs"},
        rating_scale={"scale_id":"lab_two_levels","levels":[
            {"value":1,"label":"Developing","description":"Developing."},
            {"value":2,"label":"Meeting","description":"Meeting."}]},
        basic_requirements={"paragraphs_min":1},
        minimum_requirement_policy={"allow_return_without_full_review":True})
    write_assignment_config(root, CLASS_ID, assignment)
    packet_plan = plan_printable_response_packet(root, CLASS_ID, ASSIGNMENT_ID, pages_per_student=1)
    packet = generate_printable_response_packet(packet_plan)
    require(packet.success and packet.installed and len(packet.route_ids) == 21, "Packet issuance failed")
    options = discover_scan_review_route_options(root, CLASS_ID, ASSIGNMENT_ID)
    require(not options.warnings and len(options.routes) == 21, "Route discovery mismatch")
    by_route = {option.locator.route_id: option for option in options.routes}
    ordered = [by_route[r] for r in packet.route_ids]
    require([o.student_id for o in ordered] == [s.student_id for s in packet_plan.students],
            "Issued route order mismatch")
    scope.digest(packet.output_path)
    reader = PdfReader(packet.output_path)
    require(len(reader.pages) == 21, "Issued physical page count mismatch")
    inputs = root / "synthetic_recipe_inputs"
    inputs.mkdir()
    def returned_pdf(path: Path, indices: list[int], text: str) -> None:
        scope.check()
        writer = PdfWriter()
        for page_number, index in enumerate(indices):
            writer.add_page(reader.pages[index])
            # Fictional authored text on a native issued response page.
            writer.add_annotation(page_number, FreeText(text=text,
                rect=(54, 160, 520, 225), font_size="12pt"))
        with path.open("xb") as stream:
            writer.write(stream)
        scope.digest(path)

    source = inputs / "returned-21.pdf"
    returned_pdf(source, list(range(21)),
                 "A library would give fictional residents a quiet place to read and learn.")
    retained = retain_source_scan(root, source)
    retained_path = Path(retained.retained_source_relative_path)
    require(not retained_path.is_absolute() and ".." not in retained_path.parts, "Unsafe retained path")
    require(scope.digest(root / retained_path) == retained.source_sha256 == scope.digest(source),
            "Retained PDF digest mismatch")

    # A separate physical occurrence of page 20 is selected before recovery.
    duplicate = inputs / "existing-selection.pdf"
    returned_pdf(duplicate, [19], "A different fictional response was selected earlier.")
    previous = retain_source_scan(root, duplicate)
    require(previous.source_scan_id != retained.source_scan_id, "Competing source not distinct")
    registry = ModuleRegistry((get_module_profile(),))
    dispatch = dispatch_route(root, registry, RouteDispatchRequest(ordered[19].locator, previous, 1))
    obs = persist_quillan_dispatch_success(root, dispatch)
    selected = obs.observation.observation_id
    batch = assemble_quillan_submission_manifests(root, CLASS_ID, ASSIGNMENT_ID, observation_ids=(selected,))
    require(not batch.failures and len(batch.assembled) == 1, "Initial selection not assembled")

    records: list[dict[str, Any]] = []
    for index, option in enumerate(ordered, 1):
        fid = "failure_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "_" + secrets.token_hex(8)
        unknown = index == 21
        write_routing_failure_metadata(root, RoutingFailureMetadata(
            schema_version="2", failure_id=fid, scope="page",
            stage="qr_detection" if unknown else "dispatch", created_at=now.isoformat(),
            failure_category="payload_missing" if unknown else "route_mismatch",
            failure_message="Synthetic staged retained page failure.",
            source_filename=retained.source_filename, source_scan_id=retained.source_scan_id,
            source_sha256=retained.source_sha256,
            retained_source_path=retained.retained_source_relative_path, review_copy_path=None,
            source_page_number=index, detected_payload=None,
            route_locator=None if unknown else option.locator, target=None if unknown else option.target,
            module_details={"failure_owner":"quillan",
                            "failure_origin":"qr_detection" if unknown else "core_dispatch"}))
        records.append({"failure_id":fid, "student_id":option.student_id, "physical_page":index,
                        "route_id":option.locator.route_id if not unknown else None,
                        "expected_state":"ready_for_review" if index < 20 else
                            "selection_needed" if index == 20 else "route_selection_required"})
    scope.write_plan({"class_id":CLASS_ID, "assignment_id":ASSIGNMENT_ID,
                      "source_scan_id":retained.source_scan_id, "source_sha256":retained.source_sha256,
                      "existing_selected_evidence_id":selected, "records":records})
    initial = _rows(scope)
    require(set(initial) == {r["failure_id"] for r in records}
            and all(row.state == "route_selection_required" for row in initial.values()),
            "Initial 21-page recovery state mismatch")
    paths = quillan_work_paths(root, CLASS_ID, ASSIGNMENT_ID)
    def manifest(student: str) -> dict[str, Any]:
        path = submission_manifest_path(root, paths.work_ref, student)
        scope.digest(path)
        return load_submission_manifest(path)
    def flags(row: dict[str, Any]) -> list[str]:
        return ["--route-id", row["route_id"], "--route-class-id", CLASS_ID,
                "--route-assignment-id", ASSIGNMENT_ID]
    first = records[0]
    before = dict(scope.inventory(root))
    preview = _cli(scope, ["preflight-scan-recovery", first["failure_id"], *flags(first)], json_result=True)
    require(preview["status"] == "eligible" and preview["student_id"] == first["student_id"], "Preflight mismatch")
    denied = _cli(scope, ["recover-scan-review", first["failure_id"], *flags(first)],
                  expected=2, json_result=True)
    require(denied["stage"] == "confirmation" and dict(scope.inventory(root)) == before,
            "Unconfirmed recovery changed state")
    for row in records[:20]:
        outcome = _cli(scope, ["recover-scan-review", row["failure_id"], *flags(row), "--yes"],
                       json_result=True)
        require(outcome["completion_state"] == row["expected_state"], "Recovery completion mismatch")
        row["evidence_id"] = outcome["evidence_id"]
        observation = load_contextual_response_page_observation(root, paths.work_ref, row["evidence_id"])
        require(observation.student_id == row["student_id"] and
                observation.source_scan_id == retained.source_scan_id and
                observation.source_page_number == row["physical_page"] and
                observation.source_sha256 == retained.source_sha256, "Recovered identity mismatch")
        rel = Path(observation.routed_evidence_path)
        require(not rel.is_absolute() and ".." not in rel.parts, "Unsafe routed evidence path")
        row["routed_sha256"] = scope.digest(root / rel)
        require(row["routed_sha256"] == observation.routed_evidence_sha256, "Routed bytes mismatch")
        page = manifest(row["student_id"])["pages"][0]
        if row["expected_state"] == "ready_for_review":
            require(page["selected_evidence_id"] == row["evidence_id"], "Recovered evidence not selected")
        else:
            require(page["selected_evidence_id"] == selected and len(page["evidence"]) == 2
                    and row["evidence_id"] != selected, "Competing selection was overwritten")
    def reconcile() -> dict[str, Any]:
        rows = _rows(scope)
        require(set(rows) == {r["failure_id"] for r in records}, "Failure identities changed")
        counts = Counter(r.state for r in rows.values())
        require(counts == Counter(EXPECTED) and sum(r.actionable for r in rows.values()) == 2,
                "Recovery reconciliation mismatch")
        for row in records[:20]:
            require(rows[row["failure_id"]].state == row["expected_state"] and
                    rows[row["failure_id"]].observation_id == row["evidence_id"], "Inventory evidence mismatch")
        return dict(counts)
    counts = reconcile()
    before_retry = dict(scope.inventory(root))
    retry = _cli(scope, ["recover-scan-review", first["failure_id"], *flags(first), "--yes"], json_result=True)
    require(retry["evidence_id"] == first["evidence_id"] and retry["observation_status"] == "existing"
            and retry["submission_status"] == "unchanged" and dict(scope.inventory(root)) == before_retry,
            "Exact recovery retry changed durable state")
    require(not (root / "scans" / "review" / "resolutions").exists(), "Unexpected Core resolution write")

    # Capture only the verified viewer boundary; never launch an external viewer.
    opened: list[Path] = []
    def capture_open(workspace: Path, relative: str | Path) -> OpenedEvidence:
        require(workspace == root, "Viewer escaped run")
        rel = Path(relative)
        require(not rel.is_absolute() and ".." not in rel.parts, "Unsafe viewer path")
        path = root / rel
        require(scope.digest(path) == first["routed_sha256"], "Viewer evidence bytes differ")
        opened.append(path)
        return OpenedEvidence(evidence_path=path, evidence_relative_path=rel.as_posix())
    with patch("quillan.submission_review_opening.open_workspace_evidence", side_effect=capture_open):
        seen = open_student_submission_for_review(root, CLASS_ID, ASSIGNMENT_ID, first["student_id"], page_number=1)
    require(seen.evidence_id == first["evidence_id"] and len(opened) == 1, "Review evidence identity mismatch")
    before_score = dict(scope.inventory(root))
    _score(scope, first["student_id"])
    review = review_record_path(root, paths.work_ref, first["student_id"])
    scope.digest(review)
    payload = json.loads(review.read_text(encoding="utf-8"))
    require(payload["review_state"] == "ready_for_export" and
            payload["minimum_requirement_outcome"]["status"] == "met" and
            len(payload["overall_standard_ratings"]) == 1 and
            len(payload["review_units"]) == 1, "Review state incomplete")
    after_score = dict(scope.inventory(root))
    delta = {k for k in before_score.keys() | after_score.keys() if before_score.get(k) != after_score.get(k)}
    require(delta == {review.relative_to(root).as_posix()}, "Scoring changed unexpected files")
    require(manifest(first["student_id"])["pages"][0]["selected_evidence_id"] == first["evidence_id"],
            "Scoring changed evidence selection")
    for row in records[19:]:
        require(not review_record_path(root, paths.work_ref, row["student_id"]).exists(),
                "Unresolved learner received a review")
    require(scope.digest(root / retained_path) == retained.source_sha256, "Retained source mutated")
    require(reconcile() == counts and dict(scope.inventory(root)) == after_score, "Post-score reconciliation mutated state")
    scope.check()
    return {"status":"J1_J2_J4_ADAPTER_PASS", "class_id":CLASS_ID, "assignment_id":ASSIGNMENT_ID,
            "source_scan_id":retained.source_scan_id, "source_sha256":retained.source_sha256,
            "records":records, "counts":counts, "actionable":2, "scored_student":first["student_id"],
            "scored_evidence_id":first["evidence_id"], "review_sha256":scope.digest(review),
            "remaining":["J0 authenticated controller integration", "J3 separate negative clones",
                         "fresh process and menu parity", "J5 Notes/classroom", "J6 publication", "J7 custody"]}


if __name__ == "__main__":
    raise SystemExit("Not a standalone script: use the authenticated #426 lab controller.")
