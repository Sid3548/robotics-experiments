"""Laptop side ("brain") for esp32_bridge.
  python host.py                 # just print the sensor stream
  python host.py --follow        # hand distance -> servo angle (slow, limited by the ESP32)
Needs: pip install pyserial
"""
import argparse, sys, threading, time
import serial

def parse(line):
    d = {}
    for kv in line.split():
        if "=" in kv:
            k, v = kv.split("=", 1)
            try: d[k] = float(v)
            except ValueError: d[k] = v
    return d

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/cu.usbserial-0001")
    ap.add_argument("--follow", action="store_true", help="map distance 5-40 cm to angle 45-135 deg")
    ap.add_argument("--start", type=float, default=90, help="angle the servo is at right now (for ARM)")
    a = ap.parse_args()
    # dsrdtr/rtscts off and DTR/RTS held low so opening the port does not reset the board
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = a.port, 115200, 0.2
    s.dtr = False; s.rts = False
    s.open()
    send = lambda c: (s.write((c + "\n").encode()), print(">>", c))
    if a.follow:
        send(f"ARM {a.start}")
    # type commands too (ARM 90, A 120, DIS, ...)
    threading.Thread(target=lambda: [send(l.strip()) for l in sys.stdin if l.strip()], daemon=True).start()
    last_cmd = 0
    try:
        while True:
            line = s.readline().decode(errors="replace").strip()
            if not line: continue
            print(line)
            if a.follow and line.startswith("t="):
                d = parse(line).get("dist_cm")
                if isinstance(d, float) and d == d and time.time() - last_cmd > 0.25:
                    d = min(max(d, 5), 40)
                    send(f"A {45 + (d - 5) / 35 * 90:.0f}")
                    last_cmd = time.time()
    except KeyboardInterrupt:
        pass
    finally:
        s.write(b"DIS\n"); s.close(); print("\nDisarmed, port closed.")

if __name__ == "__main__":
    main()
