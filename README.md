# Quillan

Quillan's immutable producer-owned result contract is documented in
[Academic Result Manifest v1](docs/academic_result_manifest_v1.md). Explicit
workspace generation and immutable producer storage are documented in
[Academic Result Manifest Generation](docs/academic_result_manifest_generation.md).
Installed publication compatibility is documented in
[Publication Producer Profile](docs/publication_producer_profile.md). Quillan's
Core v1 attention and readiness integration is documented in
[Module Operations Provider](docs/module_operations.md). Explicit Core
publication, supersession, withdrawal, republication, and catalog reconciliation
are documented in
[Academic Result Publication Lifecycle](docs/academic_result_publication.md).
Consumer-neutral manifest reading and separately authorized student-work/feedback
artifact resolution are documented in
[Academic Result Reader and Authorized Artifacts](docs/academic_result_reader.md).

> **Storage contract:** Quillan assignment, submission, review, feedback, and
> assignment-report services use only
> `classes/<class_id>/modules/quillan/work/<assignment_id>/`. See
> [Module-qualified record services](docs/module_qualified_record_services.md)
> for the canonical contexts, plain-paper behavior, export paths, and scan-review
> ownership boundary. The former unqualified assignment tree is unsupported and
> is never inspected or written.

## Installed PDS2 module boundary

Quillan registers the `quillan` entry point in `paper_data_suite.modules` through
`quillan.pds_module:get_module_profile`. The profile supports Core routing contract
`1`, QR schema `PDS2`, route-registration schema `1`, and only Core route status
`active`.

Publication compatibility is discovered separately through
`paper_data_suite.publication_producers`, with
`quillan = quillan.pds_publication:get_publication_producer_profile`. The
metadata-only profile declares Core Publication Record schema `1`, producer
contract `quillan_academic_work_v1`, publication kind `academic_result_set`,
manifest contract `quillan_academic_result_manifest_v1`, capability
`standards_ratings`, and no Publication Record source contract. It does not read
a workspace, publish records, expose a reader, or change routing behavior.

Operational interoperability is discovered independently through
`paper_data_suite.module_operations`, with
`quillan = quillan.pds_operations:get_module_operations_profile`. Quillan
requires `pds-core>=0.6.9,<0.7` in current development for the reviewed roster and legacy writer protections (#432). The released v0.10.6 reader declaration originated in Core 0.6.5; operations originated in Core 0.6.2.
The v1 profile exposes independent read-only attention and readiness providers.
Attention aggregates current Quillan-owned workflow projections; readiness
answers whether the supplied workspace/class context is structurally usable.
Neither provider exposes student/private review content, derives meaning from
#390 diagnostic history, executes owner actions, or mutates the workspace.
The operations profile is not launcher or Suite release-compatibility authority.

An active route is only structurally dispatchable. The response-page handler also
requires the immutable issuance lifecycle to be exactly `issued`. Student and page
meaning come from immutable page context, never QR text, fallback text, filenames,
current roster data, or current assignment data. This boundary validates one
retained source page and returns a typed runtime result. After successful dispatch,
Quillan persists an immutable page observation, materializes page-specific evidence,
and assembles the exact issued response set into a submission manifest.

For a compact, read-only diagnostic of one student's submission and review
workflow, use `quillan review-status <class_id> <assignment_id> <student_id>`;
add `--format json` for the stable versioned structured contract.

Quillan is a local-first, teacher-controlled review tool for written student
work. It helps a teacher move from student evidence to review units, Focus
Standards, teacher judgment, feedback, and assignment-local reporting.

Quillan is not an AI essay grader, OCR evaluator, gradebook, LMS, or
cross-assignment reporting engine. It does not read writing, infer scores,
calculate grades, generate feedback, or replace teacher judgment.

Quillan is subject-agnostic. It can support written response review in English
/ ELA, history / social studies, science, computer science, technical writing,
world languages, arts/humanities, and interdisciplinary writing tasks.

## Current Status

Quillan 0.11.0 is the standalone release for #426. Suite-managed installations must remain on their admitted versions pending Suite #75. The published v0.10.6 wheel remains unchanged. It declares the stable Core 0.6.5 reader contract independently of the Quillan package version. It adds Core 0.6.5 reader-contract metadata, completed #419 scan recovery, coherent
assignment-local reporting and streamlined review continuation/navigation while
keeping the active workflow standards-based:

```text
student evidence -> review unit -> Focus Standard -> teacher judgment -> feedback/reporting
```

Quillan currently supports:

* v2 assignment configuration validation and guided creation;
* pds-core standards profile selection;
* Focus Standard selection through `focus_standard_ids`;
* review-unit configuration;
* rating-scale configuration;
* basic requirements and minimum-requirement return policy;
* printable QR paper response packets;
* QR/paper routing and submission assembly;
* an assignment-level resubmission/rescan inbox with explicit evidence
  selection or dismissal and no automatic revision inference;
* read-only submission status listing and assignment review dashboards;
* workspace-safe evidence opening and selected-evidence opening;
* minimum-requirements review with explicit teacher-entered outcomes;
* review-unit Focus Standard observations;
* overall Focus Standard ratings;
* explicit immutable Academic Result manifest generation and byte-exact replay;
* explicit Core Academic Result publication, supersession, withdrawal, republication,
  and catalog reconciliation;
* a pure consumer-neutral Academic Result manifest reader with exact native lookup;
* separately authorization-gated selected student-work and feedback artifact lookup;
* Focus Standard feedback composition;
* reusable review-configuration presets in `shared/review_configuration_presets/`;
* reusable Focus Standard comments in `shared/focus_standard_comments/`;
* student feedback export to Markdown, PDF, or both;
* assignment-level print-packet and sharing-ZIP assembly from current PDFs;
* assignment-local Student Performance Summary export;
* assignment-local Comprehensive Class Summary export;
* assignment-local Focus Standard summary export;
* supervisor/administrator-ready Assignment Review PDF export;
* structured Assignment Results JSON export; and
* one-snapshot five-artifact assignment reporting packets.

The old generic tag, comment-bank, rubric, and criterion-score workflow has
been removed. Quillan has no runtime compatibility path for that model.

Canonical active records and exports live at:

```text
classes/<class_id>/roster.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/assignment.json
classes/<class_id>/modules/quillan/work/<assignment_id>/response_pages/issuances/<issuance_id>.json
classes/<class_id>/modules/quillan/work/<assignment_id>/response_pages/pages/<page_id>.json
classes/<class_id>/modules/quillan/work/<assignment_id>/templates/printable_response_pages.pdf
classes/<class_id>/modules/quillan/work/<assignment_id>/scans/
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/submission.json
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/review.json
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/exports/feedback.pdf
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/exports/feedback.md
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/student_performance_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/class_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/standards_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/assignment_review_report.pdf
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/assignment_results_manifest.json
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/manifests/academic_results/<revision>.json
shared/review_configuration_presets/<preset_id>.json
shared/focus_standard_comments/<comment_set_id>.json
shared/standards/library.json
scans/source/YYYY-MM-DD/
scans/review/
```

An assignment ID is Quillan's `work_id`; its complete identity is the module,
class, and work ID. The class roster remains a shared Core-owned class record.
Within Quillan work, `scans/` stores Quillan-routed evidence rather than Core's
retained source scan, while `routes/` is reserved for Core-owned route
registrations. Quillan supports only the module-qualified tree above: there is
no unqualified assignment path, legacy migration, or fallback. Printable class
packets now use immutable v1 issuance/page records and one verified Core route
per physical page. Each QR contains only the canonical PDS2 locator; generation
renders to a same-directory temporary PDF and installs it atomically. Successful
scan dispatch now uses immutable observations and issuance membership for
submission assembly. Routed filenames are diagnostics, never identity.

## Teacher-Facing Menu

Launch the menu with either:

```powershell
quillan
quillan menu
```

The top-level menu is:

```text
1. Assignment Management
2. Review Student Work
3. Workspace & Classroom Management — interactive only
5. Help
6. Notes & Tasks (:notes) — interactive only
Q. Quit
```

### Workspace & Classroom Management (current development, Issue #425)

Home option 3 opens Core's shared in-process administrative menu in an
interactive session. Workspace preferences, school-year administration,
class creation, roster import and individual enrollment edits, and existing
Standards profile membership use Core's guarded review/confirmation services.
Old Home option 4 points to option 3; Help (5) and Notes (6) remain stable.
After returning, Quillan reloads context and clears stale selections.
Use Home option 3 for class creation, first import and edits. Core is the sole
roster writer. Quillan previews cannot be saved or transferred to Core. Read-only commands and
`--dry-run` remain available. See [workspace lifecycle](docs/workspace_lifecycle.md).

### Notes & Tasks (current development, Issue #424)

Core 0.6.8 provides workspace-wide Notes & Tasks. Open Home option 6 or enter
`:notes` at an enabled interactive choice: Home, Review Student Work, Assignment
Review Actions, Selected Student Review (all three evidence states), Recover
Retained Scan Pages, Resolve Scan Review Items, and All Active Scan Problems.
See [Notes adoption and usage](docs/notes_tasks.md) for capture, return behavior,
excluded prompts, privacy and direct Core CLI interoperability. Quillan's
student-specific private review notes remain separate. Publication is pending #426.

### Assignment Management

Assignment Management supports:

```text
1. Create writing assignment
2. Copy writing assignment
3. View/validate assignment
4. Printable Response Pages
5. Academic Work Registration
6. Academic Result Manifests
7. Academic Result Publications
8. Review Configuration Presets
B. Back
```

Assignment creation requires an existing roster and writes:

```text
<workspace_root>/classes/<class_id>/modules/quillan/work/<assignment_id>/assignment.json
```

Printable response packets can also be generated non-interactively:

```powershell
quillan printable-responses generate <class_id> <assignment_id> --dry-run
quillan printable-responses generate <class_id> <assignment_id> --pages-per-student 2 --yes
```

Academic Result publication is a separate explicit workflow. Use
`quillan publication --help` for read-only status/list/show plus explicit publish,
supersede, republish-after-withdrawal, withdraw, and full-catalog rebuild operations.
Publication management does not require a roster for assignment discovery and does
not calculate Grades. See
[Academic Result Publication Lifecycle](docs/academic_result_publication.md).

The CLI and menu share the same canonical assignment/roster planning and packet
transaction. Dry runs allocate no identities and write nothing. `--overwrite`
replaces only the canonical PDF; immutable records and Core routes are never
overwritten or reused. Direct CLI generation never opens the result; only the
menu offers an explicit open-file or open-folder choice after installation.
The CLI writes only the assignment-local
`templates/printable_response_pages.pdf` and protects existing packets unless
`--overwrite --yes` is supplied.

The v0.9.0 creation workflow prompts for class, title, assignment ID, writing
type, student prompt, pds-core standards profile, Focus Standards, review-unit
settings, rating scale, basic requirements, and minimum-requirement policy.

The v0.10.0 assignment-copy workflow can instead construct a fresh assignment from
one exact existing assignment while reusing only approved configuration. It never
copies student work, evidence, reviews, exports, printable-page identity, routes,
Academic Work Registration, result manifests, or publication state. See
[Safe Writing-Assignment Copying](docs/assignment_copying.md).
New active assignments use schema version `2` fields such as
`student_prompt`, `focus_standard_ids`, `review_unit`, `rating_scale`,
`basic_requirements`, and `minimum_requirement_policy`.


The v0.10.0 review-configuration preset workflow stores teacher-named reusable
configuration at
`shared/review_configuration_presets/<preset_id>.json`. Presets contain exactly
`writing_type`, `standards_profile_id`, `focus_standard_ids`, `review_unit`,
`rating_scale`, `basic_requirements`, and `minimum_requirement_policy`, plus
preset identity/metadata. They contain no class/assignment identity, student
prompt, student work, review judgments, feedback composition, exports, routes,
manifests, or publication state.

Assignment creation can explicitly select and review a current valid preset.
Preset values are then materialized by value into the ordinary schema-v2
`assignment.json`; the assignment retains no `preset_id` and has no live
dependency on the preset. Manual assignment configuration remains available.
See [Reusable Review-Configuration Presets](docs/review_configuration_presets.md).

### Review Student Work

The first Review Student Work menu is:

```text
1. Assignment Review Actions
2. Scan Intake / Route Paper Responses
C. Manage active context
R. Resolve Scan Review Items
B. Back
M. Main Menu
Q. Quit
```

After selecting or reusing an exact active class/assignment, the assignment-level
menu keeps routine class-set status visible and exposes:

```text
1. Select student/submission
2. View submission status
3. Review scan problems
4. Export reports
5. View full diagnostic dashboard
6. Refresh
7. Review class progress
8. Review resubmissions / rescans
F. Batch Feedback Export
G. Prepare Feedback for Printing / Sharing
S. Share Results with Meridian
B. Back
M. Main Menu
Q. Quit
```

For a review-ready student, the compact selected-student root is:

```text
O. Open Evidence
C. Continue Review — <current continuation label>
E. Export Feedback
N. Next Student — <student label or bounded roster state>
A. Advanced Actions

P. Previous Student — <student label or bounded roster state>
W. Next Student Needing Review — <student label or bounded unavailable state>

B. Back
M. Main Menu
Q. Quit
```

`Advanced Actions` preserves direct, non-linear access to the less-common review
and recovery operations:

```text
1. View current review details
2. Review minimum requirements
3. Review units and Focus Standard observations
4. Overall Focus Standard ratings
5. Compose Focus Standard feedback
6. Manage submission pages
7. Add teacher note
8. Update review workflow state
9. Refresh summary
B. Back
M. Main Menu
Q. Quit
```

Minimum-requirement checks are generated from assignment `basic_requirements`
and stored as teacher-entered data in `minimum_requirement_checks` and
`minimum_requirement_outcome`. Missing checks are not treated as unmet
automatically. The requirement-check screen remains open so the teacher can
record several configured requirements in sequence; Back returns to the
minimum-requirements summary.

Review-unit observations record teacher-entered applicability, evidence
presence, optional ratings, rationales, and feedback-inclusion choices for a
specific review unit and Focus Standard. Overall Focus Standard ratings are
teacher-entered from the assignment `rating_scale`; Quillan does not infer
them from observations.

Feedback composition stores per-standard rating/rationale inclusion choices,
selected observation IDs, custom comments, and reusable Focus Standard comment
snapshots under `feedback.standard_feedback`.

### Scan Intake And Evidence

Scan intake uses the same QR-aware behavior as:

```powershell
quillan route-scan <source>
```

It retains each supported image/PDF source exactly once, reads only the Core
retained copy, parses strict PDS2 locators, and dispatches physical pages through
the installed Core module registry. Actionable failures use Core review schema
version `2`. Successful Quillan pages create immutable observations and evidence,
then assemble affected submissions; post-dispatch failures remain distinct from
Core dispatch outcomes.

Opening evidence delegates to the local system viewer and is read-only. It
never marks work reviewed.

### Exports

Student feedback export reads a valid matching `submission.json` and
schema-version-2 `review.json` and can write:

```text
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/exports/feedback.pdf
classes/<class_id>/modules/quillan/work/<assignment_id>/submissions/<student_id>/exports/feedback.md
```

The three assignment-local CSV reports are:

```text
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/student_performance_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/class_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/standards_summary.csv
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/assignment_review_report.pdf
classes/<class_id>/modules/quillan/work/<assignment_id>/exports/assignment_results_manifest.json
```

Student Performance Summary is the compact ordinary teacher-facing table.
Comprehensive Class Summary (`class_summary.csv`) is audit/troubleshooting
oriented. Standards Summary aggregates assignment Focus Standards.

Exports are derived artifacts. Markdown compatibility export writes only the
Markdown artifact and does not add review export metadata. PDF export, including
PDF with a Markdown companion, updates only the selected canonical `review.json`:
it records export metadata, advances ordinary reviewed work to
`review_state: exported`, and updates `updated_at`. Work returned without a full
review keeps that distinct terminal state. Export does not change teacher
judgments, ratings, rationales, comments, or observations, and it does not mutate
assignment records, submission manifests, routed evidence, rosters, standards,
reusable comments, or sibling review records.

## Direct CLI Commands

The assignment-level review dashboard is available in concise teacher text or
stable schema-version-2 JSON. Both forms are non-interactive and strictly
read-only:

```powershell
quillan review-dashboard <class_id> <assignment_id> [--format text|json]
```

It combines roster coverage, submissions, routed evidence, page states, review
workflow, minimum-requirement outcomes, feedback freshness, and assignment-
filtered scan-review attention. It does not inspect evidence, infer judgments,
assemble submissions, or write exports or reports.

Common direct CLI entry points include:

```powershell
quillan
quillan --help
quillan --version
quillan review-dashboard <class_id> <assignment_id>
quillan resubmission-inbox <class_id> <assignment_id> --format json
quillan review-status <class_id> <assignment_id> <student_id> --format json
quillan assignment --help
quillan roster --help
quillan printable-responses --help
quillan manifest --help
quillan requirements --help
quillan review-units --help
quillan observations --help
quillan ratings --help
quillan feedback --help
quillan review-workflow --help
quillan workspace --help
```

See [`docs/cli_contract.md`](docs/cli_contract.md) for the authoritative,
exhaustive implemented command surface and current option syntax.

The removed legacy commands `add-tag`, `add-comment`, and `set-score` are not
part of the active command surface.

## Data Contracts

Primary contracts:

```text
docs/data_contracts.md
docs/academic_result_manifest_generation.md
docs/assignment_contract.md
docs/review_record_contract.md
docs/focus_standard_comment_contract.md
docs/feedback_export_contract.md
docs/batch_feedback_assembly.md
docs/resubmission_inbox.md
docs/assignment_reporting_contract.md
docs/cli_contract.md
docs/prepared_review_workflow.md
docs/teacher_review_model.md
docs/workspace_lifecycle.md
```

Legacy comment-bank, tag-bank, and rubric contract docs remain as historical
or compatibility documentation when explicitly labeled that way.

## Local Setup

Create and activate a virtual environment, then install Quillan with its
development extras:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install "C:\path\to\pds_core-0.6.9-py3-none-any.whl"
python -m pip install -e ".[dev]"
python -m pip check
```

When normal dependency resolution is unavailable, install a verified compatible
PDS Core wheel first. Pip then confirms that wheel satisfies Quillan's declared
`pds-core>=0.6.9,<0.7` runtime dependency. A sibling Core checkout is not required,
and no neighboring Core source path is used. `requirements-dev.txt` is a
convenience wrapper around `.[dev]` and may be used instead of the direct
editable-install command.

To validate clean editable and noneditable installations, run:

```powershell
powershell -ExecutionPolicy Bypass `
    -File .\scripts\validate_development_install.ps1 `
    -Python .\.venv\Scripts\python.exe `
    -PdsCoreWheel "C:\path\to\pds_core-0.6.9-py3-none-any.whl"
```

The equivalent `PDS_CORE_WHEEL` environment variable may be used instead of
`-PdsCoreWheel`; an explicit parameter takes precedence. The isolated validation
checks package metadata, editable and noneditable installation, installed import
origins, CLI availability, and workspace side effects. The v0.11.0 runtime is PDS2-only and uses module-qualified storage throughout.

The current compatibility gate builds one Quillan 0.11.0 wheel/sdist pair,
authenticates released Core 0.6.9, and executes installed reader-contract,
publication lifecycle and Issue #419 recovery acceptance in one isolated
environment. Source validation runs locally, without historical multi-Core matrices.
These checks never grant release authorization or make reader metadata a
consumer authorization decision.

For routine development, use the [self-service synthetic classroom fixtures](docs/synthetic_fixtures.md). Quillan owns its regression tests. No per-run Lab approval is required.

For consolidated #426 qualification, the [release preparation plan](docs/issue426_consolidated_release_plan.md) supersedes the intermediate v0.10.6 gate. Execute new development, diagnostics and acceptance only in verified marked Synthetic Lab workspaces with separate profiles and candidate runtimes. Never test a teacher's actual workspace, even read-only. The legacy intermediate release validator is not authorized as the #426 gate.

Core 0.6 adoption is compatibility infrastructure only. It does not register
Academic Work, generate or publish Academic Result manifests, create Publication
Records or withdrawals, rebuild the academic catalog, assign Academic Periods,
calculate proficiency or Grades, or create portfolio Candidates.


PDF scan intake uses `pdf2image` and requires Poppler installed on the user's
machine.

## Quality Checks

Run tests:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Run Ruff:

```powershell
.\.venv\Scripts\ruff.exe check .
```

Run the project validation script:

```powershell
.\run_tests.ps1
```

## Synthetic Data Policy

The repository must not include real student data.

Committed examples and tests should use fake student IDs, fake class IDs,
synthetic writing samples, synthetic teacher comments, synthetic rosters,
synthetic standards libraries, and synthetic scan-like fixtures.

Do not commit real student names, rosters, student writing, grades,
accommodations, attendance or discipline context, scanned student work, review
notes, feedback, exports, screenshots, or workspace artifacts.

## Non-Goals

Quillan does not currently provide OCR, handwriting recognition, PDF text
extraction, AI tagging, AI scoring, AI feedback, automatic grading, automatic
mastery calculation, automatic evidence selection, automatic review-state
decisions, automatic requirements evaluation, recursive inbox draining,
gradebook export, LMS integration, parent/admin reporting, district or
cross-assignment dashboards, cloud sync, or hosted collaboration. The
assignment-local review dashboard is supported.

Quillan's review tools record teacher decisions. They do not replace teacher
judgment.

## Development Workflow

Use issue branches for changes:

```powershell
git checkout main
git pull
git checkout -b issue-number-short-description
git push -u origin issue-number-short-description
```

Recommended pull request workflow:

1. Make a focused change.
2. Run tests and lint checks.
3. Commit and push the branch.
4. Open a pull request into `main`.
5. Link the relevant issue using `Closes #<issue-number>`.

## License

MIT

### Plain-paper manual submissions

When a student writes on paper outside Quillan, select that roster student in
Review Student Work and choose **Create plain-paper submission for this
student**. Quillan creates a review-ready `submission.json` and `review.json`
without routing a scan, running OCR, or fabricating digital evidence. The
physical paper remains under the teacher's control, and the normal
standards-based review and export actions apply after setup. This plain-paper
workflow does not create QR, route, page, scan, or digital-evidence records.
Never commit real student data or workspace artifacts.

## Academic Work Registration (Core 0.6)

Quillan can explicitly register an existing canonical managed assignment as Core
Academic Work under producer contract `quillan_academic_work_v1`. Registration
uses the exact Quillan work identity and one assignment source reference with
native contract version `2`. It is never inferred from ordinary assignment,
PDS2, submission, review, feedback, or reporting activity.

Use `quillan academic-work --help` or Assignment Management -> Academic Work
Registration. Registration is eligibility metadata only; manifest generation,
Publication Records, Academic Period assignment, proficiency, Grades, and
portfolio policy remain separate later workflows. See
[`docs/academic_work_registration.md`](docs/academic_work_registration.md).
