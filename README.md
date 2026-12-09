# Apps

Ukrainian: [README.uk.md](README.uk.md)

One row in My Vehicle that lists the installed apps; App Installer is always the first row, the others follow by
title. The listed apps have no row of their own in My Vehicle, so the menu stays short. The list is built when the
screen opens: an app joins it by being installed, Apps does not change.

## How it works

- All HMI plugins live in one process. An app that can be opened exports one C function
  (`NBTE_OPEN_SCREEN(app, event)` from `sdk/nbte/c/nbte_apps.hpp`); Apps finds it in the loaded library and calls
  it (`nbte::openApp("Deck")`). Back returns to the Apps list.
- An app that should be listed only here hides its own row: its XML entry is
  `applicationType="Custom" insertStateID="3"`. Screen 3 is the stock main menu: it has no list for a row, but it is
  a valid parent for the app's screen.
- Each time its screen gets the focus Apps reads the `nbtapp.ini` of every installed plugin
  (`nbte::listApps`): `apps_list=yes` puts the app in the list under its `title=`, `apps_list=first` puts it on top
  (App Installer). Up to 24 rows.
- The screen is 24 buttons with texts from data models, the unused ones hidden. A `<list>` component would look the
  same, but in the emulator a press on its row never reached the plugin.

## Adding an app to the list

All of it is in the app; Apps does not change.

1. A `focusEvent` to its main screen and `NBTE_OPEN_SCREEN(app, event)` (`sdk/nbte/c/nbte_apps.hpp`).
2. The XML entry above, with an `entryButtonFocusID` no other app uses (`tests/` checks it).
3. In its `nbtapp.ini`: `title=...`, `apps_list=yes` and `requires=apps-menu` (Apps provides it), so the installer
   asks for Apps first.

The SDK examples (`sdk/examples/`) do exactly this.

## Checks (emulator only)

| Command | What it does |
|---|---|
| `python3 tools/open_check.py [--rows N]` | Presses every row and reports which ones open a screen and return to the list on Back. About 3 minutes. |
| `python3 tools/screen_review.py` | The list, App Installer opened from it, back in the list, on one picture. |

Tested in the emulator only; not yet on a car.
