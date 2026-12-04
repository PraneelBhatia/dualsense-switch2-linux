#!/bin/bash
# Back up the entire M5GO before replacing its firmware.
set -euo pipefail
umask 077
base="$HOME/.local/share/controller-link"
port=${1:?Usage: flash-receiver.sh /dev/serial/by-id/YOUR_RECEIVER}
[[ $port =~ ^/dev/[[:alnum:]_./:+-]+$ && -c $port ]] || { echo "Expected a serial device path"; exit 1; }
[[ -r $port && -w $port ]] || { echo "Receiver USB access required"; exit 1; }
exec 9>"$base/flash.lock"
flock -n 9 || { echo "A firmware operation is already running."; exit 1; }
tool=("$base/flasher/bin/python" -m esptool --chip esp32 --port "$port" --baud 460800)
cd "$base/firmware"
sha256sum -c SHA256SUMS
systemctl --user stop controller-link
trap 'systemctl --user start controller-link' EXIT
install -d -m 700 "$base/backups"
backup=$(mktemp -d "$base/backups/m5go-XXXXXXXX")
"${tool[@]}" flash_id
"${tool[@]}" read_flash 0 ALL "$backup/original.bin"
"${tool[@]}" verify_flash 0 "$backup/original.bin"
(cd "$backup" && sha256sum original.bin > SHA256SUMS)
echo "Verified original firmware: $backup/original.bin"
parts=(0x1000 m5go_receiver.ino.bootloader.bin 0x8000 m5go_receiver.ino.partitions.bin 0xe000 boot_app0.bin 0x10000 m5go_receiver.ino.bin)
"${tool[@]}" write_flash --flash_mode dio --flash_freq 40m --flash_size detect "${parts[@]}"
"${tool[@]}" verify_flash --flash_mode dio --flash_freq 40m --flash_size detect "${parts[@]}"
install -d -m 700 "$HOME/.config/controller-link"
printf 'M5GO_PORT=%s\n' "$port" > "$HOME/.config/controller-link/receiver.env"
