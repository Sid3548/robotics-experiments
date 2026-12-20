// esp32_bridge — ESP32-S3 DevKitC. ESP32 = sensors + safe servo; laptop = brain.
// Serial 115200. Streams one line every 50 ms:
//   t=<ms> dist_cm=<x|nan> armed=<0|1> pos=<deg> target=<deg>
// Commands (end with newline):
//   ARM <deg>   start servo signal AT <deg> (tell it where the horn is now, so it doesn't jump)
//   DIS         stop servo signal (servo goes limp)
//   A <deg>     move to <deg>, slowly (clamped to limits)
//   SPD <deg/s> max speed, 1..30 (default 20)
//   LIM <lo> <hi> angle limits (default 20..160)
//   ?           print status/help
// SAFETY: no servo signal at power-up or reset. Moves are rate-limited here, whatever the laptop sends.
#include <ESP32Servo.h>

const int PIN_SERVO = 18;
const int PIN_TRIG  = 4;    // S3: avoid GPIO 19/20 (USB D-/D+)
const int PIN_ECHO  = 5;    // via 1k/2k divider (HC-SR04 echo is 5 V)
const int US_MIN = 500, US_MAX = 2500;   // 0..180 deg

Servo servo;
bool  armed = false;
float pos = 90, target = 90;
float maxSpeed = 20;            // deg/s, hard cap 30
float limLo = 20, limHi = 160;
unsigned long lastStep = 0, lastSend = 0;
float lastDist = NAN;

float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000);   // 25 ms timeout ≈ 4 m
  if (us == 0) return NAN;
  return us * 0.0343f / 2.0f;
}

void writePos() { servo.writeMicroseconds((int)(US_MIN + (US_MAX - US_MIN) * pos / 180.0f)); }

void help() {
  Serial.printf("# armed=%d pos=%.1f target=%.1f speed=%.0f lim=%.0f..%.0f pins servo=%d trig=%d echo=%d\n",
                armed, pos, target, maxSpeed, limLo, limHi, PIN_SERVO, PIN_TRIG, PIN_ECHO);
  Serial.println("# cmds: ARM <deg> | DIS | A <deg> | SPD <deg/s> | LIM <lo> <hi> | ?");
}

void handle(String line) {
  line.trim(); line.toUpperCase();
  if (!line.length()) return;
  char buf[64]; line.toCharArray(buf, sizeof(buf));
  char cmd[8] = {0}; float a = NAN, b = NAN;
  int n = sscanf(buf, "%7s %f %f", cmd, &a, &b);
  String c(cmd);
  if (c == "ARM" && n >= 2) {
    pos = target = constrain(a, limLo, limHi);
    servo.setPeriodHertz(50); servo.attach(PIN_SERVO, US_MIN, US_MAX); writePos();
    armed = true; Serial.printf("# ARMED at %.1f deg\n", pos);
  } else if (c == "ARM") { Serial.println("# ERR: ARM needs the current angle, e.g. ARM 90"); }
  else if (c == "DIS") { servo.detach(); armed = false; Serial.println("# DISARMED (no signal)"); }
  else if (c == "A" && n >= 2) {
    if (!armed) { Serial.println("# ERR: not armed. Send ARM <current deg> first"); return; }
    target = constrain(a, limLo, limHi); Serial.printf("# target %.1f deg\n", target);
  } else if (c == "SPD" && n >= 2) { maxSpeed = constrain(a, 1, 30); Serial.printf("# speed %.0f deg/s\n", maxSpeed); }
  else if (c == "LIM" && n >= 3) {
    limLo = constrain(min(a, b), 0, 180); limHi = constrain(max(a, b), 0, 180);
    target = constrain(target, limLo, limHi); Serial.printf("# limits %.0f..%.0f\n", limLo, limHi);
  } else help();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT); digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_ECHO, INPUT);
  // Servo deliberately NOT attached here: no pulse = servo stays still/limp at boot.
  delay(200);
  Serial.println("# esp32_bridge ready. Servo DISARMED.");
  help();
}

void loop() {
  static String in;
  while (Serial.available()) { char ch = Serial.read(); if (ch == '\n' || ch == '\r') { handle(in); in = ""; } else if (in.length() < 60) in += ch; }

  unsigned long now = millis();
  if (armed && now - lastStep >= 20) {                 // 50 Hz ramp
    float dt = (now - lastStep) / 1000.0f; if (dt > 0.1f) dt = 0.02f;
    float step = maxSpeed * dt, d = target - pos;
    pos += (fabsf(d) <= step) ? d : (d > 0 ? step : -step);
    writePos(); lastStep = now;
  } else if (!armed) lastStep = now;

  if (now - lastSend >= 50) {                          // 20 Hz telemetry
    lastDist = readDistanceCm();
    Serial.printf("t=%lu dist_cm=%s armed=%d pos=%.1f target=%.1f\n", now,
                  isnan(lastDist) ? "nan" : String(lastDist, 1).c_str(), armed, pos, target);
    lastSend = now;
  }
}
