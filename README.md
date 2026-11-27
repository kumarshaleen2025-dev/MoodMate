# MoodMate – Smart Mood & Fatigue Monitoring System

MoodMate is a webcam-based mood and fatigue monitoring prototype built using Python, OpenCV, and ESP32. It detects user states and provides real-time feedback through an OLED display, RGB LED, and buzzer.

## Features

- Webcam-based face detection
- Eye detection and eye-closure monitoring
- Focus, stress, tired, and away states
- Fatigue alert after prolonged eye closure
- Real-time communication between Python and ESP32
- OLED-based status and suggestions
- RGB LED status indicators
- Buzzer alerts

## Technologies Used

- Python
- OpenCV
- PySerial
- ESP32
- Arduino IDE
- SSD1306 OLED Display

## How It Works

1. The webcam captures the user's face.
2. Python and OpenCV detect the face and eyes.
3. The system determines the current state.
4. Python sends state information to the ESP32 through serial communication.
5. The ESP32 updates the OLED and RGB LED.
6. A buzzer activates when the prolonged eye-closure alert is triggered.

## Hardware

- ESP32
- SSD1306 OLED display
- RGB LED
- Buzzer
- Webcam
- Jumper wires

## Installation

Install the required Python libraries:

```bash
pip install opencv-python pyserial
```

## Running the Project

1. Upload the ESP32 program using Arduino IDE.
2. Connect the ESP32 to the laptop using USB.
3. Run the Python program:

```bash
python moodmate.py
```

## Future Improvements

- Automatic stress detection
- Improved eye-closure detection accuracy
- Personalized recommendations
- Mood analytics and tracking
- Improved detection under different lighting conditions

## Project Status

Prototype – Under development.
