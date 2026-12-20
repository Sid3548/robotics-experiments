// Pin finder: GPIO 18 toggles 3.3 V / 0 V every 2 s so a DC meter shows it clearly.
constexpr int PIN = 18;
void setup() {
  Serial.begin(115200);
  pinMode(PIN, OUTPUT);
}
void loop() {
  digitalWrite(PIN, HIGH); Serial.println("GPIO18 HIGH (3.3 V)"); delay(2000);
  digitalWrite(PIN, LOW);  Serial.println("GPIO18 LOW (0 V)");   delay(2000);
}
