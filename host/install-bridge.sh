#!/bin/bash
set -euo pipefail
[[ $EUID != 0 ]] || { echo "Run the bridge installer as your normal Linux user."; exit 1; }
cd "$(dirname "$0")"
base="$HOME/.local/share/controller-link"
install -d -m 700 "$base" "$base/run"
install -d "$HOME/.local/bin" "$HOME/.config/systemd/user"
install -m 644 bridge.py inputs.py pc_receiver.py "$base/"
install -m 755 controller-link "$HOME/.local/bin/"
install -m 644 controller-link.service "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable controller-link
systemctl --user restart controller-link
