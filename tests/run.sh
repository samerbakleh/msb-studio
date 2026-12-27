#!/bin/bash
# Runs the test files side by side, each in a throwaway home folder and a private session bus. Your own desktop is never touched.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT

run() {
    local home=$temp/$1
    mkdir -p "$home"/{run,.config,.local/share}
    chmod 700 "$home/run"
    env -u DISPLAY -u WAYLAND_DISPLAY -u DBUS_SESSION_BUS_ADDRESS -u XDG_DATA_HOME -u XDG_CONFIG_HOME -u XDG_CACHE_HOME \
        HOME="$home" XDG_RUNTIME_DIR="$home/run" PYTHONDONTWRITEBYTECODE=1 \
        dbus-run-session -- python3 -m unittest discover -s tests -p "$1.py" "${@:2}" > "$temp/$1.log" 2>&1
}

declare -A jobs
for file in tests/test_*.py; do
    name=$(basename "$file" .py)
    run "$name" "$@" &
    jobs[$name]=$!
done
failed=0
for name in "${!jobs[@]}"; do
    wait "${jobs[$name]}" || failed=1
    echo "== $name"
    cat "$temp/$name.log"
done
exit $failed
