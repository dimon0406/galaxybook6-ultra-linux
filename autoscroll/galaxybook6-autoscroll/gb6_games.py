"""One definition of a game, shared by autoscroll and the touchpad gestures.

classify(client): a Hyprland client (hyprctl -j clients) -> game or None. A game is a window that is:
  * gamescope or steam_app_...;
  * started from Steam, Modrinth, Prism, Lutris, Heroic or another launcher (by the environment and parents of the process);
  * a program whose desktop file has the category Game;
  * reporting the type game itself (content type, xdg tag);
  * Wine (.exe) in real full screen;
  * holding the pointer (captured: autoscroll notices it, see PointerWatch).
Launchers are not games, and neither are ordinary programs with a desktop file outside the category Game.
anticheat(game): what protects the game, by its files, and VAC by the local Steam database (category 8). Read only.
The exception file ~/.config/galaxybook6-gaming/exclude.conf is needed only if the detection is wrong:
lines "not-a-game NAME" or "game NAME" (window class, program name or Steam number).
"""
import glob, json, os, re, select, socket, struct, time

HOME = os.path.expanduser('~')
CONF = os.path.join(os.environ.get('XDG_CONFIG_HOME') or f'{HOME}/.config', 'galaxybook6-gaming')
EXCLUDE = f'{CONF}/exclude.conf'
RUN = os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}'
CAPTURED = f'{RUN}/galaxybook6-autoscroll/captured.json'
STEAM = f'{HOME}/.local/share/Steam'

LAUNCHER = re.compile(r'(steam|steamwebhelper|steam\.sh|modrinth ?app|com\.modrinth\..*|(org\.)?(prismlauncher|multimc|polymc|fjord)(\..*)?|(net\.)?lutris(\..*)?|'
                      r'(com\.heroicgameslauncher\.)?(heroic|hgl)|(com\.usebottles\.)?bottles(-cli)?|(io\.)?itch(\.itch)?|faugus.*|.*launcher.*)', re.I)
LAUNCH_ENV = ('HEROIC_APP_NAME', 'INST_ID')     # permanent game numbers of Heroic and Prism
STOP = {'systemd', 'Hyprland', 'noctalia', 'init', 'plasmashell', 'kwin_wayland'}


def read(path, mode='r'):
    try:
        with open(path, mode) as f:
            return f.read()
    except (OSError, ValueError):
        return '' if mode == 'r' else b''


def env_of(pid):
    out = {}
    for v in read(f'/proc/{pid}/environ', 'rb').split(b'\0'):
        k, _, x = v.partition(b'=')
        out[k.decode('utf-8', 'replace')] = x.decode('utf-8', 'replace')
    return out


def stat_of(pid):
    st = read(f'/proc/{pid}/stat')
    return st[st.rindex(')') + 2:].split() if ')' in st else []


def ppid_of(pid):
    f = stat_of(pid)
    return int(f[1]) if f else 0


def comm_of(pid):
    return read(f'/proc/{pid}/comm').strip()


def exe_of(pid):
    try:
        return os.readlink(f'/proc/{pid}/exe')
    except OSError:
        return ''


def argv_of(pid):
    return [a.decode('utf-8', 'replace') for a in read(f'/proc/{pid}/cmdline', 'rb').split(b'\0')]


# ---------- desktop files ----------

_desk = {'key': None, 'map': {}}


def desktop(cls):
    """Desktop file of a window by file name or StartupWMClass: {'game': bool, 'launcher': bool} or None."""
    dirs = [f'{HOME}/.local/share/applications', f'{HOME}/.local/share/flatpak/exports/share/applications',
            '/usr/local/share/applications', '/usr/share/applications', '/var/lib/flatpak/exports/share/applications']
    key = tuple(os.stat(d).st_mtime_ns if os.path.isdir(d) else 0 for d in dirs)
    if key != _desk['key']:
        m = {}
        for d in reversed(dirs):
            for f in glob.glob(f'{d}/**/*.desktop', recursive=True):
                t = read(f).split('\n[Desktop Action', 1)[0]
                g = lambda k: (re.search(rf'^{k}=(.*)$', t, re.M) or [None, ''])[1].strip()
                cats = set(g('Categories').split(';')) - {''}
                prog = [a.strip('"') for a in g('Exec').split() if '=' not in a and a != 'env']
                name = os.path.basename(f)[:-8]
                e = {'game': 'Game' in cats, 'known': bool(cats), 'exec': prog[0] if prog else '',
                     'launcher': 'Game' in cats and (bool(cats & {'PackageManager', 'Network', 'Utility', 'Settings'}) or
                                                     any(LAUNCHER.fullmatch(x) for x in (name, os.path.basename(prog[0]) if prog else '')))}
                if prog and os.path.basename(prog[0]) == 'steam' and name.lower() != 'steam':
                    continue                    # desktop files that Steam makes for games: their windows have a class of their own (steam_app_...)
                for k in (name, g('StartupWMClass')):
                    if k:
                        m[k.lower()] = e
        _desk.update(key=key, map=m)
    return _desk['map'].get(cls.lower()) if cls else None


def is_launcher(cls, pid=0):
    e = desktop(cls)
    if e and e['launcher'] or cls and LAUNCHER.fullmatch(cls):
        return True
    return bool(pid) and _launcher_process(pid)


def _launcher_process(pid):
    """A launcher, by file name or by the first argument of an interpreter (Lutris is python, scripts are bash)."""
    names = [os.path.basename(exe_of(pid)), *(os.path.basename(a) for a in argv_of(pid)[:2])]
    if 'java' in names[0]:
        return False
    if any(n and LAUNCHER.fullmatch(n) for n in names):
        return True
    paths = {e['exec'] for e in _desk['map'].values() if e['launcher']}
    return any(a.startswith('/') and a in paths for a in argv_of(pid)[:2])


# ---------- exceptions ----------

def exceptions():
    """{'not-a-game': {...}, 'game': {...}, 'no-overlay': {...}}: window classes, program names or Steam numbers."""
    out = {'not-a-game': set(), 'game': set(), 'no-overlay': set()}
    for l in read(EXCLUDE).splitlines():
        k, _, v = l.split('#')[0].strip().partition(' ')
        if k in out and v.strip():
            out[k].add(v.strip().lower())
        elif k.isdigit():                       # old file format: just a Steam number
            out['no-overlay'].add(k)
    return out


def matches(names, cls, pid, app=''):
    return bool({cls.lower(), comm_of(pid).lower(), os.path.basename(exe_of(pid)).lower(), app} & names)


# ---------- the game ----------

_cache = {}


def _origin(pid):
    """Where a process was started from: {'id' (Steam), 'env' (name, value), 'from'}; empty if not from a launcher."""
    p, n = pid, 0
    while p > 1 and n < 24:
        n += 1
        if (c := comm_of(p)) in STOP:
            break
        e = env_of(p)
        app = next((e[k] for k in ('SteamAppId', 'SteamGameId') if e.get(k, '0').isdigit() and e.get(k, '0') != '0'), '')
        if app:
            return {'id': app, 'from': 'Steam'}
        for k in LAUNCH_ENV:
            if e.get(k):
                return {'env': [k, e[k]], 'from': 'Heroic' if k[0] == 'H' else 'Prism', 'name': e.get('INST_NAME', '')}
        if e.get('LUTRIS_GAME_UUID'):
            return {'from': 'Lutris', 'name': e.get('GAME_NAME') or e.get('game_name') or ''}
        if 'java' in c or os.path.basename(exe_of(p)) == 'java':                         # the launcher may be closed by now
            args = ' '.join(argv_of(p))
            for k, who in (('/ModrinthApp/', 'Modrinth'), ('/PrismLauncher/', 'Prism')):
                if k in exe_of(p) + args:
                    return {'from': who}
            # any other way to start Minecraft: by the arguments of the game, not by the folder
            if re.search(r'(^| )(net\.minecraft\.|cpw\.mods\.|net\.fabricmc\.loader|org\.quiltmc\.loader|net\.neoforged\.)|--gameDir |/\.minecraft/', args):
                return {'from': 'Minecraft (Java)'}
        if p != pid and _launcher_process(p):
            return {'from': comm_of(p)}
        p = ppid_of(p)
    return {}


def captured():
    try:
        return json.loads(read(CAPTURED) or '{}')
    except ValueError:
        return {}


def proc_key(pid):
    f = stat_of(pid)
    return f'{pid}-{f[19]}' if len(f) > 19 else ''


def classify(c):
    """Window -> {'id','name','gamescope','why','env','exe'} or None. Reads only /proc and desktop files."""
    pid, cls, title = int(c.get('pid') or 0), c.get('class') or '', c.get('title') or ''
    if pid <= 1:
        return None
    ex, scope = exceptions(), comm_of(pid).startswith('gamescope') or cls == 'gamescope'
    if matches(ex['not-a-game'], cls, pid):
        return None
    entry = desktop(cls)
    if not scope and (is_launcher(cls) or not cls.startswith('steam_app_') and _launcher_process(pid)):
        return None
    ordinary = bool(entry and entry['known'] and not entry['game'])
    key = (proc_key(pid), cls)
    if key not in _cache:
        if len(_cache) > 300:
            _cache.clear()
        _cache[key] = {} if ordinary and not scope else _origin(pid)
    o = _cache[key]
    m = re.fullmatch(r'steam_app_(\d+)', cls)
    java = 'java' in comm_of(pid) or os.path.basename(exe_of(pid)) == 'java'     # Java may change its process name
    why = ('gamescope' if scope else 'Steam' if m else o['from'] if o else 'exceptions file' if matches(ex['game'], cls, pid) else
           'Minecraft (Java)' if java and re.match(r'Minecraft', cls or title) else
           'desktop entry' if entry and entry['game'] else
           'content type' if c.get('contentType') == 'game' or 'game' in (c.get('xdgTag') or '').lower() else
           'Wine, full screen' if comm_of(pid).lower().endswith('.exe') and int(c.get('fullscreenClient') or 0) & 2 else
           'captured pointer' if not ordinary and proc_key(pid) in captured() else '')
    if not why:
        return None
    app = o.get('id') or (m[1] if m and m[1] != '0' else '')
    name = steam_name(app) if app else ''
    if not name:
        name = 'Minecraft' if java and re.match(r'Minecraft', title) else o.get('name') or title or cls or 'Game'
    return {'id': app, 'name': name, 'gamescope': scope, 'why': why, 'env': o.get('env'), 'exe': exe_of(pid), 'ordinary': ordinary}


# ---------- Steam ----------

def libraries():
    dirs = re.findall(r'"path"\s+"([^"]+)"', read(f'{STEAM}/steamapps/libraryfolders.vdf')) or [STEAM]
    return [f'{d}/steamapps' for d in dirs]


def manifest(path):
    t = read(path)
    g = lambda k: (re.search(rf'"{k}"\s+"([^"]*)"', t) or [None, ''])[1]
    return g('appid'), g('name'), g('installdir')


def steam_name(app):
    for d in libraries():
        if n := manifest(f'{d}/appmanifest_{app}.acf')[1]:
            return n
    return ''


def steam_games():
    """[(id, name, folder)]: what is installed, without Proton and service packages."""
    out = []
    for d in libraries():
        for f in sorted(glob.glob(f'{glob.escape(d)}/appmanifest_*.acf')):
            app, name, inst = manifest(f)
            if app and not re.match(r'(Proton|Steam Linux Runtime|Steamworks|SteamVR)', name):
                out.append((app, name, f'{d}/common/{inst}'))
    return out


def _vdf(d, i, end, keys, path, hit):
    while i < end:
        t = d[i]
        if t == 8:
            return i + 1
        k, i = keys[struct.unpack_from('<I', d, i + 1)[0]], i + 5
        if t == 0:
            i = _vdf(d, i, end, keys, path + (k,), hit)
        elif t == 1:
            i = d.index(b'\0', i) + 1
        elif t in (2, 3, 4, 6):
            if t == 2 and path[-1:] == (b'category',):
                hit.add((k, struct.unpack_from('<I', d, i)[0]))
            i += 4
        elif t in (7, 10):
            i += 8
        else:
            raise ValueError(t)
    return i


def steam_categories(app):
    """Steam store marks of a game, for example b'category_8' is VAC. Empty if there is no entry or the format is another one."""
    want = int(app)
    for f in glob.glob(f'{STEAM}/appcache/appinfo/appinfo_*.vdf'):
        d = read(f, 'rb')
        try:
            magic, _, _, _, n, table, _, strings = struct.unpack_from('<8I', d, 0)
            if d[:4] != b'*DV\x07' or table != 80 * n:
                continue
            for i in range(n):
                a, off, size = struct.unpack_from('<3I', d, 44 + 80 * i)
                if a == want:
                    s0 = 44 + table
                    keys, hit, b = d[s0:s0 + strings].split(b"\0"), set(), s0 + strings + off + 20   # 20 bytes of SHA-1
                    _vdf(d, b, b + size - 20, keys, (), hit)
                    return {k for k, v in hit if v}
        except (struct.error, ValueError, IndexError):
            continue
    return set()


# ---------- anti-cheat ----------

SIGNS = [(r'easyanticheat.*|start_protected_game.*|eac_launcher.*|eossdk-anticheat.*', 'Easy Anti-Cheat'), (r'battleye|beservice.*|beclient.*|.*_be\.exe', 'BattlEye'),
         (r'punkbuster|pbsvc.*|pbcl\.dll', 'PunkBuster'), (r'gameguard|gamemon.*\.des', 'nProtect GameGuard'), (r'anticheatexpert|ace-.*\.sys', 'Anti-Cheat Expert'),
         (r'eaanticheat.*', 'EA AntiCheat'), (r'xigncode.*|x3\.xem', 'XIGNCODE3'), (r'equ8.*', 'EQU8')]
SIGNS = [(re.compile(r, re.I), n) for r, n in SIGNS]


def anticheat_files(path):
    if not path or not os.path.isdir(path):
        return ''
    for root, dirs, files in os.walk(path):
        for n in dirs + files:
            for r, name in SIGNS:
                if r.fullmatch(n):
                    return name
        if root[len(path):].count('/') >= 4:
            dirs.clear()
    return ''


def anticheat(app='', path=''):
    if app and b'category_8' in steam_categories(app):
        return 'VAC'
    return anticheat_files(path)


# ---------- pointer capture ----------

class PointerWatch:
    """The mouse moves but the cursor keeps coming back to one point (not at a screen edge): a program captured the pointer.
    Hyprland does not report this, so we check: a short probe while the active window has no ordinary desktop file.
    Exact equality cannot be asked for: during a capture Hyprland moves the cursor for a moment and puts it back."""

    def __init__(self, ask, nodes):
        self.ask, self.nodes, self.spot = ask, nodes, None     # ask('j/cursorpos') -> dict; nodes() -> paths /dev/input/event*

    def probe(self, seconds=.2):
        fds = []
        for n in self.nodes():
            try:
                fds.append(os.open(n, os.O_RDONLY | os.O_NONBLOCK))
            except OSError:
                pass
        moved, seen, step = 0, [], 0
        end = time.monotonic() + seconds
        try:
            while fds and (left := end - time.monotonic()) > 0:
                if time.monotonic() >= step:
                    p, step = self.ask('j/cursorpos') or {}, time.monotonic() + .015
                    seen.append((p.get('x', 0), p.get('y', 0)))
                for fd in select.select(fds, [], [], min(left, .015))[0]:
                    try:
                        d = os.read(fd, 24 * 256)
                    except OSError:
                        fds.remove(fd)
                        os.close(fd)
                        continue
                    for i in range(0, len(d) - 23, 24):
                        t, code, v = struct.unpack_from('<HHi', d, i + 16)
                        if t == 2 and code in (0, 1):
                            moved += abs(v)
        finally:
            for fd in fds:
                os.close(fd)
        return moved, seen

    def check(self, monitors):
        """True if two probes in a row showed a capture."""
        moved, seen = self.probe()
        if moved < 60 or len(seen) < 6:
            return False                                    # the mouse hardly moved: nothing is known
        spot = max(set(seen), key=seen.count)
        x, y = spot
        inside = any(m['x'] + 3 < x < m['x'] + m['width'] / m['scale'] - 3 and
                     m['y'] + 3 < y < m['y'] + m['height'] / m['scale'] - 3 for m in monitors)
        spot = spot if inside and seen.count(spot) * 2 >= len(seen) else None
        same, self.spot = spot is not None and spot == self.spot, spot
        return same


def remember_capture(pid):
    c = {k: v for k, v in captured().items() if os.path.exists(f'/proc/{k.split("-")[0]}')}
    c[proc_key(pid)] = comm_of(pid)
    os.makedirs(os.path.dirname(CAPTURED), mode=0o700, exist_ok=True)
    with open(CAPTURED + '.tmp', 'w') as f:
        json.dump(c, f)
    os.replace(CAPTURED + '.tmp', CAPTURED)
