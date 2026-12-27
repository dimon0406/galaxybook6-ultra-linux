-- Galaxy Book: rules for our own programs. Loaded from hyprland.lua after settings.lua.

-- Blur under our glass layers ("Stay awake: custom time", the autoscroll mark). ignore_alpha: a transparent background is
-- not blurred, only the card is.
hl.layer_rule({
    name  = "galaxybook6",
    match = { namespace = "^galaxybook6-(dialog|autoscroll)$" },
    blur         = true,
    ignore_alpha = 0.3,
})
-- The autoscroll mark has to appear at once
hl.layer_rule({
    name  = "galaxybook6-autoscroll",
    match = { namespace = "^galaxybook6-autoscroll$" },
    no_anim = true,
})

-- The tray menu, if it is installed. A second copy quits by itself.
hl.on("hyprland.start", function()
    hl.exec_cmd("command -v galaxybook6-tray >/dev/null && galaxybook6-tray")
end)
