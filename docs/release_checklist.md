# Quillan 0.11.1 candidate checklist

Use the [#426 plan](issue426_consolidated_release_plan.md) and
[release process](release_process.md). Preserve all published artifacts through v0.11.0.

- [ ] Pin the final commit, tree and authenticated Core 0.6.9 wheel.
- [ ] Verify full synthetic regression, static analysis and documented exceptions.
- [ ] Inspect wheel and sdist, verify hashes and install outside the checkout.
- [ ] Verify retained scan recovery, scoring, Notes, navigation and publication.
- [ ] Check Windows x64 and native ARM64 with the same release wheel.
- [ ] Review interactive behavior, upgrade and recovery with the owner.
- [ ] Record Suite #75 disposition and owner approval before release.
- [ ] Verify merged tree and actual published artifacts before announcing the patch.

This checklist grants no authority to tag, create a GitHub Release, upload
artifacts, authorize publication or perform deployment. Record the owner's
decision and the exact approved revision before any release action.
