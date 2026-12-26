#!/bin/bash
# Removes MSB Studio and puts the desktop back as it was.   --dry-run only lists what would change.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

[ "$EUID" -ne 0 ] || { echo "Run it as yourself, without sudo. It asks for the password only if it is needed."; exit 1; }

# These two were installed with the password, so they need it to go away.
if [ "${1:-}" != --dry-run ]; then
    if [ -f /etc/systemd/system/msb-studio-device.service ]; then
        echo "Removing the processor and battery limits:"
        sudo bash device.sh --undo
    fi
    if [ -f /etc/default/grub.before-msb-studio ]; then
        echo "Putting the old boot screen back:"
        sudo bash grub-install.sh --undo
    fi
fi
python3 uninstall.py "$@"
