from __future__ import annotations

from itertools import product

import pytest
from pds_core import menu_navigation as core_navigation

from quillan.menu_navigation import (
    NavigationChoice,
    QuitQuillan,
    ReturnToMainMenu,
    navigation_hint,
    parse_navigation_choice,
    print_navigation_options,
)


@pytest.mark.parametrize("value", ["b", "B"])
def test_parse_navigation_choice_back_is_case_insensitive(value: str) -> None:
    assert parse_navigation_choice(value) is NavigationChoice.BACK


@pytest.mark.parametrize("value", ["m", "M"])
def test_parse_navigation_choice_unwinds_to_main_menu(value: str) -> None:
    with pytest.raises(ReturnToMainMenu):
        parse_navigation_choice(value)


@pytest.mark.parametrize("value", ["q", "Q"])
def test_parse_navigation_choice_quits(value: str) -> None:
    with pytest.raises(QuitQuillan):
        parse_navigation_choice(value)


@pytest.mark.parametrize("value", ["a", "A"])
def test_all_is_available_only_when_explicitly_enabled(value: str) -> None:
    assert parse_navigation_choice(value) is None
    assert (
        parse_navigation_choice(value, allow_all=True)
        is NavigationChoice.ALL
    )


@pytest.mark.parametrize("flags", list(product((False, True), repeat=4)))
def test_navigation_adapter_matches_released_core_for_all_flags(
    flags: tuple[bool, bool, bool, bool],
    capsys: pytest.CaptureFixture[str],
) -> None:
    back, main, quit_menu, all_items = flags
    for value in ("b", " B ", "m", " M ", "q", " Q ", "a", " A ", "",
                  "n", "w", "h", "1", ":notes", "back", "yes", "SAVE"):
        kwargs = {
            "allow_back": back, "allow_main_menu": main,
            "allow_quit": quit_menu, "allow_all": all_items,
        }
        try:
            expected = core_navigation.parse_navigation_choice(value, **kwargs)
        except core_navigation.ReturnToMainMenu:
            with pytest.raises(ReturnToMainMenu) as caught:
                parse_navigation_choice(value, **kwargs)
            assert type(caught.value) is ReturnToMainMenu
        except core_navigation.QuitPDS:
            with pytest.raises(QuitQuillan) as quit_caught:
                parse_navigation_choice(value, **kwargs)
            assert type(quit_caught.value) is QuitQuillan
        else:
            actual = parse_navigation_choice(value, **kwargs)
            assert actual is (None if expected is None else NavigationChoice(expected.value))
    print_navigation_options(back=back, main_menu=main, quit=quit_menu, all_items=all_items)
    assert capsys.readouterr().out.splitlines() == list(core_navigation.navigation_labels(
        back=back, main_menu=main, quit=quit_menu, all_items=all_items
    ))
    assert navigation_hint(all_items=all_items) == core_navigation.navigation_hint(all_items=all_items)
