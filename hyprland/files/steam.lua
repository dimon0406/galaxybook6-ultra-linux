-- Steam notifications on the desktop (an invitation to a game, a message): clicks on them.
-- They are X11 windows without a window manager (override-redirect) that take no focus. Hyprland 0.57 gives a click on such a window
-- to the active window instead (ViewHitTester.cpp): it works while Steam is active and is lost while a terminal or browser is.
-- A pinned window with allows_input is looked at earlier and gets the mouse itself.
-- The overlay in games is not concerned: the game draws those notifications. Size and scale of Steam stay as they are.
local function isToast(w) return w and w.class == "steam" and (w.title or ""):find("^notificationtoasts_") ~= nil end
local function ref(w) return "address:" .. w.address end
hl.window_rule({
    name  = "galaxybook6-steam-toast",
    match = { class = "^(steam)$", title = "^(notificationtoasts_.*)$" },
    allows_input     = true,
    no_initial_focus = true,
    no_follow_mouse  = true,     -- pointing at it does not take the keyboard
})

-- A click on a notification. For 3 seconds do what Steam asks for: show the "Accept" menu, raise the chat or the library.
local clicked, menus = false, {}
hl.bind("mouse:272", function()
    local c = hl.get_cursor_pos()
    for _, w in ipairs(c and hl.get_windows() or {}) do
        if isToast(w) and w.mapped ~= false and c.x >= w.at.x and c.y >= w.at.y and c.x < w.at.x + w.size.x and c.y < w.at.y + w.size.y then
            local mine = {}
            clicked = mine
            hl.timer(function() if clicked == mine then clicked = false end end, { timeout = 3000, type = "oneshot" })
            return
        end
    end
end, { non_consuming = true, ignore_mods = true, dont_inhibit = true, submap_universal = true })

-- Pinned by event and not by the rule: pin in a rule looks at the title the window is mapped with, which may not be the final one.
-- The "Accept" menu has no title. If such a window gets a title later, it is an ordinary one: let it go.
local function check(w)
    if not w or w.class ~= "steam" or not w.floating then return end
    local t = w.title or ""
    if isToast(w) then
        if not w.pinned then hl.dispatch(hl.dsp.window.pin({ window = ref(w), action = "enable" })) end
    elseif clicked and (t == "" or t == "Menu") and w.size.x < 600 and w.size.y < 500 then
        menus[w.address] = true
        hl.dispatch(hl.dsp.window.set_prop({ window = ref(w), prop = "allows_input", value = "1" }))
        if not w.pinned then hl.dispatch(hl.dsp.window.pin({ window = ref(w), action = "enable" })) end
    elseif menus[w.address] and t ~= "" and t ~= "Menu" then
        menus[w.address] = nil
        hl.dispatch(hl.dsp.window.set_prop({ window = ref(w), prop = "allows_input", value = "unset" }))
        if w.pinned then hl.dispatch(hl.dsp.window.pin({ window = ref(w), action = "disable" })) end
    end
end
hl.on("window.open", check)
hl.on("window.title", check)
hl.on("window.close", function(w) if w then menus[w.address] = nil end end)

-- Hyprland does not answer "show me" (misc.focus_on_activate is off): a window on another workspace would just stay there.
hl.on("window.urgent", function(w)
    if not clicked or not w or w.class ~= "steam" or isToast(w) or menus[w.address] then return end
    clicked = false
    hl.dispatch(hl.dsp.focus({ window = ref(w) }))
end)
