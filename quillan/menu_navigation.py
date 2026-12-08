"""Shared navigation primitives for teacher-facing interactive menus."""

from __future__ import annotations

from enum import Enum

from pds_core import menu_navigation as core_navigation


class NavigationChoice(Enum):
    """A recognized controlled-prompt navigation command."""

    BACK = "b"
    MAIN_MENU = "m"
    QUIT = "q"
    ALL = "a"


class ReturnToMainMenu(Exception):
    """Unwind the current workflow and redraw Quillan's main menu."""


class QuitQuillan(Exception):
    """Unwind the current workflow and exit Quillan cleanly."""


def parse_navigation_choice(
    value: str,
    *,
    allow_back: bool = True,
    allow_main_menu: bool = True,
    allow_quit: bool = True,
    allow_all: bool = False,
) -> NavigationChoice | None:
    """Parse a letter command from a controlled prompt and raise global signals."""
    try:
        choice = core_navigation.parse_navigation_choice(
            value,
            allow_back=allow_back,
            allow_main_menu=allow_main_menu,
            allow_quit=allow_quit,
            allow_all=allow_all,
        )
    except core_navigation.ReturnToMainMenu:
        raise ReturnToMainMenu from None
    except core_navigation.QuitPDS:
        raise QuitQuillan from None
    return None if choice is None else NavigationChoice(choice.value)


def print_navigation_options(
    *,
    back: bool = True,
    main_menu: bool = True,
    quit: bool = True,
    all_items: bool = False,
) -> None:
    """Print the standard commands supported by a controlled prompt."""
    core_navigation.print_navigation_options(
        back=back, main_menu=main_menu, quit=quit, all_items=all_items
    )


def navigation_hint(*, all_items: bool = False) -> str:
    """Return a concise invalid-selection hint for the standard commands."""
    return core_navigation.navigation_hint(all_items=all_items)
