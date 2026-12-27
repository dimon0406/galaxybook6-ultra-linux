-- Galaxy Book: touchpad gestures, only with what Hyprland has built in. Loaded from settings.lua.
-- Two fingers, taps and the right click are not involved. In full-screen games the gestures are taken off.
-- The workspace overview needs the patched Noctalia (folder noctalia); without it 3 fingers up and down do nothing.
local DIR = os.getenv("HOME") .. "/.config/hypr/galaxybook6/"

-- Remove the CachyOS gestures (config/inputs.lua), except "3 down closes the window", which settings.lua removed
for _, g in ipairs({ { 4, "horizontal" }, { 3, "up" }, { 3, "left" } }) do
    pcall(hl.gesture, { fingers = g[1], direction = g[2], action = "unset" })
end

-- Next workspace: the sheet follows the fingers, stops at the edge, makes no new workspaces
hl.config({ gestures = {
    workspace_swipe_create_new = false, workspace_swipe_forever = false, workspace_swipe_use_r = false, workspace_swipe_invert = true,
    workspace_swipe_distance = 500, workspace_swipe_cancel_ratio = 0.3, workspace_swipe_min_speed_to_force = 12,
    workspace_swipe_direction_lock = false,
} })

-- On a locked screen Hyprland ignores keys but not gestures: ask it before every action
-- (test, not [ ]: Hyprland takes a string that starts with "[" for window rules)
local function run(cmd) hl.exec_cmd('test "$(hyprctl locked)" = false && ' .. cmd) end

-- An action up or down. Hyprland picks the direction from the first 5 points of a move and may be wrong at an angle, so at the
-- end the whole path counts: it has to be mostly vertical and at least MIN long, otherwise there was no gesture.
-- Mostly sideways means the next workspace (3 fingers).
local MIN, SIDE = 60, 150
local function flick(sign, act)
    local x, y = 0, 0
    return {
        start  = function() x, y = 0, 0 end,
        update = function(e) x, y = x + e.delta.x, y + e.delta.y end,
        finish = function(e)
            if e.cancelled then return end
            if y * sign >= MIN and math.abs(y) > math.abs(x) then act() end
        end,
    }
end
-- The next workspace of this monitor; at the edge we stay
local function side(x)
    local now, ids = hl.get_active_workspace(), {}
    if not now or not now.id or now.id < 1 then return end
    for _, w in ipairs(hl.get_workspaces()) do
        if w.id and w.id > 0 and w.monitor and now.monitor and w.monitor.name == now.monitor.name then ids[#ids + 1] = w.id end
    end
    table.sort(ids)
    for i, id in ipairs(ids) do
        local to = id == now.id and ids[i + (x < 0 and 1 or -1)]
        if to then return hl.dispatch(hl.dsp.focus({ workspace = to })) end
    end
end
-- libinput sometimes calls a fast move at an angle a pinch. A pinch does nothing, but if the fingers went sideways and
-- hardly came closer, it is the next workspace.
local function slide()
    local x, y, s = 0, 0, 1
    return {
        start  = function() x, y, s = 0, 0, 1 end,
        update = function(e) x, y = x + e.delta.x, y + e.delta.y; s = math.max(s, e.scale, 1 / math.max(e.scale, .01)) end,
        finish = function(e)
            if not e.cancelled and s < 1.4 and math.abs(x) >= SIDE and math.abs(x) > math.abs(y) then side(x) end
        end,
    }
end
-- The Noctalia overview follows the fingers: the move goes out as events of the Hyprland socket (no programs are started) and
-- Noctalia decides. While locked it does not listen; "down" with a closed overview does nothing.
local function overview(what) hl.dispatch(hl.dsp.event("overview " .. what)) end
local shown = false                              -- the overview is on screen
local function follow(sign, sideways)
    local x, y, sent = 0, 0, false
    return {
        start  = function() x, y, sent = 0, 0, false end,
        update = function(e)
            x, y = x + e.delta.x, y + e.delta.y
            if not sent and y * sign >= 8 and math.abs(y) > math.abs(x) then
                sent = true
                overview("begin " .. (sign < 0 and "up" or "down"))
            end
            if sent then overview(string.format("move %.1f", -y)) end
        end,
        finish = function(e)
            local vertical = not e.cancelled and y * sign >= MIN and math.abs(y) > math.abs(x)
            local aside = not e.cancelled and not vertical and math.abs(x) >= SIDE and math.abs(x) > math.abs(y)
            local there = sent and (sign < 0 or shown)       -- the overview is there already: it switches the workspace itself
            if aside and there then overview(x < 0 and "side next" or "side back") end
            if sent then overview(vertical and "end 1" or "end 0") end
            if aside and not there then sideways(x) end
        end,
    }
end
-- While the overview is open, 3 fingers sideways move the workspaces inside it
local function shift()
    local x = 0
    return {
        start  = function() x = 0 end,
        update = function(e) x = x + e.delta.x; overview(string.format("slide %.1f", x)) end,
        finish = function(e) overview(string.format("slide-end %.1f", e.cancelled and 0 or x)) end,
    }
end
hl.layer_rule({ name = "galaxybook6-overview", match = { namespace = "^noctalia-overview$" }, no_anim = true, blur = false })
-- 4 fingers down: from full screen back to a window, otherwise hide
local function down4()
    local w = hl.get_active_window()
    run("hyprctl eval 'galaxybook6_windows." .. (w and (w.fullscreen or 0) ~= 0 and "full" or "hide") .. "()'")
end
local LIST = {
    { 3, "horizontal", "workspace" },
    { 3, "up",   follow(-1, side) },             -- workspace overview
    { 3, "down", follow(1, side) },              -- close it
    { 3, "pinch", slide() },
    { 4, "up",   flick(-1, function() run("hyprctl eval 'galaxybook6_windows.full()'") end) },
    { 4, "down", flick(1, down4) },
}

local on = false
local function set(want)
    if want == on then return end
    for _, g in ipairs(LIST) do hl.gesture({ fingers = g[1], direction = g[2], action = want and g[3] or "unset" }) end
    on = want
end
set(true)

local function sideways(want)
    LIST[1][3] = want
    if not on then return end
    hl.gesture({ fingers = 3, direction = "horizontal", action = "unset" })
    hl.gesture({ fingers = 3, direction = "horizontal", action = want })
end
hl.on("layer.opened", function(l) if l and l.namespace == "noctalia-overview" then shown = true; sideways(shift()) end end)
hl.on("layer.closed", function(l) if l and l.namespace == "noctalia-overview" then shown = false; sideways("workspace") end end)

local known = {}                                 -- window address -> game or not
local function check()
    local w = hl.get_active_window()
    if not w or (w.fullscreen or 0) < 2 and (w.fullscreen_client or 0) < 2 then return set(true) end
    if known[w.address] ~= nil then return set(not known[w.address]) end
    hl.exec_cmd(DIR .. "game-check")
end
hl.on("window.active", check)
hl.on("window.fullscreen", check)
hl.on("window.close", function(w) if w then known[w.address] = nil end end)
hl.on("workspace.active", check)
hl.on("config.reloaded", check)                  -- not hl.timer: "Hyprland --verify-config" crashes on it

galaxybook6_gestures = {
    game = function(addr, yes)
        if yes then known[addr] = true end       -- "not a game" is not remembered: a program may call itself a game later
        local w = hl.get_active_window()
        if w and w.address == addr then set(not yes) end
    end,
    on = function() return on end,
}
