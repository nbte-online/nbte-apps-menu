# Apps

![Apps: the installed apps in a native iDrive list](screenshot.png)
![ConnectedDrive: Apps and App Installer rows with their own icons, like Weather](connecteddrive.png)
![App Installer: the "Show:" filter and the apps, native too](store.png)

Ukrainian: [README.uk.md](README.uk.md)

One row in the ConnectedDrive apps menu that opens the app manager: the **installed** apps as a native iDrive list
(0.5.4 with App Installer 1.6.32; before, a grid App Installer drew over the HMI, still there with
`addapps_view=overlay`, see "How it works"); Apps itself and App Installer have no tile of their own (Deck >= 1.6.7). A press on an
installed app opens it at once (Deck >= 1.6.3); an app with no screen of its own (`headless=yes`, Diag) shows its
card here with a line about what it is doing (Diag: its logs and when nbte.online last took them, Deck >= 1.6.22).
Apps not on the unit are only in App Installer's store (Deck >= 1.6.22, before they were tiles here too): the first
row, **App Installer**, is the store (Add apps, with the Official and the Community tabs), and Update and Remove
live in its cards. The last row, **Running** (Deck >= 1.6.42), shows the memory and CPU of the running apps and stops
them. From 0.4.7 the row is in the ConnectedDrive apps menu (`insertStateID="50"`, after the stock
apps row `7514`, next to the App Installer row), where an owner looks for apps; 0.4.3-0.4.6 had it in
Communication, earlier versions in My Vehicle. Tested in the emulator: the HMI ignores `insertStateID` for
`applicationType="VehicleInformation"`, and a state that does not exist gives no row at all (no fallback by XML).

## Status (2026-12-20)

- On the car (2026-12-18, 0.4.6): Apps opened, but it listed apps that were not installed and the head unit stayed
  slow after Back. Both are fixed in 0.4.7, checked in the emulator.
- Not yet on the car: the native iDrive lists (0.5.4 and later).

## How it works

- Apps 0.3.0 has no drawing of its own: its screen sends `aa open apps` to deck-qnx, whose renderer (`addapps-qnx`)
  draws the window over the HMI. Knob, press and Back go through hidden HMI lists, the same code App Installer uses
  (`sdk/nbte/c/nbte_deck_window.hpp`). Without App Installer 1.6.0 or newer the screen says so.
- Native view (0.5.0, App Installer 1.6.26): with `addapps_view=native` in `/var/opt/nbtdeck/deck.conf` nothing is
  drawn over the HMI. App Installer's daemon writes the rows and Apps puts them into its own HMI lists, with the app
  icons from its ImageDB (`res/app_icons.zip`, the same pictures and ids as App Installer's). Home is native too
  (0.5.1, App Installer 1.6.27): a row a tile, the tile's options as button rows; Move carries the tile to the row
  pressed next. Russian in the native lists too (0.5.2, App Installer 1.6.29): the rows go as UTF-16 strings,
  which the HMI shows whole, not as Latin-1 char strings. Since 0.5.3 the title ("Приложения", "Главный экран") too.
  Since 0.5.4 (App Installer 1.6.32) native is the default; the title follows the window ("App Installer" for the
  store inside Apps), and long rows are shortened ("Name - Update 1.3.0"). Since 0.5.5 (App Installer 1.6.33) only
  `addapps_view=overlay` or `list` brings the overlay back: `grid`, the old default left in old plugin folders,
  counts as native, so an update never carries it over the new default.
- Icons (0.5.6, App Installer 1.6.39): the Apps row in ConnectedDrive has an icon as the stock rows and Weather do
  (`imageModel` of its entry button, drawn by `sdk/nbte/lineicon.py`), App Installer's row too. In the native lists
  every action row has an icon in the tiles' style: Install, Update, Open, Remove, Back, Restart iDrive, Home's
  Move / Show / Hide / Size / Done, and the filter row "Show: ..." two arrows, so it reads as a row that changes when
  pressed.
- The list is every installed plugin with an `nbtapp.ini` (its `title=`, version from `version.txt`); the summary and
  the latest version come from the account's catalog. Since 0.4.7 Apps lists only what is installed; new apps are
  got in App Installer. Remove (pressed twice) never touches App Installer or Apps.
  A row of Apps is the app's name alone (App Installer 1.6.40): the version and installed or not are shown in
  App Installer, Apps is there to open the app.
- Language (0.4.7, App Installer 1.6.22): on open the plugin asks the HMI for its language and writes it to
  `/dev/shmem/nbtdeck/hmi_lang`; with Russian the screens are in Russian (`apps/deck/src/aa_lang.c`) and an app's
  summary comes from its `summary_ru=`. Other languages stay English.
  App Installer's own HMI buttons are text ids (`textIdModel`) from `Deck_ALL_Texts.zip`
  (`apps/deck/res/make_texts.py`): the HMI shows char models as Latin-1, so Cyrillic cannot go through them.
- Back from the grid (0.4.7): the list state keeps "shown" when ConnectedDrive shows it in its preview pane, so
  the plugin closes the window when the list loses focus with no card over it (two polls). Before 0.4.7 the window
  stayed over the menu after Back and kept drawing, which made the whole HMI lag.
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
| `python3 tools/open_check.py [--rows N]` | Opens Apps from the ConnectedDrive apps menu, presses every row and reports which ones open a screen and whether Back returns to the same row (App Installer's window model is the measure). About 10 minutes. |
| `python3 tools/screen_review.py` | (0.2.x) The list, App Installer opened from it, back in the list, on one picture. |

These checks run in the emulator.

## Contact

Questions, ideas, bug reports: info@nbte.online. Install the apps on your car: [nbte.online](https://nbte.online).
