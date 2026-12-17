# Quillan v0.10.6 — Short Release Checklist

Historical #421: Core 0.6.5 reader-contract compatibility. Current development gate: Core 0.6.7 (#424). Publication belongs to #426. The checklist below is retained as intermediate history, not the consolidated release acceptance checklist. Use the [#426 qualification plan](issue426_consolidated_release_plan.md) and Synthetic Lab safety contract for all new execution.

- [x] Core 0.6.5 was published; exact wheel SHA-256 documented.
- [x] Source reader-contract declaration added in Slice 1.
- [ ] Current candidate source reconciled, clean, and CI green.
- [ ] Core 0.6.7 exact released wheel verified for current development.
- [ ] Exactly one v0.10.6 wheel and sdist built, inspected and Twine-checked.
- [ ] Isolated installed reader metadata/reader contract acceptance passed.
- [ ] Isolated installed publication workflow and #419 scan recovery passed.
- [ ] Exact artifact hashes, Core identity and source commit recorded.
- [ ] Consolidated #426 owner-approved version, final qualification and publication; do not re-tag v0.10.6.

Do not require historic three-Core wheel qualification, another full pytest run,
physical-paper acceptance, or synchronized Meridian/Vitrine releases.

No external package-index upload or publication, Git tag, GitHub Release, or deployment is authorized without explicit owner approval.

**Release authorization is not implicit in automated test success.**
