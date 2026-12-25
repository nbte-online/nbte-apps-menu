"""Apps, the manager: Apps.xml and apps_app.cpp agree on ids, and every app that asks for a place in Apps (nbtapp.ini
apps_list) can be opened from it and has no row of its own elsewhere."""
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
    return int(re.search(r"\b%s = (\d+)[;,]" % name, source).group(1))


def constants(source, name):
    """The values of `const unsigned name[] = {a, b, c}`."""
    return [int(v) for v in re.search(r"\b%s\[\] = \{([\d, ]+)\}" % name, source).group(1).split(",")]


class AppsScreen(unittest.TestCase):
    """The manager screen of Apps itself: states with the knob list, events to them, ids as in the source."""

    def test_states_events_and_list_follow_the_source(self):
        source = read(os.path.join(APP, "src", "apps_app.cpp"))
        root = ET.parse(os.path.join(APP, "res", "Apps.xml")).getroot()
        states = [constant(source, n) for n in ("kListState", "kCardState", "kCard2State")]
        events = [constant(source, n) for n in ("kEventList", "kEventCard", "kEventCard2")]
        found = {int(s.get("id")): s for s in root.iter("hmiState")}
        self.assertEqual(sorted(found), states + [constant(source, "kSectionState")])
        section = {constant(source, "kEventSection"): constant(source, "kSectionState")}   # Home (T57)
        self.assertEqual({int(e.get("id")): int(e.get("target")) for e in root.iter("focusEvent")},
                         {**dict(zip(events, states)), **section})
        ring, press, select = (constant(source, n) for n in ("kRingModel", "kActPress", "kActSelect"))
        rings, natives = constants(source, "kRingLists"), constants(source, "kNativeLists")
        models, presses = constants(source, "kNativeModels"), constants(source, "kActNativePress")
        for depth, state in enumerate(states):    # the blank rows and the native rows (0.5.0), one shown at a time
            lists = {int(item.get("id")): item for item in found[state].iter("list")}
            self.assertEqual(sorted(lists), [rings[depth], natives[depth]], state)
            ring_list, native_list = lists[rings[depth]], lists[natives[depth]]
            self.assertEqual((int(ring_list.get("model")), int(ring_list.get("action")),
                              int(ring_list.get("selectAction"))), (ring, press, select))
            self.assertEqual((int(native_list.get("model")), int(native_list.get("action")),
                              int(native_list.get("selectAction"))), (models[depth], presses[depth], select))
            widths = {p.get("id"): p.get("value") for p in native_list.iter("property")}
            self.assertEqual(widths, {"6": "64,700"})   # LIST_COLUMNWIDTH: the icon, then the text
        self.assertEqual(int(root.find(".//entryButton/..").find("actions/hmiAction").get("target")), states[0])
        self.assertEqual(found[states[1]].get("parentId"), str(states[0]))
        self.assertEqual(found[states[2]].get("parentId"), str(states[1]))

    def test_needs_the_app_installer_that_draws_it(self):
        """1.6.29 writes the rows of the native view in the HMI language, wrapped by characters (1.6.27: Home rows)."""
        self.assertEqual(ini_values(os.path.join(APP, "res", "nbtapp.ini"))["requires"], "app:Deck>=1.6.29")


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
            # the macro, or an own nbte_open_screen() when the app picks its screen (EngineMon: the start screen)
            self.assertTrue("NBTE_OPEN_SCREEN(" in sources or "void nbte_open_screen()" in sources, res)
            self.assertTrue(list(plugin_xml(res).iter("focusEvent")), "%s: no <focusEvent> to open" % res)

    def test_apps_only_in_the_list_hook_to_screen_3(self):
        for res, values in listed_apps():
            if values.get("requires") != "apps-menu":
                continue
            entry = plugin_xml(res).find("pluginApp")
            # the App Installer sits in ConnectedDrive's apps, next to Apps (owner 2026-12-18)
            screen = "50" if os.path.basename(os.path.dirname(res)) == "deck" else "3"
            self.assertEqual((entry.get("applicationType"), entry.get("insertStateID")), ("Custom", screen), res)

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
