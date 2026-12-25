#!/usr/bin/env python3
"""open_check - presses every row of the Apps list in the emulator and tells which ones really open a screen.

Emulator only. One run answers "do all apps still open from Apps and does Back return to the list" without
screenshots to look at: a row passes when pressing it changes the screen and Back brings the list back with the
cursor on the same row. A failed row leaves three pictures in work/ (the list, after the press, after Back).

  open_check.py            walks all rows, prints one line per row, exit status 1 if a row failed
  open_check.py --rows N   checks only the first N rows

It works on the native list (App Installer 1.6.32 and later draw nothing of their own over the HMI) and does not
depend on the coding or the language: UiLab opens the list, the screen itself tells its end.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vendor"))

from nbte import png  # noqa: E402
from nbte.emu import guest, menu, tiles                                     # noqa: E402

HUB_LOG = "/dev/shmem/Apps-app.log"     # the Apps plugin writes "open <Plugin> -> 1" there
RETURN_TIMEOUT_S = 8                    # Back closes the app screen and the list is filled again, in steps
OPEN_TIMEOUT_S = 8                      # a screen of the App Installer's window opens after its answer
CURSOR_RIGHT = 190                      # the cursor bar's column ends left of the row icons
ROW_HEIGHT = 80
STORE = "App Installer"                 # opens inside the Apps plugin itself, so no "open" line names it


def opened_lines():
    """The hub log's "open <Plugin> -> 1" lines so far."""
    done = guest.ssh("grep '^open ' %s" % HUB_LOG, capture=True)
    return (done.stdout or "").splitlines()


def difference(first, second):
    """The box (left, top, right, bottom) of what differs between two frames below the status bar, or None."""
    width, height, mode, old = first
    new = second[3]
    channels = len(mode)
    box = None
    for y in range(tiles.TILE_TOP, height, 2):
        start = y * width * channels
        row_old, row_new = old[start:start + width * channels], new[start:start + width * channels]
        if row_old == row_new:
            continue
        columns = [x for x in range(0, width, 2)
                   if row_old[x * channels:(x + 1) * channels] != row_new[x * channels:(x + 1) * channels]]
        if columns:
            left, top, right, _ = box or (columns[0], y, columns[-1], y)
            box = (min(left, columns[0]), top, max(right, columns[-1]), y)
    return box


def same(first, second):
    """True when both frames show the same list with the cursor on the same row. The cursor bar is drawn with a wide
    or a narrow glow, so a change inside the cursor's column that is no taller than one row does not count; a cursor
    on another row changes two rows."""
    box = difference(first, second)
    return box is None or (box[2] < CURSOR_RIGHT and box[3] - box[1] <= ROW_HEIGHT)


def press(walk, in_list):
    """Presses the row under the cursor; True once the screen changed. Right after an HMI restart the first press
    can be lost, so it is repeated once, but only after OPEN_TIMEOUT_S: a second press on a screen that opened late
    would press its first row."""
    for _ in range(2):
        walk.step("key:ret")
        deadline = time.time() + OPEN_TIMEOUT_S
        while time.time() < deadline:
            if not same(in_list, walk.frame()):
                return True
            time.sleep(0.5)
    return False


def returned(walk, in_list):
    """True once Back shows the list as it was before the press, cursor included."""
    walk.step("key:backspace")
    deadline = time.time() + RETURN_TIMEOUT_S
    while time.time() < deadline:
        if same(in_list, walk.frame()):
            return True
        time.sleep(0.5)
    return False


def save_failure(row, frames):
    """Keeps the frames of a failed row, so its cause can be seen after the run."""
    for name, (width, height, mode, pixels) in frames:
        tiles.save(os.path.join(ROOT, "work", "open-check-row%d-%s.png" % (row, name)),
                   png.encode(width, height, pixels, mode))


def check_row(walk, row):
    """(plugin, opened, came_back) for the row under the cursor."""
    in_list = walk.frame()
    before = len(opened_lines())
    opened = press(walk, in_list)
    lines = opened_lines()
    plugin = lines[-1].split()[1] if len(lines) > before else STORE
    pressed = walk.frame()
    came_back = opened and returned(walk, in_list)
    if not came_back:
        save_failure(row, (("list", in_list), ("pressed", pressed), ("back", walk.frame())))
    return plugin, opened, came_back


def main(argv):
    """Checks the rows one by one; the exit status."""
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    limit = int(argv[argv.index("--rows") + 1]) if "--rows" in argv else menu.WIND_LIMIT
    failed = 0
    with menu.Walker(os.path.join(ROOT, "work")) as walk:
        walk.open(menu.APP, "Apps")
        walk.wind_up()
        for row in range(limit):
            if row and not walk.move("wheel:down"):
                break
            plugin, opened, came_back = check_row(walk, row)
            good = opened and came_back
            failed += not good
            print("%-4s row %-2d %-13s screen %s, Back %s" % (
                "ok" if good else "FAIL", row, plugin, "opened" if opened else "did not open",
                "returns to the same row" if came_back else "does not return to the same row"), flush=True)
            if opened and not came_back:                                    # start over on the next row
                walk.open(menu.APP, "Apps")
                walk.wind_up()
                for _ in range(row):
                    walk.move("wheel:down")
        tiles.drive(tiles.HOME)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
