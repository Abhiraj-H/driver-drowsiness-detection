import os
import sys

# Auto-activate local .venv to prevent macOS global environment conflicts
venv_python = os.path.abspath(os.path.join(os.path.dirname(__file__), '.venv', 'bin', 'python'))
if os.path.exists(venv_python) and sys.executable != venv_python:
    print(f"Relaunching using virtual environment: {venv_python}")
    os.execv(venv_python, [venv_python] + sys.argv)

import cv2
import numpy as np
from tensorflow.keras.models import load_model

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# ─── Eye region proportions within a detected face ────────────────────────────
# These are approximate but consistent fractions of the face bounding box.
# Adjust if needed for your face/camera.
EYE_Y_START = 0.22   # top of eye region (fraction of face height)
EYE_Y_END   = 0.50   # bottom of eye region
LEFT_EYE_X_START  = 0.04
LEFT_EYE_X_END    = 0.46
RIGHT_EYE_X_START = 0.54
RIGHT_EYE_X_END   = 0.96

SLEEPY_THRESHOLD  = 0.55   # CNN confidence above which an eye is "sleepy"
SCORE_THRESHOLD   = 20     # consecutive frames before alert fires
DECAY_RATE        = 1      # score points removed per frame when awake

def crop_eye(face_gray, x_start_frac, x_end_frac):
    """Crop one eye from the face ROI using fixed proportions, resize to 24x24."""
    h, w = face_gray.shape
    y1 = int(h * EYE_Y_START)
    y2 = int(h * EYE_Y_END)
    x1 = int(w * x_start_frac)
    x2 = int(w * x_end_frac)
    eye = face_gray[y1:y2, x1:x2]
    if eye.size == 0:
        return None, None, None, None, None
    eye_resized = cv2.resize(eye, (24, 24))
    return eye_resized, x1, y1, x2 - x1, y2 - y1

def predict_eye(model, eye_gray):
    """Return (prob_awake, prob_sleepy) for a 24x24 grayscale eye crop."""
    inp = (eye_gray / 255.0).reshape(1, 24, 24, 1)
    probs = model.predict(inp, verbose=0)[0]
    # Class order (alphabetical): 0=awake, 1=sleepy
    return float(probs[0]), float(probs[1])

def draw_eye_box(frame, face_x, face_y, face_w, face_h,
                 x_start_frac, x_end_frac, prob_sleepy, label):
    """Draw a coloured box around the eye region on the original frame."""
    y1 = face_y + int(face_h * EYE_Y_START)
    y2 = face_y + int(face_h * EYE_Y_END)
    x1 = face_x + int(face_w * x_start_frac)
    x2 = face_x + int(face_w * x_end_frac)
    color = (0, 0, 255) if prob_sleepy > SLEEPY_THRESHOLD else (0, 220, 60)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.putText(frame, f"{label}: {prob_sleepy:.0%}",
                (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)

def main():
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    model_path = os.path.join(os.path.dirname(__file__), 'drowsiness_model.h5')
    if not os.path.exists(model_path):
        print(f"Model not found at '{model_path}'. Run train.py first.")
        return

    print("Loading model...")
    model = load_model(model_path)
    print("Model loaded.  Class map: 0=awake  1=sleepy")
    print(f"Alert fires when BOTH eyes > {SLEEPY_THRESHOLD:.0%} sleepy for {SCORE_THRESHOLD} frames.")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open webcam.")
        return

    score = 0
    import time
    last_alarm_time = 0.0
    border_thickness = 2

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Frame grab failed.")
            break

        height, width = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100))

        both_eyes_sleepy = False
        face_detected = len(faces) > 0

        for (fx, fy, fw, fh) in faces[:1]:   # process only the largest/first face
            cv2.rectangle(frame, (fx, fy), (fx+fw, fy+fh), (180, 180, 180), 1)
            face_gray = gray[fy:fy+fh, fx:fx+fw]

            # ── Left eye ────────────────────────────────────────────────────
            left_eye, lx, ly, lw, lh = crop_eye(
                face_gray, LEFT_EYE_X_START, LEFT_EYE_X_END)
            left_awake, left_sleepy = (0.5, 0.5)
            if left_eye is not None:
                left_awake, left_sleepy = predict_eye(model, left_eye)
                draw_eye_box(frame, fx, fy, fw, fh,
                             LEFT_EYE_X_START, LEFT_EYE_X_END,
                             left_sleepy, "L")

            # ── Right eye ───────────────────────────────────────────────────
            right_eye, rx, ry, rw, rh = crop_eye(
                face_gray, RIGHT_EYE_X_START, RIGHT_EYE_X_END)
            right_awake, right_sleepy = (0.5, 0.5)
            if right_eye is not None:
                right_awake, right_sleepy = predict_eye(model, right_eye)
                draw_eye_box(frame, fx, fy, fw, fh,
                             RIGHT_EYE_X_START, RIGHT_EYE_X_END,
                             right_sleepy, "R")

            # ── Both eyes must be sleepy to count ───────────────────────────
            if (left_sleepy > SLEEPY_THRESHOLD and right_sleepy > SLEEPY_THRESHOLD):
                both_eyes_sleepy = True

        # ── Score accumulation ──────────────────────────────────────────────
        if face_detected:
            if both_eyes_sleepy:
                score += 1
            else:
                score = max(0, score - DECAY_RATE)
        else:
            score = max(0, score - DECAY_RATE)

        # ── HUD: progress bar ───────────────────────────────────────────────
        bar_max_w = width - 40
        fill = int(min(score / SCORE_THRESHOLD, 1.0) * bar_max_w)
        bar_color = (0, 0, 255) if score >= SCORE_THRESHOLD else (0, 200, 80)
        cv2.rectangle(frame, (20, height - 28), (20 + fill, height - 10), bar_color, -1)
        cv2.rectangle(frame, (20, height - 28), (20 + bar_max_w, height - 10), (255, 255, 255), 1)
        cv2.putText(frame, f"Drowsiness: {score}/{SCORE_THRESHOLD}",
                    (20, height - 33), cv2.FONT_HERSHEY_SIMPLEX,
                    0.52, (255, 255, 255), 1, cv2.LINE_AA)

        # ── Status label ────────────────────────────────────────────────────
        if score >= SCORE_THRESHOLD:
            # ── ALERT ───────────────────────────────────────────────────────
            now = time.time()
            if now - last_alarm_time > 1.0:
                last_alarm_time = now
                try:
                    import subprocess
                    subprocess.Popen(["afplay", "/System/Library/Sounds/Ping.aiff"])
                except Exception as e:
                    print(f"Audio error: {e}")

            border_thickness = border_thickness + 2 if border_thickness < 14 else 2
            cv2.rectangle(frame, (0, 0), (width, height), (0, 0, 255), border_thickness)
            cv2.putText(frame, "DROWSINESS ALERT!",
                        (width // 2 - 170, height // 2),
                        cv2.FONT_HERSHEY_DUPLEX, 1.6, (0, 0, 255), 3, cv2.LINE_AA)
        else:
            border_thickness = 2
            if not face_detected:
                status, col = "No face", (80, 80, 255)
            elif both_eyes_sleepy:
                status, col = "Eyes closing...", (0, 120, 255)
            else:
                status, col = "Awake", (0, 210, 60)
            cv2.putText(frame, status, (12, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.85, col, 2, cv2.LINE_AA)

        cv2.imshow('Drowsiness Detector  [q = quit]', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
