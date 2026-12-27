# Quillan Workspace Layout and File Lifecycle

## Overview

Quillan uses the shared Paper Data Suite workspace root. Class, assignment,
and submission records are centered under:

```text
<PDS workspace root>/classes/<class_id>/modules/quillan/work/<assignment_id>/
```

This is the active, local-first workspace for teacher-controlled instructional
records. It is intended to support paper-first and restricted-technology
workflows as well as writing captured directly as text. Quillan preserves
student work as evidence, keeps teacher-review artifacts separate, and
organizes files without substituting software decisions for teacher judgment.

The shared `pds-core` contracts define assignment and submission locations as
well as the active scan source-retention and routing-review layout.
Quillan-specific files remain inside those shared routes.

Quillan is subject-agnostic. The workspace layout supports written-response
review across disciplines. For the prepared-review sequence and
subject-neutral storage map, see
[`prepared_review_workflow.md`](prepared_review_workflow.md).

## Workspace vs. Installation

The PDS workspace root is teacher-controlled data storage. It is separate from
the Quillan source checkout, the Python virtual environment used for
development, and the location where the Quillan package is installed. None of
those code or environment locations should be treated as the workspace root.

Quillan uses shared `pds-core` APIs to show, set, validate/create, and reset the
Paper Data Suite workspace root through existing direct commands. Home option
3 delegates interactive workspace and classroom administration to Core. It does not maintain Quillan-specific workspace
configuration. Setting a root does not migrate existing files, and resetting
the saved preference does not delete workspace files. `PDS_WORKSPACE_ROOT`
continues to take precedence over the saved preference when set.

## Core Directory Layout

The expected current and reserved layout is:

```text
<PDS workspace root>/
  scans_inbox/
  scans/
    source/
      YYYY-MM-DD/
    review/
  classes/
    <class_id>/
      roster.csv
      modules/
        quillan/
          work/
            <assignment_id>/
              assignment.json
              templates/
                printable_response_pages.pdf
              scans/
              submissions/
                <student_id>/
                  submission.json
                  review.json
                  exports/
                    feedback.pdf
                    feedback.md
              exports/
                student_performance_summary.csv
                class_summary.csv
                standards_summary.csv
              debug/
```

Reusable Focus Standard comments live outside individual assignments:

```text
<PDS workspace root>/shared/focus_standard_comments/<comment_set_id>.json
```

The active scan paths, assignment directory, `assignment.json`,
`submissions/`, and each student's submission directory follow shared PDS
contracts. The other directories and files shown above are assignment-local
Quillan records or reserved locations for future workflows. A directory does
not need to exist until a workflow has a reason to create it.

## File Responsibilities

### `roster.csv`

The canonical active class roster uses the shared `pds-core` roster contract.
Core's shared Workspace & Classroom Management menu owns roster browsing,
import and guarded individual enrollment changes. Direct Quillan roster commands support
inspection and dry runs. Only Core saves roster changes through Home option 3.
See the [CLI contract](cli_contract.md) for confirmation and recovery behavior. Required columns are `class_id`, `student_id`,
`last_name`, `first_name`, and `period`; optional columns are preserved.
Leading-zero student IDs remain strings. Core requires reviewed confirmation
before a write; cancelling a proposal does not commit it.

Removing a student from this active roster does not delete or modify
assignments, submissions, printable PDFs, scans, review records, reports,
feedback exports, or historical evidence.

### `assignment.json`

The teacher-created assignment configuration. Active schema version `2`
assignments define the task, writing type, connected class IDs, student
prompt, standards profile reference, Focus Standard IDs, review-unit
configuration, rating scale, basic requirements, and minimum-requirement
policy.

Quillan's Assignment Management menu can create this file from prompts after
the teacher selects a class with an existing canonical roster. It uses the
existing assignment validation contract and the shared assignment route:

```text
<PDS workspace root>/classes/<class_id>/modules/quillan/work/<assignment_id>/assignment.json
```

The menu can also copy, select, load, validate, and summarize canonical
assignments by exact class and assignment identity. Ordinary creation retains its
exact `OVERWRITE` confirmation for intentional replacement. Assignment copying is
stricter: it constructs a fresh schema-v2 record from an approved reusable-field
allowlist, has no overwrite mode, and rejects a target identity that already contains
Quillan work state or Core Academic Work Registration. Copying does not clone
submissions, evidence, printable-page identity, routes, reviews, exports, manifests,
or publication state. See [Safe Writing-Assignment Copying](assignment_copying.md).

These assignment-management workflows do not perform scoring, feedback, reporting,
scan routing, OCR, AI, or printable packet generation.

### `templates/`

A shared assignment-local directory for generated or teacher-facing printable
materials. The Python API, Printable Response Pages menu, and direct
`quillan printable-responses generate` command create
`templates/printable_response_pages.pdf` as one combined class packet of
roster-aware writing-response pages. Both entry points share packet planning
and generation services and require an existing canonical roster and assignment
config. The menu protects replacement with exact `OVERWRITE` confirmation; the
non-interactive CLI requires `--overwrite --yes`. CLI dry-run performs full
preflight validation without creating the directory or PDF. Generation does
not rewrite either source file. Generated PDFs are local workspace artifacts
and should not be committed. The response-page contract is defined in
[`printable_response_template.md`](printable_response_template.md).

### Workspace `scans/source/YYYY-MM-DD/`

The shared canonical store for active retained source scans, date-bucketed by
the PDS intake date in UTC. The direct `route-scan` workflow copies its
selected readable source here before Quillan-specific routing, leaves the
teacher's original selected file untouched, avoids silent overwrites, and
preserves provenance from routed evidence back to this retained source.

### Workspace `scans/review/`

The shared workspace-level location for canonical routing failure records and
optional problem artifacts. The direct `route-scan` workflow uses the shared
`pds-core` metadata shape and failure categories, with Quillan-specific
details under `module_details`, when a routing input can be safely preserved
for teacher review.

### Assignment `scans/`

The assignment-local directory for immutable page observations and routed
evidence. It is not the canonical retained source location. The direct
`route-scan` workflow obtains a strict PDS2 locator from the retained physical
page, dispatches through the current registered route, and persists successful
Quillan results under the exact module-qualified work root. Other declared QR
schemas are rejected without field interpretation. Validation, naming,
collision, provenance, and failure-review behavior is defined in
[`scan_routing_design.md`](scan_routing_design.md). Quillan does not perform
OCR or evaluate writing from scan contents.

### `submissions/<student_id>/submission.json`

The Quillan version `1` submission manifest for one student's routed
evidence for one assignment. It identifies the class, assignment, and student;
represents expected, missing, duplicate, replacement, damaged, or excluded
pages; preserves retained-source provenance; and records teacher-controlled
submission-management state without containing private notes, Focus Standard
ratings, feedback composition, or feedback exports.

Loading, validation, canonical path computation, safe writing, and
new-manifest assembly from immutable observation and issuance authority are
implemented as the only submission-manifest loader. The direct
`assemble-submissions` command discovers validated observations, verifies
routed evidence, and assembles issuance-authoritative manifests without
caller-supplied expected-page identity. `set-review-state` provides an
explicit, metadata-only teacher-controlled state update.

### `submissions/<student_id>/review.json`

The canonical active schema version `2` teacher-review record for one
submission. It stores minimum-requirement checks and outcome, review units,
review-unit Focus Standard observations, overall Focus Standard ratings, Focus
Standard feedback composition, private notes, export metadata, and an explicit
`review_state`. It references the adjacent `submission.json` and evidence IDs
without copying routed evidence paths.

`review_state` is independent of `submission_state`; neither state
automatically determines the other. The complete record contract is defined
in [`review_record_contract.md`](review_record_contract.md). Loading, writing,
guided teacher-facing menu review, and derived exports are implemented by the
runtime.

Earlier separate `tags.json`, `scores.json`, and schema version `1` review
designs are historical and are not alternate active v0.8.6 paths.

### `submissions/<student_id>/exports/feedback.pdf` and `feedback.md`

Student-readable feedback exports derived from valid matching `assignment.json`,
`submission.json`, and schema version `2` `review.json`. They remain traceable
to `review.json` and must not be treated as independent review records or a
replacement for teacher judgment. Existing output is protected unless
overwrite is explicitly requested.

### `exports/`

The assignment-local location for derived teacher-facing reports. Implemented
reports are Student Performance Summary
(`student_performance_summary.csv`), Comprehensive Class Summary
(`class_summary.csv`), and Standards Summary (`standards_summary.csv`). Reports
summarize records; they do not replace the underlying source evidence or
teacher-review artifacts.

### `debug/`

A reserved location for future assignment-local diagnostic outputs, if
needed. Debug files are operational aids and must not be treated as
authoritative instructional records, source evidence, scores, feedback, or
reports.

## Submission Review States

The version `1` manifest's `submission_state` is one of `unreviewed`,
`in_progress`, `needs_rescan`, or `reviewed`. Page and evidence entries carry
their own narrower evidence-management states. Replacement, duplicate,
damaged, and excluded artifacts remain in the manifest for traceability.

These states do not encode a score, grade, rubric result, feedback status,
tagging status, OCR result, AI judgment, or automatic grading decision. See
[`data_contracts.md`](data_contracts.md#submission-manifest) for the complete
contract.

## Source Evidence vs. Teacher-Review Artifacts

Quillan keeps three record categories distinct.

### Source Evidence

Source evidence is the student-produced work and the manifest needed to
identify routed artifacts and their retained-source provenance:

* `submission.json`

The manifest is part of the evidentiary record because
it establishes identity, provenance, page state, and teacher-controlled
submission-management state. It does not contain the teacher's notes, score,
Focus Standard ratings, feedback composition, or feedback export.

### Teacher-Review Artifacts

Teacher-review artifacts are records created by the teacher or confirmed
through teacher review:

* `review.json`

These records support efficient review while preserving the teacher as the
source of evaluative judgment. They should remain connected to, but separate
from, the source evidence. `review.json` is the canonical active schema version
`2` container for minimum requirements, review units, Focus Standard
observations, overall ratings, feedback composition, private notes, and export
metadata.

### Derived Exports and Reports

Derived outputs are generated from teacher-reviewed records:

* `submissions/<student_id>/exports/feedback.pdf`
* `submissions/<student_id>/exports/feedback.md`
* `exports/student_performance_summary.csv`
* `exports/class_summary.csv`
* `exports/standards_summary.csv`
* `exports/feedback_batches/<batch_id>/feedback_print_packet.pdf`
* `exports/feedback_batches/<batch_id>/feedback_sharing_bundle.zip`

Exports and reports should be reproducible from the applicable reviewed
records and should not become the sole copy of submission evidence or teacher
decisions.

The feedback-batch directory is a noncanonical, teacher-facing distribution
layer. Its print packet and sharing ZIP are rebuilt only from already-current
canonical per-student PDFs. Deleting any directory beneath
`exports/feedback_batches/` does not change `review.json`, `submission.json`,
feedback provenance, Academic Work, Academic Results, Publication Records, or
Meridian state.

## Active Records vs. Historical Preservation

The Quillan workspace described here contains active records for current
instructional use. Normal capture, review, correction, supersession, and
validation all occur within this active lifecycle.

The term "archive" is reserved for inactive historical preservation and future
`pds-sunset` workflows. It does not describe active scan intake, retained
source scans, routing review, or current-year teacher-working records. Moving a
record into historical preservation must not be assumed from its current
lifecycle status.

## Relationship to `docs/data_contracts.md`

[`data_contracts.md`](data_contracts.md) defines the content and validation
expectations for individual JSON, text, Markdown, and CSV records. This
document defines where those records belong in the shared PDS workspace and
how they relate to one another over time.

[`teacher_review_model.md`](teacher_review_model.md) defines what source
evidence, teacher-review artifacts, Focus Standard ratings, feedback, and
derived reports mean within Quillan's teacher-controlled review process.

[`printable_response_template.md`](printable_response_template.md) defines the
required structure, immutable issuance/page/route identities, PDS2 locator,
writing area, and
implemented `templates/printable_response_pages.pdf` output for printable
writing-response pages.

[`scan_routing_design.md`](scan_routing_design.md) defines how detected PDS2
locators are validated and how Quillan routed evidence fits the shared
`pds-core` active scan contract. The direct `route-scan` command supports
QR-aware image, PDF, or non-recursive folder intake. Canonical retained sources
belong in `scans/source/YYYY-MM-DD/`,
canonical failure records belong in `scans/review/`, and assignment-level
`scans/` contains routed evidence. OCR remains outside Quillan's scope.

## Scan Intake and Submission Assembly

`scans_inbox/` is the shared teacher drop zone for scans awaiting routing. Quillan
creates it on entry to Scan Intake and never moves or deletes its source files.
Routed assignment evidence belongs under the assignment's `scans/` directory.
That evidence is not review-ready until explicit assembly writes
`submissions/<student_id>/submission.json`. Assembly skips existing submission
files by default; regenerating an existing submission is an explicit destructive
choice because it can replace the submission record.


## Reusable review-configuration preset lifecycle

Quillan review-configuration presets are optional workspace-level teacher
configuration:

```text
shared/review_configuration_presets/<preset_id>.json
```

A workspace with no preset directory is valid. Planning and dry-run do not
create it. The directory is created only when a preset is successfully
persisted.

Issue #381 supports create-only preset persistence. An existing preset identity
blocks creation; v1 does not silently replace, edit, migrate, or delete it.
Preset creation may be direct or may extract the explicit reusable allowlist
from one exact canonical assignment. Source-assignment plans bind exact source
bytes and fail closed if that source changes before save.

Preset discovery is tolerant of independent bad files: valid, structurally
invalid, and current-standards-stale records are reported independently.
Assignment creation may use only an explicitly selected current valid preset and
rechecks the exact reviewed preset before saving. After an assignment is saved,
its materialized schema-v2 configuration is authoritative and does not depend on
the preset remaining present.

## Interactive teacher session context

The interactive Quillan menu may retain the current exact class and assignment for
the life of one process. This state is ephemeral and is not part of the workspace
contract. It is never serialized. If the canonically resolved workspace root changes,
Quillan clears class and assignment context before it can be reused. Rebinding to the
same canonical root preserves it. See `teacher_session_context.md`.

## Roster ownership and upgrades (#432)

Home option 3 opens Core's classroom menu. Core owns class creation, roster
import, enrollment changes and recovery. Quillan discards stale selections
on return. A staged preview never transfers into the menu. Discard it and
review the intended change again in Core. A partial class or unresolved
history transition requires inspection before further changes. Never infer
a baseline from missing metadata or automatically retry an uncertain save.

For standalone development, install released Core 0.6.9 before this Quillan
candidate. The published Quillan 0.11.0 wheel still declares a 0.6.8 minimum.
This branch retains that Quillan version number, so identify builds by digest.
The classroom handoff requires matching stable Core runtime and distribution
versions in the supported 0.6 series, starting with 0.6.9.

Keep managed Suite 0.2.0 on its admitted composition. Its Core 0.6.7 pin
cannot satisfy this branch. Suite #75 must qualify a compatible Core and
Quillan together before managed adoption. No workspace migration is required.
