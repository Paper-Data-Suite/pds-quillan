# Quillan 0.11.0 release verification (#426)

Use the [consolidated plan](issue426_consolidated_release_plan.md). Keep Suite 0.2.0 installations on their admitted versions. Operational deployment requires separate approval.

## Boundary

Quillan v0.11.0 adopts Core v0.6.5 publication reader-support metadata and includes
completed scan recovery (#419). The public `quillan_academic_result_manifest_v1`
and `quillan_academic_result_reader_v1` contracts are **unchanged**. The runtime
floor for current development is `pds-core>=0.6.9,<0.7` (#432), with no sibling runtime dependencies or migration. The published v0.10.6 wheel retains the original Core 0.6.5 floor.

Reader metadata is not authorization, not consumer adapter approval, and not a
compatibility promise for any future reader-contract change. Meridian #111 and
Vitrine #103 independently decide adapter compatibility against the declared
reader contract rather than a producer package-version allowlist.

## Exact released Core dependency

- `pds_core-0.6.9-py3-none-any.whl`
- SHA-256: `1a0dd68593106c74a7dcb159cc642d424199f52708ea04385df129a430d3a9f4`
- Release source commit: `6cd754ac581c4b1f08f46de0129aaafcafe9d393`

## Local checks

Use a clean, non-synced checkout and disposable synthetic profile. Verify the
[Core #258 handoff](https://github.com/Paper-Data-Suite/pds-core/issues/258#issuecomment-8039507588)
with `scripts/verify_core_wheel.py` and `--core-version 0.6.9` before installing.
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
