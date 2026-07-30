
Drone keyboard control · PY
import time
from pysimverse import Drone
from pynput import keyboard
 
# --- Initialize Drone ---
drone = Drone()
drone.connect()
drone.take_off()
 
# --- Speed Settings ---
MOVE_SPEED = 50       # Speed for forward/backward/left/right movement
VERTICAL_SPEED = 50   # Speed for up/down movement
ROTATION_SPEED = 50   # Speed for yaw (rotation) — adjust independently here
 
# --- RC Control State ---
left_right = 0
forward_backward = 0
up_down = 0
yaw = 0
 
# --- Active Keys Tracker ---
active_keys = set()
 
# --- Key Mappings (displayed on startup) ---
CONTROLS = """
╔══════════════════════════════════╗
║     DRONE KEYBOARD CONTROLS      ║
╠══════════════════════════════════╣
║  W / S   →  Forward / Backward   ║
║  A / D   →  Left / Right         ║
║  Up / Dn →  Ascend / Descend     ║
║  Q / E   →  Rotate Left / Right  ║
║  Z       →  Take Snapshot        ║
║  ESC     →  Land & Exit          ║
╚══════════════════════════════════╝
"""
 
def compute_rc():
    """Compute RC values from currently active keys."""
    global left_right, forward_backward, up_down, yaw
 
    lr = 0
    fb = 0
    ud = 0
    y = 0
 
    if keyboard.Key.left in active_keys or 'a' in active_keys:
        lr = -MOVE_SPEED
    if keyboard.Key.right in active_keys or 'd' in active_keys:
        lr = MOVE_SPEED
 
    if 'w' in active_keys:
        fb = MOVE_SPEED
    if 's' in active_keys:
        fb = -MOVE_SPEED
 
    if keyboard.Key.up in active_keys:
        ud = VERTICAL_SPEED
    if keyboard.Key.down in active_keys:
        ud = -VERTICAL_SPEED
 
    if 'q' in active_keys:
        y = -ROTATION_SPEED
    if 'e' in active_keys:
        y = ROTATION_SPEED
 
    left_right = lr
    forward_backward = fb
    up_down = ud
    yaw = y
 
def take_snapshot():
    """Capture a snapshot from the drone's camera."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"snapshot_{timestamp}.png"
    try:
        frame = drone.get_frame_read().frame
        import cv2
        cv2.imwrite(filename, frame)
        print(f"[SNAPSHOT] Saved → {filename}")
    except Exception as e:
        print(f"[SNAPSHOT ERROR] {e}")
 
def on_press(key):
    try:
        k = key.char.lower()
        active_keys.add(k)
        if k == 'z':
            take_snapshot()
    except AttributeError:
        active_keys.add(key)
        if key == keyboard.Key.esc:
            return False  # Stop listener
 
def on_release(key):
    try:
        active_keys.discard(key.char.lower())
    except AttributeError:
        active_keys.discard(key)
 
# --- Start Keyboard Listener (non-blocking) ---
print(CONTROLS)
listener = keyboard.Listener(on_press=on_press, on_release=on_release)
listener.start()
 
# --- Main Control Loop ---
print("[DRONE] Airborne. Use keyboard to fly. ESC to land.")
try:
    while listener.running:
        compute_rc()
        drone.send_rc_control(left_right, forward_backward, up_down, yaw)
        time.sleep(0.05)  # ~20Hz update rate
except KeyboardInterrupt:
    pass
 
# --- Land & Disconnect ---
print("[DRONE] Landing...")
drone.land()
time.sleep(2)
listener.stop()
print("[DRONE] Mission complete.")
 
