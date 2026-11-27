import cv2
import serial
import time

# ==============================
# SERIAL CONNECTION
# ==============================

try:
    esp = serial.Serial("COM11", 115200, timeout=1)
    time.sleep(2)
    print("ESP32 connected successfully!")

except Exception as e:
    esp = None
    print("ESP32 not connected:", e)


# ==============================
# LOAD FACE AND EYE DETECTORS
# ==============================

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml"
)

if face_cascade.empty() or eye_cascade.empty():
    print("Error loading detection files!")
    exit()


# ==============================
# WEBCAM
# ==============================

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Cannot open webcam!")
    exit()


# ==============================
# VARIABLES
# ==============================

current_state = "FOCUSED"

eyes_closed_start = None
EYE_CLOSED_LIMIT = 10

alarm = False

stress_mode = False

last_sent_state = ""
last_sent_alarm = None
last_send_time = 0


# ==============================
# SERIAL COMMUNICATION
# ==============================

def send_to_esp32(state, alarm):

    global last_sent_state, last_sent_alarm, last_send_time

    if esp is None:
        return

    # Send updates when changed or periodically
    if (
        state != last_sent_state
        or alarm != last_sent_alarm
        or time.time() - last_send_time >= 1
    ):

        try:
            esp.write(f"STATE:{state}\n".encode())
            esp.write(f"ALARM:{1 if alarm else 0}\n".encode())

            last_sent_state = state
            last_sent_alarm = alarm
            last_send_time = time.time()

        except Exception as e:
            print("Serial communication error:", e)


# ==============================
# MAIN LOOP
# ==============================

while True:

    ret, frame = cap.read()

    if not ret:
        print("Camera frame not received")
        break

    frame = cv2.flip(frame, 1)

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5,
        minSize=(80, 80)
    )

    alarm = False

    # ==========================
    # FACE NOT DETECTED
    # ==========================

    if len(faces) == 0:

        current_state = "AWAY"

        eyes_closed_start = None
        stress_mode = False

        cv2.putText(
            frame,
            "FACE NOT DETECTED - AWAY",
            (30, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

    # ==========================
    # FACE DETECTED
    # ==========================

    else:

        # Choose the largest detected face
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        face_roi = gray[y:y+h, x:x+w]

        # Detect eyes in upper region of face
        upper_face = face_roi[0:int(h * 0.65), :]

        eyes = eye_cascade.detectMultiScale(
            upper_face,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(15, 15)
        )

        # Draw detected eyes
        for (ex, ey, ew, eh) in eyes:

            cv2.rectangle(
                frame,
                (x + ex, y + ey),
                (x + ex + ew, y + ey + eh),
                (255, 0, 0),
                2
            )

        # ======================
        # EYES CLOSED LOGIC
        # ======================

        if len(eyes) == 0:

            if eyes_closed_start is None:
                eyes_closed_start = time.time()

            closed_duration = time.time() - eyes_closed_start

            if closed_duration >= EYE_CLOSED_LIMIT:

                current_state = "TIRED"
                alarm = True

            else:

                current_state = "FOCUSED"

            cv2.putText(
                frame,
                f"Eyes not detected: {closed_duration:.1f}s",
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        # ======================
        # EYES OPEN
        # ======================

        else:

            eyes_closed_start = None
            alarm = False

            if stress_mode:
                current_state = "STRESSED"
            else:
                current_state = "FOCUSED"

        # ======================
        # DISPLAY STATE
        # ======================

        cv2.putText(
            frame,
            "STATE: " + current_state,
            (30, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    # ==============================
    # SEND TO ESP32
    # ==============================

    send_to_esp32(current_state, alarm)

    # ==============================
    # KEYBOARD CONTROLS
    # ==============================

    cv2.putText(
        frame,
        "F: Focus | S: Stress | Q: Quit",
        (30, frame.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.imshow("MoodMate", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord('f') or key == ord('F'):

        stress_mode = False
        current_state = "FOCUSED"

    elif key == ord('s') or key == ord('S'):

        stress_mode = True
        current_state = "STRESSED"

    elif key == ord('q') or key == ord('Q'):

        break


# ==============================
# CLEANUP
# ==============================

cap.release()
cv2.destroyAllWindows()

if esp is not None:
    esp.close()

print("MoodMate stopped.")