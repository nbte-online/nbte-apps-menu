"""The Apps list: Apps.xml and the row table of apps_app.cpp must describe the same buttons, in the same order."""
import os
import re
import unittest
import xml.etree.ElementTree as ET

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = os.path.dirname(APP)
MONOREPO = os.path.isdir(os.path.join(APPS, "deck"))   # the other apps are next to this one only in the monorepo


def folder(plugin):
    """apps/<folder> of an app: the car name in lower case, "Apps" is apps-menu."""
    return os.path.join(APPS, "apps-menu" if plugin == "Apps" else plugin.lower())


def xml_rows():
    root = ET.parse(os.path.join(APP, "res", "Apps.xml")).getroot()
    return [(int(b.get("id")), int(b.get("action")), b.get("text")) for b in root.iter("button")]


def source_rows():
    with open(os.path.join(APP, "src", "apps_app.cpp")) as source:
        table = source.read().split("const AppRow kApps[] = {")[1].split("};")[0]
    return [(int(b), int(a), name) for b, a, name in re.findall(r'\{(\d+),\s*(\d+),\s*"(\w+)"\}', table)]


def entry(plugin):
    return ET.parse(os.path.join(folder(plugin), "res", plugin + ".xml")).getroot().find("pluginApp")


def entry_text(plugin):
    return entry(plugin).get("text")


def has_own_menu_row(plugin):
    """False for an app whose entry hooks to the stock main menu screen: it is reachable only through Apps."""
    return not (entry(plugin).get("applicationType") == "Custom" and entry(plugin).get("insertStateID") == "3")


def ini(plugin, key):
    with open(os.path.join(folder(plugin), "res", "nbtapp.ini")) as text:
        values = dict(line.strip().split("=", 1) for line in text if "=" in line and not line.startswith("#"))
    return [item.strip() for item in values.get(key, "").split(",") if item.strip()]


class AppsRows(unittest.TestCase):
    def test_buttons_match_the_table(self):
        self.assertEqual([(b, a) for b, a, _ in xml_rows()], [(b, a) for b, a, _ in source_rows()])

    def test_app_installer_is_first(self):
        self.assertEqual(source_rows()[0][2], "Deck")

    @unittest.skipUnless(MONOREPO, "needs the other apps (monorepo)")
    def test_every_row_names_an_app_by_its_own_title(self):
        for (_, _, text), (_, _, plugin) in zip(xml_rows(), source_rows()):
            self.assertEqual(text, entry_text(plugin), plugin)

    @unittest.skipUnless(MONOREPO, "needs the other apps (monorepo)")
    def test_every_listed_app_can_be_opened(self):
        for _, _, plugin in source_rows():
            sources = os.path.join(folder(plugin), "src")
            texts = [open(os.path.join(sources, f)).read() for f in os.listdir(sources) if f.endswith(".cpp")]
            self.assertTrue(any("NBTE_OPEN_SCREEN(" in t for t in texts), plugin + " has no NBTE_OPEN_SCREEN")


    @unittest.skipUnless(MONOREPO, "needs the other apps (monorepo)")
    def test_an_app_without_its_own_row_requires_the_apps_list(self):
        self.assertIn("apps-menu", ini("Apps", "provides"))
        hidden = [plugin for _, _, plugin in source_rows() if not has_own_menu_row(plugin)]
        self.assertTrue(hidden)
        for plugin in hidden:
            self.assertIn("apps-menu", ini(plugin, "requires"), plugin)

if __name__ == "__main__":
    unittest.main()
