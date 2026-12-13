# Apps

Ukrainian: [README.uk.md](README.uk.md)

One row in My Vehicle that opens the app manager: a grid of the installed apps drawn by App Installer
(Deck >= 1.6.0), App Installer included. A tile's card has Open, Update (when the account's catalog has a newer
version) and Remove; the first tile, **Get apps**, is the store (App Installer's Add apps, with the Official and
the Community tabs). The listed apps have no row of their own in My Vehicle, so the menu stays short.

## How it works

- Apps 0.3.0 has no drawing of its own: its screen sends `aa open apps` to deck-qnx, whose renderer (`addapps-qnx`)
  draws the window over the HMI. Knob, press and Back go through hidden HMI lists, the same code App Installer uses
  (`sdk/nbte/c/nbte_deck_window.hpp`). Without App Installer 1.6.0 or newer the screen says so.
- The list is every installed plugin with an `nbtapp.ini` (its `title=`, version from `version.txt`); the summary and
  the latest version come from the account's catalog. After them come the official catalog apps not on the unit
  yet ("Get", a card with Install), so Apps shows all of our apps. Remove (pressed twice) never touches App
  Installer or Apps.
- Open: all HMI plugins live in one process. An app that can be opened exports one C function
  (`NBTE_OPEN_SCREEN(app, event)` from `sdk/nbte/c/nbte_apps.hpp`); Apps finds it in the loaded library and calls
  it (`nbte::openApp(name)`). Back from the app returns to the grid.
- An app that should be listed only here hides its own row: its XML entry is
  `applicationType="Custom" insertStateID="3"`. Screen 3 is the stock main menu: it has no list for a row, but it is
  a valid parent for the app's screen.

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
| `python3 tools/open_check.py [--rows N]` | (written for the 0.2.x button list) Presses every row and reports which ones open a screen and return to the list on Back. About 3 minutes. |
| `python3 tools/screen_review.py` | (0.2.x) The list, App Installer opened from it, back in the list, on one picture. |

Tested in the emulator only; not yet on a car.
