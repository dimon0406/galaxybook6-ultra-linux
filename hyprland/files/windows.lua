-- Galaxy Book: windows in Hyprland. Loaded from settings.lua (after the CachyOS rules and glass).
-- Ordinary tiles; only dialogs, menus and the small settings windows below float.
-- Super+left button moves any window, Super+right button resizes it (binds.lua of CachyOS).

---------------- Floating: small settings windows (in addition to the CachyOS list in windowrules.lua)
local smallSettings = {
    "^(org\\.galaxybook6\\..*)$",                       -- "Stay awake: custom time" and other Galaxy Book windows
    "^(com\\.saivert\\.pwvucontrol|org\\.kde\\.kdeconnect\\.(app|sms|handler))$",
    "^(org\\.kde\\.kcmshell6|kcmshell6|org\\.kde\\.bluedevilwizard|org\\.kde\\.polkit-kde-authentication-agent-1)$",
    "^(org\\.freedesktop\\.impl\\.portal\\.desktop\\.kde|xdg-desktop-portal-kde)$",
    "^(zenity|kdialog|yad)$",
}
for i, cls in ipairs(smallSettings) do
    hl.window_rule({ name = "galaxybook6-small-float-" .. i, match = { class = cls }, float = true, center = true })
end

-- Dolphin: CachyOS makes the main window float too; only its dialogs should.
hl.window_rule({
    name  = "galaxybook6-dolphin-tile",
    match = {
        class = "^(org\\.kde\\.dolphin)$",
        title = "negative:^(Moving.*|Create New.*|Extract.*|Compress.*|Copying.*|Progress.*|Configure.*|Properties.*|Choose\\sApplication.*)$",
    },
    tile  = true,
})

---------------- The "maximize" button in the title bar
-- CachyOS ignores the maximize request of every program (suppress-maximize-events), so the button did nothing.
-- That rule is switched off here: a request maximizes the window (full screen mode 1, bars visible), the next one restores it.
hl.window_rule({ name = "suppress-maximize-events", match = { class = ".*" }, enabled = false })
-- Programs that maximize themselves at start (kitty, or Firefox and Telegram remembering it) do not open like that:
-- a maximize request in the first 1.5 s after a window opens is undone.
local freshWindows = {}
hl.on("window.open", function(w)
    if not w or not w.address then return end
    local a = w.address
    freshWindows[a] = true
    hl.timer(function() freshWindows[a] = nil end, { timeout = 1500, type = "oneshot" })
end)
hl.on("window.fullscreen", function(w)
    if w and freshWindows[w.address] and (w.fullscreen or 0) == 1 and (w.fullscreen_client or 0) ~= 2 then
        hl.dispatch(hl.dsp.window.fullscreen_state({ internal = 0, client = 0, window = "address:" .. w.address }))
    end
end)

---------------- Hiding ("minimize" does not exist in Hyprland, so the window goes to the hidden workspace special:minimized)
-- Super+H hides the active window, Super+Shift+H brings the last hidden one back to the current workspace.
-- Focusing a hidden window in any way (its icon in the Noctalia dock, Alt+Tab, the window switcher, a notification)
-- brings it back to the current workspace.
local HIDDEN = "special:minimized"
local hiddenStack = {}            -- addresses in the order of hiding (after a config reload: from the windows of that workspace)
-- On the hidden workspace a window changes its size, so Noctalia first takes its last look for the overview ("overview hide")
-- and answers hide_now within hundredths of a second. No answer in HIDE_WAIT ms: hide without it.
local HIDE_WAIT, hiding = 150, {}
-- A window hidden from within the overview: when the overview closes, it gives the keyboard back to whoever had it, the hidden
-- window included. That is not a person asking for the window, so until shortly after the closing such focus is ignored.
local overview, keep = false, {}
hl.on("layer.opened", function(l) if l and l.namespace == "noctalia-overview" then overview, keep = true, {} end end)
hl.on("layer.closed", function(l)
    if not l or l.namespace ~= "noctalia-overview" then return end
    overview = false
    local mine = keep
    hl.timer(function() if keep == mine then keep = {} end end, { timeout = 150, type = "oneshot" })
end)
local function closeHidden()                       -- focus on a hidden window opens the hidden workspace on top
    local sp = hl.get_active_special_workspace()
    if sp and sp.name == "special:minimized" then hl.dispatch(hl.dsp.workspace.toggle_special("minimized")) end
end

local function currentWorkspace()
    local mon = hl.get_active_monitor()
    local ws = mon and hl.get_active_workspace(mon.name) or hl.get_active_workspace()
    return ws
end

local function hideNow(a)
    if not hiding[a] then return end
    hiding[a] = nil
    if hl.get_window("address:" .. a) then
        if overview then keep[a] = true end
        hl.dispatch(hl.dsp.window.move({ window = "address:" .. a, workspace = HIDDEN, follow = false }))
    end
end

local function hide(w)
    if not w or not w.workspace or w.workspace.name == HIDDEN then return end
    for i = #hiddenStack, 1, -1 do
        if hiddenStack[i] == w.address then table.remove(hiddenStack, i) end
    end
    local a = w.address
    table.insert(hiddenStack, a)
    if hiding[a] then return end
    hiding[a] = true
    hl.dispatch(hl.dsp.event("overview hide " .. a))
    hl.timer(function() hideNow(a) end, { timeout = HIDE_WAIT, type = "oneshot" })
end

local function restore(w)
    local ws = currentWorkspace()
    if not w or not ws then return end
    keep[w.address] = nil
    for i = #hiddenStack, 1, -1 do
        if hiddenStack[i] == w.address then table.remove(hiddenStack, i) end
    end
    hl.dispatch(hl.dsp.window.move({ window = "address:" .. w.address, workspace = ws.id or ws.name, follow = true }))
    closeHidden()
    hl.dispatch(hl.dsp.focus({ window = "address:" .. w.address }))
end

local function lastHidden()
    for i = #hiddenStack, 1, -1 do
        local w = hl.get_window("address:" .. hiddenStack[i])
        if w and w.workspace and w.workspace.name == HIDDEN then return w end
        table.remove(hiddenStack, i)
    end
    local best
    for _, w in ipairs(hl.get_workspace_windows(HIDDEN) or {}) do
        if not best or (w.focus_history_id or 0) < (best.focus_history_id or 0) then best = w end
    end
    return best
end

hl.bind("SUPER + H",         function() hide(hl.get_active_window()) end)
hl.bind("SUPER + SHIFT + H", function() restore(lastHidden()) end)

-- A "minimize" request of a program (button in the title bar)
hl.on("window.minimize", function(w, minimized)
    if minimized ~= false then hide(w) end
end)

-- Focus on a hidden window: bring it back to the current workspace
hl.on("window.active", function(w)
    if not w or not w.workspace or w.workspace.name ~= HIDDEN then return end
    if keep[w.address] then closeHidden() else restore(w) end
end)

---------------- Super+F: the window fills the whole screen but the program does not know it
-- (Firefox keeps its tabs and address bar). fullscreenstate 2 0: full screen inside, an ordinary window for the program.
-- Full-screen video and F11 work as before (the program asks for them itself). Autoscroll stays on after Super+F.
hl.unbind("SUPER + F")
local function full()
    local w = hl.get_active_window()
    if not w then return end
    if (w.fullscreen or 0) ~= 0 then
        hl.dispatch(hl.dsp.window.fullscreen_state({ internal = 0, client = 0 }))
    else
        hl.dispatch(hl.dsp.window.fullscreen_state({ internal = 2, client = 0 }))
    end
end
hl.bind("SUPER + F", full)

-- For tests and your own scripts: hyprctl eval 'galaxybook6_windows.hide()' and so on.
galaxybook6_windows = {
    hide      = function() hide(hl.get_active_window()) end,
    hide_window = function(addr) hide(hl.get_window("address:" .. addr)) end,   -- from the Noctalia overview
    hide_now  = hideNow,                               -- Noctalia has taken the look of the window
    unhide    = function() restore(lastHidden()) end,
    full      = full,                                  -- Super+F and 4 fingers up (gestures.lua)
    hidden    = function() return #hiddenStack end,
}

---------------- The "minimize" button in title bars
-- Hyprland does not pass the minimize request of Wayland programs on, so the button is removed: GTK programs and Firefox take
-- the set of buttons from dconf. Electron programs draw buttons of their own. To undo:
--   gsettings reset org.gnome.desktop.wm.preferences button-layout
hl.on("hyprland.start", function()
    hl.exec_cmd("gsettings set org.gnome.desktop.wm.preferences button-layout 'icon:maximize,close'")
end)

---------------- Dragging a tile (Super+left button or the title bar): the point you took stays under the cursor,
-- in per cent of the size (a window gets smaller when it leaves the layout). By default Hyprland centres the window.
hl.config({ binds = { drag_center_window = false } })
