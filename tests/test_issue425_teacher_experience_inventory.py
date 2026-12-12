"""Source inventory must cover actual safe Notes sites and existing screen helpers."""

from scripts.audit_issue425_teacher_experience import inventory


def test_issue425_inventory_covers_existing_teacher_boundaries() -> None:
    report = inventory()
    assert report["prompt_adoption_matches"] is True
    assert report["notes_enabled_sites"] == 9
    assert int(str(report["direct_input_sites"])) > 9
    assert int(str(report["screen_or_prompt_functions"])) > 0
    calls = report["call_counts"]
    assert isinstance(calls, dict)
    for name in (
        "print_menu_header", "clear_screen", "parse_navigation_choice",
        "handle_session_notes_choice", "handle_scoped_notes_choice",
    ):
        assert calls[name] > 0
