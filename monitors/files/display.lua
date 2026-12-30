-- Galaxy Book: monitors. The layout is written by Monique to ~/.config/hypr/monitors.lua, its daemon picks the profile of the
-- connected monitors. Super+P and Fn+F4 open the menu of screen modes
-- (display-menu), and display-switch next to it does the switching.
pcall(require, "monitors")                       -- already loaded by the folder hyprland: then this does nothing
local dir = (os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config") .. "/hypr/galaxybook6/"
hl.on("hyprland.start", function() hl.exec_cmd("pgrep -u $(id -u) -x moniqued >/dev/null || exec moniqued") end)

-- The key sends Super+P, as in Windows, and cannot be told apart from a real Super+P. The CachyOS colour picker, which was
-- there, moves to Super+Shift+P. By key code (33 is P), so that it works with every keyboard layout.
hl.unbind("SUPER + P")
hl.bind("SUPER + code:33", hl.dsp.exec_cmd(dir .. "display-menu"), { description = "Screens: menu" })
hl.bind("SUPER + SHIFT + code:33", hl.dsp.exec_cmd("hyprpicker -a -n"), { description = "Color picker" })
-- The external monitor was unplugged in the mode "external only": turn the laptop screen on, even if the daemon is not running
hl.on("monitor.removed", function() hl.exec_cmd(dir .. "display-switch rescue") end)
