# Current ESP32 bridge

Current hardware path: ESP32-S3 sensor/servo firmware + laptop control. No LLM inference is wired into these scripts.

- `esp32_bridge/esp32_bridge.ino`: GPIO18 servo, GPIO4 trigger, GPIO5 echo through 1 kΩ / 2 kΩ divider. Serial 115200. Starts disarmed, speed cap 30°/s.
- `host.py`: telemetry reader/manual commands; optional distance-follow behavior.
- `grab.py`: automatic detect/open/wait/close/hold cycle, 5°/s; writes `last_pos.json`.
- `dist_30s_2026-12-20.csv`: 595 timestamp/distance samples, 0.329–30.027 s. Not grasp/force validation.
- `last_pos.json`: saved commanded position, not physical feedback.

Firmware needs matching ESP32 Arduino core + ESP32Servo; laptop needs pyserial. Version pins: TBD. Owner-requested upload: 115200, hold BOOT; exact board/USB settings TBD in existing records.

After uploading and checking wiring, read telemetry from this directory:

```sh
python3 host.py --port /dev/cu.usbserial-0001
```

Replace port with actual device. Confirm physical angle and calibrated travel before any ARM command. `--follow --start <known-angle>` and `grab.py` arm automatically. Saved JSON may be stale after power-off or manual movement. `grab.py --calibrate` still arms and moves; read [hardware notes](../docs/hardware.md) first. Neither firmware upload nor host scripts were run during import.
