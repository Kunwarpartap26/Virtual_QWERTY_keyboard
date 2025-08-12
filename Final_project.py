import cv2
import mediapipe as mp
import time
import pyautogui

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2)
mp_draw = mp.solutions.drawing_utils
mp_face = mp.solutions.face_mesh
face_mesh = mp_face.FaceMesh(max_num_faces=1)

screen_width = 1920
screen_height = 1080
layout = [
    ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "Backspace"],
    ["Caps","Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],         # Updated layout with Caps Lock, Shift, and numbers
    ["Shift", "A", "S", "D", "F", "G", "H", "J", "K", "L", "Enter"],
    [ "Z", "X", "C", "V", "B", "N", "M"],
    ["Space"]
]

key_height = 50
key_width_default = 80
special_key_widths = {
    "Backspace": 160,
    "Enter": 160,
    "Space": 640,
    "Exit": 100,
    "Caps": 120,
    "Shift": 140
}
gap = 10

keyboard_offset_x = 0
keyboard_offset_y = 0
prev_thumb_x = None
prev_thumb_y = None
double_tap_time = 0
movement_lock = False
caps_lock_on = False
shift_on = False

def calculate_key_positions(offset_x=0, offset_y=0):
    key_positions = []
    keyboard_total_height = len(layout) * (key_height + gap)
    start_y = 540 - (keyboard_total_height // 2) + offset_y

    for row_index, row in enumerate(layout):
        row_width = sum([special_key_widths.get(key, key_width_default) + gap for key in row]) - gap
        start_x = 700 - (row_width // 2) + offset_x
        x = start_x
        y = start_y + row_index * (key_height + gap)

        for key in row:
            width = special_key_widths.get(key, key_width_default)
            key_positions.append((key, x, y, width))
            x += width + gap

    key_positions.append(("Lock", 1820, 20, 100))
    return key_positions

key_positions = calculate_key_positions()
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, screen_width)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, screen_height)

cv2.namedWindow("Virtual Keyboard", cv2.WND_PROP_FULLSCREEN)
cv2.setWindowProperty("Virtual Keyboard", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

prev_click_time = time.time()
gesture_mode = None
start_time = time.time()
nose_positions_x = []
nose_positions_y = []

button_width = 80
button_height = 40
margin = 50  
exit_offset_y = 30  #  exit button 

while time.time() - start_time < 7:
    success, img = cap.read()
    frame_height, frame_width = img.shape[:2]

    exit_x = frame_width - button_width - margin
    exit_y = margin + exit_offset_y

    img = cv2.flip(img, 1)
    h, w, _ = img.shape
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    hand_results = hands.process(img_rgb)
    face_results = face_mesh.process(img_rgb)

    if hand_results.multi_hand_landmarks:
        gesture_mode = "hand"
        break

    if face_results.multi_face_landmarks:
        for face_landmarks in face_results.multi_face_landmarks:
            nose_tip = face_landmarks.landmark[1]
            x_nose = int(nose_tip.x * w)
            y_nose = int(nose_tip.y * h)
            nose_positions_x.append(x_nose)
            nose_positions_y.append(y_nose)

    remaining = 7 - int(time.time() - start_time)
    cv2.putText(img, "Show hand or shake head to start", (100, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    cv2.putText(img, f"Starting in {remaining}...", (100, 130),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.rectangle(img, (exit_x, exit_y),
                  (exit_x + button_width, exit_y + button_height),
                  (0, 0, 200), -1)
    cv2.putText(img, "Exit", (exit_x + 10, exit_y + 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 200), 2)

    cv2.imshow("Virtual Keyboard", img)
    if cv2.waitKey(1) & 0xFF == 27:
        break

if gesture_mode != "hand" and len(nose_positions_x) > 5:
    x_movement = max(nose_positions_x) - min(nose_positions_x)
    y_movement = max(nose_positions_y) - min(nose_positions_y)
    if x_movement > 40:
        gesture_mode = "face"
    elif y_movement > 40:
        cap.release()
        cv2.destroyAllWindows()
        exit()
    else:
        gesture_mode = "face"

while True:
    success, img = cap.read()
    img = cv2.flip(img, 1)
    h, w, _ = img.shape
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    results = hands.process(img_rgb)
    if results.multi_hand_landmarks:
        for hand_index, handLms in enumerate(results.multi_hand_landmarks):
            thumb_tip = handLms.landmark[4]
            thumb_x = int(thumb_tip.x * w)
            thumb_y = int(thumb_tip.y * h)

            if hand_index == 0:
                if prev_thumb_x is not None and prev_thumb_y is not None:
                    dx = thumb_x - prev_thumb_x
                    dy = thumb_y - prev_thumb_y
                    if abs(dx) < 10 and abs(dy) < 10:
                        if time.time() - double_tap_time < 0.5:
                            movement_lock = not movement_lock
                        double_tap_time = time.time()

                prev_thumb_x = thumb_x
                prev_thumb_y = thumb_y
                key_positions = calculate_key_positions(keyboard_offset_x, keyboard_offset_y)

    for key, x, y, key_width in key_positions:
        overlay = img.copy()

       
        if key == "Caps":
            color = (0, 200, 0) if caps_lock_on else (60, 60, 180)    # Change color if Caps or Shift is active
        elif key == "Shift":
            color = (0, 200, 0) if shift_on else (60, 60, 180)
        elif key == "Lock" and movement_lock:
            color = (0, 200, 0)
        else:
            color = (60, 60, 180)

        cv2.rectangle(overlay, (x, y), (x + key_width, y + key_height), color, -1)
        cv2.addWeighted(overlay, 0.9, img, 0.1, 0, img)

        font_scale = min(key_width / 240, 0.8)
        thickness = 2
        text_size = cv2.getTextSize(key, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
        text_x = x + (key_width - text_size[0]) // 2
        text_y = y + (key_height + text_size[1]) // 2 - 5
        cv2.putText(img, key, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)

    exit_x = w - button_width - margin
    exit_y = margin + exit_offset_y
    cv2.rectangle(img, (exit_x, exit_y),
                  (exit_x + button_width, exit_y + button_height),
                  (0, 0, 255), -1)
    cv2.putText(img, "Exit", (exit_x + 10, exit_y + 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    pointer_pos = None
    if gesture_mode == "hand" and results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)
            index_tip = handLms.landmark[8]
            x_tip = int(index_tip.x * w)
            y_tip = int(index_tip.y * h)
            pointer_pos = (x_tip, y_tip)
            cv2.circle(img, pointer_pos, 10, (0, 255, 0), -1)

    elif gesture_mode == "face":
        face_results = face_mesh.process(img_rgb)
        if face_results.multi_face_landmarks:
            for face_landmarks in face_results.multi_face_landmarks:
                nose_tip = face_landmarks.landmark[1]
                x_tip = int(nose_tip.x * w)
                y_tip = int(nose_tip.y * h)
                pointer_pos = (x_tip, y_tip)
                cv2.circle(img, pointer_pos, 10, (0, 255, 0), -1)

    if pointer_pos:
        if exit_x < pointer_pos[0] < exit_x + button_width and exit_y < pointer_pos[1] < exit_y + button_height:
            current_time = time.time()
            if current_time - prev_click_time > 2:
                cap.release()
                cv2.destroyAllWindows()
                exit()

        for key, x, y, key_width in key_positions:
            if x < pointer_pos[0] < x + key_width and y < pointer_pos[1] < y + key_height:
                current_time = time.time()
                if current_time - prev_click_time > 2:   #key pressing logic 
                    if key == "Enter":
                        pyautogui.press('enter')
                    elif key == "Backspace":
                        pyautogui.press('backspace')
                    elif key == "Space":
                        pyautogui.press('space')
                    elif key == "Lock":
                        movement_lock = not movement_lock
                    elif key == "Caps":
                        
                        caps_lock_on = not caps_lock_on   # Toggle Caps Lock state
                    elif key == "Shift":
                        shift_on = not shift_on
                    else:
                        if caps_lock_on or shift_on:
                            pyautogui.write(key.upper())
                            if shift_on:  # Turn off shift after one use
                                shift_on = False
                        else:
                            pyautogui.write(key.lower())
                    prev_click_time = current_time

    cv2.imshow("Virtual Keyboard", img)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
