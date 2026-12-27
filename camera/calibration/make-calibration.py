#!/usr/bin/env python3
"""Turns the Samsung factory camera calibration (.aiqb) from YOUR OWN driver into tuning for the libcamera software ISP.

    ./make-calibration.py /path/to/SC200PC_KAFC917_PTL.aiqb

Writes two files next to the packages, where their PKGBUILDs look for them:
    ../galaxybook6-camera-dkms/sc200pc-samsung.yaml     black level and colour matrices
    ../galaxybook6-libcamera-awb/sc200pc.yaml           the same plus the factory white points
The .aiqb file and both results are Samsung data: keep them to yourself, do not publish them.

Read are record 25 (matrices for 6 light sources; the first matrix of each is the "traditional" one, shared by all hues)
and record 31 (black level). The key "ct" is not the rated temperature of the lamp but the number libcamera computes
from the response of the sensor under that lamp (it has one formula for all sensors).
"""
import os
import struct
import sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
d = open(sys.argv[1], 'rb').read()
rec, o = {}, 0x50
while o < 0x38 + struct.unpack_from('<I', d, 0x3c)[0]:
    size, _, key = struct.unpack_from('<IHH', d, o)
    if size < 8:
        break
    rec[key] = o
    o += size
if not {25, 31} <= rec.keys():
    sys.exit('This is not the expected calibration file (records 25 and 31 are missing).')


def libcamera_ct(rg, bg):                       # src/ipa/libipa/colours.cpp estimateCCT()
    m = ((-0.14282, 1.54924, -0.95641), (-0.32466, 1.57837, -0.73191), (-0.68202, 0.77073, 0.56332))
    x, y, z = (a * rg + b + c * bg for a, b, c in m)
    s = x + y + z
    n = (x / s - 0.3320) / (0.1858 - y / s)
    return round(449 * n**3 + 3525 * n**2 + 6823.3 * n + 5520.33)


b = rec[31]
n = struct.unpack_from('<I', d, b + 8)[0]       # n entries: exposure, gain, 4x4 levels
bl = [v for i in range(n) for v in struct.unpack_from('<16f', d, b + 32 + 72 * i) if v > 0]
black = sum(bl) / len(bl)
assert 60 < black < 68, 'unexpected black level'
c = rec[25]
nsrc, nsec = struct.unpack_from('<HH', d, c + 8)
q = c + 12 + 4 * nsec
q += 4 if struct.unpack_from('<I', d, q)[0] == 360 else 0
rows = []
for _ in range(nsrc):
    src, rg, bg, x, y, cct = struct.unpack_from('<I4fI', d, q)
    f = struct.unpack_from('<9f', d, q + 24)
    q += 24 + 36 * (nsec + 1)
    assert 2000 < cct < 8000 and all(abs(sum(f[i:i+3]) - 1) < .01 for i in (0, 3, 6)), 'not the expected file'
    rows.append((libcamera_ct(rg, bg), cct, rg, bg, f))
rows.sort()
assert len({r[0] for r in rows}) == nsrc


def tuning(locus):
    out = ['# SC200PC (Galaxy Book6 front camera), libcamera software ISP. Made by make-calibration.py from a Samsung file:',
           '# for your own use only, do not publish.',
           '%YAML 1.1', '---', 'version: 1', 'algorithms:', '  - BlackLevel:',
           f'      # Factory: {black:.2f} at 10 bits, given here in 16-bit units', f'      blackLevel: {round(black)*64}',
           '  - Awb:']
    if locus:
        out += ['      # Galaxy Book IPA module only (ignored by the stock one): white balance limited to the factory white points',
                '      locus: [ ' + ', '.join(f'{r[2]:.3f}, {r[3]:.3f}' for r in rows) + ' ]',
                '      maxDeviation: 0.0', '      speed: 0.5']
    out += ['  - Ccm:', '      ccms:']
    for ct, cct, rg, bg, f in rows:
        out += [f'        - ct: {ct}   # lamp {cct} K, white at R/G {rg:.3f}, B/G {bg:.3f}',
                '          ccm: [ ' + ',\n                 '.join(', '.join(f'{v:8.5f}' for v in f[i:i+3]) for i in (0, 3, 6)) + ' ]']
    return '\n'.join(out + ['  - Adjust:', '  - Agc:', '...', ''])


here = os.path.dirname(os.path.abspath(__file__))
for path, locus in (('galaxybook6-camera-dkms/sc200pc-samsung.yaml', False), ('galaxybook6-libcamera-awb/sc200pc.yaml', True)):
    path = os.path.normpath(os.path.join(here, '..', path))
    with open(path, 'w') as f:
        f.write(tuning(locus))
    print('written:', path)
