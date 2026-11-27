import cv2
import time
import winsound
import serial

# =====================================
# 1. ESP32 SERIAL CONNECTION
# =====================================

SERIAL_PORT = "COM11"
BAUD_RATE = 115200

try:
    esp = serial.Serial(
        SERIAL_PORT,
        BAUD_RATE,
        timeout=1
    )

    time.sleep(2)
    print("ESP32 Connected Successfully!")

except serial.SerialException as e:
    print("ESP32 CONNECTION ERROR:", e)
    print("Check COM port and close Arduino Serial Monitor.")
    esp = None


# =====================================
# 2. LOAD DETECTION MODELS
# =====================================

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_eye.xml"
)

if face_cascade.empty() or eye_cascade.empty():

    print("ERROR: Detection files not loaded!")

    if esp:
        esp.close()

    exit()

print("Face and eye detection loaded!")


# =====================================
# 3. OPEN WEBCAM
# =====================================

camera = None

for i in range(5):

    cam = cv2.VideoCapture(i, cv2.CAP_DSHOW)

    if cam.isOpened():

        ret, frame = cam.read()

        if ret:
            camera = cam
            print("Webcam found:", i)
            break

        cam.release()

if camera is None:

    print("Webcam not found!")

    if esp:
        esp.close()

    exit()


# =====================================
# 4. VARIABLES
# =====================================

CLOSED_EYE_LIMIT = 10

closed_start_time = None

alarm_played = False

alarm_active = False

alarm_start_time = 0

manual_stress = False

mood = "FOCUSED"

last_sent_state = ""

last_heartbeat = 0

print("\nMOODMATE STARTED")

print("S = Stressed mode")
print("A = Automatic mode")
print("Q = Quit")


# =====================================
# 5. SEND DATA TO ESP32
# =====================================

def send_esp32(message):

    if esp is not None and esp.is_open:

        try:
            esp.write((message + "\n").encode())

        except serial.SerialException:
            print("ESP32 communication lost!")


# =====================================
# 6. MAIN LOOP
# =====================================

try:

    while True:

        ret, frame = camera.read()

        if not ret:
            print("Camera error!")
            break

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(80, 80)
        )

        # ---------------------------------
        # FACE NOT DETECTED
        # ---------------------------------

        if len(faces) == 0:

            mood = "FOCUSED"

            closed_start_time = None

            alarm_played = False

        else:

            for (x, y, w, h) in faces:

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x+w, y+h),
                    (0, 255, 0),
                    2
                )

                face_gray = gray[y:y+h, x:x+w]

                upper_face = face_gray[
                    0:int(h*0.65), :
                ]

                eyes = eye_cascade.detectMultiScale(
                    upper_face,
                    scaleFactor=1.1,
                    minNeighbors=6,
                    minSize=(15, 15)
                )

                # Draw eye rectangles

                for (ex, ey, ew, eh) in eyes:

                    cv2.rectangle(
                        frame,
                        (x+ex, y+ey),
                        (x+ex+ew, y+ey+eh),
                        (255, 0, 0),
                        2
                    )

                # ---------------------------------
                # EYES OPEN
                # ---------------------------------

                if len(eyes) >= 2:

                    closed_start_time = None

                    alarm_played = False

                    if manual_stress:
                        mood = "STRESSED"

                    else:
                        mood = "FOCUSED"

                # ---------------------------------
                # EYES CLOSED / NOT DETECTED
                # ---------------------------------

                else:

                    if closed_start_time is None:

                        closed_start_time = time.time()

                    elapsed = (
                        time.time() - closed_start_time
                    )

                    if elapsed >= CLOSED_EYE_LIMIT:

                        mood = "TIRED"

                        if not alarm_played:

                            print(
                                "WARNING: EYES CLOSED FOR 10 SECONDS!"
                            )

                            # Activate laptop alarm

                            for _ in range(2):

                                winsound.MessageBeep(
                                    winsound.MB_ICONHAND
                                )

                                time.sleep(0.15)

                            # Notify ESP32

                            send_esp32("ALARM:1")

                            alarm_active = True

                            alarm_start_time = time.time()

                            alarm_played = True

                    else:

                        mood = "EYES CLOSED"

                break

        # =================================
        # 7. AUTOMATIC ESP32 COMMUNICATION
        # =================================

        current_time = time.time()

        # Send state whenever it changes

        if mood != last_sent_state:

            send_esp32("STATE:" + mood)

            last_sent_state = mood

            print("Mood:", mood)

        # Send heartbeat every second

        if current_time - last_heartbeat >= 1:

            send_esp32("STATE:" + mood)

            last_heartbeat = current_time

        # Stop alarm indicator after 2 seconds

        if alarm_active and current_time - alarm_start_time >= 2:

            send_esp32("ALARM:0")

            alarm_active = False

        # =================================
        # 8. DISPLAY COLOURS
        # =================================

        if mood == "FOCUSED":

            color = (0, 255, 0)

        elif mood == "STRESSED":

            color = (0, 0, 255)

        elif mood == "TIRED":

            color = (0, 0, 255)

        elif mood == "EYES CLOSED":

            color = (0, 165, 255)

        else:

            color = (150, 150, 150)

        # =================================
        # 9. DISPLAY MOOD AND TIMER
        # =================================

        cv2.putText(
            frame,
            "MOODMATE",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            "STATE: " + mood,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )

        if closed_start_time is not None:

            elapsed = (
                time.time() - closed_start_time
            )

            remaining = max(
                0,
                CLOSED_EYE_LIMIT - int(elapsed)
            )

            cv2.putText(
                frame,
                "EYE TIMER: " + str(remaining) + " sec",
                (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

        cv2.imshow(
            "MOODMATE - Smart Detection",
            frame
        )

        # =================================
        # 10. KEYBOARD CONTROLS
        # =================================

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):

            break

        elif key == ord('s'):

            manual_stress = True

            print("STRESSED MODE ACTIVATED")

        elif key == ord('a'):

            manual_stress = False

            print("AUTOMATIC MODE ACTIVATED")


# =====================================
# 11. CLEANUP
# =====================================

finally:

    camera.release()

    cv2.destroyAllWindows()

    if esp is not None and esp.is_open:

        send_esp32("ALARM:0")

        esp.close()

    print("MOODMATE STOPPED")