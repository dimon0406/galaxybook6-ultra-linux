"""Battery, watts and fans, read only while the Power page is on the screen. The arithmetic is the one of the patched Noctalia
(battery_flow.h, system_power.h), so that both show the same numbers. Nothing here wakes the NVIDIA card."""
import glob, os, socket, subprocess, threading, time
from collections import deque

SOCKET = '/run/galaxybook6-power.sock'        # energy counters of the processor and memory (package noctalia-galaxybook6)
REST = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'noctalia/galaxybook6-rest-watts')


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ''


def num(path, scale=1.0):
    try:
        return float(read(path)) / scale
    except ValueError:
        return None


class Flow:
    """Which way the current goes. The firmware says Charging whenever a charger is there; the charge counter tells the truth."""
    WINDOW, KEEP, GAP, STEP, IDLE = 20, 60, 15, .0005, .5

    def __init__(self):
        self.s = deque()

    def add(self, at, charge, current, volts):
        if self.s and not 0 <= at - self.s[-1][0] <= self.GAP:
            self.s.clear()
        self.s.append((at, charge, current))
        while at - self.s[0][0] > self.KEEP:
            self.s.popleft()
        way, known, watts = 0, False, abs(current * volts)
        for t, q, _ in reversed(self.s):
            if at - t >= self.WINDOW:
                known = True
                if abs(charge - q) > self.STEP:
                    way = 1 if charge > q else -1
                    break
        if watts < self.IDLE:
            return 0, True, 0.0, 0.0
        near = [c for t, _, c in self.s if at - t <= self.WINDOW]
        return way, known, watts, sum(near) / len(near)


class System:
    """Watts of the whole laptop on the charger: processor and memory, the NVIDIA card if it is awake anyway, and the rest."""
    KEEP, GAP, SPAN, PAUSE = 6, 10, .8, 30

    def __init__(self):
        self.s, self.sock, self.gpu, self.asked, self.lock = deque(), None, None, -99, threading.Lock()
        self.card = next((d for d in glob.glob('/sys/bus/pci/devices/*') if read(d + '/vendor') == '0x10de' and read(d + '/class').startswith('0x03')), None)

    def joules(self):
        try:
            if not self.sock:
                self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM | socket.SOCK_CLOEXEC)
                self.sock.settimeout(.5)
                self.sock.connect(SOCKET)
            self.sock.sendall(b'\n')
            b = b''
            while not b.endswith(b'\n') and len(b) < 256:
                got = self.sock.recv(64)
                if not got:
                    raise OSError
                b += got
            return float(b)
        except (OSError, ValueError):
            self.close()
            return None

    def close(self):
        if self.sock:
            self.sock.close()
        self.sock = None

    def ask(self):
        """Only a card that is awake already is asked, and not more often than every 30 s, or it could not fall asleep."""
        try:
            p = subprocess.run(['nvidia-smi', '--query-gpu=power.draw', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=3)
            v = sum(float(x) for x in p.stdout.split())
        except (OSError, ValueError, subprocess.TimeoutExpired):
            v = None
        with self.lock:
            self.gpu = v

    def add(self, at):
        j = self.joules()
        if self.card and read(self.card + '/power/runtime_status') == 'active':
            if at - self.asked >= self.PAUSE:
                self.asked = at
                threading.Thread(target=self.ask, daemon=True).start()
            with self.lock:
                gpu = self.gpu
        else:
            self.asked, self.gpu, gpu = -99, None, 0.0
        if self.s and (at - self.s[-1][0] > self.GAP or j is None or self.s[-1][1] is None or j < self.s[-1][1]):
            self.s.clear()
        self.s.append((at, j))
        while len(self.s) > 2 and at - self.s[1][0] >= self.KEEP:
            self.s.popleft()
        (t0, j0), (t1, j1) = self.s[0], self.s[-1]
        if gpu is None or j0 is None or j1 is None or t1 - t0 < self.SPAN:
            return None
        rest = num(REST)
        return (j1 - j0) / (t1 - t0) + gpu + (7.0 if rest is None else min(40, max(1, rest)))


class Battery:
    def __init__(self):
        self.dir = next(iter(sorted(glob.glob('/sys/class/power_supply/BAT*'))), None)
        self.mains = [d for d in glob.glob('/sys/class/power_supply/*') if read(d + '/type') == 'Mains']
        self.fans = sorted(f for d in glob.glob('/sys/class/hwmon/*') if read(d + '/name') in ('acpi_fan', 'samsung_galaxybook') for f in glob.glob(d + '/fan*_input'))
        self.flow, self.system = Flow(), System()

    def rpm(self):
        return [int(n) for n in map(num, self.fans) if n is not None]

    def look(self, limit):
        """None without a battery, else: percent, plugged, way (+1 in, -1 out, 0 none), known, watts, system, estimated, left (seconds or None)."""
        if not self.dir:
            return None
        d, at = self.dir, time.clock_gettime(time.CLOCK_BOOTTIME)
        volts = num(d + '/voltage_now', 1e6) or 0
        charge, full, amps = num(d + '/charge_now', 1e6), num(d + '/charge_full', 1e6), num(d + '/current_now', 1e6)
        if charge is None and volts:                            # this battery counts watt hours
            charge, full, amps = (x and x / volts for x in (num(d + '/energy_now', 1e6), num(d + '/energy_full', 1e6), num(d + '/power_now', 1e6)))
        plugged = any(read(m + '/online') == '1' for m in self.mains) or read(d + '/status') in ('Charging', 'Not charging', 'Full')
        way, known, watts, mean = self.flow.add(at, charge or 0, abs(amps or 0), volts)
        r = {'percent': int(num(d + '/capacity') or 0), 'plugged': plugged, 'way': way, 'known': known, 'watts': watts, 'system': None, 'estimated': plugged, 'left': None}
        if plugged:
            s = self.system.add(at)
            r['system'] = s if s is None or way >= 0 else max(s, watts)
            if way > 0 and mean and full and full * limit / 100 > (charge or 0):
                r['left'] = (full * limit / 100 - charge) / mean * 3600
        else:
            self.system.close()
            self.system.s.clear()
            r.update(way=-1, known=True, system=watts)
            if mean and charge:
                r['left'] = charge / mean * 3600
        return r

    def rest(self):
        self.system.close()
