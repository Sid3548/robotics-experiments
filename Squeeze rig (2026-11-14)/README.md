# Squeeze-rig diagnostics

Historical Arduino sketches: `servo_test/servo_test.ino`, `signal_check/signal_check.ino`, and `pin_finder/pin_finder.ino`. Servo-test source records DS3218, separate 6.1 V supply, common ground, GPIO18. ESP32Servo is required; exact core/library versions TBD.

Open the relevant sketch folder in a matching Arduino environment to build/upload. Serial 115200. `servo_test` accepts pulse commands, `s` sweep, `d` detach; `signal_check` accepts 500–2500 µs, `off`, `on`. Inspect source before operating: diagnostic sketches attach PWM at startup and do not use current bridge's known-angle ARM protocol.

Current firmware lives in [esp32-bridge](../esp32-bridge/README.md). Captured force calibration/results: TBD. `.arduino-work/`, build outputs, and Arduino CLI binaries remain local/ignored. No hardware actions were performed during import.
