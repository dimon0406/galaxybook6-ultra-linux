-- Glass: the look and animations of Hyprland.
-- Loaded near the end of hyprland.lua, so it overrides decorations.lua and animations.lua.
-- Most things are changed in the first block. Hyprland reads the file again when it is saved.

local look = {
    gap       = 12,    -- space between windows and to the screen edge
    rounding  = 20,    -- corner radius
    border    = 2,     -- border width
    active    = 0.94,  -- opacity of the active window (1.0 = opaque)
    inactive  = 0.86,  -- opacity of the others
    blur      = 7,     -- blur strength
    passes    = 3,     -- blur quality: 2 saves battery, 4 is softer
    wobble    = false, -- jelly windows while dragging, for fun
}

---------------- Colours: from the Noctalia palette, so the border changes with the wallpaper

local ok, noctalia = pcall(require, "noctalia")
local palette = (ok and type(noctalia) == "table" and noctalia.colors) or {}

local function alpha(color, a, fallback)
    local hex = type(color) == "string" and color:match("(%x%x%x%x%x%x)") or fallback
    return "rgba(" .. hex .. a .. ")"
end

---------------- Windows, glass, shadows

hl.config({
    general = {
        gaps_in          = look.gap / 2,
        gaps_out         = look.gap,
        border_size      = look.border,
        resize_on_border = true,
        col = {
            active_border = {
                colors = {
                    alpha(palette.primary, "ff", "ffb089"),
                    alpha(palette.secondary, "77", "db7150"),
                },
                angle = 45,
            },
            inactive_border = alpha(palette.on_surface, "1f", "ffede3"),
        },
        snap = { enabled = true, window_gap = 14, monitor_gap = 14 },
    },
    decoration = {
        rounding         = look.rounding,
        rounding_power   = 2.6,
        active_opacity   = look.active,
        inactive_opacity = look.inactive,
        dim_special      = 0.35,
        blur = {
            enabled           = true,
            size              = look.blur,
            passes            = look.passes,
            xray              = true,
            noise             = 0.012,
            contrast          = 1.0,
            brightness        = 0.92,
            vibrancy          = 0.32,
            vibrancy_darkness = 0.2,
            popups            = true,
            popups_ignorealpha = 0.35,
            special           = false,
        },
        shadow = {
            enabled        = true,
            range          = 44,
            render_power   = 3,
            offset         = { 0, 12 },
            scale          = 0.97,
            color          = "rgba(00000070)",
            color_inactive = "rgba(00000038)",
        },
        wobble = { enabled = look.wobble },
    },
    animations = { enabled = true },
})

---------------- Animations

hl.curve("glassSpring", { type = "spring", mass = 1, stiffness = 260, damping = 25 }) -- windows: a slight bounce
hl.curve("glassSlide",  { type = "spring", mass = 1, stiffness = 170, damping = 24 }) -- workspaces: smoother
hl.curve("glassGlide",  { type = "bezier", points = { { 0.22, 1 }, { 0.36, 1 } } })
hl.curve("glassLeave",  { type = "bezier", points = { { 0.4, 0 }, { 0.9, 0.4 } } })

hl.animation({ leaf = "windows",     enabled = true, speed = 4,   spring = "glassSpring", style = "popin 88%" })
hl.animation({ leaf = "windowsIn",   enabled = true, speed = 4,   spring = "glassSpring", style = "popin 84%" })
hl.animation({ leaf = "windowsOut",  enabled = true, speed = 1.8, bezier = "glassLeave",  style = "popin 90%" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 4,   spring = "glassSpring" })

hl.animation({ leaf = "fade",    enabled = true, speed = 3,   bezier = "glassGlide" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 1.8, bezier = "glassLeave" })
hl.animation({ leaf = "border",  enabled = true, speed = 5,   bezier = "glassGlide" })

hl.animation({ leaf = "workspaces",       enabled = true, speed = 5, spring = "glassSlide", style = "slide" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 4, spring = "glassSlide", style = "slidefadevert 14%" })
hl.animation({ leaf = "layers",           enabled = true, speed = 3, bezier = "glassGlide", style = "popin 94%" })

---------------- Where glass is not wanted: video, pictures, colour work, games

local solid = {
    "^(firefox|zen|google-chrome|chromium|brave-browser)$",
    "^(mpv|vlc|org\\.kde\\.haruna|org\\.kde\\.gwenview|imv)$",
    "^(zoom|us\\.zoom\\.Zoom|obs|com\\.obsproject\\.Studio)$",
    "^(jetbrains-studio.*|jetbrains-.*|libreoffice.*|soffice.*)$",
    "^(steam|steam_app.*|gamescope|.*\\.exe)$",
}
for _, class in ipairs(solid) do
    hl.window_rule({ match = { class = class }, opacity = "1.0 override 1.0 override 1.0 override" })
end

-- Full screen: no rounding, border or shadow
hl.window_rule({ match = { fullscreen_state_internal = 2 }, rounding = 0, border_size = 0, no_shadow = true })

---------------- Bar, dock and menus of Noctalia

hl.layer_rule({
    name  = "glass-noctalia",
    match = { namespace = "^noctalia-(bar-.+|notification|dock|panel|attached-panel|osd|window-switcher)$" },
    no_anim      = true, -- Noctalia animates itself
    blur         = true,
    blur_popups  = true,
    ignore_alpha = 0.4,
})
