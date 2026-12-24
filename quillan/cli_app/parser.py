"""Argument parser construction for the Quillan CLI."""

from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path

from quillan.cli_app.arguments import (
    StoreOnceAction,
    nonnegative_integer,
    positive_integer,
)
from quillan.cli_app.handlers.comments import (
    handle_comments_create,
    handle_comments_list,
    handle_comments_show,
)
from quillan.cli_app.handlers.dashboard import handle_review_dashboard
from quillan.cli_app.handlers.diagnostics import (
    handle_diagnostics_list,
    handle_diagnostics_show,
)
from quillan.cli_app.handlers.review_queue import handle_review_queue
from quillan.cli_app.handlers.resubmission_inbox import handle_resubmission_inbox
from quillan.cli_app.handlers.review_status import handle_review_status
from quillan.cli_app.handlers.review_workflow import handle_review_workflow_set_state
from quillan.cli_app.handlers.exports import (
    handle_assemble_feedback_batch,
    handle_export_class_summary,
    handle_export_feedback,
    handle_export_feedback_batch,
    handle_export_student_performance_summary,
    handle_export_standards_summary,
)
from quillan.cli_app.handlers.feedback import (
    handle_feedback_add_comment,
    handle_feedback_mark_composed,
    handle_feedback_set_options,
    handle_feedback_show,
    handle_feedback_use_reusable_comment,
)
from quillan.cli_app.handlers.decoding import handle_decode_scan
from quillan.cli_app.handlers.review import (
    handle_add_note,
)
from quillan.cli_app.handlers.requirements import (
    handle_requirements_list,
    handle_requirements_set_check,
    handle_requirements_set_outcome,
)
from quillan.cli_app.handlers.review_units import (
    handle_review_units_set,
    handle_review_units_show,
)
from quillan.cli_app.handlers.observations import (
    handle_observations_list,
    handle_observations_mark_complete,
    handle_observations_set,
)
from quillan.cli_app.handlers.pages import (
    handle_pages_exclude,
    handle_pages_list,
    handle_pages_mark_needs_rescan,
    handle_pages_restore,
)
from quillan.cli_app.handlers.printable_responses import (
    handle_printable_responses_generate,
)
from quillan.cli_app.handlers.ratings import (
    handle_ratings_list,
    handle_ratings_mark_complete,
    handle_ratings_set,
)
from quillan.cli_app.handlers.rosters import (
    handle_roster_add_student,
    handle_roster_create,
    handle_roster_remove_student,
    handle_roster_show,
    handle_roster_update_student,
    handle_roster_validate,
)
from quillan.cli_app.handlers.routing import handle_route_scan
from quillan.cli_app.handlers.scan_recovery import (
    handle_list_scan_recoveries,
    handle_preflight_scan_recovery,
    handle_recover_scan_review,
    handle_replay_scan_recovery,
)
from quillan.cli_app.handlers.scan_review import (
    handle_list_scan_review,
    handle_list_post_dispatch_review,
    handle_resolve_scan_review,
    handle_resolve_post_dispatch_review,
)
from quillan.cli_app.handlers.submissions import (
    handle_assemble_submissions,
    handle_create_plain_paper_submission,
    handle_list_submissions,
    handle_open_submission,
    handle_set_review_state,
)
from quillan.cli_app.handlers.academic_work import (
    handle_academic_work_register,
    handle_academic_work_show,
    handle_academic_work_update,
)
from quillan.cli_app.handlers.publication import (
    handle_publication_list,
    handle_publication_publish,
    handle_publication_rebuild_catalog,
    handle_publication_republish_after_withdrawal,
    handle_publication_show,
    handle_publication_status,
    handle_publication_supersede,
    handle_publication_withdraw,
)
from quillan.cli_app.handlers.manifest import (
    handle_manifest_generate,
    handle_manifest_list,
    handle_manifest_show,
    handle_manifest_validate,
)
from quillan.cli_app.handlers.assignments import (
    handle_assignment_create,
    handle_assignment_show,
    handle_assignment_validate as handle_canonical_assignment_validate,
)
from quillan.cli_app.handlers.assignment_copy import handle_assignment_copy
from quillan.cli_app.handlers.review_presets import (
    handle_review_preset_create,
    handle_review_preset_list,
    handle_review_preset_save_from_assignment,
    handle_review_preset_show,
    handle_review_preset_validate,
)
from quillan.cli_app.handlers.workspace import (
    handle_menu,
    handle_workspace_reset,
    handle_workspace_set,
    handle_workspace_show,
    handle_workspace_validate,
)
from quillan.academic_work_registration import (
    SUPPORTED_ACADEMIC_INTENTS,
    SUPPORTED_ACADEMIC_WORK_LIFECYCLES,
)
from quillan.focus_standard_comments import ALLOWED_PURPOSES
from quillan.review_workflow_state import REVIEW_WORKFLOW_STATES
from quillan._version import __version__

APP_DESCRIPTION = "Quillan: standards-based writing evidence capture"


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser and register command handlers."""
    parser = argparse.ArgumentParser(description=APP_DESCRIPTION)
    parser.add_argument(
        "--version",
        action="version",
        version=f"quillan {__version__}",
        help="Show the installed Quillan version and exit.",
    )
    subparsers = parser.add_subparsers(dest="command")

    dashboard_parser = subparsers.add_parser(
        "review-dashboard",
        help="Show a read-only assignment review dashboard.",
        description=(
            "Combine roster, submission, page, review, feedback-export, routed-"
            "evidence, and scan-review status without creating or modifying files."
        ),
    )
    _add_assignment_identity_arguments(dashboard_parser)
    dashboard_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Standard-output representation (default: text).",
    )
    dashboard_parser.set_defaults(handler=handle_review_dashboard)

    review_queue_parser = subparsers.add_parser(
        "review-queue",
        help="Show the deterministic roster-ordered review work queue.",
        description=(
            "Classify each roster student from current canonical assignment, "
            "submission, review, and feedback-export state without writing files."
        ),
    )
    _add_assignment_identity_arguments(review_queue_parser)
    review_queue_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Standard-output representation (default: text).",
    )
    review_queue_parser.set_defaults(handler=handle_review_queue)

    resubmission_inbox_parser = subparsers.add_parser(
        "resubmission-inbox",
        help="Show newer unresolved scanned evidence for one assignment.",
        description=(
            "Derive a read-only teacher inbox from canonical observations, "
            "submission evidence, review activity, and feedback-export metadata."
        ),
    )
    _add_assignment_identity_arguments(resubmission_inbox_parser)
    resubmission_inbox_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Standard-output representation (default: text).",
    )
    resubmission_inbox_parser.set_defaults(handler=handle_resubmission_inbox)

    review_status_parser = subparsers.add_parser(
        "review-status",
        help="Show compact read-only review status for one student.",
        description=(
            "Inspect one student's assignment, roster, routed evidence, submission, "
            "review workflow, artifact counts, and feedback-export freshness without writing files."
        ),
    )
    _add_submission_identity_arguments(review_status_parser)
    review_status_parser.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Standard-output representation (default: text).",
    )
    review_status_parser.set_defaults(handler=handle_review_status)

    review_workflow_parser = subparsers.add_parser(
        "review-workflow",
        help="Manage standards-based review workflow state in review.json.",
        description=(
            "Manage review.json.review_state. This is separate from the lightweight "
            "submission.json.submission_state model."
        ),
    )
    review_workflow_parser.set_defaults(
        handler=partial(_print_parser_help, review_workflow_parser)
    )
    review_workflow_subparsers = review_workflow_parser.add_subparsers(
        dest="review_workflow_command"
    )
    review_workflow_set_state_parser = review_workflow_subparsers.add_parser(
        "set-state",
        help="Manually override one student's review workflow state.",
        description=(
            "Manually override review.json.review_state without changing "
            "submission.json.submission_state. This workflow-only change does not "
            "infer or create review artifacts appropriate to the selected phase."
        ),
    )
    _add_submission_identity_arguments(review_workflow_set_state_parser)
    review_workflow_set_state_parser.add_argument(
        "--state",
        required=True,
        choices=REVIEW_WORKFLOW_STATES,
        help="Requested standards-based review workflow state.",
    )
    review_workflow_set_state_parser.add_argument(
        "--yes",
        required=True,
        action="store_true",
        help="Explicitly confirm this review.json workflow-state write.",
    )
    review_workflow_set_state_parser.set_defaults(
        handler=handle_review_workflow_set_state
    )

    assignment_parser = subparsers.add_parser(
        "assignment", help="Create, copy, show, and validate canonical assignments."
    )
    assignment_parser.set_defaults(
        handler=partial(_print_parser_help, assignment_parser)
    )
    assignment_subparsers = assignment_parser.add_subparsers(dest="assignment_command")
    assignment_create_parser = assignment_subparsers.add_parser(
        "create", help="Create a canonical workspace assignment config."
    )
    _add_assignment_identity_arguments(assignment_create_parser)
    assignment_create_parser.add_argument("--title", required=True)
    assignment_create_parser.add_argument(
        "--preset-id",
        action=StoreOnceAction,
        help=(
            "Use one exact reusable review-configuration preset. "
            "Do not combine with manual review-configuration flags."
        ),
    )
    assignment_create_parser.add_argument("--writing-type")
    prompt_group = assignment_create_parser.add_mutually_exclusive_group(required=True)
    prompt_group.add_argument("--prompt")
    prompt_group.add_argument("--prompt-file", type=Path)
    assignment_create_parser.add_argument("--standards-profile-id")
    assignment_create_parser.add_argument("--focus-standard-ids")
    assignment_create_parser.add_argument("--review-unit-type")
    assignment_create_parser.add_argument("--review-unit-singular")
    assignment_create_parser.add_argument("--review-unit-plural")
    assignment_create_parser.add_argument(
        "--rating-scale", choices=("default",)
    )
    assignment_create_parser.add_argument("--paragraphs-min", type=nonnegative_integer)
    assignment_create_parser.add_argument("--paragraphs-max", type=nonnegative_integer)
    assignment_create_parser.add_argument("--word-count-min", type=nonnegative_integer)
    assignment_create_parser.add_argument("--word-count-max", type=nonnegative_integer)
    assignment_create_parser.add_argument("--required-elements")
    assignment_create_parser.add_argument(
        "--allow-return-without-full-review", type=_boolean
    )
    assignment_create_parser.add_argument("--overwrite", action="store_true")
    confirmation = assignment_create_parser.add_mutually_exclusive_group()
    confirmation.add_argument("--yes", action="store_true")
    confirmation.add_argument("--dry-run", action="store_true")
    assignment_create_parser.set_defaults(handler=handle_assignment_create)

    assignment_copy_parser = assignment_subparsers.add_parser(
        "copy",
        help="Copy reusable configuration into a fresh assignment identity.",
        description=(
            "Build a new schema-v2 assignment from an exact canonical source "
            "assignment without copying submissions, evidence, reviews, exports, "
            "routes, manifests, registrations, or publication state."
        ),
    )
    assignment_copy_parser.add_argument(
        "--source-class-id",
        required=True,
        action=StoreOnceAction,
        help="Exact source class identifier.",
    )
    assignment_copy_parser.add_argument(
        "--source-assignment-id",
        required=True,
        action=StoreOnceAction,
        help="Exact source assignment identifier.",
    )
    assignment_copy_parser.add_argument(
        "--target-class-id",
        required=True,
        action="append",
        help="Target class identifier; repeat for multiple classes.",
    )
    assignment_copy_parser.add_argument(
        "--assignment-id",
        required=True,
        action=StoreOnceAction,
        help="Fresh target assignment identifier.",
    )
    assignment_copy_parser.add_argument(
        "--title",
        action=StoreOnceAction,
        help="Target title; omission reuses the source title.",
    )
    copy_prompt_group = assignment_copy_parser.add_mutually_exclusive_group()
    copy_prompt_group.add_argument(
        "--prompt",
        action=StoreOnceAction,
        help="Target student prompt; omission reuses the source prompt.",
    )
    copy_prompt_group.add_argument(
        "--prompt-file",
        type=Path,
        action=StoreOnceAction,
        help="Read the target student prompt from a UTF-8 file.",
    )
    copy_confirmation = assignment_copy_parser.add_mutually_exclusive_group()
    copy_confirmation.add_argument(
        "--yes",
        action="store_true",
        help="Explicitly confirm create-only persistence.",
    )
    copy_confirmation.add_argument(
        "--dry-run",
        action="store_true",
        help="Fully validate and preview without writing files.",
    )
    assignment_copy_parser.set_defaults(handler=handle_assignment_copy)

    assignment_show_parser = assignment_subparsers.add_parser(
        "show", help="Show a canonical workspace assignment config."
    )
    _add_assignment_identity_arguments(assignment_show_parser)
    assignment_show_parser.set_defaults(handler=handle_assignment_show)
    assignment_validate_parser = assignment_subparsers.add_parser(
        "validate", help="Validate a canonical assignment and workspace standards."
    )
    _add_assignment_identity_arguments(assignment_validate_parser)
    assignment_validate_parser.set_defaults(
        handler=handle_canonical_assignment_validate
    )


    review_preset_parser = subparsers.add_parser(
        "review-preset",
        help="Create, inspect, and validate reusable review configuration.",
        description=(
            "Manage Quillan workspace-level review-configuration presets. "
            "Presets contain assignment review configuration only; they do not "
            "contain student work, review judgments, feedback, or exports."
        ),
    )
    review_preset_parser.set_defaults(
        handler=partial(_print_parser_help, review_preset_parser)
    )
    review_preset_subparsers = review_preset_parser.add_subparsers(
        dest="review_preset_command"
    )

    review_preset_list_parser = review_preset_subparsers.add_parser(
        "list", help="List valid, invalid, and stale preset files."
    )
    review_preset_list_parser.set_defaults(handler=handle_review_preset_list)

    review_preset_show_parser = review_preset_subparsers.add_parser(
        "show", help="Show one exact current preset."
    )
    review_preset_show_parser.add_argument(
        "--preset-id", required=True, action=StoreOnceAction
    )
    review_preset_show_parser.set_defaults(handler=handle_review_preset_show)

    review_preset_validate_parser = review_preset_subparsers.add_parser(
        "validate", help="Validate one preset against current Core standards."
    )
    review_preset_validate_parser.add_argument(
        "--preset-id", required=True, action=StoreOnceAction
    )
    review_preset_validate_parser.set_defaults(
        handler=handle_review_preset_validate
    )

    review_preset_create_parser = review_preset_subparsers.add_parser(
        "create", help="Create a preset from explicit reusable configuration."
    )
    review_preset_create_parser.add_argument(
        "--preset-id", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument(
        "--title", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument(
        "--description", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument(
        "--writing-type", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument(
        "--standards-profile-id", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument(
        "--focus-standard-ids", required=True, action=StoreOnceAction
    )
    review_preset_create_parser.add_argument("--review-unit-type")
    review_preset_create_parser.add_argument("--review-unit-singular")
    review_preset_create_parser.add_argument("--review-unit-plural")
    review_preset_create_parser.add_argument(
        "--rating-scale", choices=("default",), default="default"
    )
    review_preset_create_parser.add_argument(
        "--paragraphs-min", type=nonnegative_integer
    )
    review_preset_create_parser.add_argument(
        "--paragraphs-max", type=nonnegative_integer
    )
    review_preset_create_parser.add_argument(
        "--word-count-min", type=nonnegative_integer
    )
    review_preset_create_parser.add_argument(
        "--word-count-max", type=nonnegative_integer
    )
    review_preset_create_parser.add_argument("--required-elements")
    review_preset_create_parser.add_argument(
        "--allow-return-without-full-review", type=_boolean
    )
    preset_create_confirmation = (
        review_preset_create_parser.add_mutually_exclusive_group()
    )
    preset_create_confirmation.add_argument("--yes", action="store_true")
    preset_create_confirmation.add_argument("--dry-run", action="store_true")
    review_preset_create_parser.set_defaults(
        handler=handle_review_preset_create
    )

    review_preset_source_parser = review_preset_subparsers.add_parser(
        "save-from-assignment",
        help="Create a preset from one exact canonical assignment.",
    )
    review_preset_source_parser.add_argument(
        "--source-class-id", required=True, action=StoreOnceAction
    )
    review_preset_source_parser.add_argument(
        "--source-assignment-id", required=True, action=StoreOnceAction
    )
    review_preset_source_parser.add_argument(
        "--preset-id", required=True, action=StoreOnceAction
    )
    review_preset_source_parser.add_argument(
        "--title", required=True, action=StoreOnceAction
    )
    review_preset_source_parser.add_argument(
        "--description", required=True, action=StoreOnceAction
    )
    preset_source_confirmation = (
        review_preset_source_parser.add_mutually_exclusive_group()
    )
    preset_source_confirmation.add_argument("--yes", action="store_true")
    preset_source_confirmation.add_argument("--dry-run", action="store_true")
    review_preset_source_parser.set_defaults(
        handler=handle_review_preset_save_from_assignment
    )

    academic_work_parser = subparsers.add_parser(
        "academic-work",
        help="Explicitly register managed assignments as Core Academic Work.",
        description=(
            "Inspect, register, or update Core Academic Work Registration for one "
            "existing canonical Quillan assignment. Registration is explicit and "
            "does not publish results or create a Grade."
        ),
    )
    academic_work_parser.set_defaults(
        handler=partial(_print_parser_help, academic_work_parser)
    )
    academic_work_subparsers = academic_work_parser.add_subparsers(
        dest="academic_work_command"
    )

    academic_work_show_parser = academic_work_subparsers.add_parser(
        "show", help="Show the current Core Academic Work Registration."
    )
    _add_academic_work_identity_options(academic_work_show_parser)
    academic_work_show_parser.set_defaults(handler=handle_academic_work_show)

    academic_work_register_parser = academic_work_subparsers.add_parser(
        "register",
        help="Create revision 1 or exactly replay an existing registration.",
    )
    _add_academic_work_identity_options(academic_work_register_parser)
    academic_work_register_parser.add_argument(
        "--academic-intent",
        required=True,
        choices=SUPPORTED_ACADEMIC_INTENTS,
        action=StoreOnceAction,
        help="Explicit Core academic intent.",
    )
    academic_work_register_parser.add_argument(
        "--lifecycle",
        required=True,
        choices=SUPPORTED_ACADEMIC_WORK_LIFECYCLES,
        action=StoreOnceAction,
        help="Explicit Core registration lifecycle.",
    )
    academic_work_register_parser.set_defaults(handler=handle_academic_work_register)

    academic_work_update_parser = academic_work_subparsers.add_parser(
        "update",
        help="Update registration using an explicit expected current revision.",
    )
    _add_academic_work_identity_options(academic_work_update_parser)
    academic_work_update_parser.add_argument(
        "--academic-intent",
        required=True,
        choices=SUPPORTED_ACADEMIC_INTENTS,
        action=StoreOnceAction,
        help="Explicit Core academic intent.",
    )
    academic_work_update_parser.add_argument(
        "--lifecycle",
        required=True,
        choices=SUPPORTED_ACADEMIC_WORK_LIFECYCLES,
        action=StoreOnceAction,
        help="Explicit Core registration lifecycle.",
    )
    academic_work_update_parser.add_argument(
        "--expected-current-revision",
        required=True,
        type=positive_integer,
        action=StoreOnceAction,
        help="Exact Core registration revision observed before this update.",
    )
    academic_work_update_parser.set_defaults(handler=handle_academic_work_update)

    publication_parser = subparsers.add_parser(
        "publication",
        help="Manage explicit Core publication lifecycle state.",
        description=(
            "Inspect, publish, supersede, republish, withdraw, or reconcile Core "
            "publication state for immutable Quillan Academic Result Manifests. "
            "Publication is explicit and does not calculate a Grade."
        ),
    )
    publication_parser.set_defaults(
        handler=partial(_print_parser_help, publication_parser)
    )
    publication_subparsers = publication_parser.add_subparsers(
        dest="publication_command"
    )

    publication_status_parser = publication_subparsers.add_parser(
        "status",
        help="Show privacy-safe producer/Core publication-series status.",
    )
    _add_academic_work_identity_options(publication_status_parser)
    publication_status_parser.set_defaults(handler=handle_publication_status)

    publication_list_parser = publication_subparsers.add_parser(
        "list",
        help="List canonical Core publications with privacy-safe metadata.",
    )
    _add_academic_work_identity_options(publication_list_parser)
    publication_list_parser.set_defaults(handler=handle_publication_list)

    publication_show_parser = publication_subparsers.add_parser(
        "show",
        help="Show one exact canonical Core publication.",
    )
    _add_academic_work_identity_options(publication_show_parser)
    publication_show_parser.add_argument(
        "--publication-id",
        required=True,
        action=StoreOnceAction,
        help="Exact Core Publication Record identifier.",
    )
    publication_show_parser.set_defaults(handler=handle_publication_show)

    publication_publish_parser = publication_subparsers.add_parser(
        "publish",
        help="Publish or exactly replay the selected immutable producer head.",
    )
    _add_academic_work_identity_options(publication_publish_parser)
    publication_publish_parser.add_argument(
        "--revision",
        required=True,
        type=positive_integer,
        action=StoreOnceAction,
        help="Exact immutable producer-head revision.",
    )
    publication_publish_parser.set_defaults(handler=handle_publication_publish)

    publication_supersede_parser = publication_subparsers.add_parser(
        "supersede",
        help="Supersede one exact nonwithdrawn canonical Core head.",
    )
    _add_academic_work_identity_options(publication_supersede_parser)
    publication_supersede_parser.add_argument(
        "--revision",
        required=True,
        type=positive_integer,
        action=StoreOnceAction,
        help="Exact immutable producer-head successor revision.",
    )
    publication_supersede_parser.add_argument(
        "--expected-current-publication-id",
        required=True,
        action=StoreOnceAction,
        help="Exact canonical Core series head observed before supersession.",
    )
    publication_supersede_parser.set_defaults(handler=handle_publication_supersede)

    publication_republish_parser = publication_subparsers.add_parser(
        "republish-after-withdrawal",
        help="Explicitly resume publication after one withdrawn canonical head.",
    )
    _add_academic_work_identity_options(publication_republish_parser)
    publication_republish_parser.add_argument(
        "--expected-current-publication-id",
        required=True,
        action=StoreOnceAction,
        help="Exact withdrawn canonical Core head observed before republication.",
    )
    publication_republish_parser.set_defaults(
        handler=handle_publication_republish_after_withdrawal
    )

    publication_withdraw_parser = publication_subparsers.add_parser(
        "withdraw",
        help="Withdraw one exact canonical Core publication.",
    )
    _add_academic_work_identity_options(publication_withdraw_parser)
    publication_withdraw_parser.add_argument(
        "--publication-id",
        required=True,
        action=StoreOnceAction,
        help="Exact Core Publication Record identifier to withdraw.",
    )
    publication_withdraw_parser.add_argument(
        "--reason",
        required=True,
        action=StoreOnceAction,
        help="Required withdrawal reason; it is accepted but not echoed.",
    )
    publication_withdraw_parser.set_defaults(handler=handle_publication_withdraw)

    publication_rebuild_parser = publication_subparsers.add_parser(
        "rebuild-catalog",
        help="Rebuild Core's full disposable academic catalog.",
    )
    publication_rebuild_parser.set_defaults(handler=handle_publication_rebuild_catalog)

    manifest_parser = subparsers.add_parser(
        "manifest",
        help="Create and inspect immutable Quillan Academic Result Manifests.",
        description=(
            "List, show, validate, or explicitly generate immutable producer-owned "
            "Academic Result Manifest revisions. Generation does not publish through "
            "Core and does not create a Grade."
        ),
    )
    manifest_parser.set_defaults(
        handler=partial(_print_parser_help, manifest_parser)
    )
    manifest_subparsers = manifest_parser.add_subparsers(
        dest="manifest_command"
    )

    manifest_list_parser = manifest_subparsers.add_parser(
        "list",
        help="List immutable manifest revisions with privacy-minimized metadata.",
    )
    _add_academic_work_identity_options(manifest_list_parser)
    manifest_list_parser.set_defaults(handler=handle_manifest_list)

    manifest_show_parser = manifest_subparsers.add_parser(
        "show",
        help="Show privacy-minimized metadata for one immutable revision.",
    )
    _add_academic_work_identity_options(manifest_show_parser)
    manifest_show_parser.add_argument(
        "--revision",
        required=True,
        type=positive_integer,
        action=StoreOnceAction,
        help="Exact immutable manifest revision.",
    )
    manifest_show_parser.set_defaults(handler=handle_manifest_show)

    manifest_validate_parser = manifest_subparsers.add_parser(
        "validate",
        help="Strictly validate one immutable producer revision.",
    )
    _add_academic_work_identity_options(manifest_validate_parser)
    manifest_validate_parser.add_argument(
        "--revision",
        required=True,
        type=positive_integer,
        action=StoreOnceAction,
        help="Exact immutable manifest revision.",
    )
    manifest_validate_parser.set_defaults(handler=handle_manifest_validate)

    manifest_generate_parser = manifest_subparsers.add_parser(
        "generate",
        help="Generate the required next revision or byte-exactly replay the head.",
    )
    _add_academic_work_identity_options(manifest_generate_parser)
    manifest_generate_parser.set_defaults(handler=handle_manifest_generate)

    diagnostics_parser = subparsers.add_parser(
        "diagnostics",
        help="Inspect recent privacy-minimized Quillan-local diagnostic events.",
        description=(
            "Read bounded immutable local troubleshooting events. "
            "Inspection is read-only and never mutates diagnostic state."
        ),
    )
    diagnostics_parser.set_defaults(
        handler=partial(_print_parser_help, diagnostics_parser)
    )
    diagnostics_subparsers = diagnostics_parser.add_subparsers(
        dest="diagnostics_command"
    )

    diagnostics_list_parser = diagnostics_subparsers.add_parser(
        "list",
        help="List recent local diagnostic events with bounded safe metadata.",
    )
    diagnostics_list_parser.add_argument(
        "--limit",
        type=positive_integer,
        default=50,
        help="Maximum recent events to show (default: 50; hard maximum: 200).",
    )
    diagnostics_list_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Standard-output representation (default: text).",
    )
    diagnostics_list_parser.set_defaults(handler=handle_diagnostics_list)

    diagnostics_show_parser = diagnostics_subparsers.add_parser(
        "show",
        help="Show one exact immutable local diagnostic event.",
    )
    diagnostics_show_parser.add_argument(
        "--event-id",
        required=True,
        action=StoreOnceAction,
        help="Exact opaque diagnostic event identifier.",
    )
    diagnostics_show_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Standard-output representation (default: text).",
    )
    diagnostics_show_parser.set_defaults(handler=handle_diagnostics_show)

    printable_responses_parser = subparsers.add_parser(
        "printable-responses",
        help="Generate canonical printable response class packets.",
    )
    printable_responses_parser.set_defaults(
        handler=partial(_print_parser_help, printable_responses_parser)
    )
    printable_responses_subparsers = printable_responses_parser.add_subparsers(
        dest="printable_responses_command"
    )
    printable_responses_generate_parser = printable_responses_subparsers.add_parser(
        "generate",
        help="Generate one combined packet from a canonical assignment and roster.",
    )
    _add_assignment_identity_arguments(printable_responses_generate_parser)
    printable_responses_generate_parser.add_argument(
        "--pages-per-student",
        type=positive_integer,
        default=1,
        metavar="N",
        help="Number of numbered response pages per roster student (default: 1).",
    )
    printable_responses_generate_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace the existing canonical packet; requires --yes.",
    )
    printable_confirmation = (
        printable_responses_generate_parser.add_mutually_exclusive_group(required=True)
    )
    printable_confirmation.add_argument(
        "--yes", action="store_true", help="Confirm PDF generation."
    )
    printable_confirmation.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report without writing files.",
    )
    printable_responses_generate_parser.set_defaults(
        handler=handle_printable_responses_generate
    )

    requirements_parser = subparsers.add_parser(
        "requirements",
        help="Review assignment minimum requirements for one assembled submission.",
        description=(
            "List and record teacher-entered minimum-requirement judgments for "
            "one canonical assembled submission. These commands do not inspect "
            "student writing or infer checks or outcomes."
        ),
    )
    requirements_parser.set_defaults(
        handler=partial(_print_parser_help, requirements_parser)
    )
    requirements_subparsers = requirements_parser.add_subparsers(
        dest="requirements_command"
    )
    requirements_list_parser = requirements_subparsers.add_parser(
        "list",
        help="List configured requirements and current teacher-entered status.",
        description=(
            "Read the canonical assignment, assembled submission manifest, and "
            "optional review record without writing any files."
        ),
    )
    _add_submission_identity_arguments(requirements_list_parser)
    requirements_list_parser.set_defaults(handler=handle_requirements_list)

    requirements_check_parser = requirements_subparsers.add_parser(
        "set-check",
        help="Create or update one configured teacher-entered check.",
        description=(
            "Resolve a requirement key from the canonical assignment and record "
            "the teacher's explicit met/not-met judgment in canonical review.json."
        ),
    )
    _add_submission_identity_arguments(requirements_check_parser)
    requirements_check_parser.add_argument(
        "--requirement-key",
        required=True,
        help="Configured key, such as paragraphs_min or required_elements:thesis.",
    )
    requirements_check_parser.add_argument(
        "--met",
        required=True,
        type=_boolean,
        metavar="true|false",
        help="Explicit teacher judgment: true or false.",
    )
    requirements_check_parser.add_argument(
        "--note",
        help="Optional nonblank teacher note; omission clears an earlier note.",
    )
    requirements_check_parser.set_defaults(handler=handle_requirements_set_check)

    requirements_outcome_parser = requirements_subparsers.add_parser(
        "set-outcome",
        help="Set an eligible teacher-selected overall outcome.",
        description=(
            "Set met, unmet_continue_review, or returned_without_full_review "
            "after validating configured checks and canonical assignment policy."
        ),
    )
    _add_submission_identity_arguments(requirements_outcome_parser)
    requirements_outcome_parser.add_argument(
        "--outcome",
        required=True,
        choices=(
            "met",
            "unmet_continue_review",
            "returned_without_full_review",
        ),
        help="Explicit teacher-selected outcome.",
    )
    requirements_outcome_parser.add_argument(
        "--note",
        help=(
            "Optional nonblank teacher note; required when returning without "
            "full standards review."
        ),
    )
    requirements_outcome_parser.set_defaults(handler=handle_requirements_set_outcome)

    review_units_parser = subparsers.add_parser(
        "review-units",
        help="Display or replace review units for one assembled submission.",
        description=(
            "Display or explicitly replace canonical review units without inspecting "
            "student evidence or inferring unit boundaries."
        ),
    )
    review_units_parser.set_defaults(
        handler=partial(_print_parser_help, review_units_parser)
    )
    review_units_subparsers = review_units_parser.add_subparsers(
        dest="review_units_command"
    )
    review_units_show_parser = review_units_subparsers.add_parser(
        "show", help="Display current review units without writing files."
    )
    _add_submission_identity_arguments(review_units_show_parser)
    review_units_show_parser.set_defaults(handler=handle_review_units_show)

    review_units_set_parser = review_units_subparsers.add_parser(
        "set", help="Replace all review units from a count or JSON file."
    )
    _add_submission_identity_arguments(review_units_set_parser)
    review_units_source = review_units_set_parser.add_mutually_exclusive_group(
        required=True
    )
    review_units_source.add_argument(
        "--count",
        type=positive_integer,
        help="Create canonical units with sequences 1 through COUNT.",
    )
    review_units_source.add_argument(
        "--units",
        type=Path,
        help="UTF-8 JSON file containing constrained review-unit definitions.",
    )
    review_units_set_parser.set_defaults(handler=handle_review_units_set)

    observations_parser = subparsers.add_parser(
        "observations",
        help="List, record, and complete review-unit Focus Standard observations.",
        description=(
            "List, record, or explicitly complete teacher-entered Focus Standard "
            "observations without inspecting evidence or inferring judgments."
        ),
    )
    observations_parser.set_defaults(
        handler=partial(_print_parser_help, observations_parser)
    )
    observations_subparsers = observations_parser.add_subparsers(
        dest="observations_command"
    )
    observations_list_parser = observations_subparsers.add_parser(
        "list", help="List all current unit-standard observation pairs."
    )
    _add_submission_identity_arguments(observations_list_parser)
    observations_list_parser.set_defaults(handler=handle_observations_list)

    observations_set_parser = observations_subparsers.add_parser(
        "set", help="Create or replace one teacher-entered observation."
    )
    _add_submission_identity_arguments(observations_set_parser)
    observations_set_parser.add_argument("--unit-id", required=True)
    observations_set_parser.add_argument("--standard-id", required=True)
    observations_set_parser.add_argument(
        "--applicable", required=True, type=_true_false, metavar="true|false"
    )
    observations_set_parser.add_argument(
        "--evidence-present", type=_true_false, metavar="true|false"
    )
    observations_set_parser.add_argument(
        "--rating", type=int, help="Optional assignment-scale unit-level rating."
    )
    observations_set_parser.add_argument("--rationale")
    observations_set_parser.add_argument(
        "--include-in-feedback", type=_true_false, metavar="true|false"
    )
    observations_set_parser.set_defaults(handler=handle_observations_set)

    observations_complete_parser = observations_subparsers.add_parser(
        "mark-complete",
        help="Explicitly complete observations, including when pairs are unobserved.",
        description=(
            "Explicitly mark the observation phase complete for an existing review "
            "with defined units. Missing observations do not block completion and "
            "none are created automatically; only canonical review workflow state "
            "is changed."
        ),
    )
    _add_submission_identity_arguments(observations_complete_parser)
    observations_complete_parser.add_argument(
        "--yes",
        required=True,
        action="store_true",
        help="Explicitly confirm completion without prompting.",
    )
    observations_complete_parser.set_defaults(
        handler=handle_observations_mark_complete
    )

    ratings_parser = subparsers.add_parser(
        "ratings",
        help="List, record, and complete overall Focus Standard ratings.",
        description=(
            "Display or record explicit teacher-entered overall Focus Standard "
            "ratings without inspecting evidence or inferring judgments."
        ),
    )
    ratings_parser.set_defaults(handler=partial(_print_parser_help, ratings_parser))
    ratings_subparsers = ratings_parser.add_subparsers(dest="ratings_command")

    ratings_list_parser = ratings_subparsers.add_parser(
        "list", help="List assignment Focus Standards and current overall ratings."
    )
    _add_submission_identity_arguments(ratings_list_parser)
    ratings_list_parser.set_defaults(handler=handle_ratings_list)

    ratings_set_parser = ratings_subparsers.add_parser(
        "set", help="Create or replace one teacher-entered overall rating."
    )
    _add_submission_identity_arguments(ratings_set_parser)
    ratings_set_parser.add_argument("--standard-id", required=True)
    ratings_set_parser.add_argument(
        "--rating",
        required=True,
        type=int,
        help="Integer value from the assignment-owned rating scale.",
    )
    ratings_set_parser.add_argument(
        "--rationale",
        help="Optional teacher rationale; omission or blank text clears it.",
    )
    ratings_set_parser.add_argument(
        "--include-in-feedback",
        required=True,
        type=_true_false,
        metavar="true|false",
        help="Required explicit teacher choice: true or false.",
    )
    ratings_set_parser.set_defaults(handler=handle_ratings_set)

    ratings_complete_parser = ratings_subparsers.add_parser(
        "mark-complete",
        help="Explicitly mark overall ratings complete, including when ratings are missing.",
    )
    _add_submission_identity_arguments(ratings_complete_parser)
    ratings_complete_parser.add_argument(
        "--yes",
        required=True,
        action="store_true",
        help="Explicitly confirm completion without prompting.",
    )
    ratings_complete_parser.set_defaults(handler=handle_ratings_mark_complete)

    feedback_parser = subparsers.add_parser(
        "feedback",
        help="Display and compose student-facing Focus Standard feedback.",
        description=(
            "Display or explicitly compose Focus Standard feedback for one "
            "assembled submission. Composition does not inspect evidence, generate "
            "language, or export feedback."
        ),
    )
    feedback_parser.set_defaults(handler=partial(_print_parser_help, feedback_parser))
    feedback_subparsers = feedback_parser.add_subparsers(dest="feedback_command")

    feedback_show_parser = feedback_subparsers.add_parser(
        "show", help="Display current feedback choices without writing files."
    )
    _add_submission_identity_arguments(feedback_show_parser)
    feedback_show_parser.set_defaults(handler=handle_feedback_show)

    feedback_options_parser = feedback_subparsers.add_parser(
        "set-options", help="Replace feedback options for one Focus Standard."
    )
    _add_submission_identity_arguments(feedback_options_parser)
    feedback_options_parser.add_argument("--standard-id", required=True)
    feedback_options_parser.add_argument(
        "--include-overall-rating",
        required=True,
        type=_true_false,
        metavar="true|false",
    )
    feedback_options_parser.add_argument(
        "--include-overall-rationale",
        required=True,
        type=_true_false,
        metavar="true|false",
    )
    feedback_options_parser.add_argument(
        "--observation-ids",
        help="Comma-separated eligible observation IDs; omission clears the selection.",
    )
    feedback_options_parser.set_defaults(handler=handle_feedback_set_options)

    feedback_comment_parser = feedback_subparsers.add_parser(
        "add-comment",
        help="Add one exact teacher-authored feedback comment.",
        description=(
            "Add exact teacher-authored text. When saving for reuse, remove all "
            "student-specific details from the separately approved reusable text."
        ),
    )
    _add_submission_identity_arguments(feedback_comment_parser)
    feedback_comment_parser.add_argument("--standard-id", required=True)
    feedback_comment_parser.add_argument("--text", required=True)
    feedback_comment_parser.add_argument(
        "--include-in-feedback", required=True, type=_true_false, metavar="true|false"
    )
    feedback_comment_parser.add_argument("--save-for-reuse", action="store_true")
    feedback_comment_parser.add_argument("--reusable-label")
    feedback_comment_parser.add_argument("--reusable-text")
    feedback_comment_parser.add_argument("--purpose")
    feedback_comment_parser.add_argument("--teacher-tags")
    feedback_comment_parser.add_argument(
        "--tag-current-rating", type=_true_false, metavar="true|false"
    )
    feedback_comment_parser.set_defaults(handler=handle_feedback_add_comment)

    feedback_reusable_parser = feedback_subparsers.add_parser(
        "use-reusable-comment",
        help="Copy one compatible reusable comment as a stable review snapshot.",
    )
    _add_submission_identity_arguments(feedback_reusable_parser)
    feedback_reusable_parser.add_argument("--standard-id", required=True)
    feedback_reusable_parser.add_argument("--comment-set-id", required=True)
    feedback_reusable_parser.add_argument("--comment-id", required=True)
    feedback_reusable_parser.add_argument(
        "--include-in-feedback", required=True, type=_true_false, metavar="true|false"
    )
    feedback_reusable_parser.set_defaults(handler=handle_feedback_use_reusable_comment)

    feedback_complete_parser = feedback_subparsers.add_parser(
        "mark-composed",
        help="Explicitly mark feedback composed; missing content produces warnings.",
    )
    _add_submission_identity_arguments(feedback_complete_parser)
    feedback_complete_parser.add_argument(
        "--yes",
        action="store_true",
        help="Explicitly confirm completion without prompting.",
    )
    feedback_complete_parser.set_defaults(handler=handle_feedback_mark_composed)

    roster_parser = subparsers.add_parser(
        "roster",
        help="Inspect rosters and preview edits. Use Home option 3 to save.",
        description=(
            "Preview changes with --dry-run. Native saves pending qualification. Student IDs "
            "are strings and leading zeros are preserved."
        ),
    )
    roster_parser.set_defaults(handler=partial(_print_parser_help, roster_parser))
    roster_subparsers = roster_parser.add_subparsers(dest="roster_command")

    roster_create_parser = roster_subparsers.add_parser(
        "create",
        help="Validate a CSV with --dry-run. Use Home option 3 for creation.",
    )
    roster_create_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_create_parser.add_argument(
        "--input", type=Path, required=True, help="Source roster CSV path."
    )
    roster_create_parser.add_argument(
        "--school-year",
        help="Consecutive school year (YYYY-YYYY); defaults to the active year.",
    )
    roster_create_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Unsupported. Quillan refuses paired overwrites.",
    )
    _add_write_confirmation(roster_create_parser)
    roster_create_parser.set_defaults(handler=handle_roster_create)

    roster_show_parser = roster_subparsers.add_parser(
        "show", help="Display every canonical roster column without writing."
    )
    roster_show_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_show_parser.set_defaults(handler=handle_roster_show)

    roster_validate_parser = roster_subparsers.add_parser(
        "validate", help="Validate canonical roster.csv and existing class.json."
    )
    roster_validate_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_validate_parser.set_defaults(handler=handle_roster_validate)

    roster_add_parser = roster_subparsers.add_parser(
        "add-student",
        help="Append one string-ID student; leading zeros are preserved.",
    )
    roster_add_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_add_parser.add_argument(
        "--student-id", required=True, help="String student ID; leading zeros remain."
    )
    roster_add_parser.add_argument("--last-name", required=True)
    roster_add_parser.add_argument("--first-name", required=True)
    roster_add_parser.add_argument("--period", required=True)
    _add_optional_roster_fields(roster_add_parser)
    _add_write_confirmation(roster_add_parser)
    roster_add_parser.set_defaults(handler=handle_roster_add_student)

    roster_update_parser = roster_subparsers.add_parser(
        "update-student",
        help="Update one student while preserving its stable string student_id.",
        description=(
            "Update an active-roster student. The positional student_id is stable "
            "and cannot be changed."
        ),
    )
    roster_update_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_update_parser.add_argument(
        "student_id", help="Stable string student ID; leading zeros remain."
    )
    roster_update_parser.add_argument("--last-name")
    roster_update_parser.add_argument("--first-name")
    roster_update_parser.add_argument("--period")
    _add_optional_roster_fields(roster_update_parser)
    _add_write_confirmation(roster_update_parser)
    roster_update_parser.set_defaults(handler=handle_roster_update_student)

    roster_remove_parser = roster_subparsers.add_parser(
        "remove-student",
        help="Review removal from the active roster.",
        description=(
            "Remove a student only from the active roster. Historical evidence and "
            "all other class/module data are retained."
        ),
    )
    roster_remove_parser.add_argument("class_id", help="Canonical class identifier.")
    roster_remove_parser.add_argument(
        "student_id", help="Exact string student ID; leading zeros remain."
    )
    _add_write_confirmation(roster_remove_parser)
    roster_remove_parser.set_defaults(handler=handle_roster_remove_student)

    route_scan_parser = subparsers.add_parser(
        "route-scan",
        help="Retain scans once and dispatch PDS2 QR locators through Core.",
        description=(
            "Retain one supported image/PDF or each supported direct child of a "
            "folder exactly once, then detect PDS2 QR text and dispatch ordered "
            "physical pages through the installed PDS Core module registry."
        ),
    )
    route_scan_parser.add_argument(
        "source_file",
        type=Path,
        help="Path to a supported scan file or direct-child scan folder.",
    )
    route_scan_parser.set_defaults(handler=handle_route_scan)

    list_scan_review_parser = subparsers.add_parser(
        "list-scan-review",
        help="List unresolved and deferred Quillan scan review items.",
        description=(
            "List valid Quillan routing-review records. Resolved records are "
            "hidden unless --include-resolved is supplied."
        ),
    )
    list_scan_review_parser.add_argument(
        "--include-resolved",
        action="store_true",
        help="Include review items whose latest resolution is resolved.",
    )
    list_scan_review_parser.add_argument(
        "--limit",
        type=positive_integer,
        help="Show at most this many matching review items.",
    )
    list_scan_review_parser.add_argument("--class-id", help="Filter by class ID.")
    list_scan_review_parser.add_argument(
        "--assignment-id", help="Filter by assignment ID."
    )
    list_scan_review_parser.add_argument(
        "--failure-category", help="Filter by shared failure category."
    )
    list_scan_review_parser.set_defaults(handler=handle_list_scan_review)

    resolve_scan_review_parser = subparsers.add_parser(
        "resolve-scan-review",
        help="Resolve or defer one Quillan scan review item.",
        description=(
            "Write a new immutable shared resolution record for one valid "
            "Quillan routing-review failure."
        ),
    )
    resolve_scan_review_parser.add_argument("failure_id", help="Failure identifier.")
    resolve_scan_review_parser.add_argument(
        "--action",
        required=True,
        choices=(
            "route_selected",
            "route_corrected",
            "evidence_filed",
            "rescan_needed",
            "cannot_route",
            "dismissed_duplicate",
            "deferred",
            "other",
            # Explicitly documented teacher-facing aliases.
            "defer",
            "mixed_assignment",
        ),
        help="Teacher-selected resolution action.",
    )
    resolve_scan_review_parser.add_argument(
        "--message",
        help="Teacher message. Required for action 'other'; defaults otherwise.",
    )
    resolve_scan_review_parser.add_argument(
        "--evidence-path",
        help=(
            "Optional workspace-relative evidence path for evidence_filed; "
            "it must be an existing ordinary non-link file in the affected work."
        ),
    )
    resolve_scan_review_parser.add_argument(
        "--route-id",
        help="Exact registered PDS2 route ID for a route action.",
    )
    resolve_scan_review_parser.add_argument(
        "--route-class-id",
        help=(
            "Canonical class ID for a route action; may default from a "
            "work-scoped failure."
        ),
    )
    resolve_scan_review_parser.add_argument(
        "--route-assignment-id",
        help=(
            "Canonical assignment ID for a route action; may default from a "
            "work-scoped failure."
        ),
    )
    resolve_scan_review_parser.set_defaults(handler=handle_resolve_scan_review)

    list_recoveries_parser = subparsers.add_parser(
        "list-scan-recoveries",
        help="List unresolved and historical retained-page recovery states (read-only).",
        description=(
            "Discover Quillan failed scan pages and current verified historical "
            "evidence status without scanning QR payloads or writing state."
        ),
    )
    list_recoveries_parser.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Choose a human-readable summary or schema-1 machine-readable JSON.",
    )
    list_recoveries_parser.set_defaults(handler=handle_list_scan_recoveries)

    preflight_recovery_parser = subparsers.add_parser(
        "preflight-scan-recovery",
        help="Verify one retained physical page and exact route without writes.",
        description=(
            "Read-only preflight for an explicitly named registered Quillan route "
            "or deliberately selected latest recorded teacher route."
        ),
    )
    preflight_recovery_parser.add_argument("failure_id", help="Exact failure ID.")
    preflight_recovery_parser.add_argument(
        "--recorded-route", action="store_true",
        help="Reuse only the latest validated historical route decision.",
    )
    preflight_recovery_parser.add_argument(
        "--route-id", help="Exact registered route ID for explicit preflight."
    )
    preflight_recovery_parser.add_argument(
        "--route-class-id", help="Exact registered route class ID."
    )
    preflight_recovery_parser.add_argument(
        "--route-assignment-id", help="Exact registered route assignment ID."
    )
    preflight_recovery_parser.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output text or schema-1 JSON without writing state.",
    )
    preflight_recovery_parser.set_defaults(handler=handle_preflight_scan_recovery)

    recover_review_parser = subparsers.add_parser(
        "recover-scan-review",
        help="Recover a failed retained physical page through an explicit route.",
        description=(
            "Requires exact registered route identity and --yes. Revalidates, "
            "dispatches, persists and assembles existing Quillan evidence."
        ),
    )
    recover_review_parser.add_argument("failure_id", help="Exact failure ID.")
    recover_review_parser.add_argument(
        "--route-id", required=True, help="Exact registered route ID."
    )
    recover_review_parser.add_argument(
        "--route-class-id", required=True, help="Exact route class ID."
    )
    recover_review_parser.add_argument(
        "--route-assignment-id", required=True, help="Exact route assignment ID."
    )
    recover_review_parser.add_argument(
        "--yes", action="store_true",
        help="Explicitly authorize recovery evidence and submission writes.",
    )
    recover_review_parser.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output text or schema-1 completion JSON.",
    )
    recover_review_parser.set_defaults(handler=handle_recover_scan_review)

    replay_recovery_parser = subparsers.add_parser(
        "replay-scan-recovery",
        help="Replay one exact latest historical teacher route decision.",
        description=(
            "Requires the expected immutable resolution ID and --yes. Never "
            "automatically replays multiple decisions or modifies Core history."
        ),
    )
    replay_recovery_parser.add_argument("failure_id", help="Exact failure ID.")
    replay_recovery_parser.add_argument(
        "--expected-resolution-id", required=True,
        help="Exact immutable latest route-resolution ID that the teacher confirmed.",
    )
    replay_recovery_parser.add_argument(
        "--yes", action="store_true",
        help="Explicitly authorize recovery evidence and submission writes.",
    )
    replay_recovery_parser.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output text or schema-1 completion JSON.",
    )
    replay_recovery_parser.set_defaults(handler=handle_replay_scan_recovery)

    list_post_dispatch_parser = subparsers.add_parser(
        "list-post-dispatch-review",
        help="List Quillan-owned post-dispatch review occurrences.",
        description=(
            "List immutable post-dispatch occurrences from one selected "
            "module-qualified Quillan assignment. Resolved occurrences are "
            "hidden unless --include-resolved is supplied; deferred occurrences "
            "remain visible."
        ),
    )
    _add_assignment_identity_arguments(list_post_dispatch_parser)
    list_post_dispatch_parser.add_argument(
        "--include-resolved",
        action="store_true",
        help="Include occurrences whose latest resolution is resolved.",
    )
    list_post_dispatch_parser.add_argument(
        "--limit",
        type=positive_integer,
        help="Show at most this many matching occurrences.",
    )
    list_post_dispatch_parser.add_argument(
        "--category",
        help="Filter by exact Quillan post-dispatch category.",
    )
    list_post_dispatch_parser.set_defaults(handler=handle_list_post_dispatch_review)

    resolve_post_dispatch_parser = subparsers.add_parser(
        "resolve-post-dispatch-review",
        help="Resolve or defer one Quillan post-dispatch occurrence.",
        description=(
            "Append one Quillan-owned resolution beneath the selected "
            "module-qualified work root. The immutable occurrence and all "
            "evidence, observations, scans, manifests, and reviews are retained."
        ),
    )
    _add_assignment_identity_arguments(resolve_post_dispatch_parser)
    resolve_post_dispatch_parser.add_argument("failure_id", help="Occurrence failure ID.")
    resolve_post_dispatch_parser.add_argument(
        "--action",
        required=True,
        choices=(
            "rescan_needed",
            "record_corrected",
            "cannot_recover",
            "dismissed_duplicate",
            "deferred",
            "other",
        ),
        help=(
            "Explicit teacher-selected post-dispatch resolution action. "
            "Successful retry resolution is available only from the interactive "
            "workflow after a current shared-service retry succeeds."
        ),
    )
    resolve_post_dispatch_parser.add_argument(
        "--message",
        help="Teacher message; required for action 'other'.",
    )
    resolve_post_dispatch_parser.set_defaults(
        handler=handle_resolve_post_dispatch_review
    )

    decode_scan_parser = subparsers.add_parser(
        "decode-scan",
        help="Retain and strictly decode PDS2 QR locators without routing.",
        description=(
            "Retain a supported source once, decode each physical page, and "
            "display strict Core PDS2 locator fields without module resolution, "
            "dispatch, routed evidence, or submission writes."
        ),
    )
    decode_scan_parser.add_argument(
        "source_file",
        type=Path,
        help="Path to a supported image or PDF scan file.",
    )
    decode_scan_parser.add_argument(
        "--show-payload",
        action="store_true",
        help="Explicitly include sensitive raw QR payload text in diagnostics.",
    )
    decode_scan_parser.set_defaults(handler=handle_decode_scan)

    assemble_parser = subparsers.add_parser(
        "assemble-submissions",
        help="Assemble assignment submissions from persisted page observations.",
        description=(
            "Discover immutable response-page observations and assemble one "
            "issuance-authoritative submission manifest per student while "
            "preserving existing teacher state."
        ),
    )
    assemble_parser.add_argument("class_id", help="Class identifier.")
    assemble_parser.add_argument("assignment_id", help="Assignment identifier.")
    assemble_parser.set_defaults(handler=handle_assemble_submissions)

    plain_paper_parser = subparsers.add_parser(
        "create-plain-paper-submission",
        help="Create a review-ready submission for physical plain-paper work.",
        description=(
            "Validate and create an evidence-less submission manifest and empty "
            "review record for work completed on physical plain paper."
        ),
    )
    _add_submission_identity_arguments(plain_paper_parser)
    confirmation_group = plain_paper_parser.add_mutually_exclusive_group()
    confirmation_group.add_argument(
        "--yes",
        action="store_true",
        help="Confirm creation without an interactive prompt.",
    )
    confirmation_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report target paths without writing files.",
    )
    plain_paper_parser.set_defaults(handler=handle_create_plain_paper_submission)

    pages_parser = subparsers.add_parser(
        "pages",
        help="Inspect or change one student's canonical submission pages.",
        description=(
            "List or explicitly change page-management state in one canonical "
            "submission manifest. Evidence files and review data are not changed."
        ),
    )
    pages_parser.set_defaults(handler=partial(_print_parser_help, pages_parser))
    pages_subparsers = pages_parser.add_subparsers(dest="pages_command")

    pages_list_parser = pages_subparsers.add_parser(
        "list", help="List manifest page and evidence state without writing."
    )
    _add_submission_identity_arguments(pages_list_parser)
    pages_list_parser.set_defaults(handler=handle_pages_list)

    page_mutations = (
        (
            "exclude",
            "Exclude a page from active review without deleting evidence.",
            handle_pages_exclude,
        ),
        (
            "restore",
            "Restore an excluded page using preserved state or safe fallback.",
            handle_pages_restore,
        ),
        (
            "mark-needs-rescan",
            "Mark a page as requiring corrected evidence.",
            handle_pages_mark_needs_rescan,
        ),
    )
    for command, help_text, handler in page_mutations:
        mutation_parser = pages_subparsers.add_parser(command, help=help_text)
        _add_submission_identity_arguments(mutation_parser)
        mutation_parser.add_argument(
            "--page",
            required=True,
            type=positive_integer,
            help="Positive logical page number in the current manifest.",
        )
        mutation_parser.add_argument(
            "--yes",
            required=True,
            action="store_true",
            help="Explicitly confirm this manifest-only page change.",
        )
        mutation_parser.set_defaults(handler=handler)

    status_parser = subparsers.add_parser(
        "list-submissions",
        help="List read-only assignment submission and evidence status.",
        description=(
            "Load existing submission manifests and discover routed response "
            "evidence without creating or modifying any files."
        ),
    )
    status_parser.add_argument("class_id", help="Class identifier.")
    status_parser.add_argument("assignment_id", help="Assignment identifier.")
    status_parser.set_defaults(handler=handle_list_submissions)

    open_submission_parser = subparsers.add_parser(
        "open-submission",
        help="Open selected evidence pages for one student submission.",
        description=(
            "Open selected evidence pages for one student submission. By "
            "default, opens all selected evidence pages in page-number order. "
            "Use --page to open one logical response page."
        ),
    )
    _add_submission_identity_arguments(open_submission_parser)
    open_submission_parser.add_argument(
        "--page",
        type=positive_integer,
        help="Open only one logical response page number.",
    )
    open_submission_parser.add_argument(
        "--evidence-id",
        help=(
            "Open one explicit evidence candidate belonging to this canonical "
            "submission and, when supplied, --page."
        ),
    )
    open_submission_parser.set_defaults(handler=handle_open_submission)

    review_state_parser = subparsers.add_parser(
        "set-review-state",
        help="Update one student's lightweight submission state.",
        description=(
            "Update only submission.json.submission_state and updated_at in one "
            "canonical student submission manifest. This does not change "
            "review.json.review_state."
        ),
    )
    _add_submission_identity_arguments(review_state_parser)
    review_state_parser.add_argument(
        "state",
        help=(
            "Lightweight submission state stored in submission.json: unreviewed, "
            "in_progress, needs_rescan, or reviewed."
        ),
    )
    review_state_parser.set_defaults(handler=handle_set_review_state)

    add_note_parser = subparsers.add_parser(
        "add-note",
        help="Add a teacher note to one student review record.",
        description=(
            "Append one teacher-entered note to the canonical review.json for "
            "a student submission. Creates review.json when the adjacent "
            "submission.json exists and validates."
        ),
    )
    _add_submission_identity_arguments(add_note_parser)
    add_note_parser.add_argument(
        "--text",
        required=True,
        help="Non-empty teacher note text.",
    )
    add_note_parser.set_defaults(handler=handle_add_note)

    export_feedback_parser = subparsers.add_parser(
        "export-feedback",
        help="Export student-facing feedback from one review record.",
        description=(
            "Generate student-facing feedback from the canonical review.json "
            "for one student submission. PDF export updates feedback export "
            "metadata after a successful write."
        ),
    )
    _add_submission_identity_arguments(export_feedback_parser)
    export_feedback_parser.add_argument(
        "--format",
        choices=("markdown", "pdf", "both"),
        default="markdown",
        help="Feedback export format (default: markdown).",
    )
    export_feedback_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing feedback export files for the selected format.",
    )
    export_feedback_parser.set_defaults(handler=handle_export_feedback)

    export_feedback_batch_parser = subparsers.add_parser(
        "export-feedback-batch",
        help="Plan or execute assignment-level student feedback export.",
        description=(
            "Preview and explicitly execute a roster-ordered batch using existing "
            "single-student feedback export services. The command never creates "
            "missing teacher judgments or publishes results."
        ),
    )
    _add_assignment_identity_arguments(export_feedback_batch_parser)
    batch_scope = export_feedback_batch_parser.add_mutually_exclusive_group(
        required=True
    )
    batch_scope.add_argument(
        "--completed",
        action="store_true",
        help="Use roster students in #383 export_pending or complete state.",
    )
    batch_scope.add_argument(
        "--student-id",
        action="append",
        help="Exact roster student ID; repeat for an explicit selection.",
    )
    export_feedback_batch_parser.add_argument(
        "--format",
        required=True,
        choices=("pdf", "markdown", "both"),
        help="Requested batch artifact format.",
    )
    export_feedback_batch_parser.add_argument(
        "--overwrite-policy",
        choices=("none", "stale", "all"),
        default="none",
        help="Replacement authorization for existing requested artifacts.",
    )
    batch_execution = export_feedback_batch_parser.add_mutually_exclusive_group(
        required=True
    )
    batch_execution.add_argument(
        "--dry-run",
        action="store_true",
        help="Fully validate and print the plan without writing files.",
    )
    batch_execution.add_argument(
        "--yes",
        action="store_true",
        help="Explicitly authorize execution of the displayed deterministic plan.",
    )
    export_feedback_batch_parser.set_defaults(handler=handle_export_feedback_batch)

    assemble_feedback_batch_parser = subparsers.add_parser(
        "assemble-feedback-batch",
        help="Assemble current feedback PDFs for teacher printing or sharing.",
        description=(
            "Preview or assemble roster-ordered current canonical feedback PDFs. "
            "This command never generates feedback, changes review state, or publishes results."
        ),
    )
    _add_assignment_identity_arguments(assemble_feedback_batch_parser)
    assembly_scope = assemble_feedback_batch_parser.add_mutually_exclusive_group(
        required=True
    )
    assembly_scope.add_argument(
        "--whole-class",
        action="store_true",
        help="Evaluate every student in canonical roster order.",
    )
    assembly_scope.add_argument(
        "--student-id",
        action="append",
        help="Exact roster student ID; repeat for an explicit selection.",
    )
    assemble_feedback_batch_parser.add_argument(
        "--output",
        required=True,
        choices=("print", "bundle", "both"),
        help="Create a print packet, sharing bundle, or both.",
    )
    assemble_feedback_batch_parser.add_argument(
        "--duplex-safe",
        action="store_true",
        help="Insert separator blanks between odd-page students in print output.",
    )
    assembly_execution = assemble_feedback_batch_parser.add_mutually_exclusive_group(
        required=True
    )
    assembly_execution.add_argument(
        "--dry-run",
        action="store_true",
        help="Fully validate and print the plan without creating batch directories.",
    )
    assembly_execution.add_argument(
        "--yes",
        action="store_true",
        help="Explicitly authorize assembly of the displayed plan.",
    )
    assemble_feedback_batch_parser.set_defaults(handler=handle_assemble_feedback_batch)

    export_class_summary_parser = subparsers.add_parser(
        "export-class-summary",
        aliases=["export-comprehensive-class-summary"],
        help="Export a comprehensive assignment-local class summary CSV for audit/troubleshooting.",
        description=(
            "Generate a comprehensive audit/troubleshooting CSV summary from "
            "existing submission and review records for one class assignment. "
            "The export reports submission/review status, minimum-requirement "
            "outcomes, Focus Standard ratings, and feedback export status. It "
            "does not mutate canonical records or evidence."
        ),
    )
    _add_assignment_identity_arguments(export_class_summary_parser)
    export_class_summary_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing exports/class_summary.csv file.",
    )
    export_class_summary_parser.set_defaults(handler=handle_export_class_summary)

    export_student_performance_parser = subparsers.add_parser(
        "export-student-performance-summary",
        help="Export a compact student-by-Focus-Standard performance summary CSV.",
        description=(
            "Generate the ordinary teacher-facing student performance report with "
            "review status, minimum requirements, and one readable rating column "
            "per assignment Focus Standard."
        ),
    )
    _add_assignment_identity_arguments(export_student_performance_parser)
    export_student_performance_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing exports/student_performance_summary.csv file.",
    )
    export_student_performance_parser.set_defaults(
        handler=handle_export_student_performance_summary
    )

    export_standards_summary_parser = subparsers.add_parser(
        "export-standards-summary",
        help="Export an assignment-local Focus Standard summary CSV.",
        description=(
            "Generate a teacher-facing assignment-local CSV summary of "
            "teacher-entered overall Focus Standard ratings for one class "
            "assignment. The export includes minimum-requirement outcomes and "
            "feedback export status, and does not mutate canonical records or "
            "evidence."
        ),
    )
    _add_assignment_identity_arguments(export_standards_summary_parser)
    export_standards_summary_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing exports/standards_summary.csv file.",
    )
    export_standards_summary_parser.set_defaults(
        handler=handle_export_standards_summary
    )

    comments_parser = subparsers.add_parser(
        "comments",
        help="List, inspect, and create reusable Focus Standard comments.",
        description=(
            "Manage teacher-authored reusable Focus Standard comments without an "
            "assignment or student context. Text is stored as supplied; do not include "
            "student names, IDs, or assignment-specific private details."
        ),
    )
    comments_parser.set_defaults(handler=partial(_print_parser_help, comments_parser))
    comments_subparsers = comments_parser.add_subparsers(dest="comments_command")
    comments_list_parser = comments_subparsers.add_parser(
        "list", help="List active, student-facing reusable comments."
    )
    comments_list_parser.add_argument("--profile-id")
    comments_list_parser.add_argument("--writing-type")
    comments_list_parser.add_argument("--standard-id")
    comments_list_parser.add_argument("--rating-value")
    comments_list_parser.set_defaults(handler=handle_comments_list)
    comments_show_parser = comments_subparsers.add_parser(
        "show", help="Show every comment and all metadata in one comment set."
    )
    comments_show_parser.add_argument("comment_set_id")
    comments_show_parser.set_defaults(handler=handle_comments_show)
    comments_create_parser = comments_subparsers.add_parser(
        "create",
        help="Create one manually authored reusable comment.",
        description=(
            "Create one student-facing reusable comment. The text is preserved, not "
            "generated or rewritten. Do not include student names, IDs, or private "
            "assignment-specific details."
        ),
    )
    comments_create_parser.add_argument("comment_set_id")
    comments_create_parser.add_argument("--profile-id", required=True)
    comments_create_parser.add_argument("--writing-type", required=True)
    comments_create_parser.add_argument("--standard-id", required=True)
    comments_create_parser.add_argument("--label", required=True)
    comments_create_parser.add_argument("--text", required=True)
    comments_create_parser.add_argument(
        "--purpose", choices=sorted(ALLOWED_PURPOSES), default="general"
    )
    comments_create_parser.add_argument("--rating-values")
    comments_create_parser.add_argument("--teacher-tags")
    comments_create_parser.set_defaults(handler=handle_comments_create)

    workspace_parser = subparsers.add_parser(
        "workspace",
        help="Manage the shared Paper Data Suite workspace.",
    )
    workspace_subparsers = workspace_parser.add_subparsers(dest="workspace_command")
    workspace_show_parser = workspace_subparsers.add_parser(
        "show",
        help="Show the active Paper Data Suite workspace status.",
    )
    workspace_show_parser.set_defaults(handler=handle_workspace_show)
    workspace_set_parser = workspace_subparsers.add_parser(
        "set",
        help="Validate, create, and save a shared workspace root.",
    )
    workspace_set_parser.add_argument(
        "path",
        type=Path,
        help="Folder to use as the shared Paper Data Suite workspace.",
    )
    workspace_set_parser.set_defaults(handler=handle_workspace_set)
    workspace_validate_parser = workspace_subparsers.add_parser(
        "validate",
        help="Validate or create the currently resolved workspace root.",
    )
    workspace_validate_parser.set_defaults(handler=handle_workspace_validate)
    workspace_reset_parser = workspace_subparsers.add_parser(
        "reset",
        help="Clear the saved workspace preference without deleting files.",
    )
    workspace_reset_parser.set_defaults(handler=handle_workspace_reset)

    menu_parser = subparsers.add_parser(
        "menu",
        help="Launch the teacher-facing interactive menu.",
    )
    menu_parser.set_defaults(handler=handle_menu)

    return parser


def _add_academic_work_identity_options(
    parser: argparse.ArgumentParser,
) -> None:
    parser.add_argument(
        "--class-id",
        required=True,
        action=StoreOnceAction,
        help="Class identifier.",
    )
    parser.add_argument(
        "--assignment-id",
        required=True,
        action=StoreOnceAction,
        help="Assignment identifier.",
    )


def _add_assignment_identity_arguments(
    parser: argparse.ArgumentParser,
) -> None:
    parser.add_argument("class_id", help="Class identifier.")
    parser.add_argument("assignment_id", help="Assignment identifier.")


def _print_parser_help(
    parser: argparse.ArgumentParser, _args: argparse.Namespace
) -> int:
    parser.print_help()
    return 0


def _add_write_confirmation(parser: argparse.ArgumentParser) -> None:
    confirmation = parser.add_mutually_exclusive_group()
    confirmation.add_argument(
        "--yes",
        action="store_true",
        help="Reserved for reviewed saves. Currently disabled.",
    )
    confirmation.add_argument(
        "--dry-run", action="store_true", help="Validate and report without writing."
    )


def _add_optional_roster_fields(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--field",
        action="append",
        default=[],
        metavar="COLUMN=VALUE",
        help=(
            "Set an existing optional roster column; repeat for multiple columns. "
            "This cannot add columns or set required fields."
        ),
    )


def _boolean(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    raise argparse.ArgumentTypeError("expected true or false")


def _true_false(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise argparse.ArgumentTypeError("expected true or false")


def _add_submission_identity_arguments(
    parser: argparse.ArgumentParser,
) -> None:
    _add_assignment_identity_arguments(parser)
    parser.add_argument("student_id", help="Student identifier.")
