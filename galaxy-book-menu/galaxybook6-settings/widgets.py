"""The look of the Galaxy Book window: colours, font and icons of Noctalia, and the few widgets GTK does not have."""
import glob, json, math, os, re, sys
import gi
for n, v in (('Gtk', '4.0'), ('Gdk', '4.0'), ('Pango', '1.0'), ('PangoCairo', '1.0')):
    gi.require_version(n, v)
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo
sys.path.insert(0, '/usr/lib/galaxybook6-ui')
import gb6style as S

V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
START, CENTER, END, FILL = Gtk.Align.START, Gtk.Align.CENTER, Gtk.Align.END, Gtk.Align.FILL
RAIL, SIDE, NARROW, TWO, WIDE = 67, 237, 760, 720, 900        # widths: icons only, with names, narrow window, two columns, one long column
RU = os.environ.get('LANG', '').startswith('ru')
tr = lambda en, ru: ru if RU else en
TIGHT, EXTRA = [False], []                                     # little room: icons that only repeat the words go away
C, FONT, DRAWN, SLIDES = {}, ['Onest'], [], []                             # the colours now, the font, what draws itself
ICONS, ICONFONT = {}, ['']
HYPR = bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'))     # only Hyprland blurs what is behind
SYSTEM = {}                                                    # the colours of the desktop, before the choices below

# How this window looks. Only this file; the laptop does not know about it.
PREFS = os.path.join(GLib.get_user_config_dir(), 'galaxybook6-settings.json')
LEAST = 20
# glass: how solid the background is, 72 as in the terminal (background_opacity of kitty). cards: how solid the cards are on top of it.
STANDARD = {'glass': 72, 'cards': 40, 'blur': True, 'theme': 'system', 'accent': 'system', 'text': 100, 'density': 'normal', 'motion': True, 'side': 'last', 'start': 'last'}
P = dict(STANDARD)


def load_prefs():
    try:
        got = json.load(open(PREFS))
        ok = {'glass': lambda v: LEAST <= v <= 100, 'cards': lambda v: 0 <= v <= 100, 'theme': ('system', 'dark', 'light').__contains__, 'accent': lambda v: v == 'system' or re.fullmatch('#[0-9a-f]{6}', v),
              'text': (90, 100, 115, 130).__contains__, 'density': ('normal', 'compact').__contains__, 'side': ('last', 'open', 'closed').__contains__}
        P.update({k: v for k, v in got.items() if k in P and type(v) is type(P[k]) and ok.get(k, lambda v: True)(v)})
    except (OSError, ValueError, AttributeError):
        pass


def save_prefs():
    try:
        os.makedirs(os.path.dirname(PREFS), exist_ok=True)
        with open(PREFS + '.tmp', 'w') as f:
            json.dump({k: v for k, v in P.items() if v != STANDARD[k]}, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(PREFS + '.tmp', PREFS)
    except OSError as e:
        return e.strerror


def light_of(h):
    r, g, b = ((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in rgb(h)[:3])
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    x, y = sorted((light_of(a), light_of(b)))
    return (y + .05) / (x + .05)


def mix(a, b, k):
    return '#%02x%02x%02x' % tuple(round(255 * (x * (1 - k) + y * k)) for x, y in zip(rgb(a)[:3], rgb(b)[:3]))


def palette():
    """The colours of the desktop, unless something else was chosen for this window."""
    c = dict(SYSTEM)
    ac = c['accent'] if P['accent'] == 'system' else P['accent']
    dark = c['dark'] if P['theme'] == 'system' else P['theme'] == 'dark'
    if dark != c['dark']:
        c.update(dark=dark, bg=mix('#121212', ac, .06), card=mix('#1e1e1e', ac, .09), fg=mix('#ffffff', ac, .08)) if dark else \
            c.update(dark=dark, bg=mix('#ffffff', ac, .07), card=mix('#ffffff', ac, .16), fg=mix('#101010', ac, .12))
    if ac != SYSTEM['accent'] or dark != SYSTEM['dark']:
        for k in range(20):                                    # an accent that cannot be read on this background moves away from it
            if min(contrast(ac, c['bg']), contrast(ac, c['card'])) >= 4.5:
                break
            ac = mix(ac, '#ffffff' if dark else '#000000', .1)
        c.update(accent=ac, on_accent=max(('#ffffff', '#101010'), key=lambda x: contrast(x, ac)))
    return c


def sized(font):
    """'Onest 10' at the chosen size of the text."""
    return re.sub(r'[\d.]+$', lambda m: f'{float(m[0]) * P["text"] / 100:.1f}', font)


def load_icons():
    """The icon font of Noctalia; without Noctalia the icons stay empty and the names do the work."""
    d = '/usr/share/noctalia/assets/fonts/'
    try:
        ICONS.update({k: chr(int(v['codepoint'][2:], 16)) for k, v in json.load(open(d + 'tabler.json')).items()})
        m = PangoCairo.FontMap.get_default()
        m.add_font_file(d + 'noctalia-tabler.ttf')
        ICONFONT[0] = next(f.get_name() for f in Pango.FontMap.list_families(m) if 'tabler' in f.get_name().lower())
    except (OSError, ValueError, GLib.Error, StopIteration, AttributeError):
        pass


def find_font():
    for f in [*sorted(glob.glob(os.path.expanduser('~/.config/noctalia/*.toml'))), os.path.expanduser('~/.local/state/noctalia/settings.toml')]:
        try:
            for m in re.finditer(r'(?m)^\s*font_family\s*=\s*"([^"\n{};]+)"', open(f).read()):
                FONT[0] = m[1]
        except OSError:
            pass


def rgb(h, al=1.0):
    h = h.lstrip('#')
    return (*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)), al)


def through():
    """How much of what is behind the window is still seen through a card, from 0 to 1."""
    return (1 - P['glass'] / 100) * (1 - P['cards'] / 100)


def glass_css():
    """Only the see-through part, on its own: it changes with every step of the slider. Words, icons and controls are always solid."""
    a, bg, card, fg = S.rgba, C['bg'], C['card'], C['fg']
    g, k = P['glass'] / 100, P['cards'] / 100
    blur = ' backdrop-filter: blur(24px);' if P['blur'] and g < 1 else ''      # GTK 4.22 and later tells the desktop itself where to blur
    return f'''window.gbs {{ background: {a(bg, g)};{blur} }}
.card {{ background: {a(card, k)}; }} .side.open {{ background: {a(card, k * .7)}; }} .side.open.over {{ background: {bg}; }}'''


def css():
    a, fg, bg, ac, on, card = S.rgba, C['fg'], C['bg'], C['accent'], C['on_accent'], C['card']
    dim = .80 if C['dark'] else .82                            # words under a setting: readable over a wallpaper too
    over = lambda c, k, under=card: mix(under, c, k)            # as see-through as it looks on a card, but solid
    text = f'''
window.gbs, window.gbs * {{ font-family: "{FONT[0]}", sans-serif; font-size: 15px; letter-spacing: 0; }}
window.gbs {{ color: {fg}; }}
window.gbs .ic {{ font-family: "{ICONFONT[0]}"; font-size: 20px; font-weight: 400; }}
window.gbs .ic.s {{ font-size: 17px; }} window.gbs .ic.l {{ font-size: 30px; }}
window.gbs .h1 {{ font-size: 24px; font-weight: 600; }} window.gbs .h2 {{ font-size: 16px; font-weight: 600; }}
window.gbs .big {{ font-size: 46px; font-weight: 500; }} window.gbs .mid {{ font-size: 20px; font-weight: 600; }}
.t {{ font-weight: 500; }} window.gbs .d {{ font-size: 13.5px; color: {over(fg, dim)}; }} .v {{ font-weight: 600; color: {ac}; }}
.good {{ color: {ac}; }} .warn {{ color: {'#ffcf70' if C['dark'] else '#8a5a00'}; }} .bad {{ color: {'#ff9b8f' if C['dark'] else '#b3261e'}; }}
.side {{ padding: 11px 10px; border-right: 1px solid transparent; transition: background 200ms ease; }}
.side.over {{ border-right-color: {a(fg, .12)}; box-shadow: 8px 0 30px rgba(0,0,0,.30); }}
.scrim {{ background: rgba(0,0,0,.38); }}
.gbs button {{ background: transparent; border: none; box-shadow: none; color: {fg}; min-height: 0; min-width: 0; outline: none; transition: background 160ms ease; }}
.gbs button.nav {{ padding: 0; border-radius: 14px; min-height: 46px; color: {over(fg, .86)}; }}
.gbs button.nav:hover, .gbs button.x:hover {{ background: {a(fg, .09)}; }}
.gbs button.nav.on {{ background: {ac}; color: {on}; font-weight: 600; }}
.gbs button.x {{ border-radius: 12px; min-width: 40px; min-height: 40px; padding: 0; }}
.card {{ border: 1px solid {a(fg, .09)}; border-radius: 18px; padding: 18px 20px; }}
.row {{ padding: 13px 8px; margin: 0 -8px; border-radius: 12px; transition: background 400ms ease; }}
.row.line {{ border-top: 1px solid {a(fg, .08)}; border-radius: 0; }} .card > .row:first-child {{ padding-top: 0; }}
.card > .row:last-child, .card > box:last-child > .row:last-child {{ padding-bottom: 0; }}
.card > .seg {{ margin-bottom: 14px; }} .card > .seg:last-child {{ margin-bottom: 0; }}
.flash {{ background: {a(ac, .22)}; }}
.gbs entry {{ background: {card}; color: {fg}; border: 1px solid {a(fg, .10)}; border-radius: 12px; min-height: 38px; padding: 0 12px; box-shadow: none; outline: none; }}
.gbs entry:focus-within {{ border-color: {ac}; }} .gbs entry > text > placeholder {{ color: {over(fg, .74)}; opacity: 1; }} .gbs entry > image {{ color: {over(fg, .8)}; }}
.seg {{ background: {mix(bg, card, .3)}; border: 1px solid {a(fg, .08)}; border-radius: 12px; padding: 3px; }}
.gbs .seg > button {{ border-radius: 9px; padding: 6px 10px; min-height: 24px; color: {over(fg, .86)}; font-weight: 500; }}
.gbs .seg > button:hover {{ background: {a(fg, .08)}; }} .gbs .seg > button.on {{ background: {ac}; color: {on}; font-weight: 600; }}
.gbs button.q, .gbs menubutton.q > button {{ background: {over(fg, .08)}; border: 1px solid {over(fg, .18)}; border-radius: 10px; padding: 5px 13px; min-height: 24px; }}
.gbs button.q:hover, .gbs menubutton.q > button:hover {{ background: {over(fg, .15)}; }} .gbs button.main {{ background: {ac}; color: {on}; font-weight: 600; }}
.gbs button.main:hover {{ background: {a(ac, .86)}; }}
.gbs button:focus-visible, .gbs switch:focus-visible, .gbs scale:focus-visible > trough {{ outline: 2px solid {a(ac, .75)}; outline-offset: 2px; }}
.gbs button:disabled, .gbs switch:disabled, .gbs scale:disabled {{ opacity: .45; }}
.gbs switch {{ background: {over(fg, .22)}; border: none; border-radius: 99px; min-width: 46px; min-height: 26px; padding: 0; outline: none; transition: background 180ms ease; }}
.gbs switch:checked {{ background: {ac}; }}
.gbs switch > slider {{ background: {fg}; border: none; box-shadow: none; border-radius: 99px; min-width: 20px; min-height: 20px; margin: 3px; }}
.gbs switch:checked > slider {{ background: {on}; }} .gbs switch > image {{ -gtk-icon-source: none; min-width: 0; min-height: 0; }}
.gbs scale {{ padding: 9px 0; }} .gbs scale > trough {{ background: transparent; border: none; box-shadow: none; min-height: 6px; outline: none; }}
.gbs scale > trough > highlight, .gbs scale > trough > fill {{ background: transparent; border: none; margin: 0; padding: 0; min-width: 0; min-height: 0; }}
.gbs scale > trough > slider {{ background: {ac}; border: 4px solid {card}; box-shadow: none; outline: none; min-width: 16px; min-height: 16px; margin: -9px; border-radius: 99px; }}
.toast {{ background: {bg}; border: 1px solid {a(fg, .16)}; border-radius: 14px; padding: 10px 16px; box-shadow: 0 8px 26px rgba(0,0,0,.35); }}
.gbs popover > contents {{ background: {bg}; color: {fg}; border: 1px solid {a(fg, .16)}; border-radius: 14px; padding: 12px; }} .gbs popover > arrow {{ background: {bg}; }}
.gbs spinbutton {{ background: {card}; border: 1px solid {a(fg, .12)}; border-radius: 10px; color: {fg}; box-shadow: none; outline: none; }}
.gbs scrolledwindow, .gbs viewport, .gbs stack {{ background: transparent; }}
.gbs scrollbar {{ background: transparent; border: none; }} .gbs scrollbar slider {{ background: {a(fg, .28)}; border: none; min-width: 5px; min-height: 34px; }}
tooltip.background {{ background: {bg}; color: {fg}; border: 1px solid {a(fg, .16)}; border-radius: 10px; }}
.gbs button.fold {{ padding: 12px 8px; margin: 0 -8px; border-radius: 12px; border-top: 1px solid {a(fg, .08)}; }} .gbs button.fold:hover {{ background: {a(fg, .06)}; }}
.gbs button.dot {{ min-width: 26px; min-height: 26px; padding: 0; border-radius: 99px; border: 2px solid transparent; }} .gbs button.dot.on {{ border-color: {fg}; }}
.gbs button.pick {{ padding: 7px 12px; border-radius: 9px; }} .gbs button.pick:hover {{ background: {a(fg, .09)}; }} .gbs button.pick.on {{ background: {ac}; color: {on}; }}
.gbs .toast button.q {{ margin-left: 6px; }}
'''
    if P['density'] == 'compact':
        for was, now in (('padding: 18px 20px', 'padding: 12px 16px'), ('.row {{ padding: 13px 8px', '.row {{ padding: 8px 8px'), ('min-height: 46px', 'min-height: 38px'), ('padding: 12px 8px', 'padding: 7px 8px'),
                         ('margin-bottom: 14px', 'margin-bottom: 8px'), ('.gbs scale {{ padding: 9px 0', '.gbs scale {{ padding: 5px 0'), ('padding: 6px 10px', 'padding: 4px 9px')):
            text = text.replace(was.replace('{{', '{'), now.replace('{{', '{'))
    if not animated():
        text = re.sub(r'transition: [^;]+;', '', text)
    return re.sub(r'font-size: ([\d.]+)px', lambda m: f'font-size: {float(m[1]) * P["text"] / 100:.1f}px', text)


class Look:
    """Follows the theme: gb6style watches the files of Noctalia, or of Plasma."""
    def __init__(self):
        load_icons()
        load_prefs()
        g = Gtk.Settings.get_default()
        self.motion = g.get_property('gtk-enable-animations')
        self.own = Gtk.CssProvider()
        self.pane, self.tick = Gtk.CssProvider(), 0
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.own, Gtk.STYLE_PROVIDER_PRIORITY_USER + 20)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.pane, Gtk.STYLE_PROVIDER_PRIORITY_USER + 21)
        self.theme = S.Theme(on_change=self.changed)

    def changed(self, c):
        SYSTEM.update(c)
        find_font()
        self.apply()

    def glass(self, **k):
        """While a slider moves: no more often than the screen can show it."""
        P.update(k)

        def put():
            self.tick = 0
            self.pane.load_from_string(glass_css())
        self.tick = self.tick or GLib.timeout_add(12, put)

    def apply(self):
        Gtk.Settings.get_default().set_property('gtk-enable-animations', self.motion and P['motion'])
        C.update(palette())
        self.own.load_from_string(css())
        self.pane.load_from_string(glass_css())
        for d in DRAWN:
            d.queue_draw()


# ---- small ones
def lab(text='', *cls, **k):
    l = Gtk.Label(label=text, xalign=k.pop('xalign', 0), wrap=k.pop('wrap', False), **k)
    l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    for x in cls:
        l.add_css_class(x)
    return l


def ic(name, *cls, **k):
    return lab(ICONS.get(name, ''), 'ic', *cls, xalign=.5, accessible_role=Gtk.AccessibleRole.PRESENTATION, **k)


def box(o, gap, *kids, cls='', **k):
    b = Gtk.Box(orientation=o, spacing=gap, **k)
    for x in kids:
        if x:
            b.append(x)
    for x in cls.split():
        b.add_css_class(x)
    return b


def name(w, text):
    """What a screen reader says."""
    w.update_property([Gtk.AccessibleProperty.LABEL], [text])
    return w


def btn(text, act, cls='q', icon=None):
    b = Gtk.Button(valign=CENTER, halign=START)
    b.set_child(box(H, 7, ic(icon, 's') if icon else None, Gtk.Label(label=text)) if text else ic(icon, 's'))
    for x in cls.split():
        b.add_css_class(x)
    b.connect('clicked', lambda *_: act())
    return b


def clear(b):
    """Empty a box. Widgets that place their children themselves have to let go of them first."""
    def loose(w):
        c = w.get_first_child()
        while c:
            n = c.get_next_sibling()
            loose(c)
            if isinstance(w, Holder):
                c.unparent()
            c = n
    while c := b.get_first_child():
        loose(c)
        b.remove(c)


def animated():
    s = Gtk.Settings.get_default()
    return s is None or s.get_property('gtk-enable-animations')


class Seg(Gtk.Box):
    """A few values side by side, one of them chosen."""
    def __init__(self, options, pick, grow=False):
        super().__init__(valign=CENTER, homogeneous=grow, hexpand=grow)
        self.add_css_class('seg')
        self.pick, self.grow, self.val, self.opts, self.b = pick, grow, None, None, {}
        self.fill(options)

    def fill(self, options):
        """[(value, words, icon or None)]"""
        if options == self.opts:
            return
        self.opts = options
        clear(self)
        self.b = {}
        for v, text, *icon in options:
            k = Gtk.Button(hexpand=self.grow)
            l = Gtk.Label(label=text, ellipsize=Pango.EllipsizeMode.END)
            pic = ic(icon[0], 's', visible=not TIGHT[0]) if icon and icon[0] else None
            if pic:
                EXTRA.append(pic)
            k.set_child(box(H, 7, pic, l, halign=CENTER))
            k.connect('clicked', lambda _, v=v: v != self.val and self.pick(v))
            self.b[v] = k
            self.append(k)
        self.show(self.val)

    def show(self, val):
        self.val = val
        for v, k in self.b.items():
            (k.add_css_class if v == val else k.remove_css_class)('on')
            k.update_state([Gtk.AccessibleState.PRESSED], [int(v == val)])


class Slide(Gtk.Overlay):
    """A slider that is filled from its zero, wherever the zero is, with a mark for the zero on the line itself.

    It moves only when its knob is dragged, or by keys. A press beside the knob does nothing: a stray touch must not change a setting.
    What moves it while the window does not have the keyboard (locked, behind another one) is put back."""
    NEAR = 14
    def __init__(self, lo, hi, moved, zero=None, words='', step=1, wait=350):
        super().__init__(hexpand=True, valign=CENTER)
        self.zero, self.moved, self.wait, self.timer, self.quiet = zero, moved, wait, 0, False
        self.s = Gtk.Scale.new_with_range(H, lo, hi, step)
        self.s.set_draw_value(False)
        name(self.s, words)
        SLIDES.append(self)
        self.d = Gtk.DrawingArea(content_height=32)
        self.d.set_draw_func(self.draw)
        DRAWN.append(self.d)
        self.kept, self.how = lo, 'keys'
        self.set_child(self.d)
        self.add_overlay(self.s)
        self.live = lambda v: None                              # called while it moves, before anything is written
        self.s.connect('value-changed', self.change)
        stop = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)     # scrolling the page must not change settings
        stop.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        stop.connect('scroll', self.pass_on)
        self.s.add_controller(stop)
        for c in list(self.s.observe_controllers()):            # GTK: hold the knob for a moment and it crawls ten times slower
            if isinstance(c, Gtk.GestureLongPress):
                self.s.remove_controller(c)
        press = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        press.connect('pressed', self.press)
        self.s.add_controller(press)
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', lambda *_: setattr(self, 'how', 'keys'))
        self.s.add_controller(keys)

    def press(self, g, n, x, y):
        a, b = self.s.get_slider_range()
        if a - self.NEAR <= x <= b + self.NEAR and g.get_current_button() in (0, 1):
            self.how = 'drag'
        else:
            g.set_state(Gtk.EventSequenceState.CLAIMED)

    def let_go(self):
        """The window has lost the keyboard: whatever was being dragged is over, and what was not written yet is not going to be."""
        for c in list(self.s.observe_controllers()):
            if isinstance(c, Gtk.Gesture):
                c.reset()
        if self.timer:
            self.back()

    def back(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.show(self.kept)

    def pass_on(self, ctl, dx, dy):
        sc = self.get_ancestor(Gtk.ScrolledWindow)
        if sc:
            a = sc.get_vadjustment()
            a.set_value(a.get_value() + dy * (60 if ctl.get_unit() == Gdk.ScrollUnit.WHEEL else 1))
        return True

    def change(self, s):
        win = self.get_root()
        if not self.quiet and s.get_value() != self.kept and not (win and win.is_active()):
            return self.back()
        self.d.queue_draw()
        self.live(s.get_value())
        if not self.quiet:
            if self.timer:
                GLib.source_remove(self.timer)
            self.timer = GLib.timeout_add(self.wait, self.done)

    def done(self):
        self.timer = 0
        self.moved(round(self.s.get_value()))
        return False

    def show(self, v):
        if not self.timer:                                      # not while a hand is on it
            self.quiet, self.kept = True, v
            self.s.set_value(v)
            self.d.queue_draw()
            self.live(v)
            self.quiet = False

    def draw(self, _, c, w, h):
        a = self.s.get_adjustment()
        lo, hi, m = a.get_lower(), a.get_upper(), 3
        x = lambda v: m + (w - 2 * m) * (v - lo) / (hi - lo)
        y, z = h / 2, lo if self.zero is None else self.zero
        c.set_line_cap(1)
        c.set_line_width(6)
        for f, t, col in ((lo, hi, rgb(mix(C['card'], C['fg'], .22))), (z, self.s.get_value(), rgb(C['accent']))):
            if f != t:
                c.set_source_rgba(*col)
                c.move_to(x(f), y)
                c.line_to(x(t), y)
                c.stroke()
        if self.zero is not None:
            c.set_source_rgba(*rgb(C['fg'], .95))
            c.set_line_width(2.5)
            c.move_to(x(z), y - 7)
            c.line_to(x(z), y + 7)
            c.stroke()


def painter(area, c):
    """text(words, x, y, font, alpha, side): side 0 from x, .5 around it, 1 up to it. Returns the width."""
    def text(s, x, y, font, al=1.0, side=0, col=None):
        l = area.create_pango_layout(s)
        l.set_font_description(Pango.FontDescription(sized(font)))
        tw, th = l.get_pixel_size()
        c.set_source_rgba(*rgb(col or mix(C['card'], C['fg'], al)))
        c.move_to(x - tw * side, y - th / 2)
        PangoCairo.show_layout(c, l)
        return tw
    return text


class Fold(Gtk.Box):
    """Settings that do nothing while their function is off: one line with an arrow. The arrow opens them to look at. Turning the
    function on opens them and takes the line away. cards: cards of the page that belong to it too."""
    def __init__(self, words, *kids, cards=()):
        super().__init__(orientation=V)
        self.on, self.cards, self.words, self.said = None, cards, words, lab(words, 'd', hexpand=True, wrap=True)
        self.arrow = ic('chevron-down', 's')
        self.b = Gtk.Button(child=box(H, 12, self.said, self.arrow))
        self.b.add_css_class('fold')
        name(self.b, words)
        self.b.connect('clicked', lambda *_: self.open(not self.r.get_reveal_child()))
        self.r = Gtk.Revealer(child=box(V, 0, *kids), transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=180)
        self.append(self.b)
        self.append(self.r)
        for c in cards:
            c.fold = self

    def show(self, on):
        if on != self.on:
            self.on = on
            self.b.set_visible(not on)
            self.open(on)

    def open(self, yes=True):
        self.r.set_reveal_child(yes)
        self.arrow.set_label(ICONS.get('chevron-up' if yes else 'chevron-down', ''))
        self.b.update_state([Gtk.AccessibleState.EXPANDED], [int(yes)])
        for c in self.cards:
            c.set_visible(yes)


# ---- layout
class Holder(Gtk.Widget):
    """A widget that places its children by itself."""
    def __init__(self, *kids, **k):
        super().__init__(**k)
        self.kids = kids
        for x in kids:
            x.set_parent(self)

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def put(self, w, x, y, wd, ht):
        r = Gdk.Rectangle()
        r.x, r.y, r.width, r.height = int(x), int(y), max(0, int(wd)), max(0, int(ht))
        w.size_allocate(r, -1)


class Clip(Holder):
    """Takes any width, the rest is cut off: the names in the side panel."""
    def __init__(self, kid):
        super().__init__(kid, hexpand=True, overflow=Gtk.Overflow.HIDDEN)

    def do_measure(self, o, size):
        mn, nat, *_ = self.kids[0].measure(o, -1)
        return (0, nat, -1, -1) if o == H else (mn, nat, -1, -1)

    def do_size_allocate(self, w, h, base):
        self.put(self.kids[0], 0, 0, max(w, self.kids[0].measure(H, -1)[1]), h)


class Fit(Holder):
    """Words on the left, the control on the right; below the words when there is no room."""
    GAP = 18

    def beside(self, w):
        return w <= 0 or w >= min(230, self.kids[0].measure(H, -1)[1]) + self.GAP + self.kids[1].measure(H, -1)[1]

    def do_measure(self, o, size):
        a, b = self.kids
        if o == H:
            return max(a.measure(H, -1)[0], b.measure(H, -1)[0]), a.measure(H, -1)[1] + self.GAP + b.measure(H, -1)[1], -1, -1
        if self.beside(size):
            bw = b.measure(H, -1)[1]
            n = max(a.measure(V, size - bw - self.GAP if size > 0 else -1)[1], b.measure(V, bw)[1])
        else:
            n = a.measure(V, size)[1] + 10 + b.measure(V, size)[1]
        return n, n, -1, -1

    def do_size_allocate(self, w, h, base):
        a, b = self.kids
        if self.beside(w):
            bw = b.measure(H, -1)[1]
            ah, bh = a.measure(V, w - bw - self.GAP)[1], b.measure(V, bw)[1]
            self.put(a, 0, (h - ah) / 2, w - bw - self.GAP, ah)
            self.put(b, w - bw, (h - bh) / 2, bw, bh)
        else:
            ah = a.measure(V, w)[1]
            self.put(a, 0, 0, w, ah)
            bw = w if isinstance(b, Seg) and len(b.b) > 1 else min(w, b.measure(H, -1)[1])
            self.put(b, 0, ah + 10, bw, h - ah - 10)


class Page(Holder):
    """Cards from top to bottom. A pair stands side by side when there is room, both of the same height."""
    GAP = 14

    def __init__(self, rows, most=0):
        self.rows, self.most = [r if isinstance(r, tuple) else (r,) for r in rows if r], most
        super().__init__(*[c for r in self.rows for c in r])

    def lines(self, w):
        """[(cards, width of each, height)]"""
        w = min(w, self.most or w)
        for r in self.rows:
            r = [c for c in r if c.get_visible()]
            if len(r) == 2 and w >= TWO:
                cw = (w - self.GAP) // 2
                yield r, cw, max(c.measure(V, cw)[1] for c in r)
            else:
                for c in r:
                    yield [c], w, c.measure(V, w)[1]

    def do_measure(self, o, size):
        if o == H:
            return max(c.measure(H, -1)[0] for c in self.kids), 1000, -1, -1
        n = sum(h + self.GAP for *_, h in self.lines(size if size > 0 else 1000)) - self.GAP
        return n, n, -1, -1

    def do_size_allocate(self, w, h, base):
        y = 0
        for cards, cw, ch in self.lines(w):
            for i, c in enumerate(cards):
                self.put(c, i * (cw + self.GAP), y, cw, ch)
            y += ch + self.GAP


class Root(Holder):
    """The side panel and the page. In a wide window the page moves over when the panel opens, in a narrow one the panel lies on top."""
    MS = 220

    def __init__(self, page, scrim, side, opened, changed):
        super().__init__(page, scrim, side)
        self.page, self.scrim, self.side, self.changed = page, scrim, side, changed
        self.keep, self.over, self.narrow = opened, False, None       # keep: what is remembered; over: open on top, not remembered
        self.at, self.tick = float(opened), 0

    def is_open(self):
        return self.over if self.narrow else self.keep

    def toggle(self, to=None):
        to = not self.is_open() if to is None else to
        if to == self.is_open():
            return
        if self.narrow:
            self.over = to
        else:
            self.keep = to
        self.go()

    def go(self):
        self.changed(self)
        end = float(self.is_open())
        if self.tick:
            self.remove_tick_callback(self.tick)
            self.tick = 0
        if not animated() or not self.get_mapped():
            self.at = end
            return self.queue_allocate()
        start, t0 = self.at, []

        def step(_, clock):
            t0 or t0.append(clock.get_frame_time())
            x = min(1, (clock.get_frame_time() - t0[0]) / 1000 / self.MS)
            self.at = start + (end - start) * (1 - (1 - x) ** 3)
            self.queue_allocate()
            if x < 1:
                return True
            self.tick = 0
            return False
        self.tick = self.add_tick_callback(step)

    def fits(self, narrow):
        """The window became narrow or wide."""
        self.over = False
        if self.tick:
            self.remove_tick_callback(self.tick)
            self.tick = 0
        self.at = float(self.is_open())
        self.changed(self)
        self.queue_allocate()
        return False

    def do_measure(self, o, size):
        a, b = self.page.measure(o, max(1, size - RAIL) if o == V and size > 0 else -1), self.side.measure(o, -1)
        return (a[0] + RAIL, a[1] + RAIL, -1, -1) if o == H else (max(a[0], b[0]), max(a[1], b[1]), -1, -1)

    def do_size_allocate(self, w, h, base):
        if (w < NARROW) != self.narrow:
            self.narrow = w < NARROW
            self.at = float(self.is_open())
            GLib.idle_add(self.fits, self.narrow)
        s = round(RAIL + (SIDE * max(1, P['text'] / 100) - RAIL) * self.at)
        x = RAIL if self.narrow else s
        self.put(self.page, x, 0, w - x, h)
        if (w < 1060) != TIGHT[0]:
            TIGHT[0] = w < 1060
            GLib.idle_add(lambda: [i.set_visible(not TIGHT[0]) for i in EXTRA] and False)
        show = self.narrow and self.at > .01
        self.scrim.set_child_visible(bool(show))
        if show:
            self.scrim.set_opacity(self.at)
            self.put(self.scrim, 0, 0, w, h)
        self.put(self.side, 0, 0, s, h)
