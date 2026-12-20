#include <Arduino.h>
#include <ESP32Servo.h>
#include <ctype.h>
#include <stdlib.h>

// DS3218: separate 6.1 V supply; common GND; signal GPIO 18.
constexpr int SERVO_PIN = 18;
constexpr int MIN_US = 500;
constexpr int MAX_US = 2500;
constexpr int STEP_US = 5;
constexpr uint32_t STEP_MS = 10;

Servo servo;

// Commanded pulse only; no physical position feedback.
int currentUs = 1500;
int targetUs = 1500;
uint32_t lastStepMs = 0;
bool moving = false;

// 0: manual/idle, 1: approach 1000, 2: reach 2000, 3: return 1000.
uint8_t sweepStage = 0;

char line[64];
size_t lineLength = 0;
bool badLine = false;

bool attachServo() {
  if (servo.attached()) return true;

  servo.setPeriodHertz(50);
  servo.attach(SERVO_PIN, MIN_US, MAX_US);
  if (!servo.attached()) {
    Serial.println("ERR: attach failed.");
    return false;
  }

  // Resume last commanded pulse after detach.
  // Actual position may have changed while limp.
  servo.writeMicroseconds(currentUs);
  return true;
}

void setTarget(int pulseUs) {
  targetUs = pulseUs;
  moving = true;
  lastStepMs = millis();
}

void handleCommand(char *command) {
  while (isspace(static_cast<unsigned char>(*command))) ++command;

  char *tail = command;
  while (*tail) ++tail;
  while (tail > command &&
         isspace(static_cast<unsigned char>(tail[-1]))) {
    *--tail = '\0';
  }

  if (*command == '\0') return;

  if (command[0] == 'd' && command[1] == '\0') {
    moving = false;
    sweepStage = 0;
    targetUs = currentUs;
    servo.detach();
    pinMode(SERVO_PIN, OUTPUT);
    digitalWrite(SERVO_PIN, LOW);
    Serial.println("Detached. PWM off.");
    return;
  }

  if (command[0] == 's' && command[1] == '\0') {
    if (!attachServo()) return;
    sweepStage = 1;
    setTarget(1000);
    Serial.println("Sweep: 1000 -> 2000 -> 1000 us.");
    return;
  }

  char *end;
  // strtol saturates on overflow; range checks still clamp.
  long requested = strtol(command, &end, 10);
  if (end == command || *end != '\0') {
    Serial.println("ERR: use integer, s, or d.");
    return;
  }

  int clampedUs;
  if (requested < MIN_US) {
    clampedUs = MIN_US;
  } else if (requested > MAX_US) {
    clampedUs = MAX_US;
  } else {
    clampedUs = static_cast<int>(requested);
  }

  if (requested < MIN_US || requested > MAX_US) {
    Serial.print("WARN: clamped to ");
    Serial.print(clampedUs);
    Serial.println(" us.");
  }

  if (!attachServo()) return;
  sweepStage = 0;
  setTarget(clampedUs);
}

void readSerial() {
  // Bound work per loop so incoming data cannot stall ramp.
  for (uint8_t count = 0; count < 32 && Serial.available(); ++count) {
    char ch = static_cast<char>(Serial.read());

    if (ch == '\n') {
      if (badLine) {
        Serial.println("ERR: line too long or invalid.");
      } else {
        line[lineLength] = '\0';
        handleCommand(line);
      }
      lineLength = 0;
      badLine = false;
    } else if (!badLine) {
      if (ch == '\0' || lineLength >= sizeof(line) - 1) {
        badLine = true;  // Discard entire line through next newline.
      } else {
        line[lineLength++] = ch;
      }
    }
  }
}

void updateMotion() {
  if (!moving || !servo.attached()) return;

  if (currentUs != targetUs) {
    const uint32_t now = millis();
    if (static_cast<uint32_t>(now - lastStepMs) < STEP_MS) return;
    lastStepMs = now;  // No rapid catch-up steps after a stall.

    const int difference = targetUs - currentUs;
    if (difference > STEP_US) {
      currentUs += STEP_US;
    } else if (difference < -STEP_US) {
      currentUs -= STEP_US;
    } else {
      currentUs = targetUs;  // Final step may be smaller than 5 us.
    }

    servo.writeMicroseconds(currentUs);
  }

  if (currentUs != targetUs) return;

  Serial.print("Reached ");
  Serial.print(currentUs);
  Serial.println(" us.");

  if (sweepStage == 1) {
    sweepStage = 2;
    setTarget(2000);
  } else if (sweepStage == 2) {
    sweepStage = 3;
    setTarget(1000);
  } else {
    moving = false;
    if (sweepStage == 3) Serial.println("Sweep done.");
    sweepStage = 0;
  }
}

void setup() {
  Serial.begin(115200);

  // Startup establishes neutral; subsequent targets use ramp.
  if (attachServo()) Serial.println("Reached 1500 us.");

  Serial.println("DS3218 / GPIO 18 / 50 Hz");
  Serial.println("Send newline-terminated commands:");
  Serial.println("500-2500: target pulse, us; outside range clamps.");
  Serial.println("s: ramp to 1000, then 2000, then 1000 once.");
  Serial.println("d: detach; PWM off.");
  Serial.println("Integer or s reattaches after d.");
  Serial.println("New valid command cancels previous motion.");
  Serial.println("Ramp: 5 us per 10 ms.");
}

void loop() {
  readSerial();
  updateMotion();
}
