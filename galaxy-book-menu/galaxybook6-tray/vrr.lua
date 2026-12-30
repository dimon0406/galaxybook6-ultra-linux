-- Galaxy Book: VRR in Hyprland. The mode (Always, Fullscreen apps only, Off) and the monitors come from the Galaxy Book menu:
--   ~/.config/galaxybook6-tray.json: "vrr": 0 off, 1 always, 2 full screen only; "vrr_monitors": names of the models ("laptop": the built-in screen)
-- Without that file VRR is off. Monitors that are not chosen in the menu never get it.
-- The mode is put into the rule of every monitor and misc.vrr stays 0. A vrr value in your own monitor rules is ignored.
-- Hyprland 0.57.2 does not notice a rule in which only vrr is different (CMonitorRule::compare leaves it out), so "off" would
-- have no effect. Therefore sdrsaturation changes by 0.0000002 along with it, which cannot be seen. Any write to misc.vrr then
-- makes Hyprland apply the state.
local FILE = (os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config") .. "/galaxybook6-tray.json"
local monitor, sent = hl.monitor, {}            -- the real hl.monitor; the last rule of every monitor, without our changes

local function screens()
    local ok, all = pcall(hl.get_monitors)
    return ok and all or {}
end

-- name and description (without the serial number) of the monitor that a rule is for: "eDP-1", "DP-1" or "desc:beginning of the description"
local function which(output)
    local desc = output:match("^desc:(.*)")
    for _, m in ipairs(screens()) do
        if m.name == output or desc and desc ~= "" and (m.description or ""):sub(1, #desc) == desc then
            local d, n = m.description or "", m.serial or ""
            if n ~= "" and d:sub(-#n - 1) == " " .. n then d = d:sub(1, -#n - 2) end
            return m.name, d:gsub("%s+$", "")
        end
    end
    return desc and "" or output, desc or ""
end

local function mode(output)
    if output == "" then return 0 end
    local f = io.open(FILE)
    local conf = f and f:read("a") or ""
    if f then f:close() end
    local v = tonumber(conf:match('"vrr":%s*(%d)')) or 0
    if v < 1 or v > 2 then return 0 end
    local name, desc = which(output)
    local laptop = name:find("^eDP") or desc:find("Samsung Display Corp", 1, true)
    for want in (conf:match('"vrr_monitors":%s*(%b[])') or '"laptop"'):gmatch('"([^"]+)"') do
        if want == "laptop" and laptop or want ~= "laptop" and (desc == want or desc:sub(-#want - 1) == " " .. want) then return v end
    end
    return 0
end

local function send(s)
    local r = {}
    for k, v in pairs(s.rule) do r[k] = v end
    s.vrr = mode(r.output)
    r.vrr = s.vrr
    r.sdrsaturation = (s.rule.sdrsaturation or 1) * (1 + s.vrr * 2.4e-7)
    return monitor(r)
end

hl.monitor = function(t)
    if type(t) ~= "table" or t.output == nil then return monitor(t) end
    local s = { rule = {} }
    for k, v in pairs(t) do if k ~= "vrr" then s.rule[k] = v end end
    s.rule.output = tostring(t.output)
    for i, x in ipairs(sent) do if x.rule.output == s.rule.output then table.remove(sent, i) break end end
    sent[#sent + 1] = s
    return send(s)
end

local function settle() hl.config({ misc = { vrr = 0 } }) end
settle()

-- send again the rules whose mode is another one now
local function sync()
    local have = {}
    for _, s in ipairs(sent) do
        have[which(s.rule.output)] = true
        if mode(s.rule.output) ~= s.vrr then send(s) end
    end
    for _, m in ipairs(screens()) do            -- chosen, but it has no rule of its own that we have seen: keep it as it is now
        if not have[m.name] and (m.width or 0) > 0 and mode(m.name) > 0 then
            hl.monitor({ output = m.name, mode = string.format("%dx%d@%.3f", m.width, m.height, m.refresh_rate),
                         position = string.format("%dx%d", m.x, m.y), scale = m.scale, transform = m.transform or 0 })
        end
    end
    settle()
end
-- No screens yet: monitor.added comes later. "Hyprland --verify-config" has none either, and hl.timer crashes it (0.57.2).
local function later(...) if #screens() == 0 then return end for _, ms in ipairs({ ... }) do hl.timer(sync, { timeout = ms, type = "oneshot" }) end end

galaxybook6_vrr = { apply = function() sync() later(100, 400, 1500) end }      -- called by the menu
hl.on("config.reloaded", function() later(100, 1000) end)
hl.on("monitor.added", function() later(300, 1500) end)
