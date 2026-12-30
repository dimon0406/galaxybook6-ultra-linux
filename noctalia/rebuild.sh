#!/bin/bash
# Moves the patches to a newer Noctalia and builds it: ./rebuild.sh [version]
# Without a version: the one in the repositories. If a patch does not fit or the build fails, nothing is installed and the
# files in this folder stay as they were.
. "$(dirname "$0")/../lib/common.sh"
D=$PART_DIR/noctalia-galaxybook6; cur=$(sed -n 's/^pkgver=//p' "$D/PKGBUILD")
new=${OPTS[0]:-$(LC_ALL=C pacman -Si noctalia | awk '/^Version/ {sub(/-.*/, "", $3); print $3; exit}')}
[ -n "$new" ] || die "no version of noctalia found in the repositories"
[ "$new" != "$cur" ] || { say "The patches are for $cur already, nothing to do."; exit 0; }
say "Moving the patches from $cur to $new"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
git clone -q --filter=blob:none https://github.com/noctalia-dev/noctalia.git "$W/src" || die "could not download the sources"
cd "$W/src"; git rev-parse -q --verify "refs/tags/v$new" >/dev/null || die "there is no version $new"
git checkout -q "v$new"
git -c user.name=local -c user.email=local@localhost am -q -3 "$D"/patches/*.patch || die "the patches do not fit $new, they need manual work"
mkdir "$W/patches"; git format-patch -q -N --zero-commit --no-signature "v$new..HEAD" -o "$W/patches"
cp -r "$D" "$W/pkg"; rm -rf "$W/pkg/patches"; cp -r "$W/patches" "$W/pkg/patches"
sed -i "s/^pkgver=.*/pkgver=$new/; s/^pkgrel=.*/pkgrel=1/" "$W/pkg/PKGBUILD"
cd "$W/pkg"; sum=$(makepkg -g 2>/dev/null) || die "could not download the archive of $new"
python3 - "$sum" <<'P'
import re, sys
s = open('PKGBUILD').read()
open('PKGBUILD', 'w').write(re.sub(r"sha256sums=\(.*?\)", lambda m: sys.argv[1], s, count=1, flags=re.S))
P
say "The patches fit. Building, 10-15 minutes"
makepkg -sf --noconfirm || die "the build of $new failed"
rm -rf "$D/patches"; cp -r "$W/patches" "$D/patches"; cp PKGBUILD "$D/PKGBUILD"
mkdir -p "$BUILD/noctalia-galaxybook6"; cp ./*.pkg.tar.zst "$BUILD/noctalia-galaxybook6/"
sudo pacman -U "$BUILD/noctalia-galaxybook6/noctalia-galaxybook6-$new-"*.pkg.tar.zst
sudo systemctl start galaxybook6-power.socket || :
say "Done. Restart Noctalia or log in again."
