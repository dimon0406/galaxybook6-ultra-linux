-- Galaxy Book: reads your settings from local.lua next to this file. Do not edit this one.
-- No local.lua, or an error in it: everything works with the defaults of this file.
local o = {
    monitors = {},
    laptop   = { output = "eDP-1", mode = "2880x1800@120", position = "auto", scale = 1.6666666, vrr = 1 },
    layouts  = {},
    devices  = {},
    gpu      = "pci-0000:00:02.0",
    touchpad = { natural_scroll = true, scroll_factor = 0.5, tap_to_click = false, clickfinger_behavior = true },
}
local path = os.getenv("HOME") .. "/.config/hypr/galaxybook6/local.lua"
local f = io.open(path, "r")
if f then
    f:close()
    local ok, mine = pcall(dofile, path)
    if ok and type(mine) == "table" then
        for k, v in pairs(mine) do o[k] = v end
    else
        print("galaxybook6: error in local.lua: " .. tostring(mine))
    end
end
return o
