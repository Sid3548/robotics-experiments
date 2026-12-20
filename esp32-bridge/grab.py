"""Grab behaviour for esp32_bridge (laptop = brain, ESP32 enforces speed/limits).

Cycle:
  WAIT   arm closed. Watches for an object 6-20 cm away (<6 cm = the arm itself, ignored),
         steady for 0.3 s.
  OPEN   opens SLOWLY (OPEN_SPEED deg/s) to OPEN_DEG.
  READY  waits 10 s with the arm open (put the object in).
  CLOSE  closes slowly to CLOSED_DEG (grab).
  HOLD   holds. Press Enter to release: opens slowly, closes, back to WAIT.
Sensor readings are ignored while the arm is moving (sensor sits on the servo).
Ctrl-C at any time: DIS (servo limp) and exit.

  /opt/anaconda3/bin/python3 grab.py --calibrate     # ARM near closed, open 10 deg, stop
  /opt/anaconda3/bin/python3 grab.py                 # run the behaviour
"""
import argparse, sys, threading, time
import serial, json, os
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'last_pos.json')
def load_pos(default):
    try: return float(json.load(open(STATE))['pos'])
    except Exception: return default
def save_pos(p):
    if p is not None: json.dump({'pos': round(p,1), 'saved': time.time()}, open(STATE,'w'))

CLOSED_DEG = 135     # fully closed (Nov clamp test: 2000 us = closed). Never commanded beyond this.
ARM_DEG    = 125     # first ARM angle: slightly open, so any start-up jump goes toward OPEN
OPEN_DEG   = 85      # open position (50 deg open). Adjust after calibration.
OPEN_SPEED = 5       # deg/s while opening (slow; Sid: 10 was too fast)
CLOSE_SPEED = 5      # deg/s while closing
NEAR, FAR  = 6.0, 20.0
READY_S    = 10.0

class Bridge:
    def __init__(self, port):
        s = serial.Serial(); s.port, s.baudrate, s.timeout = port, 115200, 0.2
        s.dtr = False; s.rts = False; s.open(); self.s = s
        self.pos = None; self.target = None; self.dist = float("nan")
        # opening the port may reboot the ESP32: wait for its ready banner (or telemetry) first
        t = time.time(); ok = False
        while time.time() - t < 5:
            l = s.readline().decode(errors="replace")
            if "esp32_bridge ready" in l: ok = True; break
            if l.startswith("t=") and time.time() - t > 2.5: ok = True; break
        time.sleep(0.3); s.reset_input_buffer()
        print("# board ready" if ok else "# WARNING: no ready banner seen", flush=True)
    def send(self, c): self.s.write((c + "\n").encode()); print(">>", c, flush=True)
    def poll(self):
        line = self.s.readline().decode(errors="replace").strip()
        if line.startswith("t="):
            d = dict(kv.split("=", 1) for kv in line.split() if "=" in kv)
            try: self.dist = float(d["dist_cm"])
            except ValueError: self.dist = float("nan")
            self.pos, self.target = float(d["pos"]), float(d["target"])
        elif line.startswith("#"): print(line, flush=True)
    def moving(self): return self.pos is not None and abs(self.pos - self.target) > 0.5
    def move(self, deg, speed):
        self.send(f"SPD {speed}"); self.send(f"A {deg}")
        t = time.time()
        while time.time() - t < 0.3: self.poll()          # let target update
        while self.moving(): self.poll()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/cu.usbserial-0001")
    ap.add_argument("--calibrate", action="store_true")
    a = ap.parse_args()
    b = Bridge(a.port)
    try:
        b.send(f"LIM {min(OPEN_DEG, CLOSED_DEG)} {CLOSED_DEG}")
        b.send(f"SPD {OPEN_SPEED}")
        arm_at = load_pos(ARM_DEG)
        print(f"# arming at last known position {arm_at}", flush=True)
        b.send(f"ARM {arm_at}")
        t = time.time()
        while time.time() - t < 1: b.poll()
        if a.calibrate:
            b.move(ARM_DEG - 10, OPEN_SPEED)
            print(f"\nCALIBRATION: armed at {ARM_DEG}, commanded {ARM_DEG-10}; board pos={b.pos}. Did it OPEN a little? "
                  "Then hold for 5 s and disarm.", flush=True)
            t = time.time()
            while time.time() - t < 5: b.poll()
            return
        b.move(CLOSED_DEG, CLOSE_SPEED)                    # start closed
        release = threading.Event()
        threading.Thread(target=lambda: [release.set() for _ in sys.stdin], daemon=True).start()
        state, since = "WAIT", time.time()
        print("WAIT: arm closed, watching 6-20 cm", flush=True)
        while True:
            b.poll()
            d = b.dist
            if state == "WAIT":
                seen = (d == d) and NEAR <= d <= FAR
                if not seen: since = time.time()
                elif time.time() - since > 0.3:
                    print(f"Object at {d:.1f} cm -> OPEN (slow)", flush=True)
                    b.move(OPEN_DEG, OPEN_SPEED)
                    state, since = "READY", time.time()
                    print(f"READY: open, closing in {READY_S:.0f} s", flush=True)
            elif state == "READY" and time.time() - since >= READY_S:
                print("CLOSE (grab)", flush=True)
                b.move(CLOSED_DEG, CLOSE_SPEED)
                state = "HOLD"; release.clear()
                print("HOLD: press Enter to release", flush=True)
            elif state == "HOLD" and release.is_set():
                print("RELEASE: open slowly, then close", flush=True)
                b.move(OPEN_DEG, OPEN_SPEED); time.sleep(2)
                b.move(CLOSED_DEG, CLOSE_SPEED)
                state, since = "WAIT", time.time()
                print("WAIT: watching 6-20 cm", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        save_pos(b.pos); b.send("DIS"); b.s.close(); print("Disarmed (servo limp), port closed.")

if __name__ == "__main__":
    main()
