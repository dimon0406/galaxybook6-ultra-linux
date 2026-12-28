#!/usr/bin/env python3
"""hypr-block.py add|remove PART: our lines in ~/.config/hypr/hyprland.lua, between two marks, always in the right order.

The old file is saved as hyprland.lua.bak-galaxybook6 before every change. The new one is checked with
"Hyprland --verify-config"; if Hyprland does not accept it, the old file comes back."""
import os
import pathlib
import re
import shutil
import subprocess
import sys

BLOCKS = {                                       # in this order in the file
    'crash-lock': '-- a lock screen that crashed may be started again (the password is still needed)\n'
                  'hl.config({ misc = { allow_session_lock_restore = true } })\n',
    'glass-theme': 'pcall(function() require("noctalia").apply_theme() end)\nrequire("config.glass")\n',
    'galaxy-book-menu': '-- VRR as chosen in the Galaxy Book menu\npcall(dofile, "/usr/share/galaxybook6-tray/vrr.lua")\n',
    'hyprland': 'require("galaxybook6.settings")\nrequire("galaxybook6.galaxybook6")\n',
    'monitors': '-- Monique and Fn+F4\nrequire("galaxybook6.display")\n',
}
ANIM = 'require("config.animations")\n'
ANIM_OFF = '-- require("config.animations") -- galaxybook6 glass-theme: it would override the animations of glass\n'
FILE = pathlib.Path(os.environ.get('XDG_CONFIG_HOME') or pathlib.Path.home() / '.config') / 'hypr' / 'hyprland.lua'


def verify():
    r = subprocess.run(['Hyprland', '--verify-config', '-c', str(FILE)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    return 'config ok' in out, '\n'.join(out.strip().splitlines()[-8:])


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('add', 'remove') or sys.argv[2] not in BLOCKS:
        sys.exit(__doc__)
    what, part = sys.argv[1:]
    old = FILE.read_text()
    have, text = set(), old
    for name in BLOCKS:
        text, n = re.subn(rf'\n?-- >>> galaxybook6 {name} >>>\n.*?-- <<< galaxybook6 {name} <<<\n', '', text, flags=re.S)
        if n:
            have.add(name)
    (have.add if what == 'add' else have.discard)(part)
    text = text.rstrip('\n') + '\n'
    text = text.replace(ANIM_OFF, ANIM)
    if 'glass-theme' in have:
        text = re.sub(r'^' + re.escape(ANIM), ANIM_OFF, text, flags=re.M)
    for name, body in BLOCKS.items():
        if name in have:
            text += f'\n-- >>> galaxybook6 {name} >>>\n{body}-- <<< galaxybook6 {name} <<<\n'
    if text == old:
        print('    hyprland.lua: nothing to change')
        return 0
    was_ok, _ = verify()
    shutil.copy2(FILE, FILE.with_name('hyprland.lua.bak-galaxybook6'))
    FILE.write_text(text)
    ok, tail = verify()
    if not ok and was_ok:
        FILE.write_text(old)
        print('ERROR: Hyprland did not accept the new config, the old hyprland.lua is back:\n' + tail, file=sys.stderr)
        return 1
    if not ok:
        print('    note: Hyprland already reported errors in your config before this change')
    print(f'    hyprland.lua: block "{part}" ' + ('added' if what == 'add' else 'removed'))
    return 0


sys.exit(main())
