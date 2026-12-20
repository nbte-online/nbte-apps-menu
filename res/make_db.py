#!/usr/bin/env python3
"""Build the resource archives named by Apps.manifest, for the "Apps" main-menu tile (pad 750 in Apps.xml).

  Apps_ALL_Texts.zip   <lang>.txt with "id=text" lines (PluginsCoded text DB format)
  Apps_ALL_Images.zip  <imageId>.png

Why: the pad row in "Contents of main menu" reads its label from a textIdModel and its preview from an
imageIdModel; the tile's picture is an ImageDB id too (sdk/nbte/c/nbte_pad.hpp). Every id used in Apps.xml and
src/apps_app.cpp must exist here. The app icons of the native lists (ids 1..N, named by App Installer's daemon in
its rows, sdk/nbte/c/nbte_deck_rows.h) come from res/app_icons.zip, App Installer's own icons (apps/deck/res/
make_images.py refreshes the copy).

Usage: python3 res/make_db.py [outdir]   (default: res/)
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vendor"))   # the nbte package (vendor/nbte -> sdk/nbte)
from nbte import chromeicon, lineicon  # noqa: E402

LANGS = {"de": "Deutsch", "en-UK": "English (UK)", "en-US": "English (US)", "es-ES": "Espanol",
         "es-US": "Espanol (US)", "fr-FR": "Francais", "fr-CA": "Francais (CA)", "it": "Italiano",
         "pt": "Portugues", "ru": "Russian"}

TEXT_PAD_ENTRY = 1          # textIdModel 745: pad row label in "Contents of main menu"
TEXT_BLANK = 2              # defaultValue of the pad's String columns (CustomMapping needs an existing text id)
TEXT_STOCK_ENTRY = 3        # textIdModel 771: the "ConnectedDrive" row (pad 751, the stock globe)
IMAGE_PAD_PREVIEW = 57001   # imageIdModel 746: pad row preview
IMAGE_ENTRY = 57003         # imageIdModel 790: icon of the "Apps" row in ConnectedDrive, as Weather's (nbte.lineicon)
IMAGE_STOCK_PREVIEW = 57002 # imageIdModel 772: preview of the "ConnectedDrive" row
IMAGE_TILE = 57010          # the tile's large picture (src/apps_app.cpp kTileImage)
TILE_SIZE = 200             # the stock tile pictures (the ConnectedDrive globe) are about this size

# The HMI plugin image path shows red and blue exchanged: the warm metal of the tile picture needs the swap.
SWAP_RB = True

LABELS = {
    TEXT_PAD_ENTRY: {"en": "Apps", "ru": "Приложения", "de": "Apps", "fr": "Applis", "it": "App", "es": "Apps",
                     "pt": "Apps"},
    TEXT_BLANK: {"en": " "},
    TEXT_STOCK_ENTRY: {"en": "ConnectedDrive"},
}


def texts_for(lang):
    """id -> text of one TextDB language file ("de", "en-UK", "ru", ...)."""
    base = lang.split("-")[0]
    return {text_id: by_lang.get(base, by_lang["en"]) for text_id, by_lang in LABELS.items()}


def main():
    """Write both archives into the output folder."""
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    texts_zip = os.path.join(out, "Apps_ALL_Texts.zip")
    with zipfile.ZipFile(texts_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for lang, name in LANGS.items():
            body = "100000=%s\n" % name + "".join("%d=%s\n" % kv for kv in sorted(texts_for(lang).items()))
            z.writestr(lang + ".txt", body.encode("utf-8"))
    images_zip = os.path.join(out, "Apps_ALL_Images.zip")
    with zipfile.ZipFile(images_zip, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("%d.png" % IMAGE_PAD_PREVIEW, lineicon.icon_png("apps", 160, swap_rb=SWAP_RB))
        z.writestr("%d.png" % IMAGE_ENTRY, lineicon.icon_png("apps", swap_rb=SWAP_RB))
        z.writestr("%d.png" % IMAGE_STOCK_PREVIEW, lineicon.icon_png("globe", 160, swap_rb=SWAP_RB))
        z.writestr("%d.png" % IMAGE_TILE, chromeicon.picture_png("apps", TILE_SIZE, swap_rb=SWAP_RB))
        with zipfile.ZipFile(os.path.join(HERE, "app_icons.zip")) as icons:   # list rows: no R/B swap there
            for name in icons.namelist():
                z.writestr(name, icons.read(name))
    print("wrote %s, %s" % (texts_zip, images_zip))


if __name__ == "__main__":
    main()
