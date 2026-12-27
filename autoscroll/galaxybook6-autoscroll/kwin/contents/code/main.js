// galaxybook6-gamewatch: when the active window changes or enters or leaves full screen, tells its PID and the
// full-screen flag to galaxybook6-autoscroll (in games and full screen the mouse goes straight to the program).
var cur = null;
function report() {
    var w = workspace.activeWindow;
    callDBus("org.galaxybook6.AutoscrollGames", "/org/galaxybook6/AutoscrollGames",
             "org.galaxybook6.AutoscrollGames", "Focus", w ? w.pid : 0, w ? !!w.fullScreen : false);
}
function track(w) {
    if (cur) {
        try { cur.fullScreenChanged.disconnect(report); } catch (e) {}
    }
    cur = w;
    if (w) {
        w.fullScreenChanged.connect(report);
    }
    report();
}
workspace.windowActivated.connect(track);
track(workspace.activeWindow);
