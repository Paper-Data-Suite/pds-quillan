# Issue #424 — Core Notes & Tasks adoption

Baseline: Quillan main `1cc2fbca07c33d3bdd420516c38c46af1fbd2314`
(#423 merged and owner-reconciled). This is an implementation plan, not a
claim of Notes support or release qualification.

## Architecture decisions

- Core v0.6.7 published Python interfaces own parsing, Notes menu, records,
  revision guards and storage. Quillan owns the selected workspace, local
  navigation, caller context and refresh. No second record service or schema.
- One explicit helper/controller boundary, used only at individually reviewed
  safe menu-choice sites. Do not add global input interception. Require genuine
  interactive I/O in production, with explicitly injected I/O in tests.
- Core's `terminal.notes_command.v1`, `notes.records.v1` and `notes.menu.v1`
  capabilities are necessary, not sufficient to prove consumer adoption.
  A missing capability is different from a broken import.
- Core result exit and durability are separate. Validate the opaque token;
  map M/Q to the existing Quillan unwind exceptions; B/cancellation return
  to a freshly validated caller screen. Never log note text or private
  exceptions. Do not claim rollback when a change was committed or uncertain.
- Pass only the explicit selected workspace in the first implementation;
  optional validated non-student context is not required to capture a note.
  Student identity stays local. No review.json private_notes migration,
  automatic capture of student records, publication, or attention counts.
- No open write, unsaved feedback draft, prepared recovery confirmation or
  pending student-record mutation may be suspended.

## Planned slices

| Slice | Scope | Acceptance gate |
| --- | --- | --- |
| A | Baseline prompt census and dependency compatibility inventory | Source-only, no production change; record all input sites and proposed enabled boundaries |
| B | Authenticated Core 0.6.7 dependency floor and consumer capability adapter | Update current compatibility and CI/install gates without rewriting historical release facts; verify exact released wheel, capability and result contracts |
| C | Home and Review Student Work hub | Discoverable Notes & Tasks and :notes; B/M/Q/cancel, workspace changes, unavailable/failed/partial result tests |
| D | Assignment and selected-student review | Fresh assignment/roster/student/revision validation; all three selected-student states; N/W/C/A/O/E and conditional local actions preserved |
| E | Recovery, scan review and other safe task boundaries | Safe redraw and revalidation; no continuation with prepared route or stale inventory; audit remaining prompt exclusions |
| F | Integrated and installed qualification, docs, closeout | Core CLI interoperability, shared-storage lifecycle, no academic writes, full regression/static checks and bounded real menu acceptance; #426 publication remains separate |

Slice B needs an atomic compatibility audit: pyproject.toml, dependency and
artifact verifiers, release compatibility, current CI pins, installed runners
and current-version assertions. References to historical minimum Core 0.6.5
qualifications are not automatically obsolete. Use official v0.6.7 bytes and
published checksum evidence before changing the verifier.

## Initial eligible boundary review

The initial source review identifies these *proposed* locations; no interception
has been enabled yet. The census records exact input calls and flags proposed
sites, with the remainder disabled by default.

| Owner | Function | Boundary / planned return |
| --- | --- | --- |
| menu.py | launch_menu | Home choice; rediscover selected workspace and validate active session context |
| review_menu.py | launch_review_student_work_menu | Review hub choice; rebind and revalidate session before continuing |
| review_menu.py | _launch_assignment_review_actions | Dashboard choice; reload exact class/work/roster and dashboard before returning to actions |
| review_menu.py | _launch_selected_student_review | All three Select an option prompts; rebuild assignment read context, verify exact student membership and current review/submission; safely return to picker if invalid |
| scan_recovery_menu.py | launch_scan_recovery_menu | Inventory choice only; discard cached inventory and revalidate scope after return |
| scan_review_menu.py | _launch_core_review_menu, _launch_combined_review_menu | List choices only; refresh both inventory and scope before use |

All other input sites are excluded pending explicit audit. This includes
ordinary pauses, search and data entry, numeric values, note/comment text,
filenames, confirmation, route/student/evidence selection within a prepared
action, and any pending edit sequence. A numeric menu choice at a listed
safe boundary is still a local action; the shared parser only recognizes
the exact token :notes. Conditional shortcuts remain owned by existing code.
Additional safe task boundaries may be enabled only with an updated census,
controller-level tests and a defined refresh/return strategy.

## Qualification boundaries

No source version bump or production install. Use synthetic workspaces and
isolated released Core; do not print note bodies, student data or production
paths in receipts. No separately invented CLI writer. Full release packaging,
native Windows x64/ARM64 qualification and coordinated shared UX belong to
#426 / #425 as applicable. #427 remains an independent performance issue.


## A acceptance and B1 release foundation

Owner census: 284 direct input sites, 9 proposed and 275 disabled; exact
anchors, lint and strict typing passed. The four indirect references were
reviewed at the baseline:

- `authoring_prompt_helpers.py:27`: identifier entry (DATA_ENTRY).
- `authoring_prompt_helpers.py:40`: assignment-type entry (DATA_ENTRY).
- `authoring_prompt_helpers.py:58`: optional display order (DATA_ENTRY).
- `cli_app/handlers/rosters.py:94`: `args.input` CLI argument, not a prompt.

All remain excluded.

The official [Core #244 downstream handoff](https://github.com/Paper-Data-Suite/pds-core/blob/main/docs/issue244_v067_downstream_handoff.md)
identifies release v0.6.7, commit `0431ecb992898772f150dbda761c411f00a7ec21`,
wheel SHA-256 `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd`.
B1 extends the existing wheel verifier without removing earlier pins and
probes the installed release's version, import locations, Notes capabilities,
exact parser boundaries and noninteractive refusal. B2 will change the
dependency floor, active verification gates and consumer adapter together.
The B1 probe does not run an interactive menu or touch any workspace.


## B2 development compatibility and adapter boundary

Raise the active development floor to `>=0.6.7,<0.7`. Historical pins and
published v0.10.6 bytes remain unchanged. The current CI and installed
compatibility gate authenticate 0.6.7; no version bump or release is allowed
until #426. Use the same released wheel in a disposable development
environment for the rest of #424, rather than changing the production install.

`quillan.notes_handoff.visit_notes` is the single explicit integration
boundary. Only opted-in interactive choice sites may call it. It returns
None for local choices and disabled prompts, otherwise an outcome with
navigation separate from Core's durable receipt. It never resolves a
default workspace or supplies student metadata. Broken imports, missing
capabilities, unexpected errors and token/scope mismatches are distinct
failures; uncertain outcomes direct the teacher to inspect Core Notes.
All handled visits require caller refresh or reselection; the adapter does
not validate the caller's academic context. C–E will wire and qualify
individual loops, including display of result messages before redraw.
No menu has been enabled in B2.


## C — Home and review hub

Home retains 1–5 and Q; interactive option 6 and the exact :notes token
open Core Notes. Review Student Work retains its existing options and
uses :notes only. Both use the same helper, which resolves and revalidates
the workspace before and after a visit, reloads the remembered class
roster and canonical assignment, clears invalid selections, and displays
a one-shot result after the next screen clear. A workspace switch detected
before invocation requires reopening; a switch during the invocation
invalidates old selections. No student or work hints enter Core.
Home M redraws locally, hub M unwinds through the existing main-menu
exception, Q follows the existing quit exception. No Notes interception
or advertising in redirected/noninteractive menus. All other sites remain
disabled pending D/E. Existing Home/Review menu behavior for local choices
is unchanged; Notes scope is the selected workspace, not individual review.


## D — Scoped assignment and selected-student summaries

Four additional exact choices adopt the shared Notes boundary: the
assignment dashboard and all three selected-student summary states. The
scoped helper compares the selected Core workspace with the caller's
explicit workspace, loads the exact class roster and canonical assignment
before and after the visit, and checks active membership for a selected
student. No structured student, class or assignment information is sent
to Notes. No prepared write is suspended.

Normal Back/cancel/failure returns discard the old dashboard, selected
read context, navigation, continuation, submission status and evidence
state and redraw using the existing fresh readers. No second full routed
evidence inspection is introduced. A changed/unavailable workspace,
class or assignment, or an uncertain handoff, unwinds to Home with a
visible result and cleared stale selection. Removed/unrostered students
return to the freshly rebuilt parent with a reselection notice. The
exceptional reselection path requires acknowledgement; normal Back does
not. M and Q retain existing global navigation. All numeric choices,
N/W/P/C/A/O/E and local teacher-note authoring remain unchanged. All
child data-entry, confirmation, picker and draft prompts are excluded.


## E — Recovery and scan-review inventory boundaries

Enable the three remaining originally proposed prompts: retained-page
recovery inventory, actionable Core routing-review list and combined
Core/post-dispatch list. All share the D scoped adapter. Global and
unscoped lists validate the selected workspace; assignment-scoped lists
also validate the exact class roster and assignment. No route, failure,
evidence, student or other academic identifier is sent to Core Notes.

Every handled visit invalidates cached recovery/attention/history rows.
The combined list reloads both the Core inventory and post-dispatch
occurrences on the next redraw. No old numeric selection or prepared
action survives a visit. Existing explicit recovery and decision
confirmation, immutable Core history and evidence-identity checks remain
authoritative. The result appears on the destination screen after clearing;
M/Q and unsafe-context unwinds use the existing scoped adapter.

The safe boundary is the list, not an in-progress routing decision.
No Notes interception in global scope/source selectors, assignment
pickers, post-dispatch-only actions, history/detail pauses, route
selection, confirmation, teacher disposition messages, evidence paths,
retry decisions, open-evidence selection, draft or other data entry.
These remain deliberately excluded rather than adding automatic input
interception. Further task-screen adoption requires its own reviewed
boundary and fresh-return tests; F verifies the nine enabled sites
against the final prompt inventory and documents usage.


## F — Integrated qualification

Verify actual handler counts and the prompt census with
`python -m scripts.verify_issue424_prompt_adoption`. The audit reports the
exact enabled allowlist and the other direct prompt sites as excluded;
the four indirect references remain reviewed as documented in A/B1.

Use the existing isolated wheel build/operations acceptance runner; it
now invokes `verify_installed_issue424_notes.py` from the same fresh
environment, outside source and with isolated imports. The harness uses
only dedicated synthetic workspaces. Actual installed Home, assignment,
selected-student and recovery list loops capture records with synthetic
input; fresh Core CLI processes verify them and create/edit lifecycle
state visible back in Quillan. Tests verify cancellation, stale revision,
conflict refusal and preservation, no duplicate note store, alternate
workspace isolation and unchanged academic bytes. It emits only named
check results, not note bodies. Existing C/D/E tests cover the other
safe choices, actual recovery continuation and invalidated context.

Final owner acceptance: use the isolated wheel in a real interactive
terminal on the synthetic workspace produced by the runner, open Home
option 6, capture a synthetic reflection, Back, then Quit. Verify one
record through the Core CLI without printing its text. This is a bounded
physical smoke, not a classroom-workspace or cross-device sync test.
Full local regression, all CI jobs, owner physical smoke and source
reconciliation precede source closeout. Publication remains #426.
