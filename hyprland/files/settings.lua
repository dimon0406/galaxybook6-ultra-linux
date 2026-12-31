-- Galaxy Book: base settings. Loaded from hyprland.lua AFTER glass.lua. Your own values go into local.lua, not here.
-- The look (windows, borders, animations) is not set here.
local o = require("galaxybook6.options")

---------------- Graphics: Hyprland on the Intel card only, the NVIDIA card sleeps
-- By PCI address and not card0/card1: the numbers may change between boots. AQ_DRM_DEVICES cannot hold a path with ":"
-- (it separates the list), so the link is resolved at start. Games (prime-run, Proton) still use the NVIDIA card.
if o.gpu then
    local p = io.popen("readlink -e /dev/dri/by-path/" .. o.gpu .. "-card 2>/dev/null")
    local card = p and p:read("*l")
    if p then p:close() end
    if card and card ~= "" then hl.env("AQ_DRM_DEVICES", card) end
end
hl.env("GSK_RENDERER", "gl")   -- GTK4 without Vulkan: looking through the graphics cards woke the NVIDIA one up

---------------- Keyboard, mouse, touchpad
-- External means a USB keyboard with LEDs (Caps Lock). This is the value at start and on a config reload; the Galaxy Book
-- menu asks for a reload when a keyboard comes or goes.
local function external_keyboard()
    local f = io.open("/proc/bus/input/devices", "r")
    if not f then return false end
    local text = f:read("*a") .. "\n\n"
    f:close()
    for block in text:gmatch("(.-)\n\n") do
        local vendor, product = block:match("Vendor=(%x+) Product=(%x+)")
        local phys = block:match("P: Phys=(%S*)") or ""
        local h = " " .. (block:match("H: Handlers=([^\n]*)") or "") .. " "
        if vendor and phys:sub(1, 4) == "usb-" and h:find(" kbd ") and h:find(" leds ")
            and not (o.layouts.ignore or {})[(vendor .. ":" .. product):lower()] then
            return true
        end
    end
    return false
end
local input = { accel_profile = "adaptive", sensitivity = 0, touchpad = o.touchpad }
if o.layouts.internal then
    input.kb_layout = o.layouts.external and external_keyboard() and o.layouts.external or o.layouts.internal
end
if o.layouts.options then input.kb_options = o.layouts.options end
hl.config({ input = input })
for _, d in ipairs(o.devices) do hl.device(d) end

if o.cursor then
    local size = tostring(o.cursor.size or 24)
    hl.env("XCURSOR_THEME", o.cursor.theme)
    hl.env("XCURSOR_SIZE", size)
    hl.env("HYPRCURSOR_THEME", o.cursor.theme)
    hl.env("HYPRCURSOR_SIZE", size)
    hl.on("hyprland.start", function() hl.exec_cmd("hyprctl setcursor " .. o.cursor.theme .. " " .. size) end)
end

---------------- Gestures
-- CachyOS: 3 fingers down closed the window, which is easy to do by accident.
hl.gesture({ fingers = 3, direction = "down", action = "unset" })

---------------- Monitors
-- Bound by description, not by port. A fractional scale has to give a whole number of points: 3440x1440 takes
-- 1, 1.0666667 and 1.25; 2880x1800 takes 1.6, 1.6666667 and 1.8.
for _, m in ipairs(o.monitors) do
    local r = { output = "desc:" .. m.desc }
    for k, v in pairs(m) do if k ~= "desc" then r[k] = v end end
    hl.monitor(r)
end
if not pcall(require, "monitors") then hl.monitor(o.laptop) end

---------------- No automatic switch to HDR
-- By default (1) Hyprland offers HDR to a full-screen window; Electron programs accepted it and the monitor went black.
hl.config({ render = { cm_auto_hdr = 0 } })

require("galaxybook6.windows")
require("galaxybook6.workspaces")   -- 5 workspaces per monitor, Super+1...5
require("galaxybook6.gestures")     -- touchpad: 3 and 4 fingers

---------------- Power button: a short press does what the Galaxy Book menu says (Lock, Sleep, Nothing). While locked Hyprland
-- ignores the bind, and the patched Noctalia ignores the first 3 seconds after wake-up: the fingerprint reader is in the
-- button. Holding it for 5 seconds shuts down: folder power-button. Needs the patched Noctalia (folder noctalia).
hl.bind("XF86PowerOff", function()
    local f = io.open(os.getenv("HOME") .. "/.config/galaxybook6-tray.json")
    local what = f and f:read("a"):match('"power_key":%s*"(%a+)"')
    if f then f:close() end
    hl.exec_cmd("noctalia msg session power-key " .. ((what == "sleep" or what == "nothing") and what or "lock"))
end)
require("galaxybook6.zoom")
require("galaxybook6.steam")        -- clicks on Steam notifications

---------------- Screenshots: Print is a region, Super+Print the whole screen (CachyOS); Shift+Print the whole screen as well
hl.bind("SHIFT + Print", hl.dsp.exec_cmd("noctalia msg screenshot-fullscreen"))
require("galaxybook6.input")
