# DualSense to Switch 2 on Linux

Play Nintendo Switch 2 with a PS5 DualSense. A Linux host forwards controller input over Bluetooth and appears to the Switch as a Pro Controller.

![Tested setup: DualSense over Bluetooth to an M5GO, USB serial to Linux, then Bluetooth to Switch 2. Optional Home Assistant controls the Linux bridge.](docs/architecture.svg)

**[Install and pair](docs/setup.md)** · [Optional Home Assistant panel](docs/setup.md#optional-home-assistant-panel) · [Hardware proof](docs/hardware-proof.md)

## Choose an input receiver

| Hardware | Input to Linux | Tested |
| --- | --- | --- |
| [M5Stack M5GO](docs/setup.md#m5go-or-original-esp32-devkit) | Wireless DualSense → M5GO → USB serial | Gameplay on a physical Switch 2 |
| [Original ESP32 DevKit](docs/setup.md#m5go-or-original-esp32-devkit) | Wireless DualSense → ESP32 → USB serial | Firmware build |
| [Linux host only](docs/setup.md#local-linux-pc-with-usb) | DualSense → USB cable | Virtual SDL controller and local stream |
| [Second PC or Raspberry Pi](docs/setup.md#second-pc-or-raspberry-pi-over-ssh) | USB or Bluetooth gamepad → SSH | Command transport only |

The console host needs a compatible Bluetooth Classic adapter. Gameplay continues with the dashboard closed. For other boards or input devices, see the [porting guide and wire format](AGENTS.md).

[MIT license](LICENSE) · [Dependencies and credits](docs/setup.md#tests-and-credits)
