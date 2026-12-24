# Issue #426 — consolidated release preparation and qualification

Status: preparation only; not release authorization. Proposed version 0.11.0.
This plan supersedes the intermediate v0.10.6 short gate for #426. Preserve
historical evidence and do not retag or overwrite the published v0.10.6 artifact.

## Frozen integration evidence

- Accepted application baseline: `7b0e712dc4777bfb9128cfd8cf52811beec37dd9`, tree
  `81a5953b27c6e939c97f8755223b868dfda913f6` (#423–425 and #427).
- [#427 controlled installed performance](https://github.com/Paper-Data-Suite/pds-quillan/issues/427#issuecomment-7722999794):
  synthetic Windows x64, 81.95 s to 11.02 s mean, 7.43x, identical
  report and 45 recovery-state identities, 15 scopes, 25 actionable records,
  18,455 to 1,390 audited workspace opens, 465 to 30 PDF subprocess launches.
  Two samples per arm, instrumented, no OS cold-cache or Suite UI claim.
- [#427 split regression](https://github.com/Paper-Data-Suite/pds-quillan/issues/427#issuecomment-7722479435):
  3,361 passed across split environments, 24 Windows symlink privilege skips,
  zero unresolved failures; 82 focused installed passes; Ruff and strict mypy
  (450 files) passed. Candidate wheel SHA-256:
  `a99bb482ff55c2498c29075e67df21830b74ae38070c7fd1021840eb8bd43983`.
  This is an intermediate 0.10.6 wheel, not a published release.
- Claw development checkout reconciled at `4731906` with Core 0.6.8.
  Reserve the Surface for native ARM64 release checks. Reuse exact evidence for unchanged code; qualify
  actual versioned release bytes and any changed behavior separately.

## Safety boundary

For routine #431 development, use [self-service synthetic fixtures](synthetic_fixtures.md).
Quillan owns regression execution and acceptance. Lab supplies datasets.
The following controls apply to #426 candidate qualification.

All execution uses the [Synthetic Lab safety contract](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/SAFETY.md).
Use fresh marked lab clones, explicit roots, isolated profiles and candidate
runtimes, and authenticated artifacts. Never test, enumerate, read, hash,
copy or diagnose production workspaces/student files, including read-only.
No inherited sync credentials, normal teacher launcher or default workspace
fallback. Guard ancestry, links/reparse points, clone markers, before/after
custody, runtime origins and environment before importing application code.
Application-level controls are not an OS sandbox; block or independently
restrict experiments whose access cannot be bounded. No paid hosted CI,
production installation, tag, package upload or publication without separate
authorization. Retain receipts and failure evidence in the lab.

The existing [intermediate validator](../scripts/validate_release_candidate.ps1)
constructs ordinary OS temporary directories, inherits most of the caller's
environment, hard-codes 0.10.6 and Core 0.6.7, and omits the complete #426
workflow. **Do not run it as the #426 release qualification.** Its helpers
are reusable only after source review and explicit guarded lab binding.
Do not run audit_issue423_recovery.py with an omitted workspace or point it
at a teacher workspace; its root resolver accepts default selection.
No historical production replay or broad filesystem inventory is authorized.

## Release dependency and packaging audit

Quillan v0.10.6 remains the release baseline. Core v0.6.8 ships reviewed
roster API v1. Its legacy writer refuses tracked roster overwrites.
Quillan #432 now refuses paired publication and exercises reviewed saves in
synthetic tests. Keep native writes disabled until installed, native and mixed-version
checks support activation. Qualify any activation change on its exact bytes. See the
[writer audit](https://github.com/Paper-Data-Suite/pds-quillan/issues/432#issuecomment-7788394288)
and [Core #261 coordination](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-7788395054).
Keep the current declared Core floor >=0.6.7,<0.7 during preparation. Do not
freeze the next version or minimum dependency until #432/#261/#258 and
[Suite #75](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/75)
are explicitly dispositioned. No new sibling runtime dependencies or
publication vocabulary implied. Preserve PDS2 routing, public manifest/reader
v1, routing/publication/operations entry points, and owner boundaries.

Version change inventory (source reviewed, not a completed repository-wide
version migration):

| Surface | At final version freeze |
| --- | --- |
| quillan/_version.py, pyproject.toml | Single runtime version source; dynamic setuptools version; choose approved Core requirement; preserve Python >=3.11 and dependency constraints unless qualified change |
| README.md, SECURITY.md, development_plan.md, data_contracts.md, resubmission_inbox.md | Distinguish actual release, intermediate build, new candidate; preserve historical notes |
| CHANGELOG.md | Split historical published v0.10.6 evidence from consolidated changes; retain old release dates/sections; add approved new version once |
| scripts/verify_release_compatibility.py | Update explicit active version, previous-release/history inventory, Core specifier, changelog-heading assertions; retain sibling isolation and exact public contracts |
| scripts/inspect_release_artifacts.py, scripts/persist_release_artifacts.py | Update exact filename/metadata and artifact checks, verify wheel/sdist against final source, no overwrite |
| scripts/validate_release_candidate.ps1 | Historical intermediate tooling; replace for #426 with guard-bound orchestration, explicit version/Core pins, not blind string replacement |
| scripts/run_installed_acceptance.py, scripts/verify_installed_issue424_notes.py, scripts/verify_installed_producer_acceptance.py, scripts/verify_installed_issue419_recovery.py | Review version defaults/expectations and invoke only through guarded controller |
| tests/test_release_metadata.py, tests/test_release_compatibility.py, tests/test_issue421_release_gate.py, tests/test_release_artifact_inspection.py, tests/test_release_artifact_persistence.py | Update active assertions deliberately; keep historical fixtures and tests distinguishing published versus development identity |
| .github/workflows/ci.yml, scripts/verify_core_wheel.py | Audit supported interpreter/platform matrix and exact authenticated Core pins; no workflow dispatch or unauthorized CI; record any unavailable gates |

At freeze, run a full tracked-source version-reference inventory (exclude
historical replacements from automatic edits); classify every literal as
active, historical or fixture. Build one versioned wheel/sdist pair per final
source identity, inspect archive contents, compare packaged files with source,
Twine check, record hashes and installed RECORD/direct_url provenance,
pip check and exact imported origins outside checkout. Wheel is pure Python;
native dependencies and Poppler still need architecture-specific evidence.
Do not copy x64 venvs to ARM64 or describe x64 emulation as native acceptance.

## Integrated native synthetic journey (implementation specification)

Existing fixture receipts are inputs, not final acceptance:
[15x45](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/eeec1bb58befee39dc1495cc094f55e6524072eb/manifests/verified/quillan15x45-64be5bb21eec2975.json)
qualifies provider state/timing; [publication fixture](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/manifests/verified/quillanpub-6d4006f8c3f1d0c1.json)
has two native publications and three ratings, not admission; [returned paper](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/manifests/verified/returned-9057d2f3d1900c63.json)
is a mutable returned-paper run, not a reusable sealed seed. Verify local
receipts and exact artifact provenance rather than treating links as local
availability. Use native fixture generation, not manually fabricated
canonical JSON where native writers exist.

Build a dedicated candidate-native 21-page workload in a new marked clone
or a fresh guarded synthetic seed target. This is a new fictional scenario,
not a reconstruction of actual students. Target 19 recoverable physical pages,
one unresolved competing selection and one unresolved route (21 distinct
failure/physical-page identities); freeze the actual identities, intended
routes and expected states before the first action. Never label generated
expectations as observed results. Use distinct students with one issued page
each unless a multi-page negative case explicitly requires otherwise.
Use native roster/class/year/standards/assignment/issuance APIs, authentic
issued response PDFs and native retained scan/failure writers; only the
synthetic failure inputs may be intentionally staged. Include a fictional
written response or authored annotation when review evidence is required;
do not treat blank paper as actual student writing.

| Stage | Driver/source reuse | Required readback and refusal |
| --- | --- | --- |
| J0 custody | Lab guard/prepared receipt; exact wheel provenance from #427 | Explicit root and profile, no fallback, sealed seed unchanged; before inventory and native dependency identity |
| J1 issue and retain | scripts/run_installed_acceptance.py native packet generation and routing; 15x45 native seed approach | 21 distinct physical keys, retained bytes/hash and registration target match; no unsupported route inferred |
| J2 recover and reconcile | scripts/verify_installed_issue419_recovery.py explicit/candidate/historical cases; tests/test_issue423_core_review_reconciliation.py | Read-only list/preflight and denied confirmation leave exact bytes; 19 verified recoveries no longer actionable, two deliberate unresolved cases remain appropriately classified; native evidence and manifest selection preserved; repeated confirmed identical recovery is idempotent; fresh-process list, menu, dashboard and attention agree without inventing Core resolution records |
| J3 negative branches | separate guarded clones for ambiguous route, changed source/evidence, stale decision, interruption and integrity cases from #419 | No writes on refusal, no silent selection or successful completion claim; retain intended recoverable evidence and precise typed partial outcomes; no corruption in positive clone |
| J4 score recovered evidence | run_installed_acceptance.py _exercise_complete_review via real CLI, native review opening | Open exact recovered evidence for at least one verified learner; check physical identity, selected evidence, requirements, review units, ratings and feedback; repeat recovery/inventory does not lose scoring or change selected evidence; unresolved cases do not gain invented scores |
| J5 Notes and classroom | scripts/verify_installed_issue424_notes.py capture/edit/task/archive/return scenarios; #425 real menu/handoff tests | Same workspace through installed caller, exact revision and cancellation; verify no academic changes for Notes-only action; stale context unwinds and reselects; no inferred history; use isolated alternate clone for cross-scope negative; #432 mutating classroom coverage after Core contract |
| J6 export and publication | run_installed_acceptance.py native feedback/report export; scripts/verify_installed_producer_acceptance.py reader and catalog lifecycle | Native registration, manifest generation, authorized publication/readback for recovered rated work; exact selected identity, rating and artifact hashes; unresolved learners excluded or represented only as contract permits; Core catalog and reader agree; no publication from Notes or private comments |
| J7 fresh process and custody | installed Core module entry points, independent readback | Final recovery counts and evidence mapping, scoring/export/publication identity, report scope, all stage receipts, unchanged sealed baseline, unrelated scopes unchanged, exact allowed mutations on positive clone; retain negative clone evidence |

The table is a specification, not executable acceptance. Existing #419
fixtures alone lack the complete native classroom/score/publication journey.
Existing producer acceptance can create its own fixture; do not count
a disconnected producer run as proof recovered work was published.
Implement an adapter that carries the same work/student/evidence identities
from J1 to J7; no broad rewrite of the application. Where an existing
helper hard-codes identifiers or creates unrelated fixtures, factor or
adapt the test helper, not product behavior. Keep all raw reports, hashes,
and test inputs local; GitHub receives bounded aggregate receipts only.

## Gate and publication sequence

1. Finish #432 contract/implementation or obtain explicit owner-approved
   deferral with safe version/activation constraints. No mixed-version
   history adoption without Core and Suite approval.
2. Version/packaging freeze after independent source and documentation work.
3. Reuse unchanged #427 evidence, execute changed-source checks and actual
   versioned installed gates, including the integrated journey. Record
   skip/fail/partial distinctly. Full suite coverage and any exceptions
   remain explicit; no automatic waiver of 24 skipped symlink cases.
4. Native x64 and ARM64 qualification with platform-appropriate lab runtime,
   separate owner-bounded interactive check of green headers, screen clear,
   NO_COLOR/non-TTY, Notes/classroom/return behavior. Prefer synthetic
   rendered/re-ingested paper; physical acceptance only if a changed
   boundary requires it and explicitly authorized.
5. Final exact diff/artifact review, explicit owner release approval,
   merge/reconcile and verify final tree; build/verify exact final artifacts,
   tag/publish using established channel, verify released hashes and fresh
   installed smoke, separately admit Suite composition under #75. No
   publication or production install during preparation.

## B1 adapter implementation checkpoint

The [recovery journey adapter](../scripts/issue426_recovery_journey.py) implements the first connected positive J1/J2/J4 path and a confirmation-denial/retry check. It is deliberately not standalone: the J0 authenticated controller must bind an empty marked run, verified installed candidate wheel, profile and mutation scope before execution. It preserves a local frozen route/physical-page plan, checks all 21 initial and final identities, routes 19 pages to ready-for-review and one competing occurrence to selection-needed, leaves one unassigned route, and rates one recovered learner without exporting/publishing yet. It captures the evidence viewer boundary instead of launching external software. Separate J3 negative clones, restart/menu/attention parity, J5/J6/J7 and native ARM64 remain pending. Source implementation only; no execution or qualification claim.

## B1b controller implementation checkpoint

The [lab controller](../scripts/issue426_lab_controller.py) binds the exact accepted #427 installed wheel and C1/B2 receipts to a newly prepared empty recipe target, authenticates the pinned Lab archive and packaged application bytes, checks the installed RECORD, and uses a separate isolated child. Its preflight action exercises mutation/refusal canaries and real one-page pdfinfo/pdftoppm conversion with bounded arguments and scratch; its journey action additionally invokes the B1a adapter. Both are development-only and not authorized for production. The audit policy is application-level, not native process isolation. The new pdftoppm executable identity is recorded (not previously qualified). Windows execution, static analysis of new scripts, and actual J0/J1/J2/J4 evidence remain pending. Do not run either action until the combined qualification batch is reviewed and issued; J3/J5/J6/J7 remain separate.

## B1c/d implementation checkpoint

The [negative and restart adapter](../scripts/issue426_recovery_checks.py) is wired into the controller's batch mode. The three negative cases each use a fresh marked clone and adapt the existing #419 installed fixture; the original fixture's default behavior is retained. The positive 21-page run has a fresh-process readback with the original inventory digest and workspace writes disabled. Global menu/attention expects two items; the assignment dashboard and class-filtered attention expect one, because the unassigned failure remains genuinely unscoped. Menu screen clearing is intercepted, not a physical terminal qualification. Batch: one preflight, one positive journey, one restart of that clone, three negative clones. Actual execution, compilation/static review and Windows guard behavior remain pending. No release or publication.
