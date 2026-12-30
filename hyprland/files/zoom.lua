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
    match = { class = "^(zoom)$", title = "^(as_toolbar|annotate_toolbar.*|cpt_frame.*|zoom_linux_float_video_window)$" },
    pin = true,
})
-- The toolbar is an X11 window without a manager, of the type "tooltip". Hyprland skips pinned windows that "do not ask for focus"
-- when it looks for the window under the mouse, so clicks went to the window below. allows_input gives it the mouse back. Never give
-- that to the frame cpt_frame: it covers the whole screen.
hl.window_rule({
    name  = "galaxybook6-zoom-click",
    match = { class = "^(zoom)$", title = "^(as_toolbar|annotate_toolbar.*|zoom_linux_float_video_window)$" },
    allows_input = true,
})
-- The menus of the toolbar (More and others) are such windows too, but with changing titles: while you share, every small Zoom window
-- gets the same. A window of almost the whole screen (frame, canvas) is left alone: it would take the mouse from all below it.
hl.on("window.open", function(w)
    if not w or w.class ~= "zoom" or not w.floating or w.pinned then return end
    local m, showing = w.monitor, false
    for _, x in ipairs(hl.get_windows()) do showing = showing or (x.class == "zoom" and x.title == "as_toolbar") end
    if not showing or not m or (w.title or ""):find("^cpt_frame") then return end
    if w.size.x > m.width / m.scale * 0.7 and w.size.y > m.height / m.scale * 0.7 then return end
    local a = "address:" .. w.address
    hl.dispatch(hl.dsp.window.set_prop({ window = a, prop = "allows_input", value = "1" }))
    hl.dispatch(hl.dsp.window.pin({ window = a, action = "set" }))
end)
-- The preview before a meeting (camera and Start): Zoom makes the window as a strip of 638x155, without room for the video, and grows
-- it to 638x512 only when it becomes active, while Zoom windows take no focus here when they open. So this window gets the focus and
-- opens in full size in the middle at once. A size chosen with the mouse is remembered and used from then on.
-- The title is the topic of the meeting and can be anything, so the window is known by its shape: a wide strip while no meeting is on.
local SIZE = os.getenv("HOME") .. "/.local/state/galaxybook6-zoom-preview"
local MINE = { "^as_", "^annotate_toolbar", "^cpt_frame", "^zoom_linux_", "[Pp]anel$", "^Zoom Workplace$", "^Meeting$" }
local previews = {}
local function alive(address)
    for _, w in ipairs(hl.get_windows()) do if w.address == address then return w end end
end
local function near(a, b) return math.abs(a - b) <= 3 end
hl.on("window.open", function(w)
    if not w or w.class ~= "zoom" or not w.floating or not w.monitor then return end
    for _, t in ipairs(MINE) do if (w.title or ""):find(t) then return end end
    local k = w.monitor.scale                   -- Zoom counts in pixels, Hyprland in scaled points
    local strip = function(x, y) return x >= 500 and x <= 900 and y >= 100 and y <= 260 end
    -- x11-scale tells Zoom the scale of the screen, and then the strip is 638x155 in the points of Hyprland; without it, in pixels
    if not strip(w.size.x * k, w.size.y * k) and not strip(w.size.x, w.size.y) then return end
    for _, x in ipairs(hl.get_windows()) do if x.class == "zoom" and (x.title == "Meeting" or x.title == "as_toolbar") then return end end
    local f = io.open(SIZE)
    local ux, uy = (f and f:read("a") or ""):match("^(%d+) (%d+)")
    if f then f:close() end
    local a, m = w.address, w.monitor
    local own = { x = w.size.x, y = w.size.y, full = w.size.x * 0.8025, at = { x = w.at.x, y = w.at.y } }   -- the strip and Zoom's own growth: 638x155 -> 638x512
    local want = { x = math.min(tonumber(ux) or own.x, m.width / k * 0.95), y = math.min(tonumber(uy) or own.full, m.height / k * 0.9) }
    previews[a] = { own = own, want = want }
    local function fit()
        local n = alive(a)
        if not n then return end
        local zoom = near(n.size.x, own.x) and (near(n.size.y, own.y) or near(n.size.y, own.full))     -- a size from Zoom, not from the mouse
        local fits = near(n.size.x, want.x) and near(n.size.y, want.y)
        -- when it grows by itself, Zoom puts the window back where it was, below the middle; a place chosen with the mouse stays
        if not zoom or fits and not (near(n.at.x, own.at.x) and near(n.at.y, own.at.y)) then return end
        if not fits then hl.dispatch(hl.dsp.window.resize({ window = "address:" .. a, x = want.x, y = want.y })) end
        hl.dispatch(hl.dsp.window.center({ window = "address:" .. a }))
    end
    hl.dispatch(hl.dsp.focus({ window = "address:" .. a }))
    fit()
    for _, ms in ipairs({ 300, 1000, 2500, 5000 }) do hl.timer(fit, { timeout = ms, type = "oneshot" }) end
end)
hl.on("window.close", function(w)
    local p = w and previews[w.address]
    if not p then return end
    previews[w.address] = nil
    local x, y = w.size.x, w.size.y
    if y < 180 or near(x, p.want.x) and near(y, p.want.y) or near(x, p.own.x) and near(y, p.own.full) then return end
    local f = io.open(SIZE, "w")
    if f then f:write(string.format("%d %d\n", math.floor(x + 0.5), math.floor(y + 0.5))) f:close() end
end)
