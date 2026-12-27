"""galaxybook6-ui: the shared look of the Galaxy Book windows (Glass: font Onest, radius 20, translucent background,
thin border, accent from the palette).

Colours:
  * Hyprland and others (not KDE): the current Noctalia theme, ~/.config/gtk-4.0/noctalia.css (Noctalia rewrites it
    when the theme or wallpaper changes);
  * Plasma (XDG_CURRENT_DESKTOP contains KDE): the system colour scheme, ~/.config/kdeglobals.
A change of the file is picked up at once (inotify through Gio.FileMonitor, no polling).
"""
import os
import re

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

HOME = os.path.expanduser('~')
NOCTALIA_CSS = os.path.join(HOME, '.config/gtk-4.0/noctalia.css')
KDEGLOBALS = os.path.join(HOME, '.config/kdeglobals')

DEFAULT = {  # Glass Dunes (dark), if nothing is found
    'bg': '#1c1410', 'fg': '#ffede3', 'accent': '#ffb089', 'on_accent': '#4a1d07',
    'card': '#2a1f19', 'border': '#5a4337', 'muted': '#d8c2b8', 'dark': True,
}


def is_kde():
    return 'KDE' in os.environ.get('XDG_CURRENT_DESKTOP', '').upper().split(':')


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(x) for x in rgb[:3])


def _lum(h):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _from_noctalia():
    try:
        text = open(NOCTALIA_CSS).read()
    except OSError:
        return None
    d = dict(re.findall(r'@define-color\s+([\w-]+)\s+(#[0-9a-fA-F]{6})', text))
    if 'window_bg_color' not in d:
        return None
    c = dict(DEFAULT)
    c['bg'] = d.get('window_bg_color', c['bg'])
    c['fg'] = d.get('window_fg_color', c['fg'])
    c['accent'] = d.get('accent_bg_color', d.get('accent_color', c['accent']))
    c['on_accent'] = d.get('accent_fg_color', c['on_accent'])
    c['card'] = d.get('card_bg_color', d.get('popover_bg_color', c['card']))
    c['border'] = d.get('borders', d.get('sidebar_border_color', c['accent']))
    c['muted'] = d.get('view_fg_color', c['fg'])
    c['dark'] = _lum(c['bg']) < 0.5
    return c


def _from_kde():
    try:
        text = open(KDEGLOBALS).read()
    except OSError:
        return None
    groups, cur = {}, None
    for line in text.splitlines():
        m = re.match(r'\[(.+)\]$', line.strip())
        if m:
            cur = groups.setdefault(m.group(1), {})
        elif cur is not None and '=' in line:
            k, v = line.split('=', 1)
            cur[k.strip()] = v.strip()

    def col(group, key):
        v = groups.get(group, {}).get(key)
        if not v:
            return None
        try:
            return _hex([int(x) for x in v.split(',')])
        except ValueError:
            return None
    c = dict(DEFAULT)
    c['bg'] = col('Colors:Window', 'BackgroundNormal') or c['bg']
    c['fg'] = col('Colors:Window', 'ForegroundNormal') or c['fg']
    c['accent'] = col('Colors:Selection', 'BackgroundNormal') or c['accent']
    c['on_accent'] = col('Colors:Selection', 'ForegroundNormal') or c['on_accent']
    c['card'] = col('Colors:View', 'BackgroundNormal') or c['card']
    c['muted'] = col('Colors:Window', 'ForegroundInactive') or c['fg']
    c['border'] = col('Colors:Window', 'DecorationFocus') or c['accent']
    c['dark'] = _lum(c['bg']) < 0.5
    return c


def colors():
    if is_kde():
        return _from_kde() or _from_noctalia() or dict(DEFAULT)
    return _from_noctalia() or dict(DEFAULT)


def rgba(h, a):
    h = h.lstrip('#')
    return 'rgba(%d,%d,%d,%.3f)' % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def css(c=None):
    c = c or colors()
    a = 0.95 if is_kde() else 0.80     # Plasma does not blur layers, so almost opaque; in Hyprland it is glass with blur
    return f'''
.gb6, .gb6 * {{ font-family: "Onest", "Inter", "Noto Sans", sans-serif; }}
window.gb6, window.gb6.background {{ background: transparent; }}
.gb6-card {{
  background: {rgba(c['bg'], a)};
  color: {c['fg']};
  border: 1px solid {rgba(c['fg'], 0.14)};
  border-radius: 20px;
  box-shadow: 0 12px 36px rgba(0,0,0,0.35);
  padding: 14px;
}}
.gb6-title {{ font-size: 15px; font-weight: 600; color: {c['fg']}; }}
.gb6-muted {{ color: {rgba(c['fg'], 0.62)}; font-size: 12px; }}
.gb6 entry, .gb6 spinbutton {{
  background: {rgba(c['card'], 0.85)}; color: {c['fg']};
  border: 1px solid {rgba(c['fg'], 0.16)}; border-radius: 12px; min-height: 36px;
}}
.gb6 entry:focus-within, .gb6 spinbutton:focus-within {{ border-color: {c['accent']}; }}
.gb6 button {{
  background: {rgba(c['fg'], 0.07)}; color: {c['fg']}; border: 1px solid {rgba(c['fg'], 0.10)};
  border-radius: 14px; padding: 6px 14px; box-shadow: none;
}}
.gb6 button:hover {{ background: {rgba(c['fg'], 0.13)}; }}
.gb6 button.gb6-accent {{ background: {c['accent']}; color: {c['on_accent']}; border-color: {c['accent']}; }}
.gb6 button.gb6-accent:hover {{ background: {rgba(c['accent'], 0.85)}; }}
.gb6-tile {{
  border-radius: 18px; padding: 10px 6px; background: transparent; border: 1px solid transparent;
}}
.gb6-tile:hover, .gb6-tile.gb6-sel {{ background: {rgba(c['fg'], 0.09)}; border-color: {rgba(c['fg'], 0.12)}; }}
.gb6-tile.gb6-sel {{ border-color: {c['accent']}; }}
.gb6-tile.gb6-on {{ background: {rgba(c['accent'], 0.18)}; border-color: {rgba(c['accent'], 0.55)}; }}
.gb6-tile label {{ color: {c['fg']}; font-size: 12.5px; }}
.gb6-empty {{ border: 1px dashed {rgba(c['fg'], 0.10)}; border-radius: 18px; }}
.gb6 scrolledwindow, .gb6 viewport, .gb6 flowbox, .gb6 grid {{ background: transparent; }}
.gb6 flowboxchild {{ padding: 0; border-radius: 18px; }}
.gb6 flowboxchild:selected {{ background: transparent; }}
.gb6 flowboxchild:selected > .gb6-tile {{ background: {rgba(c['fg'], 0.09)}; border-color: {c['accent']}; }}
.gb6 flowboxchild:focus-visible {{ outline: none; }}
'''


class Theme:
    """Connects the CSS to the display and updates it when the theme changes. on_change(colors) is for Cairo drawing."""

    def __init__(self, display=None, on_change=None):
        self.display = display or Gdk.Display.get_default()
        self.provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(self.display, self.provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER + 10)
        self.on_change = on_change
        self.c = None
        self._mons = []
        for path in (NOCTALIA_CSS, KDEGLOBALS):
            d = Gio.File.new_for_path(os.path.dirname(path))
            try:
                m = d.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
            except GLib.Error:
                continue
            m.connect('changed', self._changed, os.path.basename(path))
            self._mons.append(m)
        self.reload()

    def _changed(self, mon, f, other, ev, name):
        if (f and f.get_basename() == name) or (other and other.get_basename() == name):
            GLib.timeout_add(150, lambda: self.reload() or False)

    def reload(self):
        self.c = colors()
        self.provider.load_from_string(css(self.c))
        if self.on_change:
            self.on_change(self.c)
