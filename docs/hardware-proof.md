# Hardware proof

On **4 December 2026**, the project owner played on a physical Nintendo Switch 2 with a PS5 DualSense using the M5GO → Linux bridge and confirmed it worked. The Home Assistant button check was also manually confirmed on the console during the first session.

## What was measured

The test used an original ESP32 M5GO connected over USB serial to Ubuntu 22.04. Linux ran BlueZ 5.64 with an Intel `8087:0a2b` adapter. The console paired with the Linux host as a Pro Controller.

These are two read-only samples from the live bridge on that hardware. Times are UTC. The counters come from the Classic Pro Controller backend. The public capture includes only timestamps, connection flags and report counters. The optional button-check confirmation applied to an earlier session. [Raw JSON samples](hardware-sample.jsonl).

| Time | M5GO sending reports | DualSense connected | Switch session | Reports sent | Reports received |
| --- | --- | --- | --- | ---: | ---: |
| 11:10:32 | Yes | Yes | Connected and initialized | 36,001 | 3,265 |
| 11:10:35 | Yes | Yes | Connected and initialized | 36,193 | 3,283 |

In those three seconds the backend sent **192** reports and received **18**. The counters show two-way traffic. The owner's separate on-console observation establishes that input was usable in play. These samples do not measure end-to-end input latency.

## Repeat the physical check

1. Connect the input device, pair the Linux host with the Switch, and run `~/.local/bin/controller-link status`. Check the gamepad and Switch states independently.
2. Open the Switch controller button-test screen. Press and release **circle** on a physical DualSense. Look for Nintendo **A** to press and release; move each stick in the console calibration screen.
3. Run `~/.local/bin/controller-link proof` to print two timestamped samples three seconds apart, or watch the sent/received counters on the optional Home Assistant panel. The panel's **Send A press** checks only the Linux-to-console side; it bypasses the physical pad.
4. End the console session and check that the Switch disconnects while the input receiver remains available.

The table describes the M5GO setup. For the other input paths, see the validation levels in the [hardware table](../README.md#choose-an-input-receiver).
