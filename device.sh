#!/bin/bash
# Sets the speed limit, the battery limit and the strong fans, and keeps both limits after a restart.
#   sudo bash device.sh SPEED BATTERY on|off      SPEED and BATTERY are percentages, or - to leave one alone
#   sudo bash device.sh --undo                    back to how the laptop came
# Limits of 100 also remove the file that this script installs.
set -Eeuo pipefail
export PATH=${TEST_PATH:-/usr/sbin:/usr/bin:/sbin:/bin}

ROOT=${ROOT:-}   # only the tests set this
SPEED_FILE=/sys/devices/system/cpu/intel_pstate/max_perf_pct
batteries=("$ROOT"/sys/class/power_supply/BAT*)     # the first one, like studio/device.py
BATTERY_FILE=${batteries[0]#"$ROOT"}/charge_control_end_threshold
FANS_FILE=/sys/devices/platform/msi-ec/cooler_boost
UNIT=msb-studio-device.service
UNIT_FILE=$ROOT/etc/systemd/system/$UNIT

[ -n "$ROOT" ] || [ "$EUID" -eq 0 ] || { echo "Run it with sudo."; exit 1; }

speed=${1:-} battery=${2:-} fans=${3:-}
if [ "$speed" = --undo ]; then     # everything that this laptop has goes back to how it came
    speed=- battery=- fans=-
    [ ! -e "$ROOT$SPEED_FILE" ] || speed=100
    [ ! -e "$ROOT$BATTERY_FILE" ] || battery=100
    [ ! -e "$ROOT$FANS_FILE" ] || fans=off
fi
in_range() { [ "$1" = - ] || { [[ $1 =~ ^[1-9][0-9]{1,2}$ ]] && [ "$1" -ge "$2" ] && [ "$1" -le 100 ]; }; }
if ! in_range "$speed" 40 || ! in_range "$battery" 50 || [[ ! $fans =~ ^(on|off|-)$ ]]; then
    echo "Usage: device.sh SPEED(40-100) BATTERY(50-100) on|off, or device.sh --undo"
    exit 2
fi

put() { [ "$1" = - ] || echo "$1" > "$ROOT$2"; }
put "$speed" "$SPEED_FILE"
put "$battery" "$BATTERY_FILE"
put "$fans" "$FANS_FILE"

# A limit of 100 is no limit, so there is nothing to repeat at startup.
lines=
keep() { case $1 in -|100) ;; *) lines+="ExecStart=-/bin/sh -c 'echo $1 > $2'"$'\n' ;; esac; }
keep "$speed" "$SPEED_FILE"
keep "$battery" "$BATTERY_FILE"

if [ -n "$lines" ]; then
    cat > "$UNIT_FILE" <<END
[Unit]
Description=MSB Studio: processor speed and battery limits
After=systemd-modules-load.service thermald.service power-profiles-daemon.service

[Service]
Type=oneshot
$lines
[Install]
WantedBy=multi-user.target
END
    chmod 644 "$UNIT_FILE"
    systemctl daemon-reload
    systemctl enable --quiet "$UNIT"
elif [ -f "$UNIT_FILE" ]; then
    systemctl disable --quiet "$UNIT"
    rm -f "$UNIT_FILE"
    systemctl daemon-reload
fi
echo "Done."
