# Superseded direct-servo sketch

Historical `servo180/servo180.ino`; current path is [esp32-bridge](../esp32-bridge/README.md). Exact historical date/result: TBD.

Arduino ESP32 + ESP32Servo, serial 115200; default GPIO18. Commands: `A<deg>`, `U<us>`, `P<gpio>`, `D`. Pulse range 500–2500 µs. Startup immediately attaches and commands 90°; direct commands have no speed ramp. Do not substitute this for the current known-angle ARM/speed-limited firmware. Build by opening the nested sketch folder in the matching Arduino environment; versions TBD. Not run during import.
