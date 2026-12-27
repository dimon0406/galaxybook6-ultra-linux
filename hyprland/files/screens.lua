-- Galaxy Book: workspaces and windows when monitors come and go. Loaded from workspaces.lua.
-- Every screen has 5 workspaces. The laptop alone: 1-5. Next to external monitors from local.lua: 1-5 the first,
-- 6-10 the second, 11-15 the third, 16-20 the laptop screen (always 1...5 on the keys and in the bar).
-- A screen is gone: its windows move to the workspaces of a remaining one, to the same number if that is free, otherwise to
-- the first free one. The screen is back: windows return to their workspace, place and size. A window that you moved to
-- another workspace meanwhile (a floating one: just moved) stays where you put it.
-- The memory is a file in $XDG_RUNTIME_DIR: it survives a config reload and is empty after a reboot.
local N = 5
local GROUPS = {}                                -- the order matters: the first one present takes the windows of missing ones
do
    local o = require("galaxybook6.options")
    for i, key in ipairs({ "L", "R", "T" }) do
        local m = o.monitors[i]
        if m then GROUPS[#GROUPS + 1] = { key = key, desc = m.desc, mon = "desc:" .. m.desc, base = (i - 1) * N }
        elseif i == 1 then GROUPS[1] = { key = "L", base = 0 } end   -- 1-5 belong to the laptop then
    end
    GROUPS[#GROUPS + 1] = { key = "N", prefix = "eDP", mon = o.laptop.output or "eDP-1", base = 15 }
end
local OTHER = { key = "X", base = 20 }           -- an unknown monitor (a TV, a projector)
local FILE = (os.getenv("XDG_RUNTIME_DIR") or "/tmp") .. "/galaxybook6-windows-" ..
    ((os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or "x"):gsub("[^%w_]", "")) .. ".lua"
local byKey = { X = OTHER }
for _, g in ipairs(GROUPS) do byKey[g.key] = g end

local state = { set = "", solo = true, wins = {}, active = {} }
local pending, busy = nil, false

local function each(t) return ipairs(t or {}) end
local function groupOf(mon)
    if not mon then return nil end
    for _, g in ipairs(GROUPS) do
        if g.prefix and (mon.name == g.mon or mon.name:sub(1, #g.prefix) == g.prefix)
            or g.desc and (mon.description or ""):sub(1, #g.desc) == g.desc then return g end
    end
    return mon.name ~= "FALLBACK" and not mon.name:match("^HEADLESS") and OTHER or nil
end

local function look()                            -- which screens there are: {L = monitor, ...}, signature, are they all ready
    local p, sig, ready = {}, {}, true
    for _, m in each(hl.get_monitors()) do
        local g = m.enabled ~= false and groupOf(m)
        if g and not p[g.key] then p[g.key] = m; table.insert(sig, g.key) end
        if (m.width or 0) <= 0 then ready = false end
    end
    table.sort(sig)
    return p, table.concat(sig), ready and #sig > 0
end
local function isSolo(p) return not (p.L or p.R) end
local function base(key, solo) return key == "N" and solo and 0 or byKey[key].base end

local function locate(id, solo)                  -- workspace number -> whose it is and which one
    if not id or id < 1 or id > 25 then return nil end
    local key = ({ solo and "N" or "L", "R", "T", "N", "X" })[(id - 1) // N + 1]
    return key, (id - 1) % N + 1
end

---------------- memory
local function dump(v)
    if type(v) == "table" then
        local out = {}
        for k, x in pairs(v) do out[#out + 1] = "[" .. string.format("%q", k) .. "]=" .. dump(x) end
        table.sort(out)
        return "{" .. table.concat(out, ",") .. "}"
    end
    return type(v) == "string" and string.format("%q", v) or tostring(v)
end
local saved
local function save()
    local s = dump(state)
    if s == saved then return end
    local f = io.open(FILE, "w")
    if f then f:write("return ", s, "\n"); f:close(); saved = s end
end
do
    local f = io.open(FILE, "r")
    local s = f and f:read("a")
    if f then f:close() end
    local fn = s and load(s, "windows", "t", {})
    local ok, t = pcall(fn or error)
    if ok and type(t) == "table" and t.wins then
        state = t
        for a, w in pairs(t.wins) do if not byKey[w.g] then t.wins[a] = nil end end      -- local.lua lists fewer monitors now
    end
end

---------------- workspace rules
local function rules(p, solo)
    for _, g in ipairs(GROUPS) do
        if g.key ~= "N" then
            for i = 1, N do
                local mon = g.mon
                if g.key == "L" and solo then mon = byKey.N.mon end
                if mon then hl.workspace_rule({ workspace = tostring(g.base + i), monitor = mon, persistent = true, default = i == 1 }) end
            end
        end
    end
    for i = 1, N do
        hl.workspace_rule({ workspace = tostring(byKey.N.base + i), monitor = byKey.N.mon, persistent = not solo, default = not solo and i == 1 })
        if p.X then hl.workspace_rule({ workspace = tostring(OTHER.base + i), monitor = p.X.name, persistent = true, default = i == 1 }) end
    end
end

---------------- where the windows are now
local function round(x) return math.floor(x + 0.5) end
local function topOfGroup(w) return not (w.group and w.group.current and w.group.current.address ~= w.address) end
local function geom(w)
    local m = w.monitor
    if not m then return nil end
    return round(w.at.x - m.x), round(w.at.y - m.y), round(w.size.x), round(w.size.y)
end

local function numbered(ws) return not ws.special and type(ws.id) == "number" and ws.id > 0 end   -- named workspaces have no number

local function snapshot(solo, places)            -- places = false: the screens have changed already, trust only the workspace numbers
    local seen, odd = {}, false
    for _, w in each(hl.get_windows()) do
        local ws = w.workspace
        if ws and numbered(ws) and w.mapped ~= false then
            seen[w.address] = true
            local r = state.wins[w.address]
            local key, i = locate(ws.id, solo)
            local x, y, ww, hh = geom(w)
            local moved = r and r.auto and (ws.id ~= r.auto or places and w.floating and r.fl and r.ax and
                (math.abs(x - r.ax) > 8 or math.abs(y - r.ay) > 8 or math.abs(ww - r.aw) > 8 or math.abs(hh - r.ah) > 8))
            if not (r and r.auto) or moved then
                if not key then                  -- a workspace outside the count: the first one of the screen the window is on
                    local g = groupOf(w.monitor)
                    key, i, odd = g and g.key or "N", 1, true
                elseif places and key ~= (groupOf(w.monitor) or {}).key then
                    odd = true                   -- the workspace of a screen that is gone: arrange() will place such windows
                end
                if places or moved or not r or r.g ~= key or r.i ~= i then
                    r = { g = key, i = i, fl = w.floating and true or false }
                    if places and not odd and topOfGroup(w) then
                        r.x, r.y, r.w, r.h = x, y, ww, hh
                        r.fs, r.fc = w.fullscreen or 0, w.fullscreen_client or 0
                    end
                    state.wins[w.address] = r
                end
            end
        elseif ws and state.wins[w.address] then
            state.wins[w.address] = nil          -- hidden (Super+H) or on a named workspace: not our business
        end
    end
    for a in pairs(state.wins) do if not seen[a] then state.wins[a] = nil end end
    return odd
end

local function rememberActive(p, solo)
    local w = hl.get_active_window()
    state.focus = w and w.address or state.focus
    for key, m in pairs(p) do
        local ws = hl.get_active_workspace(m.name)
        local k, i = locate(ws and ws.id, solo)
        if k == key then state.active[key] = i end
    end
end

---------------- arranging
local function run(d) hl.dispatch(d) end
local function win(a) return hl.get_window("address:" .. a) end
local function send(a, ws) run(hl.dsp.window.move({ window = "address:" .. a, workspace = ws, follow = false })) end

-- The tree of tiles from the former rectangles: order and split ratios
local function tree(ls, x0, y0, x1, y1)
    if #ls == 1 then return ls[1] end
    for _, s in ipairs(x1 - x0 > y1 - y0 and { "x", "y" } or { "y", "x" }) do
        local d, lo, hi = s == "x" and "w" or "h", s == "x" and x0 or y0, s == "x" and x1 or y1
        table.sort(ls, function(a, b) return a[s] < b[s] end)
        local far = -1e9
        for i = 1, #ls - 1 do
            far = math.max(far, ls[i][s] + ls[i][d])
            if far <= ls[i + 1][s] + 2 then
                local cut, one, two = (far + ls[i + 1][s]) / 2, {}, {}
                for k, l in ipairs(ls) do table.insert(k <= i and one or two, l) end
                local a = s == "x" and tree(one, x0, y0, cut, y1) or s == "y" and tree(one, x0, y0, x1, cut)
                local b = s == "x" and tree(two, cut, y0, x1, y1) or s == "y" and tree(two, x0, cut, x1, y1)
                if a and b then return { one = a, two = b, side = s == "x", ratio = math.min(1.9, math.max(0.1, 2 * (cut - lo) / (hi - lo))) } end
            end
        end
    end
end
local function first(t) return t.one and first(t.one) or t end
local function steps(t, out)
    if t.one then
        table.insert(out, { first(t.two).a, first(t.one).a, t.side, t.ratio })
        steps(t.one, out); steps(t.two, out)
    end
    return out
end

local KEYS = { "animations.enabled", "dwindle.smart_split", "dwindle.default_split_ratio", "dwindle.use_active_for_splits", "dwindle.split_bias" }
local function quietly(fn)                       -- focus, cursor and settings stay as they were
    local old, act, cur = {}, hl.get_active_window(), hl.get_cursor_pos()
    local fm, nw = hl.get_config("input.follow_mouse"), hl.get_config("cursor.no_warps")
    for _, k in ipairs(KEYS) do old[k] = hl.get_config(k) end
    hl.config({ input = { follow_mouse = 0 }, cursor = { no_warps = true }, animations = { enabled = false },
        dwindle = { smart_split = true, use_active_for_splits = true, split_bias = 0 } })
    local ok, err = pcall(fn)
    for k, v in pairs(old) do local s, o = k:match("([^.]+)%.(.+)"); hl.config({ [s] = { [o] = v } }) end
    return ok, err, function()
        if act and win(act.address) then
            local now = hl.get_active_window()
            if not now or now.address ~= act.address then run(hl.dsp.focus({ window = "address:" .. act.address })) end
        end
        if cur then run(hl.dsp.cursor.move({ x = cur.x, y = cur.y })) end
        hl.config({ input = { follow_mouse = fm }, cursor = { no_warps = nw } })
    end
end

local function rebuild(id)                       -- give the tiles of a workspace their former ratios; a foreign window there: leave it alone
    local ls, x0, y0, x1, y1 = {}, 1e9, 1e9, -1e9, -1e9
    for _, w in each(hl.get_workspace_windows(id)) do
        if not w.floating and topOfGroup(w) then
            local r = state.wins[w.address]
            if not r or not r.w or r.fl or (w.fullscreen or 0) ~= 0 then return end
            table.insert(ls, { a = w.address, x = r.x, y = r.y, w = r.w, h = r.h })
            x0, y0, x1, y1 = math.min(x0, r.x), math.min(y0, r.y), math.max(x1, r.x + r.w), math.max(y1, r.y + r.h)
        end
    end
    if #ls < 2 then return end
    local t = tree(ls, x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    if not t then return end
    local todo = steps(t, {})
    local _, err, back = quietly(function()
        for _, s in ipairs(todo) do send(s[1], "special:galaxybook6-tmp") end
        for _, s in ipairs(todo) do
            local w = win(s[2])
            local x, y = w.at.x + w.size.x / 2, w.at.y + w.size.y / 2
            if s[3] then x = x + w.size.x / 4 else y = y + w.size.y / 4 end
            run(hl.dsp.focus({ window = "address:" .. s[2] }))
            hl.config({ dwindle = { default_split_ratio = s[4] } })
            run(hl.dsp.cursor.move({ x = x, y = y }))
            send(s[1], id)
        end
    end)
    for _, w in each(hl.get_workspace_windows("special:galaxybook6-tmp")) do send(w.address, id) end   -- in case of an error: nothing gets lost
    back()
    if err then print("galaxybook6 rebuild: " .. tostring(err)) end
end

local function floatTo(w, m, x, y, ww, hh)
    local W, H = m.width / m.scale, m.height / m.scale
    ww, hh = math.min(ww, W - 40), math.min(hh, H - 80)
    x, y = math.max(10, math.min(x, W - ww - 10)), math.max(50, math.min(y, H - hh - 10))
    local a = "address:" .. w.address
    run(hl.dsp.window.resize({ window = a, x = round(ww), y = round(hh), relative = false }))
    run(hl.dsp.window.move({ window = a, x = round(m.x + x), y = round(m.y + y), relative = false }))
    return round(x), round(y), round(ww), round(hh)
end

local arrange
local function plan(ms)
    if pending then pending:set_enabled(false) end
    pending = hl.timer(function() pending = nil; arrange() end, { timeout = ms, type = "oneshot" })
end

function arrange()
    local p, sig, ready = look()
    if not ready then return plan(500) end
    local solo, was = isSolo(p), state.set
    snapshot(state.solo, false)
    local acted = was ~= sig and state.focus     -- after a disconnect the focus may have moved already: take the remembered one
    if was ~= sig or state.solo ~= solo then rules(p, solo) end

    -- who goes where: a present screen's window to its own place, the others to a screen that is there
    local host = p.L and "L" or p.R and "R" or p.N and "N" or p.T and "T" or "X"
    if host ~= "N" and p.N and not solo then host = p.L and "L" or "R" end
    local used, guests, order = {}, {}, {}
    for _, r in pairs(state.wins) do
        if p[r.g] then if r.g == host then used[r.i] = true end
        else
            local id = byKey[r.g].base + r.i
            if not guests[id] then guests[id] = { g = r.g, i = r.i }; table.insert(order, id) end
        end
    end
    table.sort(order)
    local slot = {}
    for pass = 1, 2 do                           -- first those whose number is free, then the others in order
        for _, id in ipairs(order) do
            local i = guests[id].i
            if not slot[id] and (pass == 2 or not used[i]) then
                if used[i] then for k = 1, N do if not used[k] then i = k; break end end end
                slot[id], used[i] = i, true
            end
        end
    end

    local back, floats, show = {}, {}, {}
    local _, err, done = quietly(function()
        for key, m in pairs(p) do                -- workspaces to their own screens
            for i = 1, N do
                local ws = hl.get_workspace(base(key, solo) + i)
                if ws and ws.monitor and ws.monitor.name ~= m.name then run(hl.dsp.workspace.move({ workspace = ws.id, monitor = m.name })) end
            end
        end
        for a, r in pairs(state.wins) do
            local w, here = win(a), p[r.g]
            if w and w.workspace then
                local id = here and base(r.g, solo) + r.i or base(host, solo) + slot[byKey[r.g].base + r.i]
                local away = r.auto ~= nil or w.workspace.id ~= id
                if w.workspace.id ~= id and topOfGroup(w) then send(a, id) end
                if here then
                    if away then
                        back[id] = true
                        if w.floating and r.w then floats[a] = p[r.g] end
                        if (r.fs or 0) ~= (w.fullscreen or 0) and topOfGroup(w) then show[a] = r end
                    end
                    r.auto, r.ax, r.ay, r.aw, r.ah = nil, nil, nil, nil, nil
                else
                    r.auto = id
                    if w.floating and r.w then floats[a] = p[host] end
                end
            end
        end
        for key, m in pairs(p) do                -- every screen shows its own workspace, spare empty ones vanish by themselves
            local now = hl.get_active_workspace(m.name)
            local k, i = locate(now and now.id, solo)
            local want = was ~= sig and state.active[key] or k == key and i or 1
            if solo and key == "N" and was ~= sig and acted and state.wins[acted] then
                local w = win(acted)
                local _, j = locate(w and w.workspace and w.workspace.id, solo)
                want = j or want
            end
            if not now or numbered(now) and now.id ~= base(key, solo) + want then run(hl.dsp.focus({ workspace = base(key, solo) + want })) end
        end
    end)
    done()
    state.set, state.solo = sig, solo
    save()
    if err then print("galaxybook6 arrange: " .. tostring(err)) end
    -- sizes in short separate steps: Hyprland allows 50 ms for one Lua call
    busy = true
    local n = 0
    local function later(fn) n = n + 1; hl.timer(function() local ok, e = pcall(fn); if not ok then print("galaxybook6: " .. tostring(e)) end end, { timeout = 60 + 60 * n, type = "oneshot" }) end
    for id in pairs(back) do later(function() rebuild(id) end) end
    later(function()
        for a, m in pairs(floats) do
            local w, r = win(a), state.wins[a]
            if w and r then
                local x, y, ww, hh = floatTo(w, m, r.x, r.y, r.w, r.h)
                if r.auto then r.ax, r.ay, r.aw, r.ah = x, y, ww, hh end
            end
        end
        for a, r in pairs(show) do
            if win(a) then run(hl.dsp.window.fullscreen_state({ window = "address:" .. a, internal = r.fs or 0, client = r.fc or 0 })) end
        end
    end)
    later(function() busy = false; save() end)
end

local function tick()                            -- every 2 s remember the places while the screens do not change
    if pending or busy then return end
    local p, sig, ready = look()
    if not ready then return end
    if sig ~= state.set then return plan(500) end
    if snapshot(state.solo, true) then return plan(1500) end
    rememberActive(p, state.solo)
    save()
end

do
    local ok, p, sig, ready = pcall(look)
    if ok and ready then rules(p, isSolo(p)); state.solo = sig == state.set and state.solo or state.solo
    else rules({}, true) end                     -- at start there are no screens yet: begin as a laptop without a dock
end
-- Timers start on an event and only with live screens: "Hyprland --verify-config" crashes on hl.timer
local started = false
local function start()
    if started then return end
    started = true
    hl.timer(tick, { timeout = 2000, type = "repeat" })
    plan(700)
end
hl.on("config.reloaded", function() if #(hl.get_monitors() or {}) > 0 then start() end end)
for _, e in ipairs({ "monitor.added", "monitor.removed" }) do hl.on(e, function() start(); plan(700) end) end
hl.on("hyprland.start", start)

local function curKey()
    local g = groupOf(hl.get_monitor_at_cursor() or hl.get_active_monitor())
    return g and g.key or "N"
end
return {
    per = N,
    base = function() local p = look(); return base(curKey(), isSolo(p)) end,
    arrange = function() arrange() end,
    dump = function() return dump(state) end,
}
