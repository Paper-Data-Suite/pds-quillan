# Quillan v0.10.6 development compatibility gate — Issues #421 / #424

The original #421 release remains historical. The current source retains the
0.10.6 version until #426. This gate is not release authorization.

**#426 supersession:** see the [consolidated release qualification plan](issue426_consolidated_release_plan.md). The short command below is historical intermediate tooling, not the current release gate. Do not execute it for #426: its ordinary temporary directories and inherited environment are not the verified Synthetic Lab boundary.

## Boundary

Quillan v0.10.6 adopts Core v0.6.5 publication reader-support metadata and includes
completed scan recovery (#419). The public `quillan_academic_result_manifest_v1`
and `quillan_academic_result_reader_v1` contracts are **unchanged**. The runtime
floor for current development is `pds-core>=0.6.7,<0.7` (#424), with no sibling runtime dependencies or migration. The published v0.10.6 wheel retains the original Core 0.6.5 floor.

Reader metadata is not authorization, not consumer adapter approval, and not a
compatibility promise for any future reader-contract change. Meridian #111 and
Vitrine #103 independently decide adapter compatibility against the declared
reader contract rather than a producer package-version allowlist.

## Exact released Core dependency

- `pds_core-0.6.7-py3-none-any.whl`
- SHA-256: `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd`
- Release source commit: `0431ecb992898772f150dbda761c411f00a7ec21`

## Short candidate gate

1. Reconcile the exact current candidate source commit and require a clean checkout.
2. Reuse passing CI source checks, rather than rerunning the full suite. CI includes
   pytest, Ruff, strict mypy, documentation and compatibility checks.
3. Authenticate released Core 0.6.7 by exact filename, embedded metadata and SHA-256.
4. Build **one** Quillan 0.10.6 wheel/sdist pair and inspect its metadata, provider
   entry points and archive contents; run Twine check.
5. In **one** source-isolated venv, install the exact Core wheel and exact Quillan
   wheel, run `pip check`, and qualify: the reader declaration and actual reader,
   representative publication/installed application workflow, and Issue #419
   synthetic scan recovery.
6. Persist exactly the qualified pair outside the repository with SHA-256 hashes,
   source commit and Core identity recorded.
7. Publication is deferred to #426; never tag or release this intermediate candidate. No external
   package-index upload without distinct authorization.

Run with:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts/validate_release_candidate.ps1 `
  -PdsCore067Wheel "$HOME\Downloads\pds_core-0.6.7-py3-none-any.whl" `
  -ArtifactOutputDirectory "$HOME\Downloads\quillan-v0.10.6-qualified" `
  -SkipRepositoryDevelopmentChecks
```

Historical v0.10.5, v0.10.4, and older acceptance records are retained as
historic evidence and are **not** repeated against obsolete Core endpoints.
Physical paper/QR testing is not repeated because the physical contract did not change.

This acceptance qualifies producer behavior, not the completeness of Meridian/Vitrine
consumer-side #111/#103 upgrades.
