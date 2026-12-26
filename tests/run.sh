#!/bin/bash
# Runs every test in a throwaway home folder and a private session bus. Your own desktop is never touched.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
home=$(mktemp -d)
trap 'rm -rf -- "$home"' EXIT
mkdir -p "$home"/{run,.config,.local/share}
chmod 700 "$home/run"
env -u DISPLAY -u WAYLAND_DISPLAY -u DBUS_SESSION_BUS_ADDRESS -u XDG_DATA_HOME -u XDG_CONFIG_HOME -u XDG_CACHE_HOME \
    HOME="$home" XDG_RUNTIME_DIR="$home/run" PYTHONDONTWRITEBYTECODE=1 \
    dbus-run-session -- python3 -m unittest discover -s tests "$@"
