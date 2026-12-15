# Apps

![The Apps grid: installed apps, a badge for actions waiting](screenshot.png)
![The store: official and Community apps](store.png)

Ukrainian: [README.uk.md](README.uk.md)

One row in the Communication menu that opens the app manager: a grid of the installed apps drawn by App Installer
(Deck >= 1.6.0); Apps itself and App Installer have no row of their own (Deck >= 1.6.7). A press on an installed app opens it at
once (Deck >= 1.6.3); Install, Update and Remove live in App Installer's store: a press on an app not installed yet,
or on an app with no screen of its own opens its store card, and Back returns here. The first tile,
**App Installer**, is the store (App Installer's Add apps, with the Official and the Community tabs).
The listed apps have no row of their own in the menus, so they stay short. From 0.4.3 the row is in Communication
(`insertStateID="30"`, the menu a knob press on the Communication tile opens), no longer in My Vehicle. Tested
in the emulator: the HMI ignores `insertStateID` for `applicationType="VehicleInformation"`, and a state that does
not exist gives no row at all (no fallback by XML).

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
  it (`nbte::openApp(name)`). Back from the app returns to the grid, on the same row (0.4.3 with App Installer 1.6.9: `aa open apps @N`).
- An app that should be listed only here hides its own row: its XML entry is
  `applicationType="Custom" insertStateID="3"`. Screen 3 is the stock main menu: it has no list for a row, but it is
  a valid parent for the app's screen.

## The Apps tile on the home screen (0.4.0)

Pad 750 "Apps" goes into the **ConnectedDrive** tile: choose it once in Options > Contents of main menu. It shows a
2 x 2 grid picture (0.4.3: metal tubes over dark glass, `nbte.chromeicon`, in the look of the stock globe) and
"N apps installed"; App Installer 1.6.8+ can show it in the Communication tile too; a **touch** on the tile opens
the app manager, a knob press opens the
ConnectedDrive menu as for stock tiles. Another tile (Communication, Navigation) cannot take it: the HMI puts every
plugin pad into the ConnectedDrive tile (docs/connecteddrive-weather.md 18.12). The label and pictures come from
`res/make_db.py` (`Apps_ALL_Texts.zip`, `Apps_ALL_Images.zip`); `tests/test_tile.py` checks the ids and the line
length.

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
| `python3 tools/open_check.py [--rows N]` | Opens Apps from the Communication menu, presses every row and reports which ones open a screen and whether Back returns to the same row (App Installer's window model is the measure). About 10 minutes. |
| `python3 tools/screen_review.py` | (0.2.x) The list, App Installer opened from it, back in the list, on one picture. |

Tested in the emulator only; not yet on a car.
