# Horn-centering utility

Historical `gripper_center.ino`, GPIO18, ESP32Servo, serial 115200. Open sketch in a matching Arduino ESP32 environment; exact versions and board selection TBD.

Startup attaches immediately and commands 1500 µs. Serial commands: integer 700–2300 µs (clamped), `c` centre, `d` detach, `a` reattach at last software pulse. Movement steps 10 µs every 20 ms. This is commanded position, not physical feedback; boot centering can move the mechanism.

Date and physical fit result: TBD. Current disarmed-at-boot firmware: [esp32-bridge](../esp32-bridge/README.md). No flashing or motion during import.
