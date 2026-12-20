// servo180: classic ESP32 + ESP32Servo. Serial 115200.
// Commands (newline-terminated): A<deg 0-180>  U<us 500-2500>  P<gpio>  D (detach)
#include <ESP32Servo.h>
Servo s;
int pin = 18;
const int MIN_US = 500, MAX_US = 2500;   // 0 deg = 500 us, 180 deg = 2500 us
void attachPin(int p){ s.detach(); pin=p; s.setPeriodHertz(50); s.attach(pin, MIN_US, MAX_US); Serial.printf("Attached GPIO %d\n", pin); }
void setup(){
  Serial.begin(115200); delay(300);
  attachPin(pin);
  s.write(90); Serial.println("Ready. At 90 deg. Send A180, A0, U1500, P<gpio>, D");
}
void loop(){
  if(!Serial.available()) return;
  String c = Serial.readStringUntil('\n'); c.trim(); if(!c.length()) return;
  char k = toupper(c[0]); int v = c.substring(1).toInt();
  if(k=='A'){ v=constrain(v,0,180); if(!s.attached()) attachPin(pin); s.write(v); Serial.printf("Angle %d deg (%d us) on GPIO %d\n", v, s.readMicroseconds(), pin); }
  else if(k=='U'){ v=constrain(v,MIN_US,MAX_US); if(!s.attached()) attachPin(pin); s.writeMicroseconds(v); Serial.printf("Pulse %d us on GPIO %d\n", v, pin); }
  else if(k=='P'){ attachPin(v); }
  else if(k=='D'){ s.detach(); Serial.println("Detached (servo limp)"); }
  else Serial.println("Unknown. Use A<deg> U<us> P<gpio> D");
}
