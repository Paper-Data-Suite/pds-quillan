# Quillan 0.11.0 candidate review for #426

**Standalone publication authorized on 2026-12-25. Deployment remains on hold.** Continue standalone
qualification with Quillan roster writes disabled. The previous published
Quillan is 0.10.6. This record supplements the
[consolidated plan](issue426_consolidated_release_plan.md).

## Evidence boundary

The tested source was [21238e2](https://github.com/Paper-Data-Suite/pds-quillan/commit/21238e2c3d2cbb6c8c667025dd604c320f02ad1e),
tree `519debbbaee8af5d8330a894d6bd98217ccbe5c4`. The owner supplied the
Windows console results. Linux results came from isolated local runs.
All application workloads used synthetic data. The following SHA-256
values identify candidate artifacts and private test packages.

| Artifact | SHA-256 |
| --- | --- |
| Quillan 0.11.0 wheel | `8d657ce4828573638c153720ff19222c70ab1adfac2f01f34a9d3d4ac9e58223` |
| Quillan source archive | `e82fd7352bcb8fdca1400eb569e3cd7e5857a2581f4db5bc89f6b0d73ab346a6` |
| Released Core 0.6.8 wheel | `b4fb914d4feb224a7f3c0a8e9f9f99a5049cd89354a4c0560a7a29a48f78549e` |
| E1 Windows x64 package | `1016412257ecc66e5a11ff6ea7e15f8d13cfc4fb42155a8236c565f370cf8120` |
| E2 Windows ARM64 package | `0cf857c1c80930508c42060a7ae08ca74028ee86722df91ce509fbe5d4f2e8aa` |

- Linux Python 3.12 full regression passed 3,380 tests and seven subtests.
  All 31 skips were Windows junction cases. Ruff lint, mypy (458 files),
  compatibility, documentation, strict Twine and artifact inspection passed.
  Formatting drift remains outside this change.
- Claw development passed 314 focused tests including the junction cases
  and seven subtests. One directory symlink privilege skip (WinError 1314)
  remains explicit. The initial final status stopped on six untracked pip
  cache files. Targeted cleanup verified the exact tree and clean status.
- E1 passed on Windows x64 Python 3.14.1, OpenCV 4.13.0.92. E2 passed
  the application checks on Windows ARM64 Python 3.14.11, OpenCV 5.1.0.95,
  with 30 ARM64 extensions. E2 remains **partial** for the full toolchain.
  Both used the same external x64 Poppler 25.07.0 binaries. Surface used
  emulation for these tools. No fully native PDF toolchain claim.
- Both Windows packages use the same test scripts with a Windows-only
  launcher adjustment that supplies the explicit allowed Poppler executable
  to the subprocess audit hook. Application wheels were unchanged.
- Both verified installed origins, dependencies, reader, Notes, application
  workflow, producer lifecycle and retained recovery. Ambiguity, replay,
  interrupted assembly and damaged evidence checks passed. The same
  synthetic journey on each platform produced 19 ready pages, one requiring
  selection and one requiring routing. One recovered response was scored,
  exported and published after Notes and classroom return. Fresh-process
  attention counts were two global and one class item. Restart preserved
  workspace bytes. E1 reported a clean checkout and E2 removed its runtime.

## Roster and upgrade decision

- [#431 fixtures](synthetic_fixtures.md) support self-service development.
  Quillan owns acceptance. The existing issue's older orchestration wording
  still needs reconciliation with the owner's revised scope.
- For [#432](https://github.com/Paper-Data-Suite/pds-quillan/issues/432),
  the installed Linux wheel rejected paired creation with overwrite and
  removal across seven classroom states, 14 refusals with unchanged
  snapshots. The 60 focused installed tests covered reviewed saves, stale
  state, history, interruption, CLI and terminal behavior. Tests enable
  writes temporarily in selected cases. Shipped behavior remains disabled.
  A Linux pseudo-terminal exercised Home, Notes, Back, classroom, Back
  and Quit with green and NO_COLOR headers. Redirected output was plain.
- An offline pip dry run rejected the authenticated Core 0.6.7 wheel with
  this candidate. The declared range is >=0.6.8,<0.7. Only 0.6.8 was
  qualified here. Dependency rejection does not test older applications
  sharing a workspace. Prevent older writers from accessing tracked classes.
- Recommend explicit owner deferral of native roster writes. Keep Home
  option 3 as the Core-owned administration path. Existing paired and
  direct save automation must handle refusal even with --yes. Never
  auto-establish history or repair a partial pair by overwriting it.
  Activation requires separate approval, installed end-to-end classroom
  writes, mixed-version integration and qualification of changed bytes.
- [Suite #75](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/75)
  remains open. Suite 0.2.0's exact pin excludes Core 0.6.8. Keep managed
  installations intact. Preserve v1 reader and manifest contracts and keep
  schema 2 publication disabled. Do not bypass dependency checks.
- Before any separately approved upgrade, inventory participating versions,
  stop concurrent writers and verify a complete backup with a separate
  restore rehearsal. Use a fresh compatible environment. Check identity,
  year, membership history, scans and publication readback before cutover.
  On failure preserve the affected state, isolate it and restore the entire
  verified pre-upgrade snapshot with matching software separately. Never
  point an older writer at newer workspace state.

## F1 Claw owner acceptance

The owner reported `QUILLAN_F1_CLAW_VISUAL_PASS` for package SHA-256
`fce2d0e9cb8c84620da3f17af677f40763a002b0411f2db0f324306c7fc01951`.
The owner confirmed the green title and the plain NO_COLOR title without
visible escape codes, screen clearing and both returns to Teacher Home
after Notes and classroom visits. The guided session allowed only 6, B, 3,
B and Q. The runner also reported 14 default roster refusals, 60 passing
installed tests, plain redirected output and a clean checkout. This covers
guided navigation on Windows x64. Roster activation, upgrade safety and
release approval remain separate.

## Owner disposition and remaining gates

On 2026-12-25 the owner accepted the self-service #431 approach, deferred
#432 native saves, accepted #426 qualification with documented limitations,
accepted the x64 Poppler configuration on ARM64 and the Windows symlink
privilege skip, and kept Suite #75 separate. The #431 and #432 scope
recommendations above are accepted for this candidate. These decisions
authorize preparation only. They do not close issues or waive final
release artifact checks. See the [release notes](releases/v0.11.0.md).

## Synthetic upgrade and restore rehearsal

On Linux, a locally built Quillan wheel from tag v0.10.6
(`93cf0ae84887d79377e6f77c1d0c818af24688a5`) with authenticated Core
0.6.7 created a fictional retained scan with an existing route decision and
missing evidence. A full snapshot and a separate candidate copy were taken.
The qualified 0.11.0 wheel with Core 0.6.8 identified that gap and replayed
the original decision to ready-for-review. Retry left the submission and
file contents unchanged. A fresh restore from the backup opened under the
old pair with the original gap. All 22 directory and file entries matched
across the original, backup and restored trees, including every file byte.

This rehearsal covers one historical recovery path. It used a tag build,
not the published old binary. It does not establish a general downgrade,
concurrent writer compatibility or Suite deployment safety.
