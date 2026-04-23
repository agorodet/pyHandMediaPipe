import cv2
import mediapipe as mp
import numpy as np
import math

class HandVisionTracker:
    def __init__(self, max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        
        # Fingers map: (MCP, PIP, DIP, TIP)
        # Finger 1: Index, 2: Middle, 3: Ring, 4: Pinky
        self.finger_landmarks = {
            1: (5, 6, 7, 8),
            2: (9, 10, 11, 12),
            3: (13, 14, 15, 16),
            4: (17, 18, 19, 20)
        }

    def process_frame(self, frame):
        """
        Process an BGR frame, returning the processed RGB image and tracked landmarks.
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        return results

    def draw_landmarks(self, frame, results):
        """
        Draws skeleton over the frame.
        """
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame, 
                    hand_landmarks, 
                    self.mp_hands.HAND_CONNECTIONS
                )
        return frame

    def calculate_angle(self, p1, p2, p3):
        """
        Calculate 3D angle between three points (p1, p2, p3) where p2 is the vertex.
        Returns the bending angle in degrees. 0 means straight line, 90 means right angle.
        """
        v1 = np.array([p1.x - p2.x, p1.y - p2.y, p1.z - p2.z])
        v2 = np.array([p3.x - p2.x, p3.y - p2.y, p3.z - p2.z])
        
        v1_norm = np.linalg.norm(v1)
        v2_norm = np.linalg.norm(v2)
        
        if v1_norm == 0 or v2_norm == 0:
            return 0.0
            
        dot_product = np.dot(v1, v2)
        # Clamp to avoid precision issues outside [-1, 1]
        cos_angle = np.clip(dot_product / (v1_norm * v2_norm), -1.0, 1.0)
        
        # Angle in radians
        angle = math.acos(cos_angle)
        
        # Convert to degrees. An angle of 180 means the points are in a straight line.
        # We want to measure the "bend", so a straight line is 0 bend.
        # Bend = 180 - angle_in_degrees
        angle_deg = math.degrees(angle)
        bend_angle = 180.0 - angle_deg
        
        return max(0.0, min(90.0, bend_angle)) # Clamp to 0-90 for the robot

    def get_finger_angles(self, results):
        """
        Returns a dictionary mapping finger_id (1-4) to {"prox_deg": float, "dist_deg": float}
        """
        angles = {}
        if not results.multi_hand_landmarks:
            return angles
            
        # For simplicity, we just use the first detected hand
        landmarks = results.multi_hand_landmarks[0].landmark
        
        # Wrist is 0
        wrist = landmarks[0]
        
        for finger_id, (mcp_idx, pip_idx, dip_idx, tip_idx) in self.finger_landmarks.items():
            mcp = landmarks[mcp_idx]
            pip = landmarks[pip_idx]
            dip = landmarks[dip_idx]
            tip = landmarks[tip_idx]
            
            # Proximal angle: bend between Wrist-MCP and MCP-PIP
            # This represents the base joint bending
            prox_deg = self.calculate_angle(wrist, mcp, pip)
            
            # Distal angle: bend between MCP-PIP and PIP-DIP
            # The robot might combine PIP/DIP into one 'distal' tendon. We use PIP as vertex.
            dist_deg = self.calculate_angle(mcp, pip, dip)
            
            angles[finger_id] = {
                "prox_deg": prox_deg,
                "dist_deg": dist_deg
            }
            
        return angles
