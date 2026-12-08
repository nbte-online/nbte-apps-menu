// apps_app.cpp - libApps.so: the "Apps" row in My Vehicle for NBT Evo: one list of our apps instead of a row each.
//
// A button shows the main screen of that app (nbte_apps.hpp: the app exports nbte_open_screen, all plugins share
// the HMI process). Buttons of apps that are not installed are hidden when the screen gets the focus, so the list
// follows what App Installer adds and removes without an HMI restart.
//
// ids shared with Apps.xml:
//   hmiState 710  buttons 751..757 (raAction 721..727), one per row of kApps in the same order; version label
//                 (raDataModel 741)
// Log: /dev/shmem/apps-app.log
#include "qnxmini.h"
#include "bmw_pluginapp.hpp"
#include "nbte_apps.hpp"

#define APPS_VERSION "0.1.0"

namespace {

struct AppRow { unsigned button, action; const char* plugin; };

// The order of Apps.xml. App Installer stays first.
const AppRow kApps[] = {
    {751, 721, "Deck"},     {752, 722, "PlayNav"},  {753, 723, "RCDash"}, {754, 724, "RCBridge"},
    {755, 725, "HeroSwap"}, {756, 726, "NetLink"},  {757, 727, "Weather"},
};
const unsigned kAppCount = sizeof kApps / sizeof kApps[0];
const unsigned kMainState = 710, kVersionModel = 741;
const char* const kLogPath = "/dev/shmem/apps-app.log";

bmw::PluginApp* g_app;
bmw::PluginApp* g_live;
void* g_vtbl[2 + bmw::kVtblSlots];

void alog(const char* fmt, ...) {
    char line[300];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line - 1, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
    line[n++] = '\n';
    int fd = open(kLogPath, O_WRONLY | O_CREAT | O_APPEND, 0666);
    if (fd >= 0) { write(fd, line, (size_t)n); close(fd); }
}

void showInstalled(bmw::PluginApp* app) {
    for (unsigned i = 0; i < kAppCount; i++)
        app->setProperty(kApps[i].button, bmw::kPropVisible, bmw::Parcel(nbte::appInstalled(kApps[i].plugin)));
}

void openRow(unsigned row) {
    bool ok = nbte::openApp(kApps[row].plugin);
    alog("open %s -> %s", kApps[row].plugin, ok ? "ok" : "not available");
    if (!ok && g_live) showInstalled(g_live);
}

// One handler per row: the action delegate carries no row number.
template <unsigned Row> bool onOpen(void*, const bmw::Parcel&) { openRow(Row); return true; }
typedef bool (*ActionStub)(void*, const bmw::Parcel&);
const ActionStub kOpenStubs[] = {&onOpen<0>, &onOpen<1>, &onOpen<2>, &onOpen<3>, &onOpen<4>, &onOpen<5>, &onOpen<6>};

bool onScreenFocus(void*, const bmw::Parcel&) {
    if (g_live) showInstalled(g_live);
    return true;
}

bool appOnInit(bmw::PluginApp* self) {
    g_live = self;
    bmw::ActionDelegate d;
    d.object = self;
    for (unsigned i = 0; i < kAppCount; i++) {
        d.stub = kOpenStubs[i];
        self->addHandler(kApps[i].action, d);
    }
    d.stub = &onScreenFocus;
    self->addHandler(kMainState, bmw::kHandlerFocus, d);
    bool ok = self->onInit();
    self->updateModel(kVersionModel, "Apps " APPS_VERSION);
    showInstalled(self);
    alog("onInit -> %d", (int)ok);
    return ok;
}

void appOnError(bmw::PluginApp*, unsigned code, const bmw::BasicString<char>& text) {
    const char* s = text.raw();
    alog("onError %u: %s", code, s ? s : "(null)");
}

void appOnFinalize(bmw::PluginApp* self) {
    alog("onFinalize");
    g_live = 0;
    self->onFinalize();
}

bmw::PluginApp* createApp(bmw::IDispatcher& dispatcher, const char* name, const bmw::Bundle& params,
                          const bmw::Bundle& config) {
    alog("create(%s) Apps " APPS_VERSION, name ? name : "(null)");
    if (g_app) return 0;
    void* mem = ::operator new(bmw::kPluginAppStorage);
    memset(mem, 0, bmw::kPluginAppStorage);
    bmw::PluginApp* app = new (mem) bmw::PluginApp(dispatcher, bmw::BasicString<char>(name ? name : "Apps"), 1, 0,
                                                   bmw::RHMI_INTERFACE_VERSION_1, params, config);
    void** base = *reinterpret_cast<void***>(app);
    memcpy(g_vtbl, base - 2, sizeof g_vtbl);
    g_vtbl[2 + bmw::kSlotOnInit] = reinterpret_cast<void*>(&appOnInit);
    g_vtbl[2 + bmw::kSlotOnError] = reinterpret_cast<void*>(&appOnError);
    g_vtbl[2 + bmw::kSlotOnFinalize] = reinterpret_cast<void*>(&appOnFinalize);
    *reinterpret_cast<void***>(app) = g_vtbl + 2;
    g_app = app;
    return app;
}

void destroyApp(void* app) {
    alog("destroy(%p)", app);
    if (!app) return;
    g_live = 0;
    void** vt = *reinterpret_cast<void***>(app);
    reinterpret_cast<void (*)(void*)>(vt[1])(app);   // deleting destructor
    if (app == g_app) g_app = 0;
}

} // namespace

extern "C" __attribute__((visibility("default"))) PluginAppInfo pluginAppInfo = {
    1, 0, "Apps", "bmwssh", 1, &createApp, &destroyApp
};
