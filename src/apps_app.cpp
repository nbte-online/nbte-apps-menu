// apps_app.cpp - libApps.so: the "Apps" row in My Vehicle for NBT Evo: one screen with the installed apps instead of
// a row each.
//
// The rows are found at run time, each time the screen gets the focus: every installed app whose nbtapp.ini has
// apps_list=yes (App Installer: first) is a button with that app's title (nbte::listApps). So an app joins the list
// by being installed, Apps itself does not change. A button shows the main screen of its app (nbte_apps.hpp: the
// app exports nbte_open_screen, all plugins share the HMI process); Back returns here.
//
// The screen is kMaxRows buttons, not a list component: a <list> fed by a raListModel shows its rows, but in the
// emulator a press on a row reached the plugin neither as a raAction nor as a combinedAction (2026-12-09).
//
// ids shared with Apps.xml: hmiState 710; row i = button 850+i, raAction 770+i, raDataModel 800+i; version label
// (raDataModel 741). Log: /dev/shmem/Apps-app.log
#include "nbte_plugin.hpp"
#include "nbte_apps.hpp"

#define APPS_VERSION "0.2.0"

namespace {

const unsigned kMainState = 710;
const unsigned kModelVersion = 741;
const unsigned kFirstAction = 770;
const unsigned kFirstModel = 800;
const unsigned kFirstButton = 850;
const unsigned kMaxRows = 24;

nbte::ListedApp g_rows[kMaxRows];
unsigned g_rowCount;

void showList(bmw::PluginApp* app) {
    g_rowCount = nbte::listApps(g_rows, kMaxRows);
    for (unsigned i = 0; i < kMaxRows; i++) {
        bool used = i < g_rowCount;
        if (used) app->updateModel(kFirstModel + i, g_rows[i].title);
        app->setProperty(kFirstButton + i, bmw::kPropVisible, bmw::Parcel(used));
    }
    nbte::log("list: %u apps", g_rowCount);
}

void openRow(unsigned row) {
    if (row >= g_rowCount) { nbte::log("press: row %u of %u", row, g_rowCount); return; }
    bool ok = nbte::openApp(g_rows[row].plugin);
    nbte::log("open %s -> %s", g_rows[row].plugin, ok ? "ok" : "not available");
    if (!ok && nbte::app()) showList(nbte::app());
}

template <unsigned Row> bool onRow(const bmw::Parcel&) { openRow(Row); return true; }

#define APPS_ROWS4(n) &onRow<n>, &onRow<n + 1>, &onRow<n + 2>, &onRow<n + 3>
const nbte::ActionFn kRowHandlers[kMaxRows] = {APPS_ROWS4(0), APPS_ROWS4(4), APPS_ROWS4(8), APPS_ROWS4(12),
                                               APPS_ROWS4(16), APPS_ROWS4(20)};

void onFocus(bool focused) {
    if (focused && nbte::app()) showList(nbte::app());
}

bool start(bmw::PluginApp* app) {
    for (unsigned i = 0; i < kMaxRows; i++) nbte::onAction(app, kFirstAction + i, kRowHandlers[i]);
    nbte::onScreen(app, kMainState, bmw::kHandlerFocus, &onFocus);
    app->updateModel(kModelVersion, "Apps " APPS_VERSION);
    showList(app);
    return true;
}

} // namespace

NBTE_PLUGIN("Apps", &start, 0)
