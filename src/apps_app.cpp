// apps_app.cpp - libApps.so: the "Apps" row in My Vehicle for NBT Evo: the app manager.
//
// The screen is App Installer's (apps/deck): its renderer draws the installed apps as tiles over this plugin's
// states, each app with a card (Open, Update when the account has a newer one, Remove), and "Get apps", the store
// with the Official and Community tabs. This plugin is the knob and the HMI side only (sdk nbte_deck_window.hpp):
// it sends "aa open apps" to App Installer's daemon, the rows of a hidden list as steps, presses, and follows the
// daemon: a deeper state for a card, App Installer's own screen for its Settings tile, an app's own screen for Open
// (nbte::openApp, nbte_apps.hpp; Back returns here).
//
// Needs App Installer (Deck) 1.6.0 or newer: nbtapp.ini requires it, the label says so when it is missing.
//
// ids shared with Apps.xml: hmiStates 720 / 722 / 724 (the list, a card, a card over a card), focusEvents 70..72 to
// them, raListModel 740 (blank rows), raAction 742 (press), selectAction 743, label model 741.
// The "Apps" main-menu tile: pad 750 (raListModel 744, LT_Table_ID6L_Not_Pad) shows a picture and how many apps are
// installed; the user picks it once in Options > Contents of main menu (ConnectedDrive tile). A tap on the tile opens
// the list (pad action 700); the knob opens the tile's own menu, as for stock tiles.
// Log: /dev/shmem/Apps-app.log
#include "nbte_plugin.hpp"
#include "nbte_apps.hpp"
#include "nbte_deck_window.hpp"
#include "nbte_pad.hpp"

#define APPS_VERSION "0.4.0"

namespace {

const unsigned kListState = 720, kCardState = 722, kCard2State = 724;
const unsigned kEventList = 70, kEventCard = 71, kEventCard2 = 72;
const unsigned kRingModel = 740, kModelLabel = 741, kActPress = 742, kActSelect = 743;
const unsigned kPadModel = 744, kTileImage = 57010;   // ids shared with Apps.xml and res/make_db.py
const unsigned kPollMs = 250, kPollsAfter = 8;          // a few polls after the last state went: the window closes

void logLine(const char* line) { nbte::log("%s", line); }

void goMain(bmw::PluginApp*) {                          // the store's Settings tile: App Installer's own screen
    nbte::log("open Deck -> %d", (int)nbte::openApp("Deck"));
}

nbte::DeckWindow g_window = {"aa open apps", {kListState, kCardState, kCard2State},
                             {kEventList, kEventCard, kEventCard2}, 3, kRingModel, &goMain, 0, &logLine};

/* The tile: the apps picture over "N apps installed" (NoMessage_Text holds about 20 characters). */
void showTile(bmw::PluginApp* app) {
    nbte::ListedApp rows[40];
    unsigned count = nbte::listApps(rows, sizeof rows / sizeof rows[0]);
    char line[32];
    snprintf(line, sizeof line, count == 1 ? "1 app installed" : "%u apps installed", count);
    nbte::PadRow().image(kTileImage).text(" ").flag(true).text(line).show(app, kPadModel);
    nbte::log("tile: %u apps", count);
}

bool openOne(const char* name) {
    if (nbte::openApp(name)) return true;
    static char cmd[48];                                // no screen to show: the app's card instead
    snprintf(cmd, sizeof cmd, "aa open apps:%s", name);
    g_window.openCmd = cmd;
    nbte::deckOpen(g_window);
    g_window.openCmd = "aa open apps";
    return false;
}

nbte::Timer g_tick;
unsigned g_idle;

void tick() {
    bmw::PluginApp* app = nbte::app();
    if (!app) return;
    nbte::deckPoll(g_window, app);
    g_idle = nbte::deckAnyShown(g_window) ? 0 : g_idle + 1;
    if (g_idle < kPollsAfter) g_tick.start(app, kPollMs, &tick);
}

void shown(unsigned level, bool on) {
    bmw::PluginApp* app = nbte::app();
    if (!app) return;
    nbte::deckShown(g_window, app, level, on);
    if (!on) return;
    if (level == 0) {
        char path[220], version[24] = "";
        bool found = nbte::deckFind();
        if (found) {
            snprintf(path, sizeof path, "%s/Deck/version.txt", nbte::deckServer().plugins);
            nbte::deckRead(path, version, sizeof version);
        }
        bool fresh = found && strncmp(version, "1.", 2) == 0 && strtol(version + 2, 0, 10) >= 6;
        app->updateModel(kModelLabel, fresh ? "Apps " APPS_VERSION : "Needs App Installer 1.6.0 or newer");
        showTile(app);
    }
    g_idle = 0;
    g_tick.start(app, kPollMs, &tick);
}

void onListShown(bool on) { shown(0, on); }
void onCardShown(bool on) { shown(1, on); }
void onCard2Shown(bool on) { shown(2, on); }

bool onSelect(const bmw::Parcel& p) { nbte::deckSelect(g_window, p); return true; }
bool onPress(const bmw::Parcel&) { nbte::deckPress(g_window); return true; }

bool start(bmw::PluginApp* app) {
    g_window.onOpenApp = &openOne;
    nbte::onAction(app, kActPress, &onPress);
    nbte::onAction(app, kActSelect, &onSelect);
    nbte::onScreen(app, kListState, bmw::kHandlerShown, &onListShown);
    nbte::onScreen(app, kCardState, bmw::kHandlerShown, &onCardShown);
    nbte::onScreen(app, kCard2State, bmw::kHandlerShown, &onCard2Shown);
    app->updateModel(kModelLabel, "Apps " APPS_VERSION);
    showTile(app);
    return true;
}

} // namespace

NBTE_PLUGIN("Apps", &start, 0)
