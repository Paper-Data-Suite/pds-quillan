# Quillan 0.11.0 release verification (#426)

Use the [consolidated plan](issue426_consolidated_release_plan.md). Keep Suite 0.2.0 installations on their admitted versions. Operational deployment requires separate approval.

## Boundary

Quillan v0.11.0 adopts Core v0.6.5 publication reader-support metadata and includes
completed scan recovery (#419). The public `quillan_academic_result_manifest_v1`
and `quillan_academic_result_reader_v1` contracts are **unchanged**. The runtime
floor for current development is `pds-core>=0.6.8,<0.7` (#432), with no sibling runtime dependencies or migration. The published v0.10.6 wheel retains the original Core 0.6.5 floor.

Reader metadata is not authorization, not consumer adapter approval, and not a
compatibility promise for any future reader-contract change. Meridian #111 and
Vitrine #103 independently decide adapter compatibility against the declared
reader contract rather than a producer package-version allowlist.

## Exact released Core dependency

- `pds_core-0.6.8-py3-none-any.whl`
- SHA-256: `b4fb914d4feb224a7f3c0a8e9f9f99a5049cd89354a4c0560a7a29a48f78549e`
- Release source commit: `4622fb8b477e625502b07f5d6bc3f482b4b091f1`

## Local checks

Use a clean, non-synced checkout and disposable synthetic profile. Verify the
[Core #258 handoff](https://github.com/Paper-Data-Suite/pds-core/issues/258#issuecomment-8039507588)
with `scripts/verify_core_wheel.py` and `--core-version 0.6.8` before installing.
Verify the installed copy with `--verify-installed` and run pip check.

Build one wheel and sdist from the pinned source. Run Twine and
`scripts/inspect_release_artifacts.py`. Test the installed wheel from outside
the checkout. Record exact hashes, versions, source tree, platform and results.
Reuse the same wheel for native checks. The earlier PowerShell validator and
#427-specific controller are historical helpers, unsuitable for #426 acceptance.

Use Home option 3 for classroom administration. Native roster publication stays
disabled. Keep Core academic evidence schema 2 publication off. Do not use
older writers against tracked classes. For recovery, preserve the affected
workspace and restore a complete verified backup separately with the matching
software. Check class identity, year, history and evidence before switching.
