# DualSense to Switch 2 on Linux

Play Nintendo Switch 2 with a PS5 DualSense. A Linux host forwards controller input over Bluetooth and appears to the Switch as a Pro Controller.

![DualSense input reaches Linux through an M5GO or another compatible device. Linux connects to the Switch 2 over Bluetooth. Home Assistant is optional.](docs/architecture.svg)

**[Install and pair](docs/setup.md)** · [Optional Home Assistant panel](docs/setup.md#optional-home-assistant-panel) · [Hardware proof](docs/hardware-proof.md)

## Choose an input receiver

| Hardware | Input to Linux | Tested |
| --- | --- | --- |
| [M5Stack M5GO](docs/setup.md#m5go-or-original-esp32-devkit) | Wireless DualSense → M5GO → USB serial | Gameplay on a physical Switch 2 |
| [Original ESP32 DevKit](docs/setup.md#m5go-or-original-esp32-devkit) | Wireless DualSense → ESP32 → USB serial | Firmware build |
| [Linux host only](docs/setup.md#local-linux-pc-with-usb) | DualSense → USB cable | Virtual SDL controller and local stream |
| [Second PC or Raspberry Pi](docs/setup.md#second-pc-or-raspberry-pi-over-ssh) | USB or Bluetooth gamepad → SSH | Command transport only |
| [Or any other device](AGENTS.md#input-adapter-contract) | Send controller frames to Linux over serial or stdout | Requires a compatible adapter implementation |

The console host needs a compatible Bluetooth Classic adapter. Gameplay continues with the dashboard closed.

[MIT license](LICENSE) · [Dependencies and credits](docs/setup.md#tests-and-credits)
