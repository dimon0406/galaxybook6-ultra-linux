-- Zoom: the meeting and the main window are ordinary windows, everything else floats with its own size and place.
-- Zoom makes its pen toolbar, menus, thumbnails and notifications as ordinary X11 windows (class zoom), so Hyprland turned
-- them into tiles of half a screen and threw the meeting out of full screen.
-- Titles of the main windows (whole). A new Zoom window that is not listed here will float.
local MAIN = "^(Meeting|Zoom Meeting.*|Zoom Webinar.*|Webinar|Zoom Workplace.*|Zoom|Zoom - .*)$"
-- Windows to type in: focus follows the mouse as usual, the border stays. The rest are tool windows.
local TYPED = "([Cc]hat|[Pp]articipants|Settings|Whiteboard|Q&A|Poll|Rename|[Bb]reakout|[Nn]otes|Recordings|event|Profile|Security|Resources|Keywords)"

hl.window_rule({
    name  = "galaxybook6-zoom-float",
    match = { class = "^(zoom)$", title = "negative:" .. MAIN },
    float = true,
    persistent_size  = false,   -- size from Zoom every time, not the last one
    no_initial_focus = true,
    no_anim          = true,
    suppress_event   = "maximize fullscreen activate activatefocus",
})
hl.window_rule({
    name  = "galaxybook6-zoom-tools",
    match = { class = "^(zoom)$", title = "negative:(" .. MAIN .. "|.*" .. TYPED .. ".*)" },
    border_size = 0, rounding = 0,
    no_shadow = true, no_blur = true, no_dim = true,
    no_follow_mouse = true,     -- hovering does not take the keyboard from the meeting; a click works
})
-- Sharing your screen: the frame around the screen lets the mouse through; toolbar and thumbnails are on every workspace.
hl.window_rule({
    name  = "galaxybook6-zoom-frame",
    match = { class = "^(zoom)$", title = "^(cpt_frame.*)$" },
    no_focus = true,
})
hl.window_rule({
    name  = "galaxybook6-zoom-share",
    match = { class = "^(zoom)$", title = "^(as_toolbar|cpt_frame.*|zoom_linux_float_video_window)$" },
    pin = true,
})
