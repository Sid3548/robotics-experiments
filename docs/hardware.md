# Hardware and operating notes

Evidence: `esp32-bridge/esp32_bridge/esp32_bridge.ino`, `host.py`, `grab.py`; historical `Squeeze rig (2026-11-14)/servo_test/servo_test.ino`; `gripper_center/gripper_center.ino`; top-level load-cell SVG. Exact ESP32-S3 DevKitC-1 N8R8 and CP2102 identification remain TBD in source files; these were the owner's requested inventory labels.

## Current wiring

| Function | Connection | Evidence / limits |
|---|---|---|
| Servo PWM | GPIO18 | ESP32Servo, 50 Hz, 500–2500 µs mapped to 0–180° |
| HC-SR04 trigger | GPIO4 | 10 µs trigger pulse |
| HC-SR04 echo | GPIO5 through 1 kΩ / 2 kΩ divider | Firmware comment specifies divider for 5 V echo; assembly confirmation TBD |
| Servo power | Separate supply, common GND | Historical DS3218 sketch records 6.1 V; present supply/servo rating TBD |
| Laptop serial | UART; 115200 baud | Python default `/dev/cu.usbserial-0001`; actual port must be checked |
| Load cell / HX711 | Pins TBD | Diagram only; current bridge has no force acquisition |

Requested upload procedure: select matching ESP32-S3 board, upload at 115200, hold BOOT. Board settings, USB mode, and exact BOOT/reset timing are TBD in existing records. Serial baud 115200 is confirmed; successful upload is not newly verified.

## Current bridge protocol

Newline-terminated commands:

| Command | Behavior |
|---|---|
| `ARM <deg>` | Attach signal at stated current angle; clamp into current limits |
| `DIS` | Detach servo signal |
| `A <deg>` | Request target; requires armed state |
| `SPD <deg/s>` | Clamp speed to 1–30°/s; default 20 |
| `LIM <lo> <hi>` | Set angle bounds, clamped into 0–180°; default 20–160° |
| `?` | Print status/help |

Firmware sends `t`, `dist_cm`, `armed`, `pos`, `target` about every 50 ms. Ultrasound timeout is 25 ms; missing echo becomes `nan`. `pos` is software command state, not measured angle. `DIS` removes PWM; physical limp behavior depends on servo hardware.

1. Confirm physical angle and mechanical limits before arming. Limit changes do not measure or establish position.
2. Keep signal off at boot: current bridge deliberately does not attach in `setup()`.
3. ARM at a known physical angle inside configured limits. ARM directly initializes the pulse; the movement ramp cannot protect an incorrect initial angle.
4. Use calibrated limits and speed ≤30°/s. CAD gripper documentation requires staying inside its measured end stops; the bridge's generic defaults are not CAD calibration.
5. `host.py` without `--follow` only reads telemetry until manual commands arrive. Ctrl-C sends `DIS`.
6. `host.py --follow --start <known-angle>` arms automatically and maps 5–40 cm to 45–135°. Confirm travel first.
7. `grab.py` arms automatically from `last_pos.json` or fallback 125°. A saved command is not proof of actual angle after power loss, manual motion, or detachment.

`grab.py`: 85° open / 135° closed, 5°/s opening/closing; steady object at 6–20 cm for 0.3 s triggers opening, then a 10 s ready period and close/hold. Enter releases; Ctrl-C saves software position and disarms. These constants are source settings, not certified safe limits for another assembly. It writes `last_pos.json`; it was not run during this import.

## Historical sketches

`servo180` attaches at boot and commands 90° immediately. `gripper_center` attaches at boot at 1500 µs. Squeeze-rig diagnostics also attach at boot; they do not implement the current known-angle ARM protocol. Preserve as historical tools and assess before flashing.

Load-cell SVG: one end fixed to jaw bracket, free end carries pad, 1–2 mm gap from jaw, 1 kg cell into HX711. This is a design diagram; calibration, wiring pins, and force-controller results are TBD.
