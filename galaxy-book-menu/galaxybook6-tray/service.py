"""Settings of the Galaxy Book menu on the session bus: org.galaxybook6.Tray, /org/galaxybook6/Settings.

The Galaxy Book window and the Power tab of Noctalia have no settings of their own: they ask here and change them here,
the same way the menu does. The menu is the only place that writes.

Get(keys)      the values; without keys everything except what costs time and has to be named (ASK below)
Set(key, v)    answers when the value is written and read back, otherwise with an error that says why
Changed(v)     what has changed, whoever did it: this menu, a Fn key, another program
"""
import glob, json, os, subprocess, sys, threading, time
from gi.repository import Gio, GLib

T = sys.modules['__main__']                   # galaxybook6-tray itself
tr, run, read, V = T.tr, T.run, T.read, GLib.Variant
LIMIT = next(iter(sorted(glob.glob('/sys/class/power_supply/BAT*/charge_control_end_threshold'))), '/nonexistent')
STATE = os.path.join(GLib.get_user_state_dir(), 'galaxybook6-tray')
ERROR = 'org.galaxybook6.Settings.Error'
PROFILES = {'quiet': 'power-saver', 'balanced': 'balanced', 'performance': 'performance'}
EDGES = {'kbd-dark': 'kbd_dark', 'kbd-light': 'kbd_light', 'kbd-m-dark': 'kbd_m_dark', 'kbd-m-lamp': 'kbd_m_lamp', 'kbd-m-light': 'kbd_m_light'}
POWER_KEYS = ('lock', 'sleep', 'nothing')

# What "standard" means, page by page. The camera, the microphone, USB charging and turning on with the lid stay as they are:
# the first two are about privacy, the other two belong to the firmware and ask for a password.
DEFAULTS = {
    'display': {'bright-auto': True, 'bright-shift': 0, 'refresh-rate': 'max', 'vrr': 0, 'vrr-monitors': 'built-in'},
    'keyboard': {'kbd-auto': True, 'kbd-mode': 'two', 'kbd-off': 10, 'kbd-levels': [3, 2, 0], 'kbd-m-levels': [3, 2, 1, 0],
                 'kbd-dark': 2, 'kbd-light': 20, 'kbd-m-dark': 2, 'kbd-m-lamp': 5, 'kbd-m-light': 20},
    'power': {'profile': 'balanced', 'charge-limit': 100},
    'sleep': {'power-key': 'lock', 'awake': -1, 'awake-screen-off': False, 'awake-lid': False},
    'mouse': {'touchpad': True, 'autoscroll': True, 'autoscroll-speed': 'normal', 'autoscroll-mode': 'hold', 'autoscroll-cursor': True},
    'camera': {'virtual-camera': True},
}
EDGE_SETS = (('kbd-dark', 'kbd-light'), ('kbd-m-dark', 'kbd-m-lamp', 'kbd-m-light'))
CLICKS = {'tray-left': ('tray_left', ('menu', 'window')), 'tray-right': ('tray_right', ('sections', 'menu'))}
# Who changes these when it is none of the programs that use this service
SOURCE = {'bright-shift': 'brightness', 'kbd-levels': 'fn', 'kbd-m-levels': 'fn', 'kbd-level': 'fn', 'mic': 'fn', 'camera': 'fn', 'touchpad': 'fn', 'awake': 'timer'}


SCREEN = ('refresh-rate', 'vrr', 'vrr-monitors')


class Settings:
    PATH, IFACE = '/org/galaxybook6/Settings', 'org.galaxybook6.Settings'
    XML = '''<node><interface name="org.galaxybook6.Settings">
     <method name="Get"><arg name="keys" type="as" direction="in"/><arg name="values" type="a{sv}" direction="out"/></method>
     <method name="Set"><arg name="key" type="s" direction="in"/><arg name="value" type="v" direction="in"/></method>
     <signal name="Changed"><arg name="values" type="a{sv}"/></signal></interface></node>'''

    def __init__(self, bus):
        """Before the name org.galaxybook6.Tray is taken: a program that has started us by a call is already waiting."""
        self.bus, self.app, self.sent, self.by, self.clicked, self.born, self.own_speed = bus, None, {}, {}, -99, time.monotonic(), None
        bus.register_object(self.PATH, Gio.DBusNodeInfo.new_for_xml(self.XML).interfaces[0], self.method, None, None)

    def start(self, app):
        self.app, self.log, self.sleep = app, Log(), SleepCheck(app)
        self.set = {
            'bright-auto': ('b', self.set_bright), 'bright-shift': ('i', self.set_shift), 'bright-shift-by': ('(is)', self.set_shift_by),
            'kbd-level': ('i', self.set_kbd_level), 'many': ('a{sv}', self.set_many),
            **{k: ('s', lambda v, d, k=k: self.set_click(k, v, d)) for k in CLICKS},
            'refresh-rate': ('i', self.set_rate), 'vrr': ('i', self.set_vrr), 'vrr-monitors': ('as', self.set_vrr_monitors),
            'kbd-auto': ('b', self.set_kbd), 'kbd-mode': ('s', self.set_kbd_mode), 'kbd-off': ('i', self.set_kbd_off),
            'kbd-levels': ('ai', lambda v, d: self.set_levels('kbd_levels', 3, v, d)),
            'kbd-m-levels': ('ai', lambda v, d: self.set_levels('kbd_m_levels', 4, v, d)),
            **{k: ('i', lambda v, d, k=k: self.set_edge(k, v, d)) for k in EDGES},
            'profile': ('s', self.set_profile), 'charge-limit': ('i', self.set_limit),
            'usb-charging': ('b', lambda v, d: self.firmware('usb-charging', 'usb_charging', v, d)),
            'lid-power-on': ('b', lambda v, d: self.firmware('lid-power-on', 'power_on_lid_open', v, d)),
            'power-key': ('s', self.set_power_key),
            **{k: ('b', lambda v, d, w=w: self.fnkey(w, v, d)) for k, w in (('mic', 'mic'), ('camera', 'cam'), ('touchpad', 'touchpad'))},
            'virtual-camera': ('b', lambda v, d: self.unit(T.VCAM, v, d)), 'autoscroll': ('b', lambda v, d: self.unit(T.ASCROLL, v, d)),
            'autoscroll-speed': ('s', self.set_as_speed), 'autoscroll-mode': ('s', self.set_as_mode),
            'autoscroll-cursor': ('b', lambda v, d: self.toml({'cursor_arrow': v}, d)),
            'awake': ('i', self.set_awake), 'awake-screen-off': ('b', lambda v, d: self.awake_opt('awake_screen_off', v, d)),
            'awake-lid': ('b', lambda v, d: self.awake_opt('awake_lid', v, d)),
            'reset': ('s', self.reset), 'check': ('b', lambda v, d: self.sleep.run('now', lambda: d(None))),
        }
        self.ask = {'light': self.light, 'brightness': self.brightness, 'curve': self.curve, 'rtx': self.rtx, 'sleep': self.sleeping,
                    'check': self.sleep.value, 'log': self.log.value, 'defaults': self.defaults}
        self.extra = getattr(app, 'extra', None)              # values and setters of your own, see extra() there
        if self.extra:
            self.set.update(self.extra(self)[1])
        self.watch = Gio.File.new_for_path(LIMIT).monitor_file(Gio.FileMonitorFlags.NONE, None)     # written by another program
        self.watch.connect('changed', lambda *a: app.changed())

    # ---- values
    def values(self):
        """Everything the menu has read for itself (App.build). A key is missing when this laptop does not have the thing."""
        a, c, s, k, f = self.app, self.app.conf, self.app.screen, self.app.kbd, self.app.facts
        aw = a.awake
        v = {
            'light-sensor': V('b', a.light.have), 'bright-auto': V('b', c['bright_auto'] and a.light.have) if a.bright.dir else None,
            'bright-shift': V('i', c['bright_shift']) if a.bright.dir else None,
            'refresh-rate': s.hz and V('i', s.hz), 'refresh-rates': V('ai', s.rates) if s.hz else None,
            'vrr': None if s.vrr is None else V('i', s.vrr), 'desktop': V('s', s.kind or ''),
            'vrr-monitors': V('as', [n for n, _ in s.ext if self.vrr_on(n)]) if s.kind == 'hypr' else None,
            'screens': V('aa{sv}', [{'name': V('s', m['name']), 'built-in': V('b', m['inner']), 'width': V('i', m['w']), 'height': V('i', m['h']),
                                     'rate': V('i', m['hz']), 'rates': V('ai', m['rates']), 'vrr': V('b', m['vrr']),
                                     'vrr-from': V('i', m['span'][0]), 'vrr-to': V('i', m['span'][1])} for m in s.all]),
            'kbd-auto': V('b', c['kbd_auto'] and a.light.have), 'kbd-mode': V('s', c['kbd_mode']), 'kbd-off': V('i', int(c['kbd_off'])),
            'kbd-level': V('i', k.now) if k.hand() and k.find() and k.now is not None else None,
            **{n: V('s', c[key]) for n, (key, _) in CLICKS.items()},
            'kbd-levels': V('ai', c['kbd_levels']), 'kbd-m-levels': V('ai', c['kbd_m_levels']),
            'kbd-zone': V('s', '' if k.zone is None or not c['kbd_auto'] else k.mode()[2][k.zone]),
            **{n: V('i', int(c[key])) for n, key in EDGES.items()},
            'profile': f['mode'] and V('s', PROFILES[f['mode']]), 'charge-limit': self.limit(), 'charge-limits': self.limit() and V('ai', T.LIMITS),
            'usb-charging': None if f['usb'] is None else V('b', f['usb'] == '1'), 'lid-power-on': None if f['lid'] is None else V('b', f['lid'] == '1'),
            'power-key': V('s', c['power_key']) if s.kind == 'hypr' else None,
            'mic': None if f['mic'] is None or not f['fnkeys'] else V('b', f['mic']), 'camera': V('b', f['camera']) if f['fnkeys'] else None,
            'touchpad': None if f['touchpad'] is None or not f['fnkeys'] else V('b', f['touchpad']),
            'virtual-camera': None if f['vcam'] is None else V('b', f['vcam'] == 'enabled'),
            'awake': V('i', -1 if not aw.active() else aw.minutes), 'awake-until': V('x', int(aw.until or 0)),
            'awake-screen-off': V('b', c['awake_screen_off']), 'awake-lid': V('b', c['awake_lid']),
        }
        if f['autoscroll'] is not None:
            v.update({'autoscroll': V('b', f['autoscroll']), 'autoscroll-speed': V('s', f['as_speed']),
                      'autoscroll-mode': V('s', 'click' if f['as_mode'] == 'toggle_progressive' else 'hold'),
                      'autoscroll-cursor': V('b', T.toml_get(T.ASET, 'cursor_arrow') != 'false') if s.kind == 'hypr' else None})
        if self.extra:
            v.update(self.extra(self)[0])
        return {n: x for n, x in v.items() if x is not None}

    def limit(self):
        n = read(LIMIT) or ''
        return V('i', int(n)) if n.isdigit() else None

    def vrr_on(self, name):
        on, s = self.app.conf['vrr_monitors'], self.app.screen
        return name in on or 'laptop' in on and any(m['name'] == name and m['inner'] for m in s.all)

    def light(self):
        l = self.app.light
        return V('d', l.lux) if l.users and l.lux is not None else None

    def brightness(self):
        try:
            return V('i', round(self.app.bright.get())) if self.app.bright.dir else None
        except (TypeError, ValueError):
            return None

    def curve(self):
        return V('a(dd)', [(x, float(self.app.bright.curve(x))) for x in [10 ** (i / 20) - 1 for i in range(81)]])

    def rtx(self):
        r = T.rtx()
        return r and V('a{sv}', {'state': V('s', r['state']), 'active': V('d', r['on']), 'total': V('d', r['total']),
                                 'use': V('as', r['use']), 'open': V('as', r['idle'])})

    def sleeping(self):
        if self.app.screen.kind != 'hypr':
            return None
        block, steps, claude = T.sleep_blockers(self.app.sys, self.app.ses)
        return V('a{sv}', {'blockers': V('a(ss)', block), 'steps': V('a(si)', steps or []), 'known': V('b', steps is not None), 'ignored': V('b', claude)})

    def tell(self):
        """After App.build(): send what has changed since the last time, and note who did it."""
        now = self.values()
        diff = {k: v for k, v in now.items() if k not in self.sent or not v.equal(self.sent[k])}
        for k, v in diff.items():
            # in the first seconds the values are still being found out
            if k in self.set and k in self.sent and (k in self.by or time.monotonic() - self.born > 6):
                self.log.add(k, self.sent[k].unpack(), v.unpack(), self.who(k))
        self.sent = now
        if diff:
            self.bus.emit_signal(None, self.PATH, self.IFACE, 'Changed', V('(a{sv})', (diff,)))

    def who(self, key):
        if key in self.by:
            return self.by[key]
        return 'menu' if time.monotonic() - self.clicked < 4 else SOURCE.get(key, 'other')

    # ---- changes. done(None) or done('what went wrong')
    def change(self, key, val, who, done):
        def end(err):
            GLib.timeout_add(3000, lambda: self.by.pop(key, None) and False)
            self.app.changed()
            done(err)
        self.by[key] = who
        self.set[key][1](val, end)

    def choose(self, key, val):
        """A choice in the menu: an error is shown as a notification."""
        self.change(key, val, 'menu', lambda err: err and self.app.error(tr('Failed: ', 'Не получилось: ') + err))

    def save(self, done, **kw):
        self.app.save(**kw)
        done(None)

    def is_(self, what, ok, done, *a):
        """Only the listed values."""
        return True if ok else done(tr('this value is not possible: ', 'такое значение нельзя: ') + str(what))

    def set_bright(self, on, done):
        if not self.app.light.have:
            return done(tr('light sensor not found', 'датчик освещённости не найден'))
        if on != self.app.conf['bright_auto']:
            self.app.do_bright()
        done(None)

    def set_shift(self, n, done, how=''):
        """The correction belongs to the person: around sleep and with the lid closed a program may not touch it. It has
        happened that a touch right after waking up landed on the line of the slider and moved it."""
        who = self.by.get('bright-shift')
        if self.is_(n, -100 <= n <= 100, done):
            if who != 'menu' and self.app.bright.calm():
                self.app.bright.note(f'correction stays {self.app.conf["bright_shift"]:+d}%, refused {n:+d}% from {who or "?"} {how}: sleep, lid or just woke up')
                return done(tr('just woke up, try again in a few seconds', 'только что проснулся, повтори через пару секунд'))
            self.app.bright.retune(n, 'Galaxy Book settings' + (how and f' ({how})'))
            done(None)

    def set_shift_by(self, v, done):
        self.by['bright-shift'] = self.by.get('bright-shift-by')
        GLib.timeout_add(3000, lambda: self.by.pop('bright-shift', None) and False)
        self.set_shift(v[0], done, ''.join(c for c in v[1] if c.isalnum() or c in ' -')[:20])

    def set_kbd_level(self, n, done):
        k = self.app.kbd
        if not k.hand():
            return done(tr('the automatic backlight is on', 'включена автоподсветка'))
        if not k.find():
            return done(tr('keyboard backlight not found', 'подсветка клавиатуры не найдена'))
        if self.is_(n, 0 <= n <= 3, done):
            k.choose(n)
            GLib.timeout_add(250, lambda: done(None if self.level_now() in (None, n) else tr('the keyboard did not accept it', 'клавиатура это не приняла')) and False)

    def level_now(self):
        k = self.app.kbd
        return self.app.sys.call(k.UP[0], k.kbd, 'org.freedesktop.UPower.KbdBacklight', 'GetBrightness')

    def set_click(self, key, v, done):
        name, may = CLICKS[key]
        if self.is_(v, v in may, done):
            self.app.save(**{name: v})
            self.app.set_icon()
            done(None)

    def set_many(self, values, done):
        """Several settings at once: going back to standard, and undoing that. What fails is named, the rest is done."""
        who, bad, todo = self.by.get('many', 'settings'), [], []
        for k, v in values.items():
            sig = self.set.get(k, (None,))[0]
            if k in ('many', 'reset', 'check') or not sig:
                return done(tr('unknown setting: ', 'нет такой настройки: ') + k)
            todo.append((k, v))
        for keys in EDGE_SETS:                                  # one may not pass its neighbour: all of them in one step
            new = {k: v for k, v in todo if k in keys}
            all_ = [new.get(k, self.app.conf[EDGES[k]]) for k in keys]
            if new and all(isinstance(n, int) and n >= 1 for n in all_) and all_ == sorted(set(all_)):
                self.by.update(dict.fromkeys(new, who))
                GLib.timeout_add(3000, lambda new=new: [self.by.pop(k, None) for k in new] and False)
                self.app.save(**{EDGES[k]: n for k, n in new.items()})
                self.app.kbd.retune()
                todo = [x for x in todo if x[0] not in keys]
        last = ('kbd-level', 'awake')                           # these ask how the others are now
        todo.sort(key=lambda kv: kv[0] in last)

        def step(err=None, key=None):
            if err:
                bad.append(f'{key}: {err}')
            if not todo:
                return done('; '.join(bad) or None)
            k, v = todo.pop(0)
            try:
                V(self.set[k][0], v)
            except (TypeError, OverflowError):
                return step(tr('wrong type of value', 'значение не того вида'), k)
            self.change(k, v, who, lambda err: step(err, k))
        step()

    def set_rate(self, hz, done):
        s = self.app.screen
        if self.is_(f'{hz} Hz', hz in s.rates, done):
            self.app.screen_set(s.set_hz, hz, 'hz', lambda err: done(err or (s.hz not in (None, hz) and tr(
                f'the screen stayed at {s.hz} Hz', f'экран остался на {s.hz} Гц') or None)))

    def set_vrr(self, n, done):
        if self.is_(n, n in (0, 1, 2) and self.app.screen.vrr is not None, done):
            self.app.screen_set(self.app.screen.set_vrr, n, 'vrr', done)

    def set_vrr_monitors(self, names, done):
        s, known = self.app.screen, [n for n, _ in self.app.screen.ext]
        if self.is_(', '.join(names), s.kind == 'hypr' and set(names) <= set(known), done):
            away = [n for n in self.app.conf['vrr_monitors'] if n not in known and n != 'laptop']     # not connected now: keep
            self.app.save(vrr_monitors=[*names, *away])
            self.app.screen_set(lambda n, end: s.hypr_vrr(end), None, None, done)

    def set_kbd(self, on, done):
        if not self.app.light.have:
            return done(tr('light sensor not found', 'датчик освещённости не найден'))
        if on != self.app.conf['kbd_auto']:
            self.app.do_kbd()
        done(None)

    def set_kbd_mode(self, m, done):
        if self.is_(m, m in ('two', 'match'), done):
            self.app.save(kbd_mode=m)
            self.app.kbd.retune()
            done(None)

    def set_kbd_off(self, n, done):
        if self.is_(n, 0 <= n <= 3600, done):
            self.app.do_kbd_off(n)
            done(None)

    def set_levels(self, name, size, v, done):
        if self.is_(v, len(v) == size and all(0 <= n <= 3 for n in v), done):
            self.app.save(**{name: list(v)})
            self.app.kbd.touch()
            done(None)

    def set_edge(self, key, n, done):
        """The thresholds of one mode go up: one may not pass its neighbour."""
        own = next(m[0] for m in self.app.kbd.MODES.values() if EDGES[key] in m[0])
        new = [n if e == EDGES[key] else self.app.conf[e] for e in own]
        if self.is_(f'{n} lx', n >= 1 and new == sorted(set(new)), done):
            self.app.save(**{EDGES[key]: n})
            self.app.kbd.retune()
            done(None)

    def set_profile(self, p, done):
        m = next((k for k, v in PROFILES.items() if v == p), None)
        if self.is_(p, m, done):
            pr = self.app.profile
            pr.set(m, quiet=True)
            GLib.timeout_add(1500, lambda: (done(None if pr.active() == m else tr('the power profile did not change', 'профиль питания не сменился')), False)[1])

    def set_limit(self, n, done):
        def written(ok, out, err):
            now = read(LIMIT)
            if ok and now != str(n):
                ok, err = False, tr(f'the laptop kept the limit at {now}%', f'ноутбук оставил лимит {now}%')
            done(None if ok else err.strip() or tr('the limit was not changed', 'лимит не изменён'))
        if n not in T.LIMITS:
            return done(tr(f'{n}% is not possible, only ', f'{n}% нельзя, только ') + ', '.join(map(str, T.LIMITS)))
        run(['pkexec', T.HELPER, 'charge-limit', str(n)], written)

    def firmware(self, cmd, attr, on, done):
        want = str(int(on))

        def written(ok, out, err):
            if ok and read(T.FW + attr + '/current_value') != want:
                ok, err = False, tr('the laptop did not accept it', 'ноутбук это не принял')
            done(None if ok else err.strip() or tr('not changed', 'не изменено'))
        run(['pkexec', T.HELPER, cmd, want], written)

    def set_power_key(self, k, done):
        if self.is_(k, k in POWER_KEYS, done):
            self.save(done, power_key=k)

    def fnkey(self, what, on, done):
        run([T.FNKEY, what, 'on' if on else 'off'], lambda ok, out, err: done(None if ok else err.strip()[:200] or tr('could not switch it', 'не удалось переключить')))

    def unit(self, name, on, done):
        run(['systemctl', '--user', 'enable' if on else 'disable', '--now', name], lambda ok, out, err: done(None if ok else err.strip()[:200] or name))

    def toml(self, values, done):
        done(None if T.toml_set(T.ASET, values) else tr('missing ', 'нет ') + T.ASET)

    def set_as_speed(self, k, done):
        if k == 'custom' and self.own_speed:                    # undoing a reset: the values of one's own from the file
            return self.toml(self.own_speed, done)
        if self.is_(k, k in T.SPEEDS, done):
            if self.app.facts['as_speed'] == 'custom':
                now = {n: T.toml_get(T.ASET, n) for n in T.SPEEDS[k]}
                self.own_speed = {n: float(x) for n, x in now.items() if x} if all(now.values()) else None
            self.toml(T.SPEEDS[k], done)

    def set_as_mode(self, m, done):
        if self.is_(m, m in ('hold', 'click'), done):
            self.toml({'mode': 'toggle_progressive' if m == 'click' else 'hold_progressive'}, done)

    def set_awake(self, m, done):
        if self.is_(m, -1 <= m <= 10080, done):
            self.app.awake.start(m, quiet=True) if m >= 0 else self.app.awake.stop()
            done(None if self.app.awake.active() == (m >= 0) else tr('the battery is too low', 'слишком низкий заряд'))

    def awake_opt(self, key, on, done):
        if on != self.app.conf[key]:
            self.app.do_awake_opt(key)
        done(None)

    # ---- back to standard
    def standard(self, page):
        """{key: value} that would change on this page."""
        now, out = {k: v.unpack() for k, v in self.values().items()}, {}
        for k, v in DEFAULTS[page].items():
            if v == 'max':
                v = max(now.get('refresh-rates') or [0])
            elif v == 'built-in':
                v = [m['name'] for m in self.app.screen.all if m['inner'] and m['vrr']]
            if k in now and now[k] != v:
                out[k] = v
        return out

    def defaults(self):
        return V('a{sa{sv}}', {p: {k: V(self.set[k][0], v) for k, v in self.standard(p).items()} for p in DEFAULTS})

    def reset(self, page, done):
        if not self.is_(page, page in DEFAULTS, done):
            return
        values = self.standard(page)
        values.pop('charge-limit', None)                        # never silently: the window asks about it separately
        self.by['many'] = self.by.get('reset', 'settings')
        self.set_many(values, lambda err: (self.by.pop('many', None), done(err)))

    # ---- D-Bus
    def caller(self, sender):
        """'panel' is Super+X in Noctalia, 'settings' the Galaxy Book window."""
        pid = self.app.ses.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'GetConnectionUnixProcessID', V('(s)', (sender,)))
        cmd = read(f'/proc/{pid}/cmdline') or ''
        return 'panel' if read(f'/proc/{pid}/comm') == 'noctalia' else 'settings' if 'galaxybook6-settings' in cmd else 'other'

    def method(self, conn, sender, path, iface, name, args, inv):
        try:
            if name == 'Get':
                return inv.return_value(V('(a{sv})', (self.answer(args.unpack()[0]),)))
            key, val = args.get_child_value(0).get_string(), args.get_child_value(1).get_variant()
            sig, act = self.set.get(key, (None, None))
            if not sig or val.get_type_string() != sig:
                return inv.return_dbus_error(ERROR, (tr('wrong type of value: ', 'значение не того вида: ') if sig else
                                                     tr('unknown setting: ', 'нет такой настройки: ')) + key)
            if key in SCREEN and self.app.screen.kind and not self.app.screen.all and time.monotonic() - self.born < 3:
                GLib.timeout_add(150, lambda: self.method(conn, sender, path, iface, name, args, inv) and False)    # just started by this very call
                return
            self.change(key, val.unpack(), self.caller(sender), lambda err: inv.return_dbus_error(ERROR, err) if err else inv.return_value(None))
        except Exception as e:                     # one bad call must not take the menu down
            print(f'{name}: {e!r}', file=sys.stderr)
            inv.return_dbus_error(ERROR, repr(e))

    def answer(self, keys):
        out = {k: v for k in keys if k in self.ask for v in [self.ask[k]()] if v is not None}
        plain = set(keys) - set(self.ask)
        if plain == {'charge-limit', 'charge-limits'} or plain == {'charge-limit'}:       # no need to look at anything else
            out.update({k: v for k, v in (('charge-limit', self.limit()), ('charge-limits', self.limit() and V('ai', T.LIMITS))) if k in plain and v})
        elif plain or not keys:
            self.app.fresh()
            out.update({k: v for k, v in self.values().items() if not keys or k in plain})
        return out


class Log:
    """The last changes: [when, key, was, is, who]. One slide of the brightness keys is one line."""
    FILE, KEEP = os.path.join(STATE, 'changes.json'), 200

    def __init__(self):
        self.timer = 0
        try:
            self.list = [x for x in json.loads(read(self.FILE) or '[]') if len(x) == 5][-self.KEEP:]
        except (ValueError, TypeError):
            self.list = []

    def add(self, key, was, now, who):
        last = self.list[-1] if self.list else None
        if last and last[1] == key and last[4] == who and time.time() - last[0] < 15:
            was = last[2]
            self.list.pop()
        if was != now:
            self.list.append([int(time.time()), key, was, now, who])
        del self.list[:-self.KEEP]
        self.timer = self.timer or GLib.timeout_add(1000, self.write)

    def write(self):
        self.timer = 0
        try:
            os.makedirs(STATE, exist_ok=True)
            with open(self.FILE + '.tmp', 'w') as f:
                json.dump(self.list, f, ensure_ascii=False)
            os.replace(self.FILE + '.tmp', self.FILE)
        except OSError:
            pass
        return False

    def value(self):
        return V('a(xssss)', [(t, k, json.dumps(a), json.dumps(b), w) for t, k, a, b, w in reversed(self.list)])


class SleepCheck:
    """Is everything back after sleep? Looks 20 s after waking up and changes nothing. The result stays until the next sleep."""
    FILE, WAIT = os.path.join(STATE, 'sleep-check.json'), 20000
    FINGER = ('1c7a', '27c6', '04f3', '06cb', '138a')          # makers of fingerprint readers

    def __init__(self, app):
        self.app, self.before, self.busy, self.waiting = app, None, False, []
        try:
            self.last = json.loads(read(self.FILE) or 'null')
        except ValueError:
            self.last = None
        app.sys.on('org.freedesktop.login1', 'org.freedesktop.login1.Manager', 'PrepareForSleep', '/org/freedesktop/login1', lambda a: self.edge(a[0]))

    def battery(self):
        n = read(os.path.dirname(LIMIT) + '/capacity') or ''
        return int(n) if n.isdigit() else -1

    def finger(self):
        return any(read(d) in self.FINGER for d in glob.glob('/sys/bus/usb/devices/*/idVendor'))

    def edge(self, down):
        if down:
            f = self.app.facts or {}
            self.before = {'at': time.time(), 'battery': self.battery(), 'touchpad': T.touchpad(), 'finger': self.finger(),
                           'mic': f.get('mic'), 'camera': f.get('camera')}
        else:
            woke, charge = time.time(), self.battery()
            GLib.timeout_add(self.WAIT, lambda: (self.run('sleep', lambda: None, woke, charge), False)[1])

    def run(self, why, done, woke=0, charge=-1):
        self.waiting.append(done)
        if self.busy:
            return
        self.busy = True
        a, b = self.app, self.before if why == 'sleep' else None
        auto = {'bright': a.bright.on, 'able': a.bright.able(), 'light': a.light.have, 'lux': a.light.lux, 'kbd': a.kbd.claimed and a.kbd.zone is not None,
                'aim': a.bright.target() if a.bright.on and a.light.lux is not None else None, 'level': a.kbd.now, 'desk': a.screen.kind,
                'mic': b and b['mic'], 'vcam': (a.facts or {}).get('vcam') == 'enabled'}

        def work():
            try:
                rows = self.look(auto, b)
            except Exception as e:
                rows = [('check', 'bad', repr(e))]
            GLib.idle_add(finish, rows)

        def finish(rows):
            self.busy = False
            self.last = {'at': int(time.time()), 'why': why, 'rows': rows}
            if b and woke:
                self.last['sleep'] = [int(b['at']), int(woke), b['battery'], charge]
            elif why != 'sleep' and self.before is None:
                self.last.pop('sleep', None)
            try:
                os.makedirs(STATE, exist_ok=True)
                with open(self.FILE, 'w') as f:
                    json.dump(self.last, f, ensure_ascii=False)
            except OSError:
                pass
            for d in self.waiting:
                d()
            self.waiting = []
            self.app.changed()
            return False
        threading.Thread(target=work, daemon=True).start()

    def look(self, auto, b):
        """[(what, ok | note | bad, words)]"""
        def sh(*argv, t=5):
            try:
                p = subprocess.run(argv, capture_output=True, text=True, timeout=t)
                return p.stdout.strip() if p.returncode == 0 else None
            except (OSError, subprocess.TimeoutExpired):
                return None
        out, add = [], lambda k, st, text: out.append((k, st, text))
        a = self.app
        # brightness and light
        if a.bright.dir:
            now = round(a.bright.get())
            far = auto['bright'] and auto['able'] and auto['aim'] is not None and abs(now - auto['aim']) > 15
            add('brightness', 'bad' if now < 1 else 'note' if far else 'ok', f'{now}%' + (tr(f', automatic brightness wants {auto["aim"]:.0f}%',
                f', автояркость хочет {auto["aim"]:.0f}%') if far else ''))
        lux = a.sys.get(*T.Light.SP, 'LightLevel') if auto['light'] else None
        add('light', 'ok' if auto['light'] else 'bad', (tr('works', 'работает') if not auto['bright'] and not auto['kbd'] or lux is None else f'{max(lux, 0):.0f} lx')
            if auto['light'] else tr('not found', 'не найден'))
        led = next(iter(glob.glob('/sys/class/leds/*kbd_backlight/brightness')), None)
        n = read(led) if led else None
        add('keyboard', 'bad' if n is None else 'note' if auto['kbd'] and auto['level'] is not None and int(n) != auto['level'] else 'ok',
            tr('not found', 'не найдена') if n is None else tr(f'level {n}', f'уровень {n}') if n != '0' else tr('off now', 'сейчас погашена'))
        tp = T.touchpad()
        same = not b or b['touchpad'] == tp
        add('touchpad', 'bad' if tp is None else 'ok' if same else 'note', tr('not found', 'не найден') if tp is None else
            (tr('on', 'включён') if tp else tr('off', 'выключен')) + ('' if same else tr(', was different before sleep', ', до сна было иначе')))
        # camera and sound
        on = not os.path.exists('/run/galaxybook6-camera-blocked')
        relay = sh('systemctl', '--user', 'is-active', T.VCAM) == 'active' if auto['vcam'] else True
        add('camera', 'ok' if relay else 'bad', (tr('on', 'включена') if on else tr('off', 'выключена')) + ('' if relay else tr(', the virtual camera does not run', ', виртуальная камера не работает')))
        for key, dev in (('sound', '@DEFAULT_AUDIO_SINK@'), ('mic', '@DEFAULT_AUDIO_SOURCE@')):
            s = sh('wpctl', 'get-volume', dev)
            muted = bool(s) and 'MUTED' in s
            moved = key == 'mic' and s and auto['mic'] is not None and auto['mic'] == muted
            add(key, 'bad' if not s else 'note' if moved else 'ok', tr('no device', 'нет устройства') if not s else
                (tr('muted', 'выключен') if muted else f'{round(float(s.split()[1]) * 100)}%') + (tr(', was different before sleep', ', до сна было иначе') if moved else ''))
        # network
        st = a.sys.get('org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager', 'org.freedesktop.NetworkManager', 'State', start=False)
        if st is not None:
            add('network', 'ok' if st >= 70 else 'note', tr('connected', 'есть') if st >= 70 else tr('no internet', 'нет интернета') if st >= 50 else tr('not connected', 'нет соединения'))
        # the graphics card, the reader, services
        r = T.rtx()
        if r:
            add('rtx', 'ok' if r['state'] == 'suspended' else 'note', tr('asleep', 'спит') if r['state'] == 'suspended' else
                tr('awake: ', 'не спит: ') + (', '.join(r['use']) or tr('nobody uses it', 'никто её не занимает')))
        f = self.finger()
        if f or b and b['finger']:
            add('finger', 'ok' if f else 'bad', tr('there', 'на месте') if f else tr('gone', 'пропал'))
        bad = [l.split()[0] for kind in ([], ['--user']) for l in (sh('systemctl', *kind, '--failed', '--plain', '--no-legend') or '').splitlines() if l.split()]
        add('services', 'note' if bad else 'ok', ', '.join(bad) if bad else tr('none failed', 'сбоев нет'))
        return out

    def value(self):
        l = self.last
        return l and V('a{sv}', {'at': V('x', l['at']), 'why': V('s', l['why']), 'rows': V('a(sss)', [tuple(r) for r in l['rows']]),
                                 'busy': V('b', self.busy), **({'sleep': V('ax', l['sleep'])} if 'sleep' in l else {})})
