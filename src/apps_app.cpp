// apps_app.cpp - libApps.so: the "Apps" row in the Communication menu of NBT Evo: the app manager.
//
// The screen is App Installer's (apps/deck): its renderer draws the installed apps as tiles over this plugin's
// states, each app with a card (Open, Update when the account has a newer one, Remove), and "App Installer", the store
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
// the list (pad action 700); the knob opens the tile's own menu, as for stock tiles. On the Communication tile that
// menu held the "Apps" row (now ConnectedDrive, state 50), so the knob reaches the list in one more press.
// Home (T57, an SDK example): App Installer calls nbte_open_home for the MENU key when /var/opt/nbtdeck/home-screen.txt
// says "on": the same list opens with "aa open home", the six stock sections first ("@N": HMI state N,
// opened through App Installer, see kSections), then every app, with no limit of six tiles.
// Native view (0.5.0, App Installer 1.6.26 with addapps_view=native in its deck.conf): no renderer over the HMI.
// Each state also holds a list of the window's real rows (781 / 783 / 785 on raListModel 780 / 782 / 784, press
// raAction 786 / 787 / 788): App Installer's daemon writes the rows, nbte_deck_list.hpp puts them in, with the
// site's icons from this plugin's ImageDB (res/app_icons.zip). The plugin shows either those lists or the blank rows
// (setVisible), read again each time the list opens. Home is native too (0.5.1, App Installer 1.6.27): a row a tile,
// the tile's options as button rows; Move carries the tile to the row pressed next. MENU on Home starts and ends
// arranging ("aa edit").
// Log: /dev/shmem/Apps-app.log
#include "nbte_plugin.hpp"
#include "nbte_apps.hpp"
#include "nbte_deck_window.hpp"
#include "nbte_deck_list.hpp"
#include "nbte_pad.hpp"
#include "nbte_text.hpp"
#include "nbte_attention.h"

#define APPS_VERSION "0.5.8"

namespace {

const unsigned kListState = 720, kCardState = 722, kCard2State = 724;
const unsigned kEventList = 70, kEventCard = 71, kEventCard2 = 72;
const unsigned kRingModel = 740, kModelLabel = 741, kActPress = 742, kActSelect = 743;
const unsigned kModelTitle = 789;                       // textModel of states 720/722/724: "Apps" or "Home"
const unsigned kPadModel = 744, kTileImage = 57010;   // ids shared with Apps.xml and res/make_db.py
const unsigned kRingLists[] = {731, 733, 735}, kNativeLists[] = {781, 783, 785};   // per depth, Apps.xml
const unsigned kNativeModels[] = {780, 782, 784}, kActNativePress[] = {786, 787, 788};
const unsigned kStockPadModel = 770;   // pad 751: the stock ConnectedDrive variant (T56)
// Home's stock sections: a focusEvent to a stock state is dropped, and requestState from this thread crashes the HMI
// (getHmiTimer of a null proc unit). So App Installer is told the section (nbte_next_state) and this plugin asks for
// its own state 726: the request runs on the HMI thread, where App Installer's hook asks for the section instead.
const unsigned kSectionState = 726, kEventSection = 73;
const unsigned kSections[] = {20, 30, 40, 50, 60, 1502};
const unsigned kGlobe = 0x5000070d;                     // the HMI's own ConnectedDrive globe (theme resource)
const unsigned kPollMs = 250, kPollsAfter = 8;          // a few polls after the last state went: the window closes

void logLine(const char* line) { nbte::log("%s", line); }

void goMain(bmw::PluginApp*) {                          // the store's Settings tile: App Installer's own screen
    nbte::log("open Deck -> %d", (int)nbte::openApp("Deck"));
}

bool g_home;                                            // the list is Home (nbte_open_home), not Apps

nbte::DeckWindow g_window = {"aa open apps", {kListState, kCardState, kCard2State},
                             {kEventList, kEventCard, kEventCard2}, 3, kRingModel, &goMain, 0, &logLine, false};
nbte::DeckList g_rows = {{kNativeModels[0], kNativeModels[1], kNativeModels[2]}};
bool g_native;                                          // the window goes into the native lists (see the header)

const char* openCommand() {
    if (g_home) return g_native ? "aa open home native" : "aa open home";
    return g_native ? "aa open apps native" : "aa open apps";
}

/* Native or drawn over: read on every opening of the list (App Installer's conf can change between). */
void chooseView(bmw::PluginApp* app) {
    const bool native = nbte::deckNativeView();
    nbte::log("view %s", native ? "native" : "overlay");   // every opening: says which conf the owner had
    g_native = g_window.native = native;
    g_window.openCmd = openCommand();
    for (unsigned k = 0; k < 3; k++) {
        bmw::Parcel ring(!native), rows(native);
        app->setProperty(kRingLists[k], bmw::kPropVisible, ring);
        app->setProperty(kNativeLists[k], bmw::kPropVisible, rows);
    }
}

/* What waits for the driver: each app's own count (its attention file, nbte_attention.h) plus the updates Deck
 * found in the account catalog the last time it ran (kept in its data folder; deck-qnx runs only on demand). */
unsigned waitingActions() {
    nbte::ListedApp rows[40];
    unsigned apps = nbte::listApps(rows, sizeof rows / sizeof rows[0]), total = 0;
    for (unsigned i = 0; i < apps; i++) {
        int count = 0;
        nbte_attention_read(rows[i].plugin, &count, 0, 0);
        total += static_cast<unsigned>(count);
    }
    char value[16];
    int fd = open("/var/opt/nbtdeck/aa_updates", O_RDONLY);
    if (fd >= 0) {
        int n = static_cast<int>(read(fd, value, sizeof value - 1));
        close(fd);
        if (n > 0) {
            value[n] = 0;
            long updates = strtol(value, 0, 10);
            if (updates > 0 && updates < 100) total += static_cast<unsigned>(updates);
        }
    }
    return total;
}

nbte::Timer tileTimer;
unsigned lastActions;

void showTile(bmw::PluginApp* app) {
    nbte::ListedApp rows[40];
    unsigned count = nbte::listApps(rows, sizeof rows / sizeof rows[0]);
    char line[32];
    lastActions = waitingActions();
    if (lastActions)
        snprintf(line, sizeof line, lastActions == 1 ? "1 action waiting" : "%u actions waiting", lastActions);
    else snprintf(line, sizeof line, count == 1 ? "1 app installed" : "%u apps installed", count);
    nbte::PadRow().image(kTileImage).text(" ").flag(true).text(line).show(app, kPadModel);
    nbte::PadRow().themeImage(kGlobe).text(" ").flag(true).text(" ").show(app, kStockPadModel);
    nbte::log("tile: %u apps", count);
}

void refreshTile() {
    bmw::PluginApp* app = nbte::app();
    if (!app) return;
    if (waitingActions() != lastActions) showTile(app);
    tileTimer.start(app, 5000, &refreshTile);
}

/* A stock HMI state asked from here: App Installer's hook takes it on the HMI thread (see kSections). */
bool goState(unsigned state) {
    typedef void (*NextState)(int);
    NextState next = reinterpret_cast<NextState>(nbte::appSymbol("Deck", "nbte_next_state"));
    if (!next || !nbte::app()) return false;
    next((int)state);
    nbte::app()->triggerEvent(kEventSection);
    return true;
}

bool openOne(const char* name) {
    if (name[0] == '@') {                               // a stock section of Home: its HMI state
        unsigned state = (unsigned)strtol(name + 1, 0, 10);
        for (unsigned i = 0; i < sizeof kSections / sizeof kSections[0]; i++)
            if (kSections[i] == state) return goState(state);
        return false;
    }
    if (nbte::openApp(name)) return true;
    static char cmd[48];                                // no screen to show: the app's card instead
    snprintf(cmd, sizeof cmd, "aa open apps:%s%s", name, g_native ? " native" : "");
    g_window.openCmd = cmd;
    nbte::deckOpen(g_window);
    g_window.openCmd = openCommand();
    return false;
}

/* Which screen the daemon's window shows: 'h' Home, 'a' Apps, 'r' the running apps,
 * 's' the store (App Installer inside Apps), 0 none. */
char windowMode() {
    static char model[8192];
    int n = nbte::deckRead("/dev/shmem/addapps.txt", model, sizeof model - 1);
    if (n <= 0) return 0;
    model[n] = 0;
    if (strstr(model, "mode\thome\n")) return 'h';
    if (strstr(model, "mode\tapps\n")) return 'a';
    if (strstr(model, "mode\trunning\n")) return 'r';
    return strncmp(model, "quit", 4) ? 's' : 0;
}

/* The title of the list states in the HMI language (a UTF-16 string, so Russian shows: nbte_text.hpp): Home, Apps,
 * or App Installer / Running once a row of Apps opened them. Sent again only when it changes, or with force (a new
 * opening: the HMI language may have changed). */
void showTitle(bmw::PluginApp* app, bool force = true) {
    static char shownMode;
    char mode = g_window.open ? windowMode() : 0;
    if (!mode) mode = g_home ? 'h' : 'a';
    if (mode == shownMode && !force) return;
    shownMode = mode;
    const bool ru = !strcmp(nbte::hmiLanguage(), "ru");
    if (mode == 'h') nbte::updateText(app, kModelTitle, ru ? "Главный экран" : "Home");
    else if (mode == 's') nbte::updateText(app, kModelTitle, ru ? "Установка приложений" : "App Installer");
    else if (mode == 'r') nbte::updateText(app, kModelTitle, ru ? "Запущенные" : "Running");
    else nbte::updateText(app, kModelTitle, ru ? "Приложения" : "Apps");
}

/* The list's mode: Home or Apps. An open window switches at once. */
void setHome(bool home) {
    if (g_home == home) return;
    g_home = home;
    showTitle(nbte::app());
    g_window.openCmd = openCommand();
    if (g_window.open) nbte::deckSend(g_window, g_window.openCmd);
    nbte::log("mode %s", home ? "home" : "apps");
}

nbte::Timer g_tick;
unsigned g_idle;

/* Home asked by MENU must show within kHomeWaitPolls; else (App Installer's daemon not answering, its window not
 * opening) the stock main menu opens, so MENU always leads somewhere. The daemon writes the window's model with
 * "mode home" once it took the command. */
const unsigned kHomeWaitPolls = 24, kStockMainMenu = 1;
unsigned g_homeWait;                                    // polls since MENU asked for Home, 0 = not waiting

bool homeOnScreen() { return windowMode() == 'h'; }

void checkHome() {
    if (!g_homeWait) return;
    if (homeOnScreen()) { g_homeWait = 0; return; }
    if (++g_homeWait < kHomeWaitPolls) return;
    g_homeWait = 0;
    nbte::log("Home did not open: the stock main menu");
    nbte::deckClose(g_window);
    setHome(false);
    goState(kStockMainMenu);
}

/* The list state keeps "shown" after Back: ConnectedDrive's preview pane shows it (as App Installer's 710). The
 * list's focus tells instead: lost with no card over it for two polls = Back to the menu, the window goes. Without
 * this the window stayed over the menu after Back and kept drawing (the owner's lag, 2026-12-18). */
bool g_listFocus;
unsigned g_unfocused;

void checkLeft() {
    const nbte::DeckWindow& w = g_window;
    bool left = w.open && w.shown[0] && !g_listFocus && !w.shown[1] && !w.shown[2];
    if (!left) { g_unfocused = 0; return; }
    if (++g_unfocused < 2) return;
    g_unfocused = 0;
    nbte::log("list left: close");
    g_window.shown[0] = false;
    nbte::deckClose(g_window);
}

void tick() {
    bmw::PluginApp* app = nbte::app();
    if (!app) return;
    checkLeft();
    if (g_native) nbte::deckListRefresh(g_rows, g_window, app);
    nbte::deckPoll(g_window, app);
    checkHome();
    showTitle(app, false);
    g_idle = nbte::deckAnyShown(g_window) ? 0 : g_idle + 1;
    if (g_idle >= kPollsAfter) { setHome(false); g_homeWait = 0; }   // left: Apps next time unless MENU asks
    if (g_idle < kPollsAfter) g_tick.start(app, kPollMs, &tick);
}

void shown(unsigned level, bool on) {
    bmw::PluginApp* app = nbte::app();
    if (!app) return;
    if (level == 0 && on) showTitle(app);   /* the HMI language may have changed since the last opening */
    if (level == 0 && on && !g_window.open) chooseView(app);
    else if (level == 0 && on) nbte::log("shown while open: view kept");
    if (g_native) nbte::deckListShown(g_rows, g_window, app, level, on);
    else nbte::deckShown(g_window, app, level, on);
    if (!on) return;
    if (level == 0) {
        char path[220], version[24] = "";
        bool found = nbte::deckFind();
        if (found) {
            snprintf(path, sizeof path, "%s/Deck/version.txt", nbte::deckServer().plugins);
            nbte::deckRead(path, version, sizeof version);
        }
        bool fresh = found && strncmp(version, "1.", 2) == 0 && strtol(version + 2, 0, 10) >= 6;
        app->updateModel(kModelLabel, fresh ? "" : "Needs App Installer 1.6.0 or newer");   // no version on screen
        showTile(app);
    }
    g_idle = 0;
    g_tick.start(app, kPollMs, &tick);
}

void onListShown(bool on) { shown(0, on); }
void onListFocus(bool on) {
    g_listFocus = on;
    if (on && !g_window.shown[0]) shown(0, true);   // back in the list after checkLeft closed the window
    else if (bmw::PluginApp* app = nbte::app()) { g_idle = 0; g_tick.start(app, kPollMs, &tick); }
}
void onCardShown(bool on) { shown(1, on); }
void onCard2Shown(bool on) { shown(2, on); }

bool onSelect(const bmw::Parcel& p) { nbte::deckSelect(g_window, p); return true; }
bool onPress(const bmw::Parcel&) { nbte::deckPress(g_window); return true; }
bool onNativePress(const bmw::Parcel& p) { nbte::deckListPress(g_rows, g_window, 0, p); return true; }
bool onNativeCardPress(const bmw::Parcel& p) { nbte::deckListPress(g_rows, g_window, 1, p); return true; }
bool onNativeCard2Press(const bmw::Parcel& p) { nbte::deckListPress(g_rows, g_window, 2, p); return true; }

bool start(bmw::PluginApp* app) {
    g_window.onOpenApp = &openOne;
    nbte::onAction(app, kActPress, &onPress);
    nbte::onAction(app, kActSelect, &onSelect);
    nbte::onAction(app, kActNativePress[0], &onNativePress);
    nbte::onAction(app, kActNativePress[1], &onNativeCardPress);
    nbte::onAction(app, kActNativePress[2], &onNativeCard2Press);
    nbte::onScreen(app, kListState, bmw::kHandlerShown, &onListShown);
    nbte::onScreen(app, kListState, bmw::kHandlerFocus, &onListFocus);
    nbte::onScreen(app, kCardState, bmw::kHandlerShown, &onCardShown);
    nbte::onScreen(app, kCard2State, bmw::kHandlerShown, &onCard2Shown);
    app->updateModel(kModelLabel, "");
    showTitle(app);
    showTile(app);
    tileTimer.start(app, 5000, &refreshTile);
    return true;
}

} // namespace

NBTE_PLUGIN("Apps", &start, 0)
// the widget tile (App Installer >= 1.6.5) opens the list; the MENU key with "Own home screen" on opens Home
extern "C" __attribute__((visibility("default"))) void nbte_open_screen() {
    if (!nbte::app()) return;
    setHome(false);
    nbte::app()->triggerEvent(kEventList);
}

extern "C" __attribute__((visibility("default"))) void nbte_open_home() {
    if (!nbte::app()) return;
    if (g_home && g_window.open && homeOnScreen()) {    // MENU on Home: arranging on / off, Home stays
        nbte::deckSend(g_window, "aa edit");
        nbte::log("MENU on Home: arrange");
        return;
    }
    setHome(true);
    g_homeWait = 1;
    nbte::app()->triggerEvent(kEventList);
}
