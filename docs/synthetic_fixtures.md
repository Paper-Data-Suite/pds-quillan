# Synthetic classrooms for Quillan development

[Quillan #431](https://github.com/Paper-Data-Suite/pds-quillan/issues/431) ·
[Suite #72](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/72) ·
[Synthetic Lab](https://github.com/Paper-Data-Suite/pds-synthetic-lab) family `pds-synthetic-lab-v1`

Use only fictional inputs. Never inspect, copy, hash or diagnose a real classroom
or student file, even read-only. Use a dedicated local non-sync development
checkout with its own virtual environment. Keep operational installations separate.

## Run the classroom tests

From the Quillan checkout on the Claw with development dependencies installed:

```powershell
& .\.venv\Scripts\python.exe -B -m unittest -v tests.test_synthetic_classroom
```

Core 0.6.8 exercises six tests. Core 0.6.7 skips the two history tests.
Windows may skip the link-refusal test if directory symlinks are unavailable.
Read the individual results. Any unexpected skip or error needs investigation.
No separate Lab install, batch approval, remote service or access to previous runs
is needed. The tests are also collected by pytest.

## Reuse the fixture

```python
from quillan.roster_management import plan_remove_student
from tests.synthetic_classroom import CLASS, Scenario, classroom

with classroom(Scenario.TRACKED) as root:
    plan = plan_remove_student(root, CLASS, "01002")
    assert len(plan.roster.students) == 2
```

[The helper](../tests/synthetic_classroom.py) accepts only a named scenario.
It creates a fresh marked directory below the checkout's ignored `.pytest-tmp`,
sets an explicit workspace and private profile, and cleans up on normal or
exceptional exit. Use the yielded root explicitly for every operation.
The environment changes are process-wide. Use separate processes for parallel
runs. These controls assume trusted, bounded test code and exclusive access to
the checkout. They do not sandbox untrusted programs.

The fixed [fictional roster](../examples/rosters/english12_p3_synthetic.csv)
defines class `english12_p3` and IDs `01001`, `01002`, `01003` in order.
The active year is 2026-2027. Core writes the class metadata, roster and
history. Expect repeatable membership and ordered roster data. Temporary paths,
event identifiers and history timestamps can vary.

| Scenario | Initial state and purpose |
| --- | --- |
| EMPTY | Active year, no class files. Exercise creation. |
| METADATA_ONLY | One class metadata file, missing roster. Preserve a competing half. |
| ROSTER_ONLY | Three students, no metadata. Never infer a year from the roster. |
| UNTRACKED | Complete pair, three students, no history baseline. |
| TRACKED | Three students, explicitly established coherent baseline. |
| DEPARTED | Two students after reviewed removal. 01002 is historically verified. |
| CONFLICT | After that removal the helper restores the original native CSV in the disposable case only. Three rows disagree with history. Review must refuse. |

The last three cases require Core 0.6.8. The conflict is intentional fault
injection. Never repair it automatically. For stale-edit tests, make a second
reviewed change inside the same case between planning and confirmation.
The partial pairs represent observable states. They do not prove interruption
safety or successful recovery. Verify those behaviors in #432.

## Ownership and reuse

- **Development.** Quillan owns its test cases, assertions and results. Use the
  small local seed for isolated roster tests. Use Synthetic Lab for larger shared
  datasets and record the recipe and seed or fixture ID when needed to reproduce
  a failure. Routine runs require no Lab review or centralized execution tracking.
- **Integration.** Review changes to shared contracts independently. Suite owns
  cross-application compatibility. The fixture helper adds no runtime dependency.
- **Release.** Follow [#426](issue426_consolidated_release_plan.md) for installed
  artifacts, recovery, native devices and release evidence. Keep separate
  candidate runtimes, explicit marked roots and disposable copies. A passing
  fixture test cannot establish release readiness.

Reuse [recovery inventory](../tests/test_issue423_recovery_inventory.py),
[ratings](../tests/test_review_ratings.py) and
[publication](../tests/test_academic_result_publication.py) tests for their
respective contracts. The [15×45 recipe](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/docs/quillan-recovery-15x45.md)
already has #427 evidence for 15 scopes, 45 retained records and 25 actionable
records. Preserve that evidence. The 21-page journey, ambiguous recovery,
scoring and actual installed publication still need candidate-specific checks
under #426.
