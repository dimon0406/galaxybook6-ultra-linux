-- Galaxy Book: workspaces. Every monitor has 5 of its own, bound to the monitor model, not to the port:
--   first external monitor of local.lua   workspaces 1-5
--   second one                            workspaces 6-10
--   third one                             workspaces 11-15
--   laptop screen                         1-5 on its own, 16-20 next to a listed external monitor
--   any other monitor                     workspaces 21-25
-- In the bar and on the keys they are 1-5 on every monitor.
-- Super+1...5: workspace of the monitor under the cursor (the other monitors do not change).
-- Super+Shift+1...5: move the window to that workspace of the same monitor, you stay where you are.
-- Super+6...0 and Super+Shift+6...0: nothing.
-- Loaded from settings.lua (after binds.lua and workspaces.lua of CachyOS, which it overrides).

local screens = require("galaxybook6.screens")   -- workspaces, rules, and bringing windows back when monitors come and go
local PER_MONITOR = screens.per

---------------- Remove the old workspace and monitor shortcuts of CachyOS
local function code(d) return "code:" .. (d == 0 and 19 or (9 + d)) end
for d = 0, 9 do
    for _, mods in ipairs({ "SUPER", "SUPER + SHIFT", "SUPER + ALT", "SUPER + CONTROL", "SUPER + SHIFT + CONTROL", "SUPER + SHIFT + ALT" }) do
        pcall(hl.unbind, mods .. " + " .. code(d))
    end
end
pcall(hl.unbind, "SUPER + CONTROL + Down")   -- "empty workspace" made workspaces beyond the five

---------------- New ones
local function focusN(n)
    hl.dispatch(hl.dsp.focus({ workspace = screens.base() + n }))
end
local function moveN(n)
    hl.dispatch(hl.dsp.window.move({ workspace = screens.base() + n, follow = false }))
end
for n = 1, PER_MONITOR do
    hl.bind("SUPER + " .. code(n), function() focusN(n) end)
    hl.bind("SUPER + SHIFT + " .. code(n), function() moveN(n) end)
end
for _, d in ipairs({ 6, 7, 8, 9, 0 }) do
    hl.bind("SUPER + " .. code(d), function() end)
    hl.bind("SUPER + SHIFT + " .. code(d), function() end)
end

---------------- Super+Shift+arrow: one press, one step.
-- A tile next to it in that direction on the same workspace: they swap places.
-- None (the window is at the edge): it goes to the next monitor in that direction, on the near side.
-- The last monitor: nothing (no wrapping around). The focus stays on the window.
-- A floating window just moves in that direction.
local OPP = { l = "r", r = "l", u = "d", d = "u" }   -- the opposite side

local function box(w) return w.at.x, w.at.y, w.size.x, w.size.y end

local function neighbour(w, d)   -- the nearest tile in that direction on the same workspace
    local x, y, ww, hh = box(w)
    local cx, cy = x + ww / 2, y + hh / 2
    local best, bestGap, bestOff
    for _, o in ipairs(hl.get_workspace_windows(w.workspace.id) or {}) do
        if o.address ~= w.address and not o.floating and not o.hidden and o.mapped ~= false then
            local ox, oy, ow, oh = box(o)
            local vOverlap = oy < y + hh and y < oy + oh
            local hOverlap = ox < x + ww and x < ox + ow
            local gap, off
            if d == "r" and ox >= x + ww - 2 and vOverlap then gap, off = ox - (x + ww), math.abs(oy + oh / 2 - cy)
            elseif d == "l" and ox + ow <= x + 2 and vOverlap then gap, off = x - (ox + ow), math.abs(oy + oh / 2 - cy)
            elseif d == "d" and oy >= y + hh - 2 and hOverlap then gap, off = oy - (y + hh), math.abs(ox + ow / 2 - cx)
            elseif d == "u" and oy + oh <= y + 2 and hOverlap then gap, off = y - (oy + oh), math.abs(ox + ow / 2 - cx) end
            if gap and (not best or gap < bestGap - 1 or (math.abs(gap - bestGap) <= 1 and off < bestOff)) then
                best, bestGap, bestOff = o, gap, off
            end
        end
    end
    return best
end

local function monitorInDir(mon, d)
    local mx, my = mon.x, mon.y
    local mw, mh = mon.width / mon.scale, mon.height / mon.scale
    if mon.transform == 1 or mon.transform == 3 or mon.transform == 5 or mon.transform == 7 then mw, mh = mh, mw end
    local best, bestDist
    for _, o in ipairs(hl.get_monitors() or {}) do
        if o.name ~= mon.name and o.enabled ~= false then
            local ow, oh = o.width / o.scale, o.height / o.scale
            if o.transform == 1 or o.transform == 3 or o.transform == 5 or o.transform == 7 then ow, oh = oh, ow end
            local ok, dist = false, 0
            if d == "r" then ok = o.x >= mx + mw - 2 and o.y < my + mh and my < o.y + oh; dist = o.x - (mx + mw)
            elseif d == "l" then ok = o.x + ow <= mx + 2 and o.y < my + mh and my < o.y + oh; dist = mx - (o.x + ow)
            elseif d == "d" then ok = o.y >= my + mh - 2 and o.x < mx + mw and mx < o.x + ow; dist = o.y - (my + mh)
            elseif d == "u" then ok = o.y + oh <= my + 2 and o.x < mx + mw and mx < o.x + ow; dist = my - (o.y + oh) end
            if ok and (not bestDist or dist < bestDist) then best, bestDist = o, dist end
        end
    end
    return best
end

local function moveDir(d)
    local w = hl.get_active_window()
    if not w or not w.workspace or w.workspace.special then return end
    local addr = "address:" .. w.address
    if w.floating then
        hl.dispatch(hl.dsp.window.move({ direction = d }))
        return
    end
    local nb = neighbour(w, d)
    if nb then
        hl.dispatch(hl.dsp.window.swap({ with = "address:" .. nb.address }))   -- exactly with the neighbour, on the same workspace
    else
        local target = w.monitor and monitorInDir(w.monitor, d)
        if not target then return end
        hl.dispatch(hl.dsp.window.move({ monitor = target.name }))
        -- stand on the near side: move to the edge we came from while there are neighbours
        local back = OPP[d]
        for _ = 1, 8 do
            local w2 = hl.get_window(addr)
            local nb2 = w2 and neighbour(w2, back)
            if not nb2 then break end
            local before = w2.at.x .. "," .. w2.at.y
            hl.dispatch(hl.dsp.window.swap({ with = "address:" .. nb2.address }))
            local w3 = hl.get_window(addr)
            if not w3 or (w3.at.x .. "," .. w3.at.y) == before then break end
        end
    end
    hl.dispatch(hl.dsp.focus({ window = addr }))
end
for key, d in pairs({ Left = "l", Right = "r", Up = "u", Down = "d" }) do
    pcall(hl.unbind, "SUPER + SHIFT + " .. key)   -- remove the "move" of CachyOS: otherwise the key has two actions and steps over one place
    hl.bind("SUPER + SHIFT + " .. key, function() moveDir(d) end)
end

-- For tests: hyprctl eval 'galaxybook6_workspaces.restore()'
galaxybook6_workspaces = { restore = screens.arrange, dump = screens.dump, focus = focusN, move = moveN, move_dir = moveDir }

