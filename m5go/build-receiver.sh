#!/bin/bash
# Requires the Bluepad32 Arduino core and M5GFX. See README for installation.
set -euo pipefail
cd "$(dirname "$0")"
base="$HOME/.local/share/controller-link"
out=${1:-"$base/firmware"}
case "${RECEIVER_BOARD:-m5go}" in
    m5go) fqbn=esp32-bluepad32:esp32:m5stack-core-esp32 ;;
    esp32) fqbn=esp32-bluepad32:esp32:esp32 ;;
    *) echo "Use RECEIVER_BOARD=m5go or esp32."; exit 2 ;;
esac
mkdir -p "$out"
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
arduino-cli compile --fqbn "$fqbn" --output-dir "$build" m5go_receiver
properties=$(arduino-cli compile --show-properties --fqbn "$fqbn" m5go_receiver)
platform=$(sed -n 's/^runtime.platform.path=//p' <<< "$properties")
install -d "$out"
install -m 644 "$build"/m5go_receiver.ino{,.bootloader,.partitions}.bin "$platform/tools/partitions/boot_app0.bin" "$out/"
(cd "$out" && sha256sum m5go_receiver.ino{,.bootloader,.partitions}.bin boot_app0.bin > SHA256SUMS)
