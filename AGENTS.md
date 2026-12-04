# Porting Controller Link

Use this repo to adapt a controller setup to the hardware someone already owns. Preserve the existing M5GO setup, the standalone Linux CLI, and optional Home Assistant support.

Use plain punctuation in documentation and UI copy. Avoid em dashes.

## Start with the two connections

Identify the input controller, how its receiver will read it, and how the console-facing host will reach the Switch. Ask for exact chip and board revisions when they affect USB or Bluetooth roles. A machine running Home Assistant can also be the console host. Home Assistant is an optional UI and is outside the gameplay data path.

| Available input hardware | First path to try |
| --- | --- |
| Linux console host and a USB data cable | Plug the gamepad into Linux, select local SDL2 input and reserve the Bluetooth adapter for the Switch. |
| Second PC or Raspberry Pi | Pair the gamepad to that computer or connect it by USB. Run the SDL2 helper there and transport stdout over SSH to the Linux console host. |
| Original ESP32 development board with USB serial | Build the display-free ESP32 target. Pair from the CLI or panel. |
| M5GO | Use the M5GO target and its physical controls. |
| Different MCU, OS, USB host, or custom device | Write an adapter that emits the existing frame format over serial or stdout. Keep the console backend intact. |

For a wireless DualSense receiver, check Bluetooth Classic HID host support. Verify the specific USB connector and whether the board supports host, device or serial-only operation. ESP32-S3/C3 BLE support alone does not provide the DualSense Classic link. A wired USB-host receiver is a separate port. A second adapter on the same Linux machine is not automatically isolated: the current console launcher restarts host-wide BlueZ and checks active links. Use USB input locally or put wireless input on independent hardware.

## Input adapter contract

Use the existing public wire identifier, including the M5 prefix, on every receiver. Send a complete ASCII line terminated by LF. Send current state at roughly 60 Hz while connected and send disconnected heartbeats at least every 200 ms when there is no pad. Flush stdout after each report. Diagnostic messages belong on stderr.

```text
M5PAD1 connected pairing right middle left lx ly rx ry
M5PAD1 1 0 8 0 0 2159 1916 2070 2013
M5PAD1 0 0 0 0 0 2159 1916 2070 2013
```

The example connected frame presses Nintendo A. Flags are integers 0 or 1. Button bytes range from 0 to 255. Stick axes range from 0 to 4095 and use the exact neutral centers shown. Positive X is right and positive Y is up. Map buttons by physical position.

| Byte | Bits 0 to 7 |
| --- | --- |
| right | Y, X, B, A, unused, unused, R, ZR |
| middle | Minus, Plus, R-stick click, L-stick click, Home, Capture, unused, unused |
| left | Down, Up, Right, Left, unused, unused, L, ZL |

For serial adapters use 115200 baud, 8N1. The host can send `PAIR\n` and `STATE <phase>\n`. Boards with buttons may send `M5ACTION link\n`, `M5ACTION pair\n` or `M5ACTION stop\n`. A serial receiver should implement PAIR if it exposes pairing in the panel. Command adapters are input-only; their operating system owns controller pairing. Preserve the 600 ms stale-input timeout, disconnected neutral frames, and separate receiver, gamepad and console states. Drop held buttons immediately on unplug or EOF.

## Where to change things

- `host/pc_receiver.py` reads an SDL2 gamepad locally or on a second computer. `host/inputs.py` validates frames and manages serial, local and command modes. Prefer a new external input adapter before changing the wire format.
- `m5go/m5go_receiver/m5go_receiver.ino` shares gamepad handling across original ESP32 boards. Keep display operations and M5 button pins inside the M5GO board guard. Check flash size, partition layout, bootloader offsets and backup support before adding another board to the flasher.
- `host/bridge.py` owns console sessions and the local control socket. `host/install-console.sh` builds the pinned Linux emulator. Porting the console-facing side to another OS or MCU requires a compatible controller implementation and real-console validation.
- `custom_components/controller_link/` is a client of the bridge. Derive controls from receiver capabilities. Keep playing possible with the dashboard closed.

## Verification and publication

1. Run the Python tests, including the SDL virtual-pad test when changing PC input. Exercise held buttons, neutral release, axis sign, pad unplug, process/SSH loss and reconnection.
2. Build both ESP32 targets after changing shared firmware. Enable M5-specific pins only for the M5GO. Back up the entire board and verify the backup before flashing user hardware.
3. On actual hardware, check each hop independently: controller input, Linux report forwarding, Switch pairing, a visible physical button press, and a clean stop. Classify results as hardware-confirmed, compile-tested, or simulated in the README and proof notes.
4. Keep hostnames, addresses, SSH material, paired-device records, Bluetooth captures and full flash backups out of public commits. Use a short allowlisted status sample for public evidence. Keep upstream attribution and license notices when porting.
