#!/usr/bin/env python3
"""open_check - presses every row of the Apps list in the emulator and tells which ones really open a screen.

Emulator only. One run answers "do all apps still open from Apps and does Back return to the list" without
screenshots to look at: a row passes when pressing it changes the screen and Back brings the same list back.

  open_check.py            walks all rows, prints one line per row, exit status 1 if a row failed
  open_check.py --rows N   checks only the first N rows

The path to the list is by position (English HMI, the plugin set of this repository).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))

from nbte.emu import guest, menu, tiles                                     # noqa: E402

APPS = ("m", 4, 5)                      # main menu > My Vehicle > Apps
HUB_LOG = "/dev/shmem/apps-app.log"     # the Apps plugin writes "open <Plugin> -> ok" there


def last_opened():
    """Plugin name from the last line of the hub log, or '?'."""
    done = guest.ssh("tail -1 %s" % HUB_LOG, capture=True)
    words = (done.stdout or "").split()
    return words[1] if len(words) > 1 and words[0] == "open" else "?"


def same(first, second):
    return tiles.changed_slot(first, second) is None


def check_row(walk, row):
    """(plugin, opened, came_back) for the row with this index; the list is on screen before and after."""
    if row and not walk.move("wheel:down"):          # Back leaves the cursor on the row that was opened
        return None
    in_list = walk.frame()
    walk.step("key:ret")
    opened = not same(in_list, walk.frame())
    if not opened:                                   # right after an HMI restart the first press can be lost
        walk.step("key:ret")
        opened = not same(in_list, walk.frame())
    plugin = last_opened()
    if opened:
        walk.step("key:backspace")
    return plugin, opened, same(in_list, walk.frame())


def main(argv):
    limit = int(argv[argv.index("--rows") + 1]) if "--rows" in argv else menu.WIND_LIMIT
    failed = 0
    with menu.Walker(os.path.join(ROOT, "work")) as walk:
        walk.open(*APPS)
        walk.wind_up()
        for row in range(limit):
            result = check_row(walk, row)
            if result is None:
                break
            plugin, opened, came_back = result
            good = opened and came_back
            failed += not good
            print("%-4s row %d  %-9s screen %s, Back %s" % (
                "ok" if good else "FAIL", row, plugin, "opened" if opened else "did not open",
                "returns to the list" if came_back else "does not return to the list"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
