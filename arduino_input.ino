// --- PIN SETUP ---
const int pinLeft = A0;
const int pinRight = A1;
const int pinUp = A2;
const int pinDown = A3;

// --- PIEZO SENSITIVITY ---
const int threshold = 50;

// --- TIMERS ---
unsigned long lastTimeLeft = 0;
unsigned long lastTimeRight = 0;
unsigned long lastTimeUp = 0;
unsigned long lastTimeDown = 0;
const int debounceDelay = 300;

// --- STATE FLAGS (THE KEY FIX) ---
// Track whether a tile is currently "active" to prevent re-entry
bool leftActive = false;
bool rightActive = false;
bool upActive = false;
bool downActive = false;

void setup() {
  Serial.begin(9600);
}

// --- IMPROVED CLEAN READ ---
// High-impedance sources (1MΩ) need MORE settling time
// Reading twice with longer delay gives ADC cap time to fully charge
int cleanRead(int pin) {
  analogRead(pin);   // Dummy read to switch multiplexer
  delay(5);          // Increased from 2ms → 5ms for 1MΩ source impedance
  return analogRead(pin);
}

void loop() {
  unsigned long currentTime = millis();

  // --- LEFT TILE (A) ---
  int valLeft = cleanRead(pinLeft);
  if (valLeft > threshold) {
    // Only fire if not already active AND debounce has passed
    if (!leftActive && (currentTime - lastTimeLeft > debounceDelay)) {
      Serial.println("A");
      lastTimeLeft = currentTime;
    }
    leftActive = true;  // Mark as active while signal is high
  } else {
    leftActive = false; // Signal dropped — ready for next press
  }

  // --- RIGHT TILE (D) ---
  int valRight = cleanRead(pinRight);
  if (valRight > threshold) {
    if (!rightActive && (currentTime - lastTimeRight > debounceDelay)) {
      Serial.println("D");
      lastTimeRight = currentTime;
    }
    rightActive = true;
  } else {
    rightActive = false;
  }

  // --- UP TILE (W) ---
  int valUp = cleanRead(pinUp);
  if (valUp > threshold) {
    if (!upActive && (currentTime - lastTimeUp > debounceDelay)) {
      Serial.println("W");
      lastTimeUp = currentTime;
    }
    upActive = true;
  } else {
    upActive = false;
  }

  // --- DOWN TILE (S) ---
  int valDown = cleanRead(pinDown);
  if (valDown > threshold) {
    if (!downActive && (currentTime - lastTimeDown > debounceDelay)) {
      Serial.println("S");
      lastTimeDown = currentTime;
    }
    downActive = true;
  } else {
    downActive = false;
  }
}