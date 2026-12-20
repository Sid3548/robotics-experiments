// gripper_center.ino
#include <Arduino.h>
#include <ESP32Servo.h>
#include <stdlib.h>

constexpr int MIN_US = 700;
constexpr int MAX_US = 2300;
constexpr int CENTRE_US = 1500;
constexpr int SERVO_PIN = 18;
constexpr int STEP_US = 10;
constexpr uint32_t STEP_MS = 20;

static_assert(MIN_US >= 500 && MAX_US <= 2500 &&
              MIN_US <= CENTRE_US && MAX_US >= CENTRE_US,
              "Limits must include 1500 and stay within 500..2500");

Servo servo;
int currentUs = CENTRE_US;
int targetUs = CENTRE_US;
uint32_t lastStepMs = 0;

String input;
bool badLine = false;

void printAt() {
  Serial.print("at ");
  Serial.println(currentUs);
}

void requestPulse(int pulseUs) {
  if (!servo.attached()) {
    Serial.println("detached; use a");
    return;
  }

  targetUs = pulseUs;
  lastStepMs = millis();
  if (currentUs == targetUs) {
    printAt();
  }
}

void handleLine() {
  input.trim();
  if (input.length() == 0) {
    return;
  }

  if (input == "d") {
    targetUs = currentUs;
    servo.detach();
    pinMode(SERVO_PIN, OUTPUT);
    digitalWrite(SERVO_PIN, LOW);
    Serial.println("detached");
    return;
  }

  if (input == "a") {
    if (!servo.attached()) {
      servo.attach(SERVO_PIN, 500, 2500);
      servo.writeMicroseconds(currentUs);
      targetUs = currentUs;
      lastStepMs = millis();
    }

    if (servo.attached()) {
      printAt();
    } else {
      Serial.println("attach failed");
    }
    return;
  }

  if (input == "c") {
    requestPulse(CENTRE_US);
    return;
  }

  const char *start = input.c_str();
  char *end = nullptr;
  long pulseUs = strtol(start, &end, 10);

  if (end == start || *end != '\0') {
    Serial.println("invalid; use integer, c, d, a");
    return;
  }

  // strtol saturates on overflow; clamp before converting to int.
  if (pulseUs < MIN_US) pulseUs = MIN_US;
  if (pulseUs > MAX_US) pulseUs = MAX_US;
  requestPulse(static_cast<int>(pulseUs));
}

void readSerial() {
  // One byte per loop keeps movement responsive during serial traffic.
  if (Serial.available() <= 0) {
    return;
  }

  const char ch = static_cast<char>(Serial.read());

  if (ch == '\r' || ch == '\n') {
    if (badLine) {
      Serial.println("invalid line");
    } else {
      handleLine();
    }
    input = "";
    badLine = false;
    return;
  }

  if (!badLine) {
    if (ch == '\0' || input.length() >= 63) {
      badLine = true;
    } else {
      input += ch;
    }
  }
}

void stepServo() {
  if (!servo.attached() || currentUs == targetUs) {
    return;
  }

  const uint32_t now = millis();
  if (static_cast<uint32_t>(now - lastStepMs) < STEP_MS) {
    return;
  }
  lastStepMs = now;

  const int difference = targetUs - currentUs;
  if (difference > STEP_US) {
    currentUs += STEP_US;
  } else if (difference < -STEP_US) {
    currentUs -= STEP_US;
  } else {
    currentUs = targetUs;  // Final step may be less than 10 us.
  }

  servo.writeMicroseconds(currentUs);
  if (currentUs == targetUs) {
    printAt();
  }
}

void setup() {
  Serial.begin(115200);
  servo.setPeriodHertz(50);
  servo.attach(18, 500, 2500);
  servo.writeMicroseconds(1500);

  input.reserve(64);

  // Centre immediately; allow USB CDC up to two seconds to connect.
  const uint32_t startedMs = millis();
  while (!Serial &&
         static_cast<uint32_t>(millis() - startedMs) < 2000) {
    delay(10);
  }

  if (servo.attached()) {
    Serial.println("CENTRE 1500 us - fit horn now with jaws half-open");
  } else {
    Serial.println("attach failed");
  }

  Serial.print("integer us: ");
  Serial.print(MIN_US);
  Serial.print("..");
  Serial.println(MAX_US);
  Serial.println("c = 1500; d = detach; a = attach last");
  lastStepMs = millis();
}

void loop() {
  readSerial();
  stepServo();
  delay(1);
}
