"""Validate the header audit's gap categories without emitting screen contents."""

from tests.menu_screen_recorder import RecordedScreen, screen_header_findings


def test_screen_header_findings_distinguish_clear_segments() -> None:
    screens = (
        RecordedScreen(1, "Quillan\nTeacher Home\n\n1. Assignment Management"),
        RecordedScreen(2, ""),
        RecordedScreen(3, "Saved output."),
        RecordedScreen(4, "Quillan\n\n1. Choice"),
        RecordedScreen(5, "\x1b[32mQuillan\x1b[0m\nReview Student Work"),
    )
    assert screen_header_findings(screens) == {
        "blank_segments": [2],
        "missing_identity_segments": [3],
        "missing_title_segments": [4],
    }
