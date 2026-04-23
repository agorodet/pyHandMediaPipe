import cv2
import time
from controller import RobotHandController
from vision import HandVisionTracker

# --- CONFIGURATION ---
ESP_IP = "192.168.1.100"  # CHANGE THIS TO YOUR ESP32 IP
WEBCAM_INDEX = 0          # Default webcam
SEND_RATE_HZ = 15         # How many times per second to send commands to the hand
SMOOTHING_FACTOR = 0.6    # For exponential moving average (1.0 = no smoothing)
# ---------------------

def main():
    print("Initializing Vision Tracker...")
    vision = HandVisionTracker()
    
    print(f"Connecting to Robot Hand at {ESP_IP}...")
    hand = RobotHandController(ESP_IP)
    hand.connect()
    
    if not hand.connected:
        print("[Warning] Could not connect to the hand. Running in vision-only mode.")
    
    cap = cv2.VideoCapture(WEBCAM_INDEX)
    if not cap.isOpened():
        print(f"Error: Could not open webcam {WEBCAM_INDEX}")
        return

    # To calculate FPS
    prev_time = time.time()
    
    # Rate limiting for websocket sends
    last_send_time = time.time()
    send_interval = 1.0 / SEND_RATE_HZ

    # State for smoothing angles
    # current_angles[finger_id] = {"prox": 0, "dist": 0}
    current_smoothed_angles = {
        1: {"prox_deg": 0.0, "dist_deg": 0.0},
        2: {"prox_deg": 0.0, "dist_deg": 0.0},
        3: {"prox_deg": 0.0, "dist_deg": 0.0},
        4: {"prox_deg": 0.0, "dist_deg": 0.0}
    }

    print("Starting Main Loop. Press 'q' to quit.")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        # Mirror the frame so it acts like a mirror
        frame = cv2.flip(frame, 1)
        
        # Process vision
        results = vision.process_frame(frame)
        
        # Draw skeleton
        frame = vision.draw_landmarks(frame, results)
        
        # Get raw angles
        raw_angles = vision.get_finger_angles(results)
        
        current_time = time.time()
        fps = 1 / (current_time - prev_time)
        prev_time = current_time
        
        if raw_angles:
            # Apply Exponential Moving Average (EMA) smoothing
            for finger_id, angles in raw_angles.items():
                current_smoothed_angles[finger_id]["prox_deg"] = (
                    SMOOTHING_FACTOR * angles["prox_deg"] + 
                    (1 - SMOOTHING_FACTOR) * current_smoothed_angles[finger_id]["prox_deg"]
                )
                current_smoothed_angles[finger_id]["dist_deg"] = (
                    SMOOTHING_FACTOR * angles["dist_deg"] + 
                    (1 - SMOOTHING_FACTOR) * current_smoothed_angles[finger_id]["dist_deg"]
                )
                
            # Send to ESP32 at defined rate
            if hand.connected and (current_time - last_send_time) >= send_interval:
                for finger_id, smoothed in current_smoothed_angles.items():
                    hand.move_finger_deg(
                        finger_id, 
                        prox_deg=round(smoothed["prox_deg"], 1), 
                        dist_deg=round(smoothed["dist_deg"], 1)
                    )
                last_send_time = current_time

            # UI Overlay - Show Angles
            y_offset = 60
            for finger_id, smoothed in current_smoothed_angles.items():
                text = f"F{finger_id}: P={int(smoothed['prox_deg'])} D={int(smoothed['dist_deg'])}"
                cv2.putText(frame, text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                y_offset += 25
        else:
            cv2.putText(frame, "No hand detected", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # UI Overlay - Status
        status_text = "Connected" if hand.connected else "Disconnected"
        status_color = (0, 255, 0) if hand.connected else (0, 0, 255)
        cv2.putText(frame, f"ESP: {status_text}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        cv2.putText(frame, f"FPS: {int(fps)}", (frame.shape[1] - 100, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

        # Show the window
        cv2.imshow("Robot Hand Vision Controller", frame)

        # Handle keypresses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            print("Manual calibrate requested.")
            hand.calibrate()
        elif key == ord('s'):
            print("Stopping all motors.")
            hand.stop_all()

    # Cleanup
    print("Cleaning up...")
    hand.stop_all()
    time.sleep(0.5)
    hand.disconnect()
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
