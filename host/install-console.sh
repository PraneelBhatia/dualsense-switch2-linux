#!/bin/bash
# Install the Switch-side Bluetooth backend for Ubuntu 22.04 and compatible systemd hosts.
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run this installer with sudo."; exit 1; }
revision=adb16415a03e4ab9de60c8fb49382b1b059a706a
account=${SUDO_USER:?Run this script with sudo from the account that will use the bridge}
adapter=${1:-hci0}
[[ $adapter =~ ^hci[0-9]+$ && -d /sys/class/bluetooth/$adapter ]] || { echo "Invalid adapter: $adapter"; exit 1; }
address=$(busctl --system get-property org.bluez "/org/bluez/$adapter" org.bluez.Adapter1 Address | cut -d '"' -f2)
[[ $address =~ ^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$ ]] || { echo "Could not read adapter address"; exit 1; }
uid_number=$(id -u "$account")
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
apt-get install -y --no-install-recommends git gcc pkg-config libglib2.0-dev libjson-glib-dev libbluetooth-dev bluez
git -C "$build" init -q
git -C "$build" fetch -q --depth=1 https://github.com/wozt/pcble2gamepad.git "$revision"
git -C "$build" checkout -q --detach FETCH_HEAD
cd "$build"
[[ $(git rev-parse HEAD) == "$revision" ]]
dest=/usr/local/libexec/controller-link
install -d -m 755 "$dest"
# This pinned upstream revision uses g_chmod without including its declaration.
sed -i '/^#define _GNU_SOURCE$/a #include <glib/gstdio.h>' poc/pro-controller.c
gcc -std=gnu11 -O2 poc/pro-controller.c poc/protocol.c poc/control.c src/ipc.c -o backend $(pkg-config --cflags --libs gio-unix-2.0 json-glib-1.0 bluez)
gcc -std=gnu11 poc/test-protocol.c poc/protocol.c -o wire-test $(pkg-config --cflags --libs gio-2.0)
./wire-test
install -m 755 backend "$dest/pcble2gamepad-controller-backend"
install -m 644 poc/pro-controller.xml "$dest/"
if [[ -x /usr/libexec/bluetooth/bluetoothd ]]; then
    install -m 755 poc/run-classic.sh "$dest/run-classic.sh"
else
    test -x /usr/lib/bluetooth/bluetoothd
    sed 's@/usr/libexec/bluetooth/bluetoothd@/usr/lib/bluetooth/bluetoothd@g' poc/run-classic.sh > "$dest/run-classic.sh"
    chmod 755 "$dest/run-classic.sh"
fi
install -d -m 755 /etc/controller-link
printf '%s\n' "$adapter" > /etc/controller-link/adapter
printf '%s\n' "$address" > /etc/controller-link/address
cat > "$dest/start" <<'START'
#!/bin/bash
set -euo pipefail
IFS= read -r -t 3 command
args=()
if [[ $command =~ ^reconnect\ (([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2})$ ]]; then
    args=(--reconnect "${BASH_REMATCH[1]}")
elif [[ $command != pair ]]; then
    echo "Unknown session action"; exit 2
fi
exec 9>/run/controller-link-session.lock
flock -n 9 || { echo "A controller session is already running"; exit 1; }
exec /usr/local/libexec/controller-link/run-classic.sh "$(cat /etc/controller-link/adapter)" --expect-primary-address "$(cat /etc/controller-link/address)" --desktop --profile pro "${args[@]}"
START
chmod 755 "$dest/start"
cat > /etc/systemd/system/controller-link-start.socket <<UNIT
[Unit]
Description=Controller Link session requests
[Socket]
ListenStream=/run/controller-link-start.sock
SocketUser=$account
SocketMode=0600
Accept=yes
MaxConnections=1
RemoveOnStop=yes
[Install]
WantedBy=sockets.target
UNIT
cat > /etc/systemd/system/controller-link-start@.service <<UNIT
[Unit]
Description=Switch Pro Controller session
[Service]
Environment=PKEXEC_UID=$uid_number
ExecStart=$dest/start
StandardInput=socket
StandardOutput=socket
StandardError=inherit
UNIT
systemctl daemon-reload
systemctl enable --now controller-link-start.socket
echo "Console pairing backend installed. Start pairing from the M5GO, CLI, or optional panel."
