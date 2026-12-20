#include <Arduino.h>
#include <ESP32Servo.h>
#include <ctype.h>
#include <stdlib.h>
#include <string.h>

// Signal check: GPIO 18, 50 Hz. Common GND with the multimeter.
constexpr int SERVO_PIN = 18;
constexpr int MIN_US = 500;
constexpr int MAX_US = 2500;
constexpr uint32_t STATUS_MS = 2000;

Servo servo;
int currentUs = 1500;
uint32_t lastStatusMs = 0;
char line[64];
size_t lineLength = 0;
bool badLine = false;

void holdLow() {
  servo.detach();
  pinMode(SERVO_PIN, OUTPUT);
  digitalWrite(SERVO_PIN, LOW);
}

bool attachServo() {
  if (servo.attached()) return true;

  servo.setPeriodHertz(50);
  servo.attach(SERVO_PIN, MIN_US, MAX_US);
  if (!servo.attached()) {
    holdLow();
    Serial.println("ERR: attach failed.");
    return false;
  }

  servo.writeMicroseconds(currentUs);
  return true;
}

void printStatus() {
  if (!servo.attached()) {
    Serial.println("OFF pin LOW");
    return;
  }

  Serial.print("pulse=");
  Serial.print(currentUs);
  Serial.print("us expected_avg_V=");
  Serial.println(3.3 * currentUs / 20000.0, 3);
}

void handleCommand(char *command) {
  while (isspace(static_cast<unsigned char>(*command))) ++command;

  char *tail = command + strlen(command);
  while (tail > command && isspace(static_cast<unsigned char>(tail[-1]))) {
    *--tail = '\0';
  }

  if (strcmp(command, "off") == 0) {
    holdLow();
  } else if (strcmp(command, "on") == 0) {
    attachServo();
  } else {
    char *end;
    const long requested = strtol(command, &end, 10);
    if (end == command || *end != '\0' ||
        requested < MIN_US || requested > MAX_US) {
      Serial.println("ERR: use integer 500-2500, off, or on.");
    } else {
      currentUs = static_cast<int>(requested);
      if (attachServo()) servo.writeMicroseconds(currentUs);
    }
  }
  printStatus();
}

void readSerial() {
  // Bound input work so periodic status remains responsive.
  for (uint8_t count = 0; count < 32 && Serial.available(); ++count) {
    const char ch = static_cast<char>(Serial.read());
    if (ch == '\n') {
      if (badLine) {
        Serial.println("ERR: line too long or invalid.");
        printStatus();
      } else {
        line[lineLength] = '\0';
        handleCommand(line);
      }
      lineLength = 0;
      badLine = false;
    } else if (!badLine) {
      if (ch == '\0' || lineLength >= sizeof(line) - 1) {
        badLine = true;
      } else {
        line[lineLength++] = ch;
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  attachServo();
  Serial.println("Signal check / GPIO 18 / 50 Hz");
  Serial.println("Commands: 500-2500 (us), off, on; end with newline.");
  printStatus();
  lastStatusMs = millis();
}

void loop() {
  readSerial();
  const uint32_t now = millis();
  if (static_cast<uint32_t>(now - lastStatusMs) >= STATUS_MS) {
    lastStatusMs = now;
    printStatus();
  }
}
