"""Host tests of the "Apps" main-menu tile (pad 750): ids shared by Apps.xml, src/apps_app.cpp and res/make_db.py,
and the tile's text line against the measured room of the stock widget (sdk/nbte/pad.py)."""
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(APP, "vendor"))
sys.path.insert(0, os.path.join(APP, "res"))
from nbte import pad  # noqa: E402
import make_db  # noqa: E402


def source():
    with open(os.path.join(APP, "src", "apps_app.cpp"), encoding="utf-8") as f:
        return f.read()


class TileTest(unittest.TestCase):
    """The pad the user picks in Contents of main menu and what it shows."""

    def setUp(self):
        self.app = ET.parse(os.path.join(APP, "res", "Apps.xml")).getroot().find("pluginApp")
        self.pad = self.app.find("hmiViews/pad")

    def test_pad_models_exist(self):
        """model, textModel and iconModel of the pad are declared, and their ids are in the resource DBs."""
        models = self.app.find("models")
        table = models.find("raListModel[@id='%s']" % self.pad.get("model"))
        self.assertEqual(table.get("modelType"), "CustomMapping")
        text = models.find("textIdModel[@id='%s']" % self.pad.get("textModel"))
        self.assertIn(int(text.get("textId")), make_db.LABELS)
        icon = models.find("imageIdModel[@id='%s']" % self.pad.get("iconModel"))
        self.assertEqual(int(icon.get("imageId")), make_db.IMAGE_PAD_PREVIEW)
        for column in table.iter("column"):
            if column.get("defaultValue"):
                self.assertIn(int(column.get("defaultValue")), make_db.LABELS)

    def test_tap_opens_the_list(self):
        """The pad action is the entry button's action: a tap on the tile opens the app manager."""
        self.assertEqual(self.pad.get("action"), self.app.find("entryButton").get("action"))

    def test_code_ids_match(self):
        code = source()
        self.assertIn("kPadModel = %s" % self.pad.get("model"), code)
        self.assertIn("kTileImage = %d" % make_db.IMAGE_TILE, code)

    def test_tile_line_fits(self):
        """The longest count line stays inside NoMessage_Text of LT_Table_ID6L_Not_Pad (clipped without an ellipsis)."""
        fmt = re.search(r'"(%u apps installed)"', source()).group(1)
        columns = [c.get("key") for c in self.app.find("models/raListModel[@id='%s']" % self.pad.get("model"))
                   .iter("column")]
        actions = re.search(r'"(%u actions waiting)"', source()).group(1)
        self.assertIn('"1 action waiting"', source())
        for line in (fmt % 40, "1 action waiting", actions % 4000):
            cells = [None, " ", None, line]
            self.assertEqual(pad.overlong(self.pad.get("widgetName"), columns, cells), [])


if __name__ == "__main__":
    unittest.main()
