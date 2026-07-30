
Hand gesture drone · PY
"""
Hand Gesture Drone Control — MediaPipe + PySimVerse
----------------------------------------------------
Requirements:
    pip install mediapipe opencv-python
 
Model file (place in same folder as this script):
    https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
 
Gesture Map:
    ✊ Fist (0 fingers)     → STOP (all controls zero)
    🖐 Open hand (5 fingers) → HOVER (same as stop but explicit)
    ☝ 1 finger up           → ASCEND
    🤞 2 fingers up          → DESCEND
    🤟 3 fingers up          → FORWARD
    🖖 4 fingers up          → BACKWARD
 
Press Q in the webcam window to land and quit.
"""
 
import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe import solutions
from mediapipe.framework.formats import landmark_pb2
from pysimverse import Drone
import numpy as np
 
# ── Constants ──────────────────────────────────────────────────────────────────
SPEED        = 60    # Movement speed sent to drone (0–100)
GESTURE_HOLD = 0.15  # Seconds a gesture must be stable before acting on it
 
# Landmark indices
TIPS        = [4, 8, 12, 16, 20]
PIP_JOINTS  = [3, 6, 10, 14, 18]
 
# ── Gesture Detection Helpers ──────────────────────────────────────────────────
 
def count_fingers(hand_landmarks) -> int:
    """Count extended fingers on one hand."""
    count = 0
    for tip, pip in zip(TIPS, PIP_JOINTS):
        if tip == 4:                                        # Thumb: use x-axis
            if hand_landmarks[tip].x < hand_landmarks[pip].x:
                count += 1
        else:                                               # Fingers: use y-axis
            if hand_landmarks[tip].y < hand_landmarks[pip].y:
                count += 1
    return count
 
 
def fingers_to_gesture(finger_count: int) -> str:
    return {
        0: "STOP",
        1: "ASCEND",
        2: "DESCEND",
        3: "FORWARD",
        4: "BACKWARD",
        5: "HOVER",
    }.get(finger_count, "STOP")
 
 
def gesture_to_rc(gesture: str):
    """Return (left_right, forward_backward, up_down, yaw) for a gesture."""
    if gesture == "FORWARD":
        return (0,  SPEED, 0, 0)
    if gesture == "BACKWARD":
        return (0, -SPEED, 0, 0)
    if gesture == "ASCEND":
        return (0, 0,  SPEED, 0)
    if gesture == "DESCEND":
        return (0, 0, -SPEED, 0)
    return (0, 0, 0, 0)   # STOP / HOVER
 
 
# ── Drawing Helper ─────────────────────────────────────────────────────────────
 
def draw_landmarks(rgb_image: np.ndarray, detection_result) -> np.ndarray:
    annotated = np.copy(rgb_image)
    for hand_landmarks in detection_result.hand_landmarks:
        proto = landmark_pb2.NormalizedLandmarkList()
        proto.landmark.extend([
            landmark_pb2.NormalizedLandmark(x=lm.x, y=lm.y, z=lm.z)
            for lm in hand_landmarks
        ])
        solutions.drawing_utils.draw_landmarks(
            annotated, proto,
            solutions.hands.HAND_CONNECTIONS,
            solutions.drawing_styles.get_default_hand_landmarks_style(),
            solutions.drawing_styles.get_default_hand_connections_style(),
        )
    return annotated
 
 
# ── Gesture Stability Buffer ───────────────────────────────────────────────────
 
class GestureBuffer:
    """Only emit a gesture once it has been held for GESTURE_HOLD seconds."""
    def __init__(self, hold_secs: float = GESTURE_HOLD):
        self.hold_secs   = hold_secs
        self._candidate  = None
        self._since      = 0.0
        self.current     = "STOP"
 
    def update(self, gesture: str) -> str:
        now = time.time()
        if gesture != self._candidate:
            self._candidate = gesture
            self._since     = now
        elif now - self._since >= self.hold_secs:
            self.current = gesture
        return self.current
 
 
# ── Main ───────────────────────────────────────────────────────────────────────
 
def main():
    # --- MediaPipe setup ---
    base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.5,
    )
    detector = vision.HandLandmarker.create_from_options(options)
 
    # --- Webcam setup ---
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam.")
 
    # --- Drone setup ---
    drone = Drone()
    drone.connect()
    drone.streamon()
    drone.take_off()
    time.sleep(1)
 
    gesture_buf = GestureBuffer()
    snapshot_count = 0
 
    print("\nGesture Controls:")
    print("  ✊ Fist (0 fingers)      → STOP")
    print("  🖐 Open hand (5 fingers)  → HOVER")
    print("  ☝ 1 finger               → ASCEND")
    print("  🤞 2 fingers              → DESCEND")
    print("  🤟 3 fingers              → FORWARD")
    print("  🖖 4 fingers              → BACKWARD")
    print("\nPress Q in the webcam window to land and quit.\n")
 
    while True:
        # ── Read webcam frame ──────────────────────────────────────────────────
        ret, cam_frame = cap.read()
        if not ret:
            break
        cam_frame = cv2.flip(cam_frame, 1)
        rgb_cam   = cv2.cvtColor(cam_frame, cv2.COLOR_BGR2RGB)
 
        # ── Detect hand gesture ────────────────────────────────────────────────
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_cam)
        result   = detector.detect(mp_image)
 
        raw_gesture = "STOP"
        if result.hand_landmarks:
            fingers     = count_fingers(result.hand_landmarks[0])
            raw_gesture = fingers_to_gesture(fingers)
 
        gesture = gesture_buf.update(raw_gesture)
        lr, fb, ud, yaw = gesture_to_rc(gesture)
 
        # ── Send RC command ────────────────────────────────────────────────────
        drone.send_rc_control(lr, fb, ud, yaw)
 
        # ── Draw landmarks on webcam feed ──────────────────────────────────────
        annotated_rgb = draw_landmarks(rgb_cam, result)
        display       = cv2.cvtColor(annotated_rgb, cv2.COLOR_RGB2BGR)
 
        # Gesture overlay
        color = (0, 200, 0) if gesture != "STOP" else (0, 0, 220)
        cv2.putText(display, f"Gesture: {gesture}", (10, 40),
                    cv2.FONT_HERSHEY_DUPLEX, 1.1, color, 2, cv2.LINE_AA)
        cv2.putText(display, "Q = land & quit", (10, display.shape[0] - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
 
        cv2.imshow("Hand Gesture Control — Webcam", display)
 
        # ── Drone camera feed ──────────────────────────────────────────────────
        drone_frame, ok = drone.get_frame()
        if ok and drone_frame is not None:
            cv2.imshow("Drone Feed", drone_frame)
 
        # ── Quit ───────────────────────────────────────────────────────────────
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("Landing...")
            break
 
        time.sleep(0.05)
 
    # ── Cleanup ────────────────────────────────────────────────────────────────
    drone.land()
    time.sleep(1)
    cap.release()
    cv2.destroyAllWindows()
    detector.close()
    print("Drone landed. Goodbye!")
 
 
if __name__ == "__main__":
    main()
 
