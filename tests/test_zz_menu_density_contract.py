"""Collection and execution contract for all real density acceptance tests."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
import inspect
import json
import os

import pytest

from tests.menu_screen_recorder import (
    recorded_workflow,
    recorder_events,
    screen_header_findings,
    workflow_audit_metrics,
)
from tests.test_menu_density_matrix import (
    MENU_DENSITY_ACCEPTANCE_MATRIX,
    REQUIRED_MENU_DENSITY_WORKFLOWS,
)


@pytest.mark.menu_density_contract
def test_menu_density_matrix_collected_and_executed_exactly_once(
    request: pytest.FixtureRequest,
) -> None:
    registered = set(MENU_DENSITY_ACCEPTANCE_MATRIX.values())
    collected = {item.nodeid: item for item in request.session.items}
    marked_items: dict[str, list[pytest.Item]] = {}
    for item in request.session.items:
        marker = item.get_closest_marker("menu_density_workflow")
        if marker is None:
            continue
        assert len(marker.args) == 1 and not marker.kwargs
        label = marker.args[0]
        assert isinstance(label, str)
        marked_items.setdefault(label, []).append(item)

    assert set(marked_items) == REQUIRED_MENU_DENSITY_WORKFLOWS
    assert Counter(
        label for label, items in marked_items.items() for _item in items
    ) == Counter({label: 1 for label in REQUIRED_MENU_DENSITY_WORKFLOWS})
    assert registered == {
        items[0].nodeid for items in marked_items.values()
    }
    assert registered <= collected.keys()

    expected_events = frozenset(
        {"instantiated", "installed", "screens", "asserted"}
    )
    audit_rows: list[dict[str, object]] = []
    header_rows: list[dict[str, object]] = []
    for label, node_id in MENU_DENSITY_ACCEPTANCE_MATRIX.items():
        item = collected[node_id]
        marker = item.get_closest_marker("menu_density_workflow")
        assert marker is not None and marker.args == (label,)
        assert recorder_events(node_id) == expected_events
        source = inspect.getsource(getattr(item, "obj"))
        assert "MenuScreenRecorder" in source
        assert ".install(" in source
        assert ".screens(" in source
        assert "assert_focused_child_screen(" in source
        assert "RecordedScreen(" not in source

        metrics = workflow_audit_metrics(node_id)
        assert metrics is not None
        audit_rows.append({"label": label, **asdict(metrics)})
        workflow = recorded_workflow(node_id)
        assert workflow is not None
        header_rows.append({
            "label": label, "screen_count": len(workflow.screens),
            **screen_header_findings(workflow.screens),
        })

    if os.environ.get("QUILLAN_TEACHER_WORKFLOW_AUDIT") == "1":
        print("=== QUILLAN TEACHER WORKFLOW AUDIT METRICS BEGIN ===")
        for row in audit_rows:
            print(json.dumps(row, sort_keys=True))
        print("=== QUILLAN TEACHER WORKFLOW AUDIT METRICS END ===")
        print("=== QUILLAN SCREEN HEADER AUDIT BEGIN ===")
        for row in header_rows:
            print(json.dumps(row, sort_keys=True))
        print("=== QUILLAN SCREEN HEADER AUDIT END ===")
