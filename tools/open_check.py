#!/usr/bin/env python3
"""open_check - presses every row of the Apps list in the emulator and tells which ones really open a screen.

Emulator only. One run answers "do all apps still open from Apps and does Back return to the list" without
screenshots to look at: a row passes when pressing it changes the screen and Back brings the list back on the same
row (the HMI list keeps its row, App Installer's window has to open on it: "aa open apps @N").

  open_check.py            walks all rows, prints one line per row, exit status 1 if a row failed
  open_check.py --rows N   checks only the first N rows

The path to the list is by position (English HMI, the plugin set of this repository).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))

from nbte.emu import guest, menu, tiles                                     # noqa: E402

APPS = ("m", 3, 0)                      # main menu > ConnectedDrive > Apps
HUB_LOG = "/dev/shmem/Apps-app.log"     # the Apps plugin writes "open <Plugin> -> ok" there
DECK_MODEL = "/dev/shmem/addapps.txt"   # App Installer's window model: "quit" while the window is closed
DECK_NAV = "/dev/shmem/nbtdeck/aa_nav"  # list | card | card2 | main | open:APP | closed
RETURN_TIMEOUT_S = 8                    # Back closes the app screen and opens the list again, in steps


def opened_lines():
    """The hub log's "open <Plugin> -> ok" lines so far."""
    done = guest.ssh("grep '^open ' %s" % HUB_LOG, capture=True)
    return (done.stdout or "").splitlines()


def last_opened(before):
    """Plugin name from an "open" line newer than the lines in before, or '?'."""
    lines = opened_lines()
    words = lines[-1].split() if len(lines) > len(before) else []
    return words[1] if len(words) > 1 else "?"


def window_open():
    """True while App Installer's window (the Apps list or a card) is up."""
    done = guest.ssh("cat %s" % DECK_MODEL, capture=True)
    return (done.stdout or "quit").strip() != "quit"


def opens_so_far():
    """How many times the Apps plugin asked for its window: the model files outlive an HMI restart, this does not."""
    done = guest.ssh("grep -c '^cmd aa open apps' %s" % HUB_LOG, capture=True)
    return int((done.stdout or "0").strip() or 0)


def opened_since(count):
    """True once the Apps plugin asked for its window again, within RETURN_TIMEOUT_S."""
    deadline = time.time() + RETURN_TIMEOUT_S
    while time.time() < deadline:
        if opens_so_far() > count:
            return True
        time.sleep(0.5)
    return False


def list_row():
    """The row App Installer's Apps list is on, or None while that list is not what the window shows."""
    done = guest.ssh("cat %s; echo; cat %s" % (DECK_NAV, DECK_MODEL), capture=True)
    lines = (done.stdout or "").splitlines()
    if not lines or lines[0].strip() != "list":
        return None
    for line in lines[1:]:
        if line.startswith("sel\t"):
            return int(line.split("\t")[1])
    return None


def close_window(walk):
    """Back until the window is closed: an open list catches the menu key, and Back on the main menu zooms it out."""
    for _ in range(3):
        if not window_open():
            return
        walk.step("key:backspace")


def open_apps(walk):
    """Opens the Apps list; True once its window is up. The carousel walk lands elsewhere now and then (a wheel
    step during the menu animation), so a miss backs out of that submenu and walks again."""
    for _ in range(3):
        close_window(walk)
        count = opens_so_far()
        walk.open(*APPS)
        if opened_since(count):
            return True
        walk.step("key:backspace")
    return False


def same(first, second):
    return tiles.changed_slot(first, second) is None


def back_in_list(row, count):
    """True once the list is back on the row the HMI list kept: Back from an app comes through the ConnectedDrive
    menu and opens the window again (a new open after count; None: the same window, as from the store), in steps."""
    if count is not None and not opened_since(count):
        return False
    deadline = time.time() + RETURN_TIMEOUT_S
    while time.time() < deadline:
        if list_row() == row:
            return True
        time.sleep(0.5)
    return False


def wheel_to(row):
    """Turns the knob until App Installer's list is on this row; False if it does not get there (past the end). The
    window's own row is the measure: the HMI frame shows only the hidden list's cursor, which stops moving early."""
    for _ in range(menu.WIND_LIMIT):
        now = list_row()
        if now == row:
            return True
        if now is None:
            return False
        tiles.drive("wheel:down" if now < row else "wheel:up")
        deadline = time.time() + RETURN_TIMEOUT_S
        while time.time() < deadline and list_row() == now:
            time.sleep(0.3)
        if list_row() == now:
            return False
    return False


def check_row(walk, row):
    """(plugin, opened, came_back) for the row with this index, or None past the end; the list is on screen before
    and after. Row 0 is the store: it opens in the same window, Back there brings the list back without a new open."""
    if not wheel_to(row):
        return None
    in_list = walk.frame()
    before = opened_lines()
    count = opens_so_far()
    walk.step("key:ret")
    opened = not same(in_list, walk.frame())
    if not opened:                                   # right after an HMI restart the first press can be lost
        walk.step("key:ret")
        opened = not same(in_list, walk.frame())
    plugin = last_opened(before)
    if opened:
        walk.step("key:backspace")
    came_back = back_in_list(row, count if plugin != "?" else None)
    return plugin, opened, came_back


def main(argv):
    limit = int(argv[argv.index("--rows") + 1]) if "--rows" in argv else menu.WIND_LIMIT
    failed = 0
    with menu.Walker(os.path.join(ROOT, "work")) as walk:
        if not open_apps(walk):
            print("FAIL the Apps list does not open from the ConnectedDrive menu")
            return 1
        wheel_to(0)
        for row in range(limit):
            result = check_row(walk, row)
            if result is None:
                break
            plugin, opened, came_back = result
            good = opened and came_back
            failed += not good
            print("%-4s row %d  %-9s screen %s, Back %s" % (
                "ok" if good else "FAIL", row, plugin, "opened" if opened else "did not open",
                "returns to the same row" if came_back else "does not return to the same row"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
