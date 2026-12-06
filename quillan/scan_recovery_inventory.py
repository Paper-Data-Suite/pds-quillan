"""Read-only reconciliation of Core failure history and current evidence.

An observation identifies a retained physical occurrence, not a historical
failure-specific route decision. Legacy association is deliberately conservative.
Neither inventory state nor a candidate route grants write authorization.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
import os
from pathlib import Path, PurePosixPath
from typing import Literal, TypeAlias

from pds_core.routing_models import ModuleRecordRef, ModuleWorkRef, RouteLocator
from pds_core.scan_failure_metadata import load_routing_failure_metadata

from quillan.pds2_scan_intake import validate_scan_workspace
from quillan.printable_response_persistence import load_printable_response_page_context
from quillan.printable_response_records import response_page_target
from quillan.response_page_observations import (
    QuillanResponsePageObservation,
    derive_observation_id,
    load_contextual_response_page_observation,
)
from quillan.scan_recovery_historical import HistoricalEvidenceState, _read_evidence_state
from quillan.scan_recovery_preflight import (
    PreparedScanRecovery,
    _InventorySourceChecks,
    _prepare_discovered_scan_recovery,
)
from quillan.scan_review_resolution import QuillanReviewItem, discover_scan_review_items
from quillan.work_paths import (
    _is_link_like,
    _preflight_path_chain,
    preflight_quillan_work_collection,
    preflight_work_directory_destination,
    quillan_work_ref,
)

PhysicalKey: TypeAlias = tuple[str, str, str, str, int]
RecoveryState: TypeAlias = HistoricalEvidenceState | Literal[
    "route_selection_required", "ambiguous", "resolved_non_route", "deferred"
]
Association: TypeAlias = Literal["recorded_route", "unique_physical_observation", "none"]
_ROUTE_ACTIONS = frozenset({"route_selected", "route_corrected"})


@dataclass(frozen=True, slots=True)
class RecoveryInventoryItem:
    failure: QuillanReviewItem
    state: RecoveryState
    association: Association = "none"
    route_locator: RouteLocator | None = None
    target: ModuleRecordRef | None = None
    observation_id: str | None = None
    selected_evidence_id: str | None = None
    student_id: str | None = None
    logical_page: int | None = None
    resolution_id: str | None = None
    reason: str | None = None

    @property
    def class_id(self) -> str | None:
        """Verified destination when known; otherwise original failure scope."""
        if self.route_locator is not None:
            return self.route_locator.class_id
        return self.failure.class_id

    @property
    def assignment_id(self) -> str | None:
        if self.route_locator is not None:
            return self.route_locator.work_id
        return self.failure.assignment_id

    @property
    def actionable(self) -> bool:
        """Not an all-clear: candidates and blocked items still need attention."""
        return self.state not in {"ready_for_review", "resolved_non_route"}

    @property
    def recovery_required(self) -> bool:
        """Only these states offer a recovery attempt, with fresh authorization."""
        return self.state in {
            "route_selection_required", "evidence_missing", "assembly_pending"
        }


@dataclass(frozen=True, slots=True)
class RecoveryInventory:
    items: tuple[RecoveryInventoryItem, ...]
    warnings: tuple[str, ...]
    work_scopes_inspected: int
    observation_coverage_complete: bool

    @property
    def complete(self) -> bool:
        return self.observation_coverage_complete and not self.warnings


def _failure_key(item: QuillanReviewItem) -> PhysicalKey | None:
    if (
        item.source_scan_id is None
        or item.source_sha256 is None
        or item.retained_source_path is None
        or item.source_page_number is None
    ):
        return None
    return (
        item.source_scan_id, item.source_sha256, item.retained_source_path,
        item.source_filename, item.source_page_number,
    )


def _observation_key(obs: QuillanResponsePageObservation) -> PhysicalKey:
    return (
        obs.source_scan_id, obs.source_sha256, obs.retained_source_path,
        obs.source_filename, obs.source_page_number,
    )


def _children(root: Path, directory: Path) -> tuple[Path, ...]:
    """Do not follow links, silently swallow permission errors, or create paths."""
    _preflight_path_chain(root, directory, expect_file=False)
    try:
        return tuple(sorted(directory.iterdir(), key=lambda child: child.name))
    except FileNotFoundError:
        return ()


def _work_refs(root: Path, warnings: list[str]) -> tuple[ModuleWorkRef, ...]:
    refs: list[ModuleWorkRef] = []
    try:
        classes = _children(root, root / "classes")
    except (OSError, ValueError, RuntimeError):
        warnings.append("Recovery class collection could not be inspected safely.")
        return ()
    for child in classes:
        try:
            if _is_link_like(child):
                raise ValueError("Linked class child")
            if not child.is_dir():
                continue
            collection = preflight_quillan_work_collection(root, child.name)
            for work in _children(root, collection):
                try:
                    if _is_link_like(work) or not work.is_dir():
                        raise ValueError("Unsafe work child")
                    refs.append(quillan_work_ref(child.name, work.name))
                except (OSError, ValueError, RuntimeError):
                    warnings.append("A Quillan work child could not be inspected safely.")
        except (OSError, ValueError, RuntimeError):
            warnings.append("A Quillan work collection could not be inspected safely.")
    return tuple(refs)


def _observation_index(
    root: Path,
    keys: set[PhysicalKey],
    warnings: list[str],
) -> tuple[dict[PhysicalKey, list[QuillanResponsePageObservation]], int]:
    """Index canonical metadata once; validate bytes only for relevant candidates.

    A damaged observation can conceal a competing association, so any
    uninspectable metadata makes legacy inference incomplete. A readable
    observation with damaged evidence still gets a targeted blocked state.
    """
    candidates: dict[PhysicalKey, list[QuillanResponsePageObservation]] = defaultdict(list)
    inspected = 0
    for ref in _work_refs(root, warnings):
        try:
            directory = preflight_work_directory_destination(
                root, ref, Path("scans") / "observations"
            )
            children = _children(root, directory)
        except (OSError, ValueError, RuntimeError):
            warnings.append("A Quillan observation collection could not be inspected.")
            continue
        complete = True
        for path in children:
            try:
                obs = load_contextual_response_page_observation(root, ref, path.stem)
                if path.name != f"{obs.observation_id}.json" or (
                    obs.class_id, obs.assignment_id
                ) != (ref.class_id, ref.work_id):
                    raise ValueError("Observation identity disagrees with its path.")
            except (OSError, ValueError, RuntimeError):
                complete = False
                warnings.append("A Quillan observation record could not be verified.")
                continue
            key = _observation_key(obs)
            if key in keys:
                candidates[key].append(obs)
        if complete:
            inspected += 1
    return candidates, inspected


def _verified(
    root: Path,
    failure: QuillanReviewItem,
    prepared: PreparedScanRecovery,
    association: Association,
) -> RecoveryInventoryItem:
    state, selected = _read_evidence_state(root, prepared)
    observation_id = derive_observation_id(
        prepared.retained_source.source_scan_id,
        prepared.source_page_number,
        prepared.route_locator.route_id,
        prepared.page_id,
    )
    if association == "unique_physical_observation" and state == "evidence_missing":
        # Metadata was seen in this redraw but disappeared before verification.
        state = "blocked"
    return RecoveryInventoryItem(
        failure=failure,
        state=state,
        association=association,
        route_locator=prepared.route_locator,
        target=prepared.target,
        observation_id=observation_id,
        selected_evidence_id=selected,
        student_id=prepared.student_id,
        logical_page=prepared.logical_page,
        resolution_id=prepared.historical_resolution_id,
        reason="Evidence changed during inspection." if state == "blocked" else None,
    )


def _recorded(
    root: Path, failure: QuillanReviewItem, source_checks: _InventorySourceChecks
) -> RecoveryInventoryItem:
    try:
        prepared = _prepare_discovered_scan_recovery(
            root, failure, use_recorded_route=True, source_checks=source_checks
        )
        if failure.latest_resolution_path is None or (
            prepared.historical_resolution_id
            != PurePosixPath(failure.latest_resolution_path).stem
        ):
            raise ValueError("Recorded route changed during discovery.")
        return _verified(root, failure, prepared, "recorded_route")
    except Exception:
        # As in historical discovery, a damaged item is not a success or a
        # safe replay. Keep diagnostics bounded and avoid leaking raw paths.
        return RecoveryInventoryItem(
            failure, "blocked", reason="Recorded route or evidence could not be verified."
        )


def _legacy(
    root: Path,
    failure: QuillanReviewItem,
    observation: QuillanResponsePageObservation,
    source_checks: _InventorySourceChecks,
) -> RecoveryInventoryItem:
    try:
        ref = quillan_work_ref(observation.class_id, observation.assignment_id)
        locator = RouteLocator("PDS2", ref, observation.route_id)
        context = load_printable_response_page_context(root, ref, observation.page_id)
        target = response_page_target(context.page)
        original = load_routing_failure_metadata(root, failure.failure_id)
        # Without an explicit failure-specific receipt, a changed known route
        # needs confirmation. Never automatically bless a different student,
        # work, or target merely because physical source provenance matches.
        if (
            (failure.class_id is not None and (
                failure.class_id, failure.assignment_id
            ) != (ref.class_id, ref.work_id))
            or (failure.student_id is not None
                and failure.student_id != observation.student_id)
            or (original.route_locator is not None and original.route_locator != locator)
            or (original.target is not None and original.target != target)
        ):
            return RecoveryInventoryItem(
                failure, "ambiguous",
                reason="Candidate contradicts an originally known route or target.",
            )
        prepared = _prepare_discovered_scan_recovery(
            root, failure, route_locator=locator, target=target,
            source_checks=source_checks,
        )
        return _verified(root, failure, prepared, "unique_physical_observation")
    except Exception:
        return RecoveryInventoryItem(
            failure, "blocked", reason="Matching observation or evidence could not be verified."
        )


def discover_scan_recovery_inventory(workspace_root: str | Path) -> RecoveryInventory:
    """Fresh workspace-wide evidence projection; scope only after reconciliation.

    Global uniqueness is required for inferred associations. Explicit historical
    decisions keep their own route authority. No Core disposition, observation,
    submission, or review is created or modified by discovery.
    """
    root = validate_scan_workspace(Path(os.path.abspath(workspace_root)))
    discovery = discover_scan_review_items(root, include_resolved=True)
    keys = Counter(
        key for item in discovery.items if (key := _failure_key(item)) is not None
    )
    warnings: list[str] = []
    needed = {
        key
        for item in discovery.items
        if item.latest_resolution_status is None
        and (key := _failure_key(item)) is not None
    }
    if needed:
        candidates, inspected = _observation_index(root, needed, warnings)
    else:
        candidates, inspected = {}, 0
    coverage = not warnings
    source_checks = _InventorySourceChecks()
    items: list[RecoveryInventoryItem] = []
    for failure in discovery.items:
        key = _failure_key(failure)
        if failure.latest_resolution_status == "resolved":
            if failure.latest_resolution_action not in _ROUTE_ACTIONS:
                item = RecoveryInventoryItem(failure, "resolved_non_route")
            elif discovery.warnings:
                item = RecoveryInventoryItem(
                    failure, "blocked", reason="Core resolution discovery is incomplete."
                )
            else:
                item = _recorded(root, failure, source_checks)
        elif failure.latest_resolution_status == "deferred":
            item = RecoveryInventoryItem(failure, "deferred")
        elif key is None:
            item = RecoveryInventoryItem(
                failure, "blocked", reason="Exact retained physical identity is missing."
            )
        elif discovery.warnings or not coverage:
            item = RecoveryInventoryItem(
                failure, "blocked", reason="Recovery discovery is incomplete."
            )
        elif keys[key] != 1 or len(candidates.get(key, ())) > 1:
            item = RecoveryInventoryItem(
                failure, "ambiguous",
                reason="Multiple failures or observations share the physical occurrence.",
            )
        elif not candidates.get(key):
            item = RecoveryInventoryItem(failure, "route_selection_required")
        else:
            item = _legacy(root, failure, candidates[key][0], source_checks)
        items.append(item)

    # Never quietly hide a page on the strength of a changed failure snapshot.
    # This is still a read-only view, not a transaction; actions reauthorize.
    after = discover_scan_review_items(root, include_resolved=True)
    if after != discovery:
        warnings.append("Core review state changed during recovery discovery; refresh.")
    source_changed = not source_checks.unchanged()
    if source_changed:
        warnings.append("Retained source changed during recovery discovery; refresh.")
    if after != discovery or source_changed:
        items = [
            replace(
                item, state="blocked", association="none", route_locator=None,
                target=None, observation_id=None, selected_evidence_id=None,
                student_id=None, logical_page=None, resolution_id=None,
                reason="Recovery authority changed during discovery; refresh.",
            )
            for item in items
        ]
    return RecoveryInventory(
        tuple(items), tuple((*discovery.warnings, *warnings)), inspected, coverage
    )
