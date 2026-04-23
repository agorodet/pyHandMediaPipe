import json
import threading
import time
import websocket

class RobotHandController:
    def __init__(self, ip_address):
        self.ip_address = ip_address
        self.ws_url = f"ws://{ip_address}/ws"
        self.ws = None
        self.connected = False
        self._thread = None
        self._stop_event = threading.Event()

    def _on_message(self, ws, message):
        # We can parse telemetry here if needed
        # For now, just silently accept to avoid spamming console
        pass

    def _on_error(self, ws, error):
        print(f"[Hand] Error: {error}")

    def _on_close(self, ws, close_status_code, close_msg):
        self.connected = False
        print("[Hand] Connection closed.")

    def _on_open(self, ws):
        print("[Hand] Connected! Sending auto-calibration 'cf' command...")
        self.connected = True
        self.calibrate()

    def connect(self):
        """Starts the WebSocket connection in a background thread."""
        websocket.enableTrace(False)
        self.ws = websocket.WebSocketApp(
            self.ws_url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close
        )
        self._thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self._thread.start()
        
        # Wait for connection to establish
        timeout = 5
        start_time = time.time()
        while not self.connected and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        if not self.connected:
            print(f"[Hand] Failed to connect to {self.ws_url} within {timeout} seconds.")

    def disconnect(self):
        if self.ws:
            self.ws.close()
        self.connected = False

    def send_cmd(self, payload: dict):
        """Helper to send a JSON command if connected."""
        if self.connected and self.ws:
            try:
                self.ws.send(json.dumps(payload))
            except Exception as e:
                print(f"[Hand] Failed to send command: {e}")
        else:
            print("[Hand] Warning: Cannot send command, not connected.")

    # --- Safety & Init Commands ---
    def calibrate(self):
        self.send_cmd({"cmd": "cf"})

    def stop_all(self):
        self.send_cmd({"cmd": "sa"})

    def reset_all_encoders(self):
        self.send_cmd({"cmd": "ra"})

    def move_all_to_zero(self):
        self.send_cmd({"cmd": "mz"})

    # --- High-Level Finger Commands ---
    def move_finger_deg(self, finger_id: int, prox_deg: float, dist_deg: float, tol: int = 5):
        """
        Move finger by degrees.
        Fingers are ID'd 1 through 4.
        """
        self.send_cmd({
            "cmd": "finger_deg",
            "finger": finger_id,
            "prox_deg": float(prox_deg),
            "dist_deg": float(dist_deg),
            "tol": tol
        })

    def move_finger_counts(self, finger_id: int, prox: int, dist: int, tol: int = 5):
        self.send_cmd({
            "cmd": "finger",
            "finger": finger_id,
            "prox": int(prox),
            "dist": int(dist),
            "tol": tol
        })

    # --- Individual Motor Control ---
    def pos(self, motor_id: int, pos: int, tol: int = 5):
        self.send_cmd({
            "cmd": "pos",
            "motor": motor_id,
            "pos": int(pos),
            "tol": tol
        })

    def jog(self, motor_id: int, direction: str):
        """direction: 'f' or 'b'"""
        self.send_cmd({
            "cmd": "jog",
            "motor": motor_id,
            "dir": direction
        })

    def stop_motor(self, motor_id: int):
        self.send_cmd({
            "cmd": "stop",
            "motor": motor_id
        })

    # --- Demo Sequences ---
    def play_demo(self, demo_type: str):
        """
        Valid types: 'fd' (curl/uncurl), 'fp' (peace), 'fr' (rock on), 
        'fm' (middle), 'f_pt' (pointing), 'f_hc' (half curl)
        """
        self.send_cmd({
            "cmd": "demo",
            "type": demo_type
        })

if __name__ == "__main__":
    # Test script usage
    ESP_IP = "192.168.1.100"  # Replace with actual IP
    print(f"Connecting to ESP at {ESP_IP}...")
    hand = RobotHandController(ESP_IP)
    hand.connect()
    
    if hand.connected:
        print("Waiting 2 seconds...")
        time.sleep(2)
        print("Triggering Half Curl demo...")
        hand.play_demo("f_hc")
        time.sleep(5)
        print("Stopping all...")
        hand.stop_all()
        hand.disconnect()
