# Changelog

All notable changes to this project will be documented in this file.

Quillan is in early pre-1.0 development. Package versions describe the
installable project state; GitHub issues and milestones may be used for
planning and do not by themselves represent releases.

## 0.11.1 - Unreleased

- Require `pds-core>=0.6.9,<0.7` for the workspace and school year checks in Core #263.
  Home option 3 refuses unsupported or mismatched Core installations. Core alone
  saves rosters. Remove the dormant Quillan writer and retain previews (#432).

## 0.11.0 - 2026-12-25

- Require `pds-core>=0.6.8,<0.7` for reviewed classroom operations and protection
  against legacy writes to classes with enrollment history.
- Use Home option 3 for classroom changes. Quillan refuses paired creation and
  overwrite. Native roster saves remain disabled pending #432 acceptance.
  Existing scripts using roster `--yes` must handle a refusal.
- Support reusable synthetic classroom fixtures for development (#431).
- Keep the academic result reader and manifest at v1. No automatic migration,
  history establishment or Suite admission occurs.
- Reconcile verified retained-scan recoveries with active attention and review
  queues (#423), keeping recovered evidence available to scoring.
- Adopt Core-owned workspace Notes & Tasks and shared classroom administration
  handoff (#424–425); preserve review drafts, scope revalidation and owner
  durability semantics.
- Share validated invocation-local recovery and review-completion snapshots in
  full attention evaluation (#427). Controlled installed x64 synthetic comparison:
  81.95 s to 11.02 s mean, exact report/state parity; no persistent cache or
  production-workspace benchmark. Suite UI and ARM64 timing not established.

## 0.10.6 - 2026-10-08

- Adopt PDS Core 0.6.5 producer reader-support metadata; declare exact
  `quillan_academic_result_reader_v1` for `quillan_academic_result_manifest_v1`.
- The published v0.10.6 reader foundation used `pds-core>=0.6.5,<0.7`.
- Include #419 registered-route failed scan recovery, historical replay,
  teacher-confirmed menu and CLI operations, and idempotent evidence persistence.
- Preserve the exact public manifest and reader contract, so Quillan package
  version changes alone do not require Meridian or Vitrine releases.

## 0.10.5 - 2026-10-03

### Changed

- Added one immutable assignment-reporting snapshot shared by Student
  Performance, Comprehensive Class, and Focus Standard CSV renderers (#417).
  The snapshot loads canonical assignment, roster/student, standards, review,
  rating, and feedback-export status once and exposes no student writing,
  private notes, feedback text, or scan contents.
- Added snapshot-backed renderer entry points so a later reporting-packet
  workflow can generate multiple formats from one coherent canonical read
  without introducing a persisted cache or second source of truth.
- Added schema-version `1` `assignment_results_manifest.json` as the
  machine-readable assignment-local handoff. It carries assignment/rating-scale
  metadata, explicit completion and data-quality counts, per-standard
  distributions with rated-student denominators, privacy-bounded student rows,
  warnings, and generated-artifact inventory.
- Completed the snapshot aggregate projection with assignment summary counts and
  per-Focus-Standard distributions so JSON and later PDF rendering do not
  independently reinterpret canonical review state.
- Added `assignment_review_report.pdf`, a supervisor/administrator-ready
  assignment-local PDF rendered from the same reporting snapshot. It includes
  explicit roster/submission/review counts, Focus Standard distributions with
  rated-student denominators, scalable student detail, and attention/data-quality
  summaries without student writing, private notes, feedback text, rating
  rationales, Grades, or cross-assignment analysis.
- Added explicit rostered-student and unrostered-submission counts to the shared
  snapshot and JSON handoff.
- Added coherent reporting-packet orchestration: one snapshot and one generation
  timestamp now drive the three CSV reports, Assignment Review PDF, and
  Assignment Results JSON. Packet generation preflights create-only conflicts
  across all five destinations before writing and reports any bounded partial
  derived outputs if an unexpected runtime write fails.
- Expanded the teacher-facing Assignment Reports menu with deliberate whole-packet,
  PDF, and JSON generation while preserving the three existing CSV actions.
- Streamlined guided review continuation so successful minimum-requirement
  finalization, observation completion, overall-rating completion, and feedback
  completion return directly to Selected Student Review. The root then rebuilds
  canonical read state and recalculates `C. Continue Review`; canceled, failed,
  and no-change terminal attempts remain in the child workflow.
- Standardized teacher-review Back navigation on the shared `B. Back`,
  `M. Main Menu`, and `Q. Quit` contract. Removed numbered Back displays and
  hidden numeric Back aliases so numbered choices represent domain actions.

### Fixed

- Made all three assignment-local report CSV writers use one spreadsheet-safe
  UTF-8-with-BOM encoding contract so Windows spreadsheet applications preserve
  Unicode standards labels and student names instead of producing mojibake
  such as a misdecoded em dash (#417).

### Validation

- Added regression coverage for the real standards-header em dash, accented
  student names, curly punctuation, exactly one UTF-8 BOM, BOM-aware logical
  headers, and overwrite regeneration across Student Performance,
  Comprehensive Class, and Focus Standard summaries.
- Added snapshot immutability/non-mutation, one-load canonical read, and
  one-snapshot/multi-renderer regression coverage.
- Added manifest schema, explicit-denominator distribution, privacy exclusion,
  create-only/overwrite, no-reread, and canonical-source non-mutation coverage.
- Added PDF content/privacy, explicit-denominator, multi-page layout,
  no-source-reread, create-only/overwrite, and canonical-source non-mutation
  regression coverage.
- Added single-snapshot/single-timestamp packet, five-artifact inventory,
  preflight conflict/no-partial-write, bounded runtime-partial reporting, and
  Assignment Reports menu-surface regression coverage.
- Updated the recorder-backed complete-review acceptance to remove redundant
  post-completion Back navigation and added explicit terminal-result, child
  unwind, cancellation/failure/no-change, and fresh-root continuation coverage.
- Added source-level and interactive review-navigation regressions covering
  shared B/M/Q rendering, Main Menu propagation, rejection of legacy numeric
  Back aliases, and updated recorder inputs for the canonical letter contract.
- Added exact installed-wheel #417 acceptance for the five-artifact reporting
  packet, UTF-8 BOM/Unicode round-trip, privacy/non-mutation boundary, and
  installed shared B/M/Q navigation at Core 0.6.2/0.6.3/0.6.4 endpoints.

### Compatibility

- Runtime compatibility remains `pds-core>=0.6.2,<0.7`; exact v0.10.5
  qualification uses released Core 0.6.2, 0.6.3, and final 0.6.4 wheel bytes.
- Existing workspaces require no migration. #417 adds only derived reporting
  artifacts and review-menu flow behavior; assignment, submission, review,
  evidence, routing, publication, and Academic Work contracts are unchanged.
- Final Core 0.6.4 authentication uses the released wheel rather than the
  pre-release #226 handoff artifact retained in historical v0.10.4 evidence.

## 0.10.4 - 2026-10-01

### Fixed

- Preserved historical Core 0.6 retained-source provenance without
  reconstructing stored identity through the currently installed Core writer
  (#416).
- Moved retained PDF page counting/rendering and retained image loading behind
  Quillan-controlled byte reads so Poppler/OpenCV no longer need to open the
  canonical historical retained path directly.
- Bounded newly created routed-evidence filenames to the fixed observation-ID
  leaf while retaining legacy readable evidence paths and idempotent replay
  without rename, rewrite, or workspace migration.

### Validation

- Added historical/fresh provenance, byte-decoding, bounded-evidence,
  legacy-reader, and replay regression coverage.
- Added installed deep-path acceptance against the exact Core 0.6.4 #226
  candidate while preserving runtime compatibility `pds-core>=0.6.2,<0.7`.
- Release qualification covers released Core 0.6.2 and 0.6.3 plus the exact
  authenticated Core 0.6.4 #226 candidate endpoint.

## 0.10.3 - 2026-09-25

### Added

- Added an assignment-level **Resubmission / Rescan Review** inbox (#415) that
  derives newer unresolved page evidence fresh from canonical observations,
  submission manifests, review records, and feedback-export metadata.
- Added direct selected/candidate evidence opening, explicit teacher-confirmed
  candidate promotion and dismissal, pending-assembly visibility, deterministic
  multiple-rescan ordering, and the read-only `resubmission-inbox` text/JSON CLI.

### Safety

- Rescans remain immutable additional observations. Quillan does not inspect
  writing or infer that a student revised it, never selects a winner
  automatically, and retains old evidence and provenance after every decision.
- Inbox state is a redraw-scoped projection rather than a stored queue. Viewing,
  refreshing, opening, and canceling are write-free; only explicit assembly or
  evidence-resolution actions write canonical records.
- Feedback exports bind to a deterministic fingerprint of the authoritative
  selected evidence. Candidate assembly and dismissal preserve freshness;
  selecting different evidence makes prior feedback stale without changing
  teacher judgments or rewriting feedback. Legacy v0.10.2 export metadata is
  grandfathered until the first explicit selection change so upgrading alone does
  not incorrectly stale previously current feedback.

### Validation

- Added functional, CLI, menu-numbering, no-write, chronology, identical-byte
  physical-intake, explicit resolution, feedback-freshness, and bounded
  read-amplification coverage.
- Runtime compatibility remains `pds-core>=0.6.2,<0.7`; release qualification
  covers authenticated Core 0.6.2 and Core 0.6.3 endpoints.

## 0.10.2 - 2026-09-24

### Changed

- Optimized `Selected Student Review` (#414) around one fresh redraw-scoped
  assignment review context shared by the selected-student summary, class-set
  queue/navigation, active assignment presentation, and selected submission
  branch decision.
- Reused the already validated assignment context for per-student review loads
  and removed repeated roster, assignment, routed-observation, and
  assignment-wide submission-status reads from an ordinary redraw.
- Routine review queue/navigation now skips scan-review diagnostic discovery;
  the full diagnostic assignment dashboard keeps scan-review discovery by
  default.
- Freshness remains action-scoped: no cache survives a teacher action, P/N/W
  navigation, export, cancel, or child-workflow return.

### Fixed

- Corrected assignment-dashboard classification of unassembled routed
  observations to use the observation's authoritative `logical_page` rather
  than manifest-only duplicate fields.

### Validation

- Added a deterministic 30-student acceptance with four observations per
  student and 120 actual routed evidence files. One redraw performs one strict
  observation pass and exactly one routed-evidence verification/hash per file.
- Added exact-wheel selected-review read acceptance for both authenticated Core
  0.6.2 and Core 0.6.3 candidate environments.
- Preserved write-free redraw behavior, strict path/provenance validation, and
  fail-closed observation discovery.

### Compatibility

- No assignment, submission, review, feedback, diagnostic, Academic Work,
  Academic Result, publication, routing, or PDS2 schema changes are introduced.
- Runtime compatibility remains `pds-core>=0.6.2,<0.7`.

## 0.10.1 - 2026-09-20

### Added

- Added assignment-level feedback batch assembly (#412) for roster-ordered print
  packets and byte-preserving sharing ZIPs built only from current canonical
  per-student PDFs.
- Added optional duplex-safe separator pages, whole-class and exact selected-
  student scopes, dry-run previews, state revalidation, staged atomic output,
  and safe menu result opening.

### Changed

- Promoted `pypdf>=5,<7` from the development-only set to runtime dependencies
  for PDF composition.
- Added installed-wheel acceptance for feedback assembly while preserving the
  v0.10.0 physical-paper evidence because no paper intake or review boundary
  changed.

### Compatibility

- Canonical feedback remains
  `submissions/<student_id>/exports/feedback.pdf`; batch artifacts are disposable
  teacher-facing derivatives and never create publication or academic state.

## 0.10.0 - 2026-08-26

### Added

- Added the v0.10.0 teacher-workflow milestone: safe assignment copying,
  reusable review-configuration presets, recent context, deterministic class-set
  review queues, student navigation, Continue Review guidance, compact routine
  review, batch feedback export, class completion status, guided Share Results,
  privacy-conscious local diagnostics, and Core module-operations attention and
  readiness providers.
- Added installed and physical class-set candidate acceptance under #393.

### Changed

- Promoted the installable candidate identity from released v0.9.0 to v0.10.0.
- Require PDS Core `>=0.6.2,<0.7`; candidate qualification authenticates both
  released Core 0.6.2 and 0.6.3 endpoint wheels.
- Candidate qualification builds one exact wheel/sdist pair and reuses those
  bytes across endpoint and physical acceptance.

### Compatibility

- PDS2 routing, Academic Result Manifest v1, publication producer contracts,
  and teacher-authoritative review semantics remain unchanged.
- Unified mixed-module paper intake remains Suite-owned; Quillan only proves
  interoperability with Core routing and dispatch.
- #393 installed/physical candidate acceptance and #394 final release audit
  completed before the v0.10.0 release.

## 0.9.0 - 2026-08-16

### Added

- Added explicit Core-owned Academic Work Registration under
  `quillan_academic_work_v1`, independent of ordinary Quillan workflows and
  immutable result-manifest revision.
- Added privacy-safe immutable Academic Result Manifest v1 generation and replay
  under `exports/manifests/academic_results/<revision>.json`.
- Added the `paper_data_suite.publication_producers` profile, Core publication,
  replay, supersession, withdrawal, and republication lifecycle, plus full
  installed producer acceptance.
- Added the consumer-neutral `quillan.academic_result_reader` and separately
  authorized student-work and feedback artifact resolver.

### Changed

- Changed the Quillan distribution, runtime, CLI, and artifact identity from the
  historical Core 0.5 `0.8.9` release to `0.9.0` for the Core 0.6 academic-
  publication boundary.
- Require PDS Core `>=0.6,<0.7`; release qualification authenticates the exact
  released Core 0.6.0 wheel.

### Compatibility

- Preserved the PDS2 routing contract and the exact publication identity:
  producer `quillan`, kind `academic_result_set`, record set `academic_results`,
  missing source record, and capability `standards_ratings` only.
- Preserved native ratings and non-score states without calculating Grades,
  proficiency, attempt selection, or portfolio policy.
- The release remains pending final post-merge qualification, owner physical
  acceptance, and explicit release authorization. No final artifact hashes,
  release date, or publication claim is recorded here yet.

## 0.8.9 - 2026-07-23

### Added

- Completed the installed PDS2 workflow from immutable per-page route
  registration through retained-once intake, Core dispatch, observation and
  evidence persistence, issuance-authoritative assembly, teacher review,
  feedback, and assignment-local reports.
- Added immutable generation, artifact, issuance, and response-page records;
  continuation pages; regeneration with new identities; plain-paper submissions;
  routing and post-dispatch review; dashboard schema version 2; student review
  status schema version 1; and installed module-profile discovery.
- Added release metadata, artifact and clean-install gates, recursive
  CLI/documentation checks, physical-owner instructions, and nonpublishing CI.

### Changed

- Require PDS Core `>=0.5,<0.6`, using released Core 0.5.0 for acceptance.
- Store assignment data only below
  `classes/<class_id>/modules/quillan/work/<assignment_id>/`.

### Fixed

- Hardened temporary artifact ownership against replacement races and
  filesystem identity reuse.
- Enforced symlink and Windows-junction rejection consistently on Python 3.11
  through 3.14.
- Stabilized cross-platform release validation, authenticated Windows Poppler
  provisioning, and clean mypy/Ruff execution in the supported CI matrix.

### Validation

- Passed 1,917 source tests with 17 reconciled local Windows privilege skips,
  Ruff, mypy across 245 source files, documentation and hard-cutover checks,
  exact wheel and sdist inspection, and separate clean installed acceptance.
- Passed Windows and Ubuntu CI on Python 3.11, 3.12, 3.13, and 3.14.
- Owner Stephen Severino passed physical cases A, B, and C and authorized the
  exact validated wheel and source distribution for release on July 23, 2026.

### Breaking

- v0.8.9 provides no compatibility for PDS1 parsing, generation, routing, or QR
  payloads; unqualified assignment directories; text submission metadata;
  filename-authoritative discovery; retired compatibility modules; legacy
  migration; or read-only legacy access. Old development workspaces may be
  discarded. PDF scan intake requires Poppler.

## Historical pre-v0.8.9 development log (superseded)

The incremental entries below preserve history and are not the active contract.

### Changed

- PDS1 support was removed; PDS1 QR text is rejected as unsupported without
  interpreting its fields.

- Removed legacy Quillan standards-profile files and validation before
  production use. Quillan now relies on pds-core for shared standards
  definitions, durable `standard_id` values, reusable `profile_id` values, and
  profile validation; no production-data migration is provided for the retired
  pre-1.0 shape.

### Added

- Added a teacher-facing Review Student Work menu skeleton for selecting class,
  assignment, and student/submission context before guided review entry.
- Added a teacher-facing menu workflow for QR-aware scan intake from image,
  PDF, or folder sources.
- Added post-intake submission assembly next-step guidance based on routed scan
  intake results.
- Added folder-based QR scan intake to `quillan route-scan <folder> --decode-qr`.
  The command processes supported image/PDF scan files directly inside the
  folder in deterministic order, skips unsupported files with an aggregate
  count, preserves recoverable failures for review, and reports one structured
  intake summary across all processed sources.
- Added structured QR scan-intake summaries for image and PDF routing,
  including routed, preserved, failed, and review-required counts.
- Added Quillan assignment validation support for the shared pds-core
  standards library contract.
- Added QR-aware PDF page intake to `quillan route-scan --decode-qr`. The
  command converts each PDF page to an image, decodes and validates each page
  independently, files routed page evidence as PNG files, preserves page-level
  and conversion-level failures under `scans/review/`, and continues after
  handled per-page failures. This adds the `pdf2image` runtime dependency;
  Poppler must be installed separately by the user.
- Added QR-aware single-image intake for supported local images.
- Added a decode-only `quillan decode-scan` diagnostic command that reads one
  supported local image, reports QR decode and Quillan response-page validation
  details, distinguishes decode and payload failures with exit codes, and does
  not route, preserve, or write workspace data.
- Added structured raw QR detection outcomes.
- Added an internal, local OpenCV QR image detector for supported response-page
  image files.

### Changed

- Hardened QR-aware `route-scan` failure preservation so decode, payload
  validation, payload parse, route-planning, and evidence-filing failures use
  consistent routing-review metadata, stable `failure_origin` details, shared
  failure categories, schema validation coverage, and no invented identity
  fields before payload identity is available.
- Validated the repository documentation against the completed v0.7.0
  milestone implementation. The docs now distinguish direct CLI/API review
  and export support from the current teacher-facing menu, use the canonical
  `review.json` and export paths consistently, and keep QR recognition,
  production scan intake, OCR, AI, automatic grading, and guided menu review
  workflows identified as future work. This is milestone documentation
  validation, not a published v0.7.0 package release.
- Split the CLI implementation into smaller internal parser, argument,
  output, and command-handler modules. Public command behavior and the
  `quillan.cli:main` console-script entrypoint remain unchanged.
- Removed obsolete standalone review-artifact storage helpers and empty stale
  placeholder modules. Canonical review data remains in `review.json`, with
  feedback and assignment summaries written only as derived exports.
- Added explicit shared-bank provenance to selected version `1` review
  comments. `comment_bank` snapshots now require a valid `bank_id` and
  `comment_id`; standards-profile snapshots require `standard_id` and
  `comment_id`; and custom comments reject source identifiers. Bank provenance
  does not perform lookup or turn snapshotted label and text into live
  references.
- Defined the v0.7 canonical `review.json` contract, separating
  teacher-entered notes, tags, criterion scores, selected comments, and
  `review_state` from the `submission.json` evidence manifest.
- Reconciled older `tags.json`, `scores.json`, and `feedback.md` design
  language: the first two are historical concepts, while feedback and summary
  files are derived exports from the canonical review record.
- Documented the v0.6 reviewable-evidence workflow, including retained source
  scans, routed evidence, student submission manifests, local evidence opening,
  student submission opening, status listing, and lightweight review-state
  updates.
- Refined routed-evidence assembly so callers can preserve candidate,
  replacement, and excluded roles plus active, damaged, needs-rescan, and
  excluded states. Only a single ordinary active item with no explicit role is
  auto-selected; replacement, problematic, excluded, and ambiguous evidence
  remains preserved and unselected for later teacher choice.
- Aligned the future Quillan scan-routing design with the shared `pds-core`
  active scan contract, including source retention, routed evidence,
  `scans/review/`, shared failure metadata, and ownership boundaries.
- Adding a student to an existing single-period roster now offers that shared
  period as the default while preserving explicit entry for mixed rosters.

### Added

- Added a synthetic end-to-end v0.7 smoke test covering routed-evidence
  submission assembly, canonical teacher notes, structured tags, reusable
  comments, criterion scores, and all three review exports, with explicit
  non-mutation checks for manifests, review records, evidence, and comment
  banks.
- Added `quillan export-standards-summary` and a focused read-only API for
  writing assignment-level `exports/standards_summary.csv`. Rows are sorted by
  `standard_id` and aggregate standards-linked tag polarity, selected
  comment feedback inclusion, and distinct-student counts while retaining
  assignment-level missing, invalid, and identity-mismatch counts. The export
  excludes scores and notes, read evidence
  or comment banks, infer mastery or grades, use a roster, or mutate canonical
  records.
- Added `quillan export-class-summary` and a focused read-only API for writing
  assignment-level `exports/class_summary.csv`. The deterministic CSV includes
  one row per discovered student directory, status rows for missing, invalid,
  and identity-mismatched records, review/submission states, transparent
  teacher-entered score totals, selected-comment, tag, and note counts, and
  feedback-export existence. It does not read evidence or comment banks,
  calculate grades or mastery, use a roster, or mutate canonical records.
- Added `quillan export-feedback` and a focused read-only API for generating
  `submissions/<student_id>/exports/feedback.md` from valid matching
  `submission.json` and `review.json` records. The Markdown includes ordered
  teacher-entered criterion scores and snapshotted comments marked for
  feedback, excludes private notes, tags, score notes, excluded comments, and
  provenance, and never reads source comment banks. Existing exports require
  `--overwrite`; canonical records, evidence, timestamps, and `review_state`
  remain unchanged.
- Added `quillan add-comment` and a focused reusable-comment selection API.
  Shared comment banks are fully validated before selection; student-facing
  comments are appended to `review.json.comments` with sequential local IDs,
  `bank_id + comment_id` provenance, snapshotted label and text, optional
  standard selection, and bank-default or teacher-overridden feedback
  inclusion. Existing review content and later review states are preserved,
  while comment banks, submission manifests, and evidence remain unchanged.
- Defined the version `1` shared reusable comment bank contract at
  `shared/comment_banks/<bank_id>.json`, including writing-type filters,
  categories, standards and criterion links, polarity, severity defaults,
  search metadata, student-facing controls, future assignment activation,
  and snapshot semantics for selected `review.json.comments`. Added a
  synthetic multi-category example without implementing runtime loading,
  selection, export, grading, or AI behavior.
- Added `quillan set-score` and a focused criterion-score API for setting
  teacher-entered scores in canonical `review.json` records. New criteria
  receive stable sequential IDs; existing criteria update in place by
  `criterion_id` while preserving their IDs and unrelated review data.
  Inputs, timestamps, identities, and complete proposed records validate
  before atomic writes. The workflow does not infer scores, calculate an
  overall score, validate against a rubric profile, or mutate submission
  manifests or evidence.
- Added `quillan add-tag` and a focused structured-tag API for appending
  teacher-entered tags to canonical `review.json` records. The workflow
  validates tag fields, timestamps, pages, evidence IDs, locations, assignment
  standards, and reusable profile comments; assigns stable sequential IDs;
  preserves existing review content and later review states; and never mutates
  submission manifests or evidence.
- Added `quillan add-note` and a focused quick-note API for appending
  timestamped, teacher-entered notes to a student's canonical `review.json`.
  The workflow requires a valid matching `submission.json`, creates a missing
  review record in `in_progress`, advances only `not_started` records, preserves
  later review states and all existing review sections, and never mutates the
  submission manifest or student evidence.
- Added Quillan-owned version `1` review-record infrastructure with strict
  loading and validation for identities, canonical manifest references,
  review states, timestamps, notes, tags, locations, scores, comments, and
  extension objects, plus canonical `review.json` path helpers and atomic
  UTF-8 writing with explicit overwrite protection.
- Added a synthetic submission review record demonstrating notes, positive and
  developing tags, a criterion score, selected reusable feedback language,
  evidence references, and timezone-aware timestamps.
- Added a synthetic v0.6 reviewable-evidence smoke test covering routed
  evidence, submission assembly, manifest validation, status listing, mocked
  submission opening, review-state updates, and non-destructive behavior.
- Added `quillan set-review-state` and a focused API for explicit
  teacher-controlled updates to a validated submission manifest's
  `submission_state` and `updated_at`, supporting only `unreviewed`,
  `in_progress`, `needs_rescan`, and `reviewed` while preserving all evidence,
  selection, provenance, and other manifest content.
- Added read-only `quillan open-submission` support for locating and validating
  one student's canonical submission manifest, requiring exactly one selected
  evidence item, and opening its routed evidence through Quillan's existing
  workspace-safe local evidence opener without changing review state.
- Added `quillan open-evidence` and a focused evidence-opening API for safely
  opening an existing workspace-relative evidence file through the shared
  `pds-core` system opener, without inspecting or modifying evidence or review
  state.
- Added read-only `quillan list-submissions` status reporting for validated
  assignment manifests and routed evidence, including submission/page states,
  present-but-unselected pages, students needing assembly, unassembled routed
  files, skipped filenames, and optional expected-page visibility without
  creating or modifying manifests.
- Added `quillan assemble-submissions` and an assignment-level assembly API
  that discover routed PDF/image evidence by filename convention, group it by
  student, write canonical version `1` manifests, report malformed or
  unrelated files plus missing and duplicate pages, skip existing manifests
  by default, and support explicit full regeneration with `--overwrite`.
- Added a focused routed-evidence assembly API for building and safely writing
  new version `1` submission manifests. It preserves workspace-relative source
  provenance, represents expected missing pages and ambiguous duplicates,
  assigns deterministic evidence IDs, and refuses overwrites by default.
- Added Quillan-owned helpers for canonical version `1` submission manifest
  paths and safe writing of caller-provided manifests, with validation,
  parent-directory creation, readable UTF-8 JSON, and overwrite protection.
- Added the reviewable-evidence submission manifest loader and validator with
  page, evidence, retained-source, selection, path, timestamp, state, and
  identifier validation. The superseded text-oriented submission contract was
  later removed.
- Documented the draft version `1` reviewable-evidence `submission.json`
  contract, including page and evidence states, duplicate and replacement
  preservation, retained-source provenance, safe relative paths, and a fully
  synthetic three-page example.
- Added a routing failure preservation API that writes shared `pds-core`
  failure metadata exclusively under `scans/review/`, adapts route-planning and
  evidence-filing failures, and records workspace-relative retained-source
  provenance when available without copying review artifacts.
- Added a successful-route evidence filing API that exclusively retains source
  scans under `scans/source/YYYY-MM-DD/`, files response evidence under
  assignment `scans/`, preserves duplicate rescans, and returns retained-source
  and routed-evidence provenance.
- Added a teacher-facing Printable Response Pages menu that generates one
  combined class packet from an existing canonical roster and assignment
  config using the existing roster-aware PDF generator.
- Added positive pages-per-student validation, clear assignment validation and
  class-mismatch errors, canonical output-path reporting, and exact
  `OVERWRITE` protection for existing printable packets.
- Added a teacher-facing Assignment Management menu for creating validated
  one-class writing assignment configs at the canonical shared assignment
  route and viewing/validating existing configs without rewriting them.
- Added exact overwrite confirmation for existing assignment configs and
  roster-gated class selection for assignment creation.
- Added a teacher-facing Roster Management menu for creating, viewing, staged
  editing, and validating canonical shared `pds-core` class rosters.
- Added preservation of leading-zero student IDs and existing optional roster
  columns, with explicit `SAVE`, `DISCARD`, `REMOVE`, and overwrite
  confirmations.
- Added a full Workspace Settings menu and matching direct commands for
  showing, setting, validating/creating, and resetting the shared Paper Data
  Suite workspace root through `pds-core`.
- Added a root security policy covering private classroom data, synthetic
  repository fixtures, local artifacts, concern reporting, and dependency
  updates.
- Added this changelog to track notable project changes and future releases.

## 0.1.0 - Foundation

### Added

- Added assignment configuration loading and validation for local writing
  assignments.
- Added submission metadata loading and validation for teacher-controlled
  writing evidence records.
- Added pds-core standards references for standards-aligned writing review.
- Added teacher-review model documentation emphasizing that teacher judgment
  remains central.
- Added printable writing-response PDF generation for paper-based writing
  workflows.
- Added synthetic paper-workflow fixtures for repository-safe tests and
  examples.
- Added canonical synthetic roster fixture support using the shared
  `pds-core` roster contract.
- Added printable response generation support using shared `pds-core` roster
  records.
- Added workspace status reporting using the shared `pds-core` workspace
  status API.
- Added scan-routing design documentation for future routed scan evidence.

### Notes

- Quillan remains an early local-first, teacher-controlled writing evidence
  project.
- This foundation does not implement OCR, production scan routing, AI scoring,
  AI feedback, automatic grading, or full teacher menu workflows.
