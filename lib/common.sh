# Shared helpers of the install.sh and uninstall.sh scripts. Sourced, not run.
# System files that exist already are saved to /var/lib/galaxybook6-setup/<part>/, your own files to
# ~/.local/state/galaxybook6-setup/<part>/. Uninstalling brings them back.
set -euo pipefail
PART_DIR=$(cd "$(dirname "${BASH_SOURCE[1]}")" && pwd); PART=${PART_DIR##*/}
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SYS_BACKUP=/var/lib/galaxybook6-setup/$PART
USER_BACKUP=${XDG_STATE_HOME:-$HOME/.local/state}/galaxybook6-setup/$PART
BUILD=${XDG_CACHE_HOME:-$HOME/.cache}/galaxybook6-setup
YES=0; OPTS=()
for a in "$@"; do case $a in -y|--yes) YES=1 ;; *) OPTS+=("$a") ;; esac; done

say()  { printf '\033[1m==> %s\033[0m\n' "$*"; }
note() { printf '    %s\n' "$*"; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
has_opt() { local o; for o in ${OPTS[@]+"${OPTS[@]}"}; do [ "$o" = "$1" ] && return 0; done; return 1; }
confirm() { [ "$YES" = 1 ] && return 0; local a; read -r -p "$1 [y/N] " a; [[ $a = [yY]* ]]; }

[ "$(id -u)" != 0 ] || die "run this as your normal user, it asks for sudo itself"
command -v pacman >/dev/null || die "these scripts are for CachyOS and Arch Linux"

MODEL=$(cat /sys/class/dmi/id/product_name 2>/dev/null || :)
check_model() {
    case $MODEL in *"Galaxy Book6 Ultra"*) return 0 ;; esac
    note "This computer says it is \"$MODEL\". Everything here was tested on a Galaxy Book6 Ultra only."
    confirm "Continue anyway?" || die "stopped, nothing was changed"
}

# build_install DIR...: build the packages in a clean copy, then install them all at once
build_install() {
    local d n pkgs=() list ask=()
    for d in "$@"; do
        n=${d##*/}; say "Building $n"
        rm -rf "${BUILD:?}/$n"; mkdir -p "$BUILD"; cp -r "$PART_DIR/$d" "$BUILD/$n"
        ( cd "$BUILD/$n" && makepkg -srf --noconfirm ) || die "building $n failed, nothing of this part was installed"
        list=$(cd "$BUILD/$n" && ls -t ./*.pkg.tar* | grep -v -- '-debug-' | grep -v '\.sig$')
        while read -r n; do pkgs+=("$(readlink -f "$BUILD/${d##*/}/$n")"); done <<<"$list"
    done
    say "Installing: ${pkgs[*]##*/}"
    [ "$YES" = 0 ] || ask=(--noconfirm --ask 4)          # 4: yes, replace the conflicting original package
    sudo pacman -U ${ask[@]+"${ask[@]}"} "${pkgs[@]}"
}
remove_pkgs() {
    local p have=() ask=()
    for p in "$@"; do pacman -Qq "$p" >/dev/null 2>&1 && have+=("$p"); done
    [ ${#have[@]} -gt 0 ] || { note "not installed: $*"; return 0; }
    [ "$YES" = 0 ] || ask=(--noconfirm)
    sudo pacman -R ${ask[@]+"${ask[@]}"} "${have[@]}"
}
# swap_back OURS ORIGINAL: put the original package of the repositories back in place of ours
swap_back() {
    pacman -Qq "$1" >/dev/null 2>&1 || { note "$1 is not installed"; return 0; }
    local ask=(); [ "$YES" = 0 ] || ask=(--noconfirm --ask 4)
    sudo pacman -S ${ask[@]+"${ask[@]}"} "$2"
}

# sys_put SOURCE TARGET MODE / sys_take SOURCE TARGET: system files that belong to no package
sys_put() {
    if sudo test -e "$2" && ! sudo cmp -s "$1" "$2" && ! sudo test -e "$SYS_BACKUP$2"; then
        sudo install -d "$SYS_BACKUP${2%/*}"; sudo cp -a "$2" "$SYS_BACKUP$2"; note "saved the old $2"
    fi
    sudo install -Dm"$3" "$1" "$2"; note "installed $2"
}
sys_take() {
    if sudo test -e "$SYS_BACKUP$1"; then
        sudo cp -a "$SYS_BACKUP$1" "$1"; sudo rm -f "$SYS_BACKUP$1"; note "restored $1"
    else
        sudo rm -f "$1"; note "removed $1"
    fi
}

# user_put SOURCE TARGET / user_take SOURCE TARGET: files in your home folder
user_put() {
    local b="$USER_BACKUP/before/${2#"$HOME"/}"
    if [ -e "$2" ] && ! cmp -s "$1" "$2"; then
        if [ ! -e "$b" ] && [ ! -e "$USER_BACKUP/ours/${2#"$HOME"/}" ]; then
            mkdir -p "${b%/*}"; cp -a "$2" "$b"; note "saved your old $2"
        elif ! cmp -s "$2" "$USER_BACKUP/ours/${2#"$HOME"/}"; then
            cp -a "$2" "$2.yours"; note "you had changed $2, your version is now $2.yours"
        fi
    fi
    mkdir -p "${2%/*}" "$USER_BACKUP/ours/$(dirname "${2#"$HOME"/}")"
    cp "$1" "$2"; cp "$1" "$USER_BACKUP/ours/${2#"$HOME"/}"; note "installed $2"
}
user_take() {
    local rel=${1#"$HOME"/}
    if [ -e "$1" ] && ! cmp -s "$1" "$USER_BACKUP/ours/$rel"; then
        cp -a "$1" "$1.yours"; note "you had changed $1, your version is kept as $1.yours"
    fi
    if [ -e "$USER_BACKUP/before/$rel" ]; then
        cp -a "$USER_BACKUP/before/$rel" "$1"; rm -f "$USER_BACKUP/before/$rel"; note "restored $1"
    else
        rm -f "$1"; note "removed $1"
    fi
    rm -f "$USER_BACKUP/ours/$rel"
}

# our block in ~/.config/hypr/hyprland.lua (checked by Hyprland; on an error the old file comes back)
hypr_block() { python3 "$REPO/lib/hypr-block.py" "$@"; }
need_hypr() {
    [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/hyprland.lua" ] \
        || die "no ~/.config/hypr/hyprland.lua. This part builds on the CachyOS Hyprland + Noctalia desktop (package cachyos-hypr-noctalia)."
}
