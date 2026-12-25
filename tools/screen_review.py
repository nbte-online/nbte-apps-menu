#!/usr/bin/env python3
"""screen_review - the Apps list in the emulator on one picture: the list, an app opened from it, back in the list.

Emulator only. UiLab opens the list by its plugin name, so the coding and the language do not matter.

  screen_review.py                 the sheet in work/apps-screen.png
  screen_review.py --out FILE.png
  screen_review.py --check GOLDEN.png   compare with an earlier sheet; exit status 1 and the new one in work/
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))

from nbte.emu import screens                                                # noqa: E402

APPS = ("app", "Apps")
PAGES = [
    ("the list", APPS, (screens.TOP,)),
    ("App Installer opened from the list", None, ("key:ret",)),             # App Installer is always the first row
    ("back in the list", None, ("key:backspace",)),
]

if __name__ == "__main__":
    screens.menu_review_main(sys.argv[1:], PAGES, "apps-screen", os.path.join(ROOT, "work"))
