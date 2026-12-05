"""Issue #423 baseline audit; no workspace writes or recovery decisions.

Run from the repository root with python -m scripts.audit_issue423_recovery.
Only aggregate counts and fixed diagnostic categories leave the process.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from pds_core.classes import list_class_folders
from pds_core.routing_models import ModuleWorkRef, RouteLocator
from pds_core.workspace import resolve_workspace_root

from quillan.assignment_discovery import discover_quillan_assignments
from quillan.pds2_scan_intake import validate_scan_workspace
from quillan.printable_response_persistence import load_printable_response_page_context
from quillan.printable_response_records import response_page_target
from quillan.response_page_observations import (
    QuillanResponsePageObservation,
    discover_quillan_page_observations_status,
)
from quillan.scan_recovery_historical import _read_evidence_state
from quillan.scan_recovery_preflight import prepare_scan_review_recovery
from quillan.scan_review_resolution import QuillanReviewItem, discover_scan_review_items
from quillan.work_paths import preflight_quillan_work_collection, quillan_work_ref

PhysicalKey = tuple[str, str, str, str, int]


def _failure_key(item: QuillanReviewItem) -> PhysicalKey | None:
    if (
        item.source_scan_id is None
        or item.source_sha256 is None
        or item.retained_source_path is None
        or item.source_page_number is None
    ):
        return None
    return (
        item.source_scan_id,
        item.source_sha256,
        item.retained_source_path,
        item.source_filename,
        item.source_page_number,
    )


def _observation_key(item: QuillanResponsePageObservation) -> PhysicalKey:
    return (
        item.source_scan_id,
        item.source_sha256,
        item.retained_source_path,
        item.source_filename,
        item.source_page_number,
    )


def _warning_category(message: str) -> str:
    # Never emit raw warning text, which can include student or path data.
    for prefix, category in (
        ("Skipped unreadable review record", "unreadable_failure"),
        ("Skipped unreadable resolution record", "unreadable_resolution"),
        ("Skipped unsafe review", "unsafe_failure_path"),
        ("Skipped unsafe resolution", "unsafe_resolution_path"),
        ("Could not inspect review directory", "failure_directory_unreadable"),
        ("Could not inspect resolution directory", "resolution_directory_unreadable"),
        ("Skipped duplicate failure ID", "duplicate_failure_id"),
        ("Skipped duplicate resolution ID", "duplicate_resolution_id"),
        ("Could not enrich failure", "failure_target_enrichment"),
    ):
        if message.startswith(prefix):
            if category == "unreadable_resolution" and (
                "resolution references an absent valid failure" in message
            ):
                return "resolution_without_discovered_failure"
            return category
    return "other_discovery_warning"


def audit(
    root: Path,
    *,
    source_filename: str,
    work_refs: tuple[ModuleWorkRef, ...] | None = None,
) -> dict[str, object]:
    """Inspect matching failures and existing evidence; never infer authorization.

    Explicit work scope is partial by definition. Even workspace discovery is
    best effort: unavailable collections and malformed records are reported.
    Candidate states are evidence facts, not durable failure-resolution links.
    """
    root = validate_scan_workspace(root)
    discovery = discover_scan_review_items(root, include_resolved=True)
    warnings = Counter(_warning_category(w) for w in discovery.warnings)
    selected = tuple(
        item for item in discovery.items if item.source_filename == source_filename
    )
    groups: Counter[PhysicalKey] = Counter()
    labels: dict[tuple[str, int], set[PhysicalKey]] = defaultdict(set)
    for item in discovery.items:
        key = _failure_key(item)
        if key is not None:
            groups[key] += 1
            labels[(key[3], key[4])].add(key)

    coverage: Counter[str] = Counter()
    refs: list[ModuleWorkRef] = []
    if work_refs is None:
        try:
            classes = list_class_folders(root)
        except Exception:
            classes = ()
            coverage["class_discovery_failed"] += 1
        for folder in classes:
            try:
                collection = preflight_quillan_work_collection(root, folder.class_id)
                if not collection.exists():
                    continue
                assignments = discover_quillan_assignments(root, folder.class_id)
                if not assignments:
                    coverage["empty_or_unavailable_collection"] += 1
                for assignment in assignments:
                    if assignment.assignment is None:
                        coverage["invalid_assignment"] += 1
                        continue
                    refs.append(quillan_work_ref(folder.class_id, assignment.assignment_id))
            except Exception:
                coverage["work_discovery_failed"] += 1
    else:
        refs.extend(work_refs)
        coverage["explicit_scope_only"] += 1

    keys = {_failure_key(item) for item in selected}
    candidates: dict[PhysicalKey, list[QuillanResponsePageObservation]] = defaultdict(list)
    for ref in refs:
        coverage["work_attempted"] += 1
        try:
            observations = discover_quillan_page_observations_status(
                root, ref.class_id, ref.work_id
            ).observations
        except Exception:
            coverage["work_observation_discovery_failed"] += 1
            continue
        coverage["work_observations_verified"] += 1
        for observation in observations:
            key = _observation_key(observation)
            if key in keys:
                candidates[key].append(observation)

    states: Counter[str] = Counter()
    core_states: Counter[str] = Counter()
    pairs: Counter[str] = Counter()
    for item in selected:
        core_states[item.display_status] += 1
        key = _failure_key(item)
        if key is None:
            states["missing_exact_source_identity"] += 1
            continue
        if groups[key] > 1:
            pairs["failure_occurrences_sharing_exact_source_page"] += 1
        if len(labels[(key[3], key[4])]) > 1:
            pairs["same_label_distinct_source_identity"] += 1
        if item.latest_resolution_status == "resolved":
            if item.latest_resolution_action not in {"route_selected", "route_corrected"}:
                states["resolved_non_route"] += 1
                continue
            try:
                prepared = prepare_scan_review_recovery(
                    root, item.failure_id, use_recorded_route=True
                )
                state, _ = _read_evidence_state(root, prepared)
                states["recorded_" + state] += 1
            except Exception:
                states["recorded_blocked"] += 1
            continue

        matches = candidates.get(key, [])
        if item.class_id is not None:
            matches = [
                obs
                for obs in matches
                if (obs.class_id, obs.assignment_id)
                == (item.class_id, item.assignment_id)
            ]
        if not matches:
            states["no_candidate_in_inspected_work"] += 1
            continue
        if len(matches) != 1:
            states["multiple_candidate_observations"] += 1
            continue
        if groups[key] != 1:
            states["candidate_shared_by_multiple_failures"] += 1
            continue
        obs = matches[0]
        try:
            ref = quillan_work_ref(obs.class_id, obs.assignment_id)
            context = load_printable_response_page_context(root, ref, obs.page_id)
            prepared = prepare_scan_review_recovery(
                root,
                item.failure_id,
                route_locator=RouteLocator("PDS2", ref, obs.route_id),
                target=response_page_target(context.page),
            )
            state, _ = _read_evidence_state(root, prepared)
            states["unique_candidate_" + state] += 1
        except Exception:
            states["unique_candidate_blocked"] += 1

    return {
        "audit": "issue423_baseline_v1",
        "read_only": True,
        "global_discovered_failures": len(discovery.items),
        "global_discovery_warning_count": len(discovery.warnings),
        "global_discovery_warning_categories": dict(sorted(warnings.items())),
        "matching_failure_count": len(selected),
        "matching_core_states": dict(sorted(core_states.items())),
        "matching_physical_identity_findings": dict(sorted(pairs.items())),
        "matching_evidence_candidates": dict(sorted(states.items())),
        "coverage": dict(sorted(coverage.items())),
        "limitations": [
            "No candidate is proof of a historical failure-specific route decision.",
            "Absence in inspected work does not prove absence elsewhere.",
            "Discovery warnings may include other work or modules.",
            "Live state may change during this read-only audit.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--source-filename", required=True)
    parser.add_argument("--class-id")
    parser.add_argument("--assignment-id")
    args = parser.parse_args()
    if (args.class_id is None) != (args.assignment_id is None):
        parser.error("--class-id and --assignment-id must be supplied together")
    try:
        refs = (
            None
            if args.class_id is None
            else (quillan_work_ref(args.class_id, args.assignment_id),)
        )
        result = audit(
            resolve_workspace_root(args.workspace),
            source_filename=args.source_filename,
            work_refs=refs,
        )
    except Exception as error:
        # Do not print exception messages or tracebacks containing private data.
        print(json.dumps({"audit_failed": type(error).__name__}))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
