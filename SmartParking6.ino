/*
  Smart Parking 6 Slots - Arduino UNO (Proteus)
  Wiring:
    Slot switches: D2..D7 to GND when ON/occupied.
    INPUT_PULLUP means:
      switch ON (pin connected to GND) = occupied
      switch OFF (pin open) = free
  Serial protocol (one JSON line every 500 ms):
    {"slots":[1,0,0,1,0,0]}
  1 = occupied, 0 = free
*/
const byte SLOT_COUNT = 6;
const byte slotPins[SLOT_COUNT] = {2, 3, 4, 5, 6, 7};
const unsigned long SEND_INTERVAL_MS = 500;
unsigned long lastSend = 0;

void setup() {
  Serial.begin(9600);
  for (byte i = 0; i < SLOT_COUNT; i++) {
    pinMode(slotPins[i], INPUT_PULLUP);
  }
}

void loop() {
  unsigned long now = millis();
  if (now - lastSend >= SEND_INTERVAL_MS) {
    lastSend = now;
    sendStatus();
  }
}

void sendStatus() {
  Serial.print("{\"slots\":[");
  for (byte i = 0; i < SLOT_COUNT; i++) {
    // With INPUT_PULLUP, LOW means the switch is closed to GND.
    byte occupied = (digitalRead(slotPins[i]) == LOW) ? 1 : 0;
    Serial.print(occupied);
    if (i < SLOT_COUNT - 1) Serial.print(",");
  }
  Serial.println("]}");
}
