# DualSense to Switch 2 on Linux

Use a PS5 DualSense on Nintendo Switch 2 through a Linux Bluetooth host. Read the controller on that host over USB, pair it wirelessly with a second computer, or use a Bluetooth-capable microcontroller. The Linux service keeps forwarding input with the dashboard closed. **Home Assistant is optional.**

```text
DualSense ──► input receiver ──► Linux bridge ── Bluetooth ──► Switch 2
             USB / serial / SSH       ▲
                              CLI or Home Assistant
```

**Verified on a physical Switch 2 with an original ESP32 M5GO and an Intel Bluetooth adapter.** Read the hardware results, including a live capture showing 192 outgoing reports and 18 incoming reports over three seconds. [Hardware proof](docs/hardware-proof.md)

## Choose an input receiver

| Hardware available | How the DualSense connects | Validation |
| --- | --- | --- |
| M5Stack M5GO | Bluetooth to M5GO, USB serial to Linux | Physical gameplay confirmed |
| Original ESP32 DevKit with USB serial | Bluetooth to ESP32, USB serial to Linux | Display-free firmware compile-tested |
| Linux console host and a USB data cable | USB directly to the host, SDL2 input | Virtual SDL controller and local stream tested |
| Second PC or Raspberry Pi | USB or Bluetooth to the second computer, input over SSH | Command transport tested with an input process; physical two-PC gameplay unverified |
| Other hardware | Implement the serial or stdout input protocol | [Porting guide and wire format](AGENTS.md) |

Every route uses a Linux console host within Bluetooth range of the Switch, with systemd, Python 3.10+, BlueZ, and a compatible Bluetooth Classic adapter. The installer targets Ubuntu 22.04 with APT. Reconnection behavior varies by radio. The console launcher restarts host-wide BlueZ, so use a separate computer or microcontroller for wireless input. A local USB gamepad avoids sharing the Linux Bluetooth service.

## 1. Set up the Linux bridge

```sh
git clone https://github.com/PraneelBhatia/dualsense-switch2-linux.git
cd dualsense-switch2-linux
ls /sys/class/bluetooth
sudo bash host/install-console.sh hci0
bash host/install-bridge.sh
```

Use the adapter name from your machine. The installer records its Bluetooth address so a changed adapter index cannot silently select a different radio. The console backend starts on demand. A console session temporarily restarts the **host-wide** Bluetooth service in compatibility mode. The upstream launcher checks for existing Bluetooth connections and restores the service at session end. Consider this when choosing a host that also uses Bluetooth for other devices.

For a headless host that should run the user service after logout or reboot, enable lingering for the bridge account with `sudo loginctl enable-linger "$USER"`.

## 2. Set up one input path

### Local Linux PC with USB

Connect the DualSense to the host over a USB **data** cable. On Ubuntu install `python3-sdl2` and `libsdl2-2.0-0`; verify `/usr/bin/python3 -c 'import sdl2'` works for the service user. The helper selects the first SDL-mapped gamepad and handles unplug/replug.

```sh
mkdir -p ~/.config/controller-link
echo CONTROLLER_LINK_INPUT=local > ~/.config/controller-link/input.env
systemctl --user restart controller-link
~/.local/bin/controller-link status
```

### Second PC or Raspberry Pi over SSH

Pair the DualSense using the input computer's Bluetooth settings or use USB. Install Python 3, PySDL2 and the SDL2 runtime there. Copy `host/pc_receiver.py` to that computer. Run it there and check for lines beginning with `M5PAD1 1` when the gamepad is connected. Stop the manual check with Ctrl-C.

On the Linux console host, make sure your bridge user can SSH into the input computer noninteractively, using a previously verified host key. Create the following launcher, replacing `input-pc` with your SSH alias and the script path with its location on that computer:

```sh
mkdir -p ~/.config/controller-link
cat > ~/.config/controller-link/input-command <<'SH'
#!/bin/sh
exec ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 input-pc /usr/bin/python3 /path/to/pc_receiver.py
SH
chmod 700 ~/.config/controller-link/input-command
echo CONTROLLER_LINK_INPUT=command > ~/.config/controller-link/input.env
systemctl --user restart controller-link
~/.local/bin/controller-link status
```

On other operating systems, use their SSH server and an appropriate Python executable and script path. Physical validation here used Linux as the console host.

The same command mode supports a custom executable that writes the documented frames to stdout. Only the console host needs the Linux emulator. The input computer needs access to its gamepad under the account running the helper. For example, desktop-session device permissions can differ from SSH-session permissions.

### M5GO or original ESP32 DevKit

Use the default serial mode. If switching from another input mode, set `CONTROLLER_LINK_INPUT=serial` in `~/.config/controller-link/input.env`. Install Arduino CLI on the Linux host for the one-time build. [Arduino CLI installation](https://arduino.github.io/arduino-cli/latest/installation/).


Plug in the board and run `ls -l /dev/serial/by-id/`. Set `M5GO_PORT` to its actual serial-device path. Your Linux account needs read/write access. On Ubuntu this is usually provided by the `dialout` group after a fresh login.

Run these commands from the repository root:

```sh
sudo apt-get install python3-venv
python3 -m venv "$HOME/.local/share/controller-link/flasher"
. "$HOME/.local/share/controller-link/flasher/bin/activate"
python -m pip install 'esptool==4.8.1'

arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli config add board_manager.additional_urls https://raw.githubusercontent.com/ricardoquesada/esp32-arduino-lib-builder/master/bluepad32_files/package_esp32_bluepad32_index.json
arduino-cli core update-index
arduino-cli core install esp32-bluepad32:esp32@4.1.0
arduino-cli lib install M5GFX@0.2.32
# Choose one board. Use esp32 for a classic DevKit with no M5 display or buttons.
RECEIVER_BOARD=m5go bash m5go/build-receiver.sh

export M5GO_PORT=/dev/serial/by-id/YOUR_RECEIVER
bash host/flash-receiver.sh "$M5GO_PORT"
```

Flashing replaces the app on the selected ESP32. The tested flash layout is for the original ESP32 with USB serial. The script first reads the entire flash, verifies it against the board, and prints the backup path. It then writes and verifies the receiver firmware. Backups stay under `~/.local/share/controller-link/backups/`. Keep the backup private because it may include settings from the previous firmware.

## 3. Pair and play

1. For a serial receiver, hold **Create + PS** until the light bar flashes, then run `~/.local/bin/controller-link pair-pad`. The left M5GO button does the same thing. With PC input, connect or pair the gamepad in the input computer’s OS instead.
2. On the Switch 2, open **Controllers → Change Grip/Order**. Run `~/.local/bin/controller-link pair-switch` or hold the **middle M5GO button** for one second and release. When the Pro Controller appears, press **L1 + R1** on the DualSense.
3. Try the D-pad on the console. For later sessions, turn on the DualSense with the Switch awake. The bridge attempts the saved console when the pad reconnects. Use `reconnect` or `stop` in the CLI for any input. On the M5GO, tap the **middle button** to retry or press the **right button** to stop.

Face buttons map by position: circle → A, cross → B, square → Y, triangle → X. The receiver also forwards sticks, D-pad, shoulders, triggers, stick clicks, Create, Options and PS. Motion, vibration, adaptive triggers and audio are outside the current input implementation.

### Linux controls

The CLI works over a private Unix socket on the host. Pairing commands take effect immediately; prerequisites are the same as for the physical buttons.

```sh
~/.local/bin/controller-link status
~/.local/bin/controller-link proof
~/.local/bin/controller-link pair-pad
~/.local/bin/controller-link pair-switch
~/.local/bin/controller-link reconnect
~/.local/bin/controller-link stop
```

For a console-side check, open the Switch button-test screen and run `~/.local/bin/controller-link test` to send one A press. To test the full path, press a physical DualSense button and watch the Switch screen.

## Optional Home Assistant panel

The admin-only **Controller Link** sidebar panel shows the DualSense and Switch connections separately. It can start pairing, reconnect, end a session and send the test press. The Linux service keeps forwarding input when you close the dashboard.

For **Home Assistant Container on the same host**:

1. Copy `custom_components/controller_link/` into the Home Assistant configuration directory under `custom_components/`.
2. Add the following top-level entry to `configuration.yaml`:

   ```yaml
   controller_link:
   ```

3. Add a bind mount to the Home Assistant container's existing volumes. Substitute the absolute home directory of the account running the bridge:

   ```yaml
   volumes:
     - /home/YOUR_USER/.local/share/controller-link/run:/run/controller-link:ro
   ```

4. Recreate the Home Assistant container to apply the mount, sign in as an administrator and open **Controller Link**. The default root-running Home Assistant container can access the private socket. For a non-root container, the process needs the bridge user's UID or equivalent local socket access.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| M5GO missing | Check the USB data cable, serial-device permissions and `M5GO_PORT` in `~/.config/controller-link/receiver.env`. |
| USB detected, receiver waiting | The USB interface exists, but the firmware hasn't sent a valid report. Check the flashed sketch and close any serial monitor. |
| DualSense connected, Switch disconnected | The input side is ready. Wake the console and choose Reconnect. If it fails, reopen Change Grip/Order and start a fresh pairing. |
| Panel says bridge unavailable | Check `systemctl --user status controller-link`, the shared directory mount and container permissions. The Linux CLI can isolate a container issue. |
| Pairing service unavailable | Check `systemctl status controller-link-start.socket` and `journalctl --user -u controller-link`. |

## Tests and credits

Run `python3 -m unittest discover -s tests -v` for session lifecycle tests. They exercise disconnects and cancellation using local sockets. Testing a new adapter still requires a console.

The Linux console emulation comes from **wozt/pcble2gamepad**. The installer builds its Classic Pro Controller backend from a pinned revision and runs the upstream wire-protocol tests. DualSense input comes from **Bluepad32**, with **M5GFX** driving the receiver display. [Console backend and adapter validation](https://github.com/wozt/pcble2gamepad/tree/adb16415a03e4ab9de60c8fb49382b1b059a706a) · [Bluepad32](https://github.com/ricardoquesada/bluepad32) · [M5GFX](https://github.com/m5stack/M5GFX).

Original project source is released under the [MIT License](LICENSE). Dependencies are fetched separately and retain their own licenses. In particular, Bluepad32 uses BlueKitchen's BTstack, which has separate commercial-use terms. [Backend license](https://github.com/wozt/pcble2gamepad/blob/adb16415a03e4ab9de60c8fb49382b1b059a706a/LICENSE) · [Bluepad32 license](https://github.com/ricardoquesada/bluepad32/blob/main/LICENSE) · [BTstack license](https://github.com/bluekitchen/btstack/blob/master/LICENSE).
