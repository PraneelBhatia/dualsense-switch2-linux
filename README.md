# DualSense to Switch 2 on Linux

Play Nintendo Switch 2 with a wireless PS5 DualSense. An M5Stack M5GO receives the controller, and a Linux host presents it to the console as a Nintendo Switch Pro Controller. After setup you can pair and play using the buttons on the M5GO. **Home Assistant is optional.**

```text
DualSense ── Bluetooth ──► M5GO ── USB serial ──► Linux ── Bluetooth ──► Switch 2
                                                    ▲
                                           CLI or Home Assistant
```

The working setup used an original ESP32 M5GO, Ubuntu 22.04 on x86-64, BlueZ 5.64 and an Intel Bluetooth adapter with USB ID `8087:0a2b`. Gameplay was confirmed on a physical Switch 2. Other radios may pair successfully but behave differently when reconnecting. The M5GO is required for the wireless input path implemented here.

## What you need

- A DualSense, a Switch 2 and a Linux host within Bluetooth range of the Switch.
- An M5GO with the original ESP32 and a **USB data cable**. The receiver uses Bluetooth Classic.
- A Linux host running systemd, Python 3.10 or later, BlueZ, and a Bluetooth Classic adapter. The installer targets Ubuntu 22.04 with APT; it installs a local system service and a user service.
- Arduino CLI on the Linux host for the one-time firmware build. [Arduino CLI installation](https://arduino.github.io/arduino-cli/latest/installation/).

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

## 2. Build and flash the M5GO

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
bash m5go/build-receiver.sh

export M5GO_PORT=/dev/serial/by-id/YOUR_RECEIVER
bash host/flash-receiver.sh "$M5GO_PORT"
```

Flashing replaces the app on the M5GO. The script first reads the entire flash, verifies it against the board, and prints the backup path. It then writes and verifies the receiver firmware. Backups stay under `~/.local/share/controller-link/backups/`. Keep the backup private because it may include settings from the previous firmware.

## 3. Pair and play

1. Hold **Create + PS** until the DualSense light bar flashes. Press the **left M5GO button** to open its 60-second pairing window. The receiver screen shows **Connected** when the pad has paired.
2. On the Switch 2, open **Controllers → Change Grip/Order**. Hold the **middle M5GO button** for one second, then release. When the Pro Controller appears, press **L1 + R1** on the DualSense.
3. Try the D-pad on the console. For later sessions, turn on the DualSense with the Switch awake. The bridge attempts the saved console when the pad reconnects. Tap the **middle button** to retry, or hold it to pair again. The **right button** ends the console session.

Face buttons map by position: circle → A, cross → B, square → Y, triangle → X. The receiver also forwards sticks, D-pad, shoulders, triggers, stick clicks, Create, Options and PS. Motion, vibration, adaptive triggers and audio are outside the current input implementation.

### Linux controls

The CLI works over a private Unix socket on the host. Pairing commands take effect immediately; prerequisites are the same as for the physical buttons.

```sh
~/.local/bin/controller-link status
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
