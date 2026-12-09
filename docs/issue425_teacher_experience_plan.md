# Issue #425 — Shared teacher experience adoption plan

## Baseline and authority

Start at main `94942d87d58150990bd04a63447ba1d309af63a1`, the #424 squash
merge after #423. Core v0.6.7 is the authenticated dependency; no new Core
release, sibling import, or Suite private implementation is required. The
released [teacher-experience contract](https://github.com/Paper-Data-Suite/pds-core/blob/v0.6.7/docs/teacher_experience_contract_v1.md)
is normative; source-era availability caveats in that document do not override
the qualified #244 release. #426 owns publication and production installation.

## Initial conformance matrix

| Boundary | Baseline source finding | Planned disposition |
| --- | --- | --- |
| Home, nested task, result and error screens | Existing common print_menu_header; Home has no task title; raw unconditional green ANSI | Delegate to Core teacher_ui; explicit Home title; audit header dominance on every transition |
| Screen clearing | Existing clear_screen guards stdin/stdout TTY, uses cls/clear | Retain default; handle failed probes; no direct CLI/redirected clears |
| Navigation | Local duplicate enum/parser/labels, local unwind exceptions | Delegate to Core public parser/labels; translate exceptions only at Quillan boundary; preserve local semantics |
| Notes | #424 nine safe boundaries; 287 direct sites, 278 excluded at qualified head | Preserve existing adapter and audit, no widened interception |
| Workspace and roster | Home 3 roster management, 4 workspace settings; local writers and paths | One shared Core classroom entry; preserve CLI and stable choices where safe, retire duplicate interactive mutation routes |
| Classroom return | Existing workspace binding/Notes revalidation; no classroom return | Validate token, exit/durability/scopes; refresh school year, class, roster, assignment and standards; conservative reselection |
| Diagnostic detail | Existing diagnostic dashboard and explicit details; raw paths/IDs in some routine screens | Inspect by task; move nonactionable details to optional Technical Details route; preserve actionable warnings and exact identity checks |
| Installed interoperability | #424 installed Core/Quillan qualification | Extend existing single wheel runner and supported Suite composition proof; no source-only claim |
| Academic contracts | #423 recovery reconciliation and #424 read-only return checks | Preserve evidence/ratings/feedback/publication/attention contracts; no new academic features |

## Screen family review

The source inventory covers all production Python files, with exact file/function/
line, static prompt expressions, local navigation flags, header and clear calls,
launch calls, ANSI sites and candidate diagnostic output. It is deliberately
not a claim that each dynamic screen is conformant. Review each family against
the actual traces and child result/error branches:

- Home, Help, workspace settings and roster/class/student selection.
- Assignment management, creation, validation, copying, presets, printable
  packets, registration, manifests and publication.
- Scan intake, post-route actions, recovery, Core-only and post-dispatch review,
  route choices and explicit confirmations.
- Assignment dashboard, class progress, student queue/selection, all selected
  student states, evidence opening, page management, plain-paper creation,
  continuation, requirements, review units, observations, ratings, feedback,
  private teacher notes, workflow state and resubmission.
- Student/batch feedback exports, print/share, reporting, Meridian sharing,
  diagnostics and recoverable errors.

## Implementation and acceptance sequence

A: freeze baseline and capture current source inventory plus all 32 existing
recorder-backed density workflows and their collection contract. Keep evidence
outside the source tree, preserve the historical #379 report unchanged. The
inventory reports candidates for manual review rather than guessing runtime
transitions; no production changes in A.

B: common header and clear policy, all screen families including results/errors;
Core color capability and control rejection tests. Keep helper signature where
practical, update obsolete tests that depend on raw ANSI, and preserve existing
recorder instrumentation. Review existing screen-clear exceptions explicitly.

C: Core navigation delegation and focused labels/density. Preserve B/M/Q and
local N/W/H/numeric choices, data-entry/confirmation boundaries and #424 Notes.
Compare current workflow metrics with A rather than the historic #379 counts.
No additional routine prompts without a documented safety justification.

D: in-process Core Workspace & Classroom Management and actual guarded
administration/return tests, including workspace/year/class/roster/standards
changes, cancellation, partial/uncertain result and stale-context refusal.
Prefer Home boundary; avoid interrupting active producer writes. Do not create
a second classroom registry or writer. Review old Home 3/4 compatibility and
document any intentional changed interactive choices. Direct CLI stays stable.

E: operational/privacy and diagnostics audit; teacher-safe labels, optional
technical route, no misleading readiness/attention, no note bodies or student
data in receipts. Qualify recovery, publication and direct CLI regression.

F: integrated before/after workflow traces, full regression, static checks,
installed-wheel and supported Suite entry-point evidence, real terminal
acceptance on synthetic workspace, x64/ARM64 release-gate coordination,
documentation and merge/reconciliation. Record unexecuted gates explicitly.
Use existing CI and combined wheel acceptance rather than parallel pipelines.
Do not claim publication until #426.

## Baseline procedure

Run `python -m scripts.audit_issue425_teacher_experience` and retain the JSON
outside the repository. Run the existing marked density workflows with
`QUILLAN_TEACHER_WORKFLOW_AUDIT=1` and capture their metrics. This uses the
same real synthetic menu journeys and recorder contract from #379 and subsequent
workflow improvements. Do not run the old report generator because it would
overwrite its historical report. Compare the exact same matrix at F. Preserve
prompt/clear counts and explain any changes to title-based transition counts.
The #424 Notes allowlist must remain verified throughout. No classroom data,
real note contents, or production workspace access is needed.


## B1 — Common header and printable response transitions

All existing callers of print_menu_header (including imported aliases) now
delegate to the released Core teacher_ui renderer. Home has the explicit
Teacher Home title. The optional context parameter is validated by Core and
not inferred by the renderer. Noninteractive input or output forces plain
text; Core alone decides ANSI/NO_COLOR/TERM/Windows VT support for real TTY
output. Clear remains the default for real interactive transitions; failed
TTY probes refuse effects. No global I/O replacement or Core private API.

The printable packet journey no longer clears twice at entry, or clears
the generated result before showing the open actions. Keep generation
warnings/partial failure visible on the titled result screen, including
noninstalled results. Expected representative density: seven prompts,
seven clear-delimited screens (previously nine). No new confirmations.
Other workflow families retain their existing prompts and clears in B1;
B2 will address additional header/result gaps found by full trace review.
No context-label or navigation redesign is included in B1.


## B2 — Clear ownership and screen-header evidence

Assignment creation owns its initial clear/title before workspace resolution
(including failure), eliminating the extra parent clear. Legacy roster editing
also owns its first clear/title. Keep the parent clear for child workflows
which only print a header. Assignment Reports invalid choice redraws the
titled list with a one-shot visible instruction instead of an empty clear;
valid actions and B/M/Q semantics are unchanged. No new prompt.

The existing 32-workflow recorder contract now emits a separate
QUILLAN SCREEN HEADER AUDIT block with per-workflow screen counts and
clear-event indexes for blank, missing-identity and missing-title segments.
It reports no screen text or answers, and leaves existing quantitative
metric shape and historical audit intact. It detects gaps in recorded
clear-delimited output, not all possible branches or screens without clears.
Representative assignment creation expects 14 rather than 15 screens;
repeated creation should save two clears. Roster and invalid-report
regressions exercise the actual menu paths without academic changes.
Remaining gaps reported by this audit need explicit review; a zero count
alone cannot prove universal screen conformance. Other teacher label and
invalid-input improvements remain in C/E, shared classroom in D.


## C1 — Shared navigation and routine review presentation

Delegate standard controlled-prompt parsing, labels and invalid-selection
hint to released Core menu_navigation. Keep Quillan NavigationChoice and
the two local unwind exception classes stable; translate only Core's two
navigation exceptions at the adapter boundary. All flag combinations and
non-navigation tokens are exercised against the released Core parser. No
global input interception, no new commands, no change to local N/W/H or
numeric/confirmation semantics; #424 Notes dispatch remains separate.

Remove duplicate class/assignment blocks from the selected-student and
compact assignment review summaries; retain the existing active-context
block and the student identity, progress, and attention counts. Translate
two observed routine warning codes into actionable teacher language and
use the existing review state label in feedback screens. Unknown warning
codes remain visible; broader diagnostic privacy and status mapping are
reserved for E. Direct CLI and stored codes are unchanged. All existing
32 recorder journeys must preserve or improve baseline interaction costs
and retain zero header gaps.


## D1 — Released classroom boundary and context refresh

Qualify the adapter independently before replacing Home choices in D2.
Core v0.6.7 advertises classroom.menu.v1 and classroom.roster_edits.v1;
require both plus contract version 1. Use the public in-process controller,
not previews/private switches or subprocesses. No request workspace override:
both sides resolve the effective current workspace, including saved
preference changes and environment overrides. No class/work/student
payload or draft is transferred. Core returns after durable operations.

Before and after a visit, read the authoritative workspace/year and exact
selected class, roster, assignment bytes and current Standards membership
(if an assignment is selected). Preserve context only for verified unchanged
no-change results. Clear selections for any durable/uncertain change or
changed/unverifiable read; never restore a cached student or producer
revision. A mismatched token, unrelated Notes scope or unexpected exception
must not authorize Quit or claim rollback. Return sanitized notice and
verified receipt separately. No producer writer. Home is the only planned
caller; it holds no student or unfinished write.

Tests exercise actual installed Core 0.6.7 navigation, cancelled removal,
guarded enrollment removal, year close and isolated saved workspace switch,
plus external changes, invalid receipts and noninteractive/missing capability
gates. Source tests are not installed-wheel acceptance. D2 wires Home,
updates help and compatibility tests, qualifies remaining Core admin paths
and audits the transition; final installed and physical acceptance remain F.


## D2 — Home adoption

Home 3 opens the released shared classroom controller via the D1 adapter.
Remove legacy roster and workspace dispatch from Home; old 4 offers migration
guidance without an extra pause. Keep Help 5 and Notes 6, and preserve the
internal legacy helpers and direct CLI for compatibility (no Home fallback).
Noninteractive selection is refused by the adapter without reading Core input.
Display a one-shot classroom notice after clearing on Home; verified Quit
displays the outcome before the existing Quillan exit. Back and Main Menu
return to the same Home loop. No new Notes prompt site or producer writer.
Retain old helper regression tests directly, separately test actual Home
handoff and refusal; update obsolete captured-ANSI assertions in test_cli.
The released Core controller's own headers, prompts and operation limits
remain Core-owned. Remaining actual administrative action coverage and
installed integration are qualified with D2/F.


## E1 — Post-dispatch operational presentation

The standalone and combined post-dispatch lists display teacher-language
problem categories and roster labels with exact ID fallback, preserving
numbered selection identity. Routine problem and action screens retain
class/work/student context, status, counts and action choices without raw
failure messages, opaque failure/route/page/observation IDs or occurrence
paths. T at the existing acknowledgement opens a separate titled local
Technical Details screen; Enter continues to the unchanged numbered action
route. Raw failure/stage/path strings in that explicit diagnostic screen
are escaped, and a privacy notice discourages sharing without redaction.
The normal journey has the same prompt/clear count. Confirmation and result
screens still retain exact decision identity and persistence references;
broader result formatting and Core recovery diagnostics are subsequent
E work. Direct CLI, stored records, retry/resolution operations and Notes
allowlist remain unchanged.

If post-dispatch discovery has malformed-record warnings and no loadable
items, show incomplete discovery rather than a clean bill of health and
return nonzero. No change to discovery service, attention provider or
readiness semantics; no implication that an empty partial inventory is
complete. Tests cover default suppression, explicit diagnostic access,
byte preservation, incomplete discovery, and routine workflow density.


## E2 — Routine assignment and feedback presentation

Use teacher_view for interactive assignment creation/copy/validation summaries,
retaining exact class/work/Standards identities, rating levels and prompt text
needed to review the configuration. Render known requirements as individual
minimum/maximum/element labels and the return policy as teacher language,
not dictionary dumps. Extra requirement/policy fields are counted, not silently
presented as standard requirements; direct assignment show retains the full
existing summary including schema, canonical path and raw configuration.
Creation/copy destination and overwrite previews retain exact destinations;
saved results retain locations. Validation is read-only and points to direct
technical inspection. No new prompt or mutation.

Student feedback export reuses active context, displays planned filenames,
retains exact existing paths at overwrite authorization, and gives each
actual saved output path once on normal non-overwrite success. CLI printers
default to their prior detailed output; only the menu passes include_context=False.
The optional full diagnostic dashboard is explicitly grouped as Technical
Details and warns about local student identifiers and workspace paths.

Operational provider review: existing attention uses aggregated authoritative
read projections and partial/unavailable notices; readiness is structural,
not a function of backlog. Preserve action references, entry points, schemas
and provider semantics unchanged. Existing privacy-minimized local diagnostic
events remain distinct from the explicitly opened local diagnostic views.
Qualify attention/readiness and diagnostic instrumentation tests alongside
assignment, feedback and routine screen regressions. Additional raw recovery
result/path and exceptional error presentation remains a separate E pass;
do not claim universal suppression from this bounded change.


## E3 — Core scan review and recovery result boundaries

Core failure detail screens show fixed teacher-language category labels,
physical source/page, exact known scope and routing/recovery distinction.
At the existing acknowledgement, T opens local Technical Details with
raw failure text and path references escaped; the usual Enter journey
and numbered action choices remain unchanged. Do not expose QR payloads.
Recovery attention details and completion/error receipts likewise offer
T at the existing acknowledgement for exact diagnostic IDs or exception
text, not a new prompt on the routine journey. Verified completion is
described distinctly for ready-for-review, selection-needed and other
teacher-action states. Incomplete execution distinguishes a verified
durable observation from unverified completion and warns that partial
writes are possible. Refresh/inspect before retrying. Recovery authorization
retains exact file, physical/logical page, route, target and decision identity.
Existing discovery reasons are bounded service-generated descriptions.
Core decision results and explicit overwrite/evidence-opening paths retain
exact persistence references. Preflight and discovery error paths outside
this change still may report local exception details; no blanket claim of
sanitized terminal output. Direct CLI, stored schemas and operation semantics
remain unchanged. Existing #424 prompt allowlist is not expanded.


## F1 — Integrated source qualification

The accepted E3 runtime is frozen. Add Home composition regression cases
for confirmed empty class creation followed by first roster import,
confirmed/cancelled paginated roster replacement, confirmed enrollment
addition, and exact-ID enrollment editing with duplicate names. Use the
actual released Core controller with isolated synthetic roots and configuration.
Compare existing producer work bytes, untouched roster rows and candidate
CSV bytes; verify context invalidation on commits and preservation on
cancelled unchanged review. No new runtime changes or capability toggles.

Run all source tests in the qualified development interpreter, then capture
the complete marked matrix/contract with the original Slice A baseline.
Require exactly 32 unique workflow labels, zero recorded blank/untitled/
missing-identity segments, no increases in measured prompts/screens/pauses/
transitions or repeated context/configuration interactions, and preserve
the accepted B improvements. Compare against D2 as well for any E regression.
Require exact nine Notes prompt boundaries, no raw ANSI sites, Ruff,
strict mypy, documentation, release compatibility, pip and clean exact
source. Record skips and inspect their cause; Windows symlink limitations
do not establish symlink safety on that host. Installed-wheel composition
and physical TTY qualification are separate F2/F3 gates. No production
installation, release or merge in F1.
