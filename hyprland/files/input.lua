-- Galaxy Book: input guard and keys. Loaded from settings.lua.

-- Ctrl+Alt+Esc: emergency reset of the mouse: release all buttons, restart autoscroll, close what lies above the windows
-- (menus, the overview). Needs the package galaxybook6-autoscroll. On the lock screen it only releases the buttons.
hl.bind("CTRL + ALT + Escape", hl.dsp.exec_cmd("systemctl --user start --no-block galaxybook6-input-reset@key.service"),
    { locked = true, dont_inhibit = true, submap_universal = true })

-- The click guard (service galaxybook6-autoscroll) checks whether mouse clicks reach Hyprland: it gets only the bare fact,
-- no button, place or window. The click itself goes to the window as usual.
for _, b in ipairs({ "mouse:272", "mouse:273" }) do
    hl.bind(b, function() hl.dispatch(hl.dsp.event("gb6-click")) end,
        { non_consuming = true, ignore_mods = true, locked = true, dont_inhibit = true, submap_universal = true })
end

-- Ctrl+Shift+Esc: your task manager from local.lua. If its window is open or hidden, it is shown.
local tasks = require("galaxybook6.options").task_manager
if tasks then
    hl.unbind("CONTROL + SHIFT + Escape")
    hl.bind("CTRL + SHIFT + Escape", function()
        for _, w in ipairs(hl.get_windows()) do
            if w.class == tasks.class then return hl.dispatch(hl.dsp.focus({ window = "address:" .. w.address })) end
        end
        hl.exec_cmd(tasks.cmd)
    end)
end

-- Fn+F5: the touchpad. The keyboard sends F24 (code 194, 202 for Hyprland), which is Ctrl+Win+F24 in Windows; bound by code,
-- with any modifiers. The kernel switches it off (package galaxybook6-fnkeys), no state is kept here.
hl.bind("code:202", hl.dsp.exec_cmd("galaxybook6-fnkey touchpad toggle"),
    { ignore_mods = true, locked = true, dont_inhibit = true, submap_universal = true })
