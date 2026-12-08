# Apps

Ukrainian: [README.uk.md](README.uk.md)

One row in My Vehicle that lists our installed apps; App Installer is always the first row. The other apps have no
row of their own in My Vehicle, so the menu stays short.

## How it works

- All HMI plugins live in one process. An app that can be opened exports one C function
  (`NBTE_OPEN_SCREEN(app, event)` from `sdk/nbte/c/nbte_apps.hpp`); Apps finds it in the loaded library and calls
  it (`nbte::openApp("Deck")`). Back returns to the Apps list.
- An app that should be listed only here hides its own row: its XML entry is
  `applicationType="Custom" insertStateID="3"`. Screen 3 is the stock main menu: it has no list for a row, but it is
  a valid parent for the app's screen.
- A row is shown only when that app is installed.

## Adding an app to the list

1. In the app: a `focusEvent` to its main screen, `NBTE_OPEN_SCREEN`, the XML entry above, and
   `requires=apps-menu` in its `nbtapp.ini` (Apps provides it), so the installer asks for Apps first.
2. Here: a button and an action in `res/Apps.xml`, a line in `kApps` in `src/` (same order as the XML).

## Checks (emulator only)

| Command | What it does |
|---|---|
| `python3 tools/open_check.py` | Presses every row and reports which ones open a screen and return to the list on Back. About 3 minutes. |
| `python3 tools/screen_review.py` | The list, App Installer opened from it, back in the list, on one picture. |

Tested in the emulator only; not yet on a car.
