#!/bin/bash
# Installs a GRUB theme. It never restarts the computer.
#   sudo bash grub-install.sh FOLDER NAME SECONDS
#   sudo bash grub-install.sh --undo      back to how GRUB was before the studio
set -Eeuo pipefail
export PATH=${TEST_PATH:-/usr/sbin:/usr/bin:/sbin:/bin}

ROOT=${ROOT:-}   # only the tests set this
DEFAULTS=$ROOT/etc/default/grub
BACKUP=$DEFAULTS.before-msb-studio
THEMES=$ROOT/usr/share/grub/themes
CONFIG=$ROOT/boot/grub/grub.cfg

[ -n "$ROOT" ] || [ "$EUID" -eq 0 ] || { echo "Run it with sudo."; exit 1; }

# Puts the old settings back if anything fails before the new menu is in place.
previous=$(mktemp)
fresh=
cp -p "$DEFAULTS" "$previous"
trap 'cp -p "$previous" "$DEFAULTS"; rm -f "$previous" "$CONFIG.msb-studio-new"; [ -z "$fresh" ] || rm -rf -- "$fresh"; echo "Stopped. The GRUB menu was not changed."; exit 1' ERR

set_option() {
    if grep -q "^$1=" "$DEFAULTS"; then
        sed -i "s|^$1=.*|$1=$2|" "$DEFAULTS"
    else
        echo "$1=$2" >> "$DEFAULTS"
    fi
}

# The new menu is written next to the old one and replaces it only after these checks.
rebuild_menu() {
    grub-mkconfig -o "$CONFIG.msb-studio-new"
    grub-script-check "$CONFIG.msb-studio-new"
    grep -q '^menuentry ' "$CONFIG.msb-studio-new"
    grep -qE '^\s*linux\s' "$CONFIG.msb-studio-new"
    cp -p "$CONFIG" "$CONFIG.before-msb-studio"
    mv "$CONFIG.msb-studio-new" "$CONFIG"
}

if [ "${1:-}" = --undo ]; then
    [ -f "$BACKUP" ] || { rm -f "$previous"; echo "Nothing to undo."; exit 1; }
    cp -p "$BACKUP" "$DEFAULTS"
    rebuild_menu
    rm -rf -- "$THEMES"/msb-studio-*
    rm -f "$BACKUP"
    echo "Done. The previous GRUB look is back."
else
    source=$1 name=$2 seconds=$3
    # One check per line: a failure inside an && chain would not stop the script.
    [[ $name =~ ^[a-z0-9-]{1,40}$ ]]
    [[ $seconds =~ ^[0-9]{1,2}$ ]]
    [ -f "$source/theme.txt" ]
    target=$THEMES/msb-studio-$name

    # The theme may come from the web. Only plain pictures, fonts and texts are copied, never links.
    fresh=$(mktemp -d "$THEMES/.new-XXXXXX")
    (cd "$source" && find . -type f \( -iname '*.txt' -o -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.tga' -o -iname '*.pf2' \) -size -40M -print0) |
        while IFS= read -r -d '' file; do
            install -D -m 644 "$source/$file" "$fresh/$file"
        done
    [ -f "$fresh/theme.txt" ]
    find "$fresh" -type d -exec chmod 755 {} +

    [ -f "$BACKUP" ] || cp -p "$DEFAULTS" "$BACKUP"
    if [ -d "$target" ]; then rm -r -- "$THEMES/msb-studio-$name"; fi
    mv "$fresh" "$target"
    fresh=
    set_option GRUB_THEME "\"/usr/share/grub/themes/msb-studio-$name/theme.txt\""
    set_option GRUB_TIMEOUT_STYLE menu
    set_option GRUB_TIMEOUT "$seconds"
    rebuild_menu
    echo "Done. You will see it the next time you start the computer."
fi
trap - ERR
rm -f "$previous"
