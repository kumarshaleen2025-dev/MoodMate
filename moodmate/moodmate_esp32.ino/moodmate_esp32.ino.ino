#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// -------------------------------
// OLED CONFIGURATION
// -------------------------------

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64

#define OLED_SDA 21
#define OLED_SCL 22

Adafruit_SSD1306 display(
  SCREEN_WIDTH,
  SCREEN_HEIGHT,
  &Wire,
  -1
);

// -------------------------------
// RGB LED PINS
// -------------------------------

#define RED_PIN 25
#define GREEN_PIN 26
#define BLUE_PIN 27

// -------------------------------
// VARIABLES
// -------------------------------

String state = "AWAY";
String inputLine = "";

bool alarmOn = false;
bool oledOK = false;

unsigned long lastMessage = 0;
unsigned long lastOLEDUpdate = 0;

const unsigned long LINK_TIMEOUT = 5000;

bool receivedFirstMessage = false;


// -------------------------------
// RGB LED CONTROL
// -------------------------------

void setColor(bool r, bool g, bool b) {

  digitalWrite(RED_PIN, r ? HIGH : LOW);
  digitalWrite(GREEN_PIN, g ? HIGH : LOW);
  digitalWrite(BLUE_PIN, b ? HIGH : LOW);
}


void updateLED() {

  // Laptop disconnected
  if (!receivedFirstMessage ||
      millis() - lastMessage > LINK_TIMEOUT) {

    setColor(0, 0, 1);
    return;
  }

  // Alarm active
  if (alarmOn) {

    setColor(1, 0, 0);
    return;
  }

  if (state == "FOCUSED") {
    setColor(0, 1, 0);
  }

  else if (state == "STRESSED") {
    setColor(1, 1, 0);
  }

  else if (state == "TIRED") {
    setColor(1, 0, 0);
  }

  else if (state == "AWAY") {
    setColor(0, 0, 0);
  }

  else {
    setColor(0, 0, 1);
  }
}


// -------------------------------
// SERIAL MESSAGE HANDLING
// -------------------------------

void handleMessage(String msg) {

  msg.trim();

  lastMessage = millis();
  receivedFirstMessage = true;

  if (msg.startsWith("STATE:")) {

    state = msg.substring(6);

    Serial.println("Current state: " + state);
  }

  else if (msg == "ALARM:1") {

    alarmOn = true;
    Serial.println("ALARM ACTIVATED");
  }

  else if (msg == "ALARM:0") {

    alarmOn = false;
    Serial.println("ALARM STOPPED");
  }
}


void readSerial() {

  while (Serial.available()) {

    char c = Serial.read();

    if (c == '\n') {

      handleMessage(inputLine);
      inputLine = "";

    }

    else if (c != '\r') {

      inputLine += c;

      if (inputLine.length() > 100) {
        inputLine = "";
      }
    }
  }
}


// -------------------------------
// OLED DISPLAY
// -------------------------------

void updateOLED() {

  if (!oledOK) return;

  if (millis() - lastOLEDUpdate < 300) {
    return;
  }

  lastOLEDUpdate = millis();

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(2);
  display.setCursor(15, 0);
  display.println("MOODMATE");

  display.drawLine(0, 22, 128, 22, SSD1306_WHITE);

  display.setTextSize(1);

  if (!receivedFirstMessage ||
      millis() - lastMessage > LINK_TIMEOUT) {

    display.setCursor(10, 35);
    display.println("Waiting for laptop");

    display.setCursor(10, 48);
    display.println("Check USB connection");
  }

  else if (alarmOn) {

    display.setCursor(20, 32);
    display.println("WAKE UP!");

    display.setCursor(10, 46);
    display.println("Eyes closed 10 sec");
  }

  else {

    display.setCursor(10, 32);
    display.print("STATE: ");

    display.println(state);

    display.setCursor(10, 48);

    if (state == "FOCUSED") {
      display.println("Keep it up!");
    }

    else if (state == "STRESSED") {
      display.println("Take a deep breath");
    }

    else if (state == "TIRED") {
      display.println("Take a short break");
    }

    else if (state == "AWAY") {
      display.println("User not detected");
    }
  }

  display.display();
}


// -------------------------------
// SETUP
// -------------------------------

void setup() {

  Serial.begin(115200);

  pinMode(RED_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);
  pinMode(BLUE_PIN, OUTPUT);

  setColor(0, 0, 1);

  Wire.begin(OLED_SDA, OLED_SCL);

  oledOK = display.begin(
    SSD1306_SWITCHCAPVCC,
    0x3C
  );

  if (oledOK) {

    display.clearDisplay();

    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(2);

    display.setCursor(15, 20);
    display.println("MOODMATE");

    display.setTextSize(1);
    display.setCursor(25, 45);
    display.println("Starting...");

    display.display();
  }

  Serial.println("MOODMATE ESP32 READY");
}


// -------------------------------
// MAIN LOOP
// -------------------------------

void loop() {

  readSerial();

  updateLED();

  updateOLED();
}