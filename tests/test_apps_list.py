"""The Apps list: Apps.xml and apps_app.cpp agree on ids, and every app that asks for the list (nbtapp.ini apps_list)
can be opened from it and has no row of its own elsewhere."""
import glob
import os
import re
import unittest
import xml.etree.ElementTree as ET

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = os.path.dirname(APP)
ROOT = os.path.dirname(APPS)
MONOREPO = os.path.isdir(os.path.join(APPS, "deck"))   # the other apps are next to this one only in the monorepo


def read(path):
    with open(path, encoding="utf-8") as source:
        return source.read()


def ini_values(path):
    """key -> value of an nbtapp.ini."""
    values = {}
    for line in read(path).splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def listed_apps():
    """(res folder, nbtapp.ini values) of every app and SDK example whose nbtapp.ini has apps_list."""
    found = []
    for ini in sorted(glob.glob(os.path.join(APPS, "*", "res", "nbtapp.ini")) +
                      glob.glob(os.path.join(ROOT, "sdk", "examples", "*", "res", "nbtapp.ini"))):
        values = ini_values(ini)
        if values.get("apps_list"):
            found.append((os.path.dirname(ini), values))
    return found


def plugin_xml(res):
    manifests = glob.glob(os.path.join(res, "*.manifest"))
    name = os.path.splitext(os.path.basename(manifests[0]))[0]
    return ET.parse(os.path.join(res, name + ".xml")).getroot()


def constant(source, name):
    return int(re.search(r"const unsigned %s = (\d+);" % name, source).group(1))


class AppsScreen(unittest.TestCase):
    """The list screen of Apps itself."""

    def test_rows_follow_the_id_scheme_of_the_source(self):
        source = read(os.path.join(APP, "src", "apps_app.cpp"))
        root = ET.parse(os.path.join(APP, "res", "Apps.xml")).getroot()
        rows = constant(source, "kMaxRows")
        button, action, model = (constant(source, name) for name in ("kFirstButton", "kFirstAction", "kFirstModel"))
        expected = [(button + i, action + i, model + i) for i in range(rows)]
        found = [(int(b.get("id")), int(b.get("action")), int(b.get("model"))) for b in root.iter("button")]
        self.assertEqual(found, expected)
        self.assertEqual({int(a.get("id")) for a in root.iter("raAction")}, {action + i for i in range(rows)})
        models = {int(m.get("id")) for m in root.iter("raDataModel")}
        self.assertLessEqual({model + i for i in range(rows)} | {constant(source, "kModelVersion")}, models)
        self.assertEqual(int(root.find(".//hmiState").get("id")), constant(source, "kMainState"))


@unittest.skipUnless(MONOREPO, "the other apps are in the monorepo only")
class ListedApps(unittest.TestCase):
    """Apps that ask for a row in Apps."""

    def test_values_are_known_and_app_installer_is_first(self):
        flags = {values["apps_list"] for _, values in listed_apps()}
        self.assertLessEqual(flags, {"yes", "first"})
        first = [values["title"] for _, values in listed_apps() if values["apps_list"] == "first"]
        self.assertEqual(first, ["App Installer"])

    def test_every_listed_app_has_a_title(self):
        for res, values in listed_apps():
            self.assertTrue(values.get("title"), res)

    def test_every_listed_app_can_be_opened(self):
        for res, _ in listed_apps():
            sources = "".join(read(p) for p in glob.glob(os.path.join(os.path.dirname(res), "src", "*.cpp")))
            self.assertIn("NBTE_OPEN_SCREEN(", sources, res)
            self.assertTrue(list(plugin_xml(res).iter("focusEvent")), "%s: no <focusEvent> to open" % res)

    def test_apps_only_in_the_list_hook_to_screen_3(self):
        for res, values in listed_apps():
            if values.get("requires") != "apps-menu":
                continue
            entry = plugin_xml(res).find("pluginApp")
            self.assertEqual((entry.get("applicationType"), entry.get("insertStateID")), ("Custom", "3"), res)

    def test_entry_focus_ids_are_unique(self):
        seen = {}
        for xml in glob.glob(os.path.join(APPS, "*", "res", "*.xml")) + \
                glob.glob(os.path.join(ROOT, "sdk", "examples", "*", "res", "*.xml")):
            for entry in ET.parse(xml).getroot().iter("pluginApp"):
                focus = entry.get("entryButtonFocusID")
                if focus:
                    self.assertNotIn(focus, seen, "%s and %s" % (xml, seen.get(focus)))
                    seen[focus] = xml


if __name__ == "__main__":
    unittest.main()
