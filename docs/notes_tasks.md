# Quillan Notes & Tasks — Core 0.6.7 adoption

Current development source; availability in a published Quillan release is
tracked separately in #426.

## Teacher use

Open Home option 6 or type `:notes` at one of these interactive menu choices:
Home; Review Student Work; Assignment Review Actions; Selected Student Review
(no evidence, awaiting assembly, or review-ready); Recover Retained Scan Pages;
Resolve Scan Review Items; All Active Scan Problems. Nine exact prompt sites.

Core opens its existing Notes & Tasks menu. Quick Capture offers Idea, Task and
Reflection. Enter text, then `:save` on its own line; `:cancel` discards the draft.
Browse Open Tasks or Recent Notes, search/filter, edit text, complete/reopen a
Task, archive/unarchive. Back restores a fresh originating screen where safe;
M returns to Quillan Home and Q quits. A confirmed save remains saved after Back
or cancellation. Read the actual outcome; uncertain/partial results require
inspection before retrying.

The caller revalidates workspace, roster, assignment and selected student as
appropriate. Stale scope unwinds for reselection. Recovery inventories refresh
before a new numbered choice. Normal navigation does not write academic data.

## Exclusions and privacy

All other prompts are excluded by default, including route/evidence selection,
confirmation, picker, numeric/data entry, search, file paths, pauses, and
unfinished review/feedback drafts. In note text `:notes` is literal data.
Redirected/noninteractive Quillan prompts do not intercept it. The source
census records each prompt; the adoption verifier checks actual handler counts.

Workspace Notes are stored only by Core in `.pds/notes/v1/` and are visible to
other qualified consumers using the same workspace. They are not Quillan
`review.json` private_notes, ratings, feedback, results or attention counts.
Quillan sends only the selected workspace, never structured student metadata.
Notes follow workspace permissions; they are not encrypted or individually
access-controlled by this integration. Avoid confidential student information.
Do not include note bodies in diagnostics or acceptance receipts.

## Direct Core commands

Use the canonical Core CLI rather than a second Quillan writer:

```powershell
pds-core notes --help
pds-core notes list
pds-core notes search "planning"
pds-core notes create --category task --text-file task.txt
```

Use global `--workspace PATH` before `notes` for an explicit invocation-only
workspace. Show/edit/complete/reopen/archive/unarchive use exact note IDs and
expected revisions for mutations. JSON output can include private text; do
not attach it to issue reports. On stale revision reload first; on conflict
preserve both copies and investigate rather than retry blindly.

See the [Core teacher-experience contract](https://github.com/Paper-Data-Suite/pds-core/blob/v0.6.7/docs/teacher_experience_contract_v1.md)
and [Core CLI contract](https://github.com/Paper-Data-Suite/pds-core/blob/v0.6.7/docs/notes_cli_240.md).
