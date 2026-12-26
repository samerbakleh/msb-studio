#!/bin/bash
# Installs or updates MSB Studio for the current user.
#   ./install.sh [--terminal] [--font]
#     --terminal   also use the prompt and the greeting in new terminals (adds one line to ~/.bashrc)
#     --font       also download JetBrainsMono Nerd Font (7 MB, from its GitHub page)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

terminal='' font=''
for option in "$@"; do
    case $option in
        --terminal) terminal=--terminal ;;
        --font) font=yes ;;
        *) sed -n '2,5s/^# \{0,1\}//p' "$0"; exit 2 ;;
    esac
done

[ "$EUID" -ne 0 ] || { echo "Run it as yourself, without sudo."; exit 1; }

version=$(gnome-shell --version 2>/dev/null | grep -oE '[0-9]+' | head -1 || true)
if [ "$version" != 50 ]; then
    echo "MSB Studio needs GNOME 50. This computer has: ${version:-no GNOME Shell}."
    exit 1
fi

missing=()
need() { command -v "$1" >/dev/null || missing+=("$2"); }
need glib-compile-schemas libglib2.0-bin
need dconf dconf-cli
need rsvg-convert librsvg2-bin
need fc-match fontconfig
need pkexec pkexec
has_python() { python3 -c "$1" 2>/dev/null || missing+=("$2"); }
has_python 'import gi' python3-gi
has_python 'import cairo, gi; gi.require_foreign("cairo")' python3-gi-cairo
has_python 'import PIL' python3-pil
has_python 'import numpy' python3-numpy
has_python 'import gi; gi.require_version("Adw", "1")' gir1.2-adw-1
if [ ${#missing[@]} -gt 0 ]; then
    echo "Some packages are missing. Install them and run this again:"
    echo "  sudo apt install ${missing[*]}"
    exit 1
fi

if [ -n "$font" ]; then
    url=https://github.com/ryanoasis/nerd-fonts/releases/download/v3.5.1/JetBrainsMono.tar.xz
    sum=04d5e8f903693f9dd13e16f867e994834e681eb3c72c0d337a770dcda09010cf
    folder=${XDG_DATA_HOME:-$HOME/.local/share}/fonts/JetBrainsMonoNerd
    temp=$(mktemp -d)
    trap 'rm -rf -- "$temp"' EXIT
    curl -fL --proto '=https' -o "$temp/font.tar.xz" "$url"
    echo "$sum  $temp/font.tar.xz" | sha256sum --check --quiet
    mkdir -p "$folder"
    tar -xJf "$temp/font.tar.xz" -C "$folder" --wildcards '*.ttf'
    fc-cache "$folder"
fi

python3 install.py $terminal

[[ $(fc-list) == *'JetBrainsMono Nerd Font'* ]] || echo "Tip: ./install.sh --font adds the font that the bar and the prompt are drawn with."
for tool in grub-mkfont grub-mkrescue qemu-system-x86_64 xorriso; do
    command -v "$tool" >/dev/null || { echo "Tip: to see boot screens before installing them: sudo apt install grub2-common grub-pc-bin qemu-system-x86 xorriso"; break; }
done
echo
echo "Now log out and in again, then press Super+F12 or run: msb-studio"
