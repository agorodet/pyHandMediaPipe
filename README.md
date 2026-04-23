# pyHand MediaPipe Controller

This project uses MediaPipe hand tracking to control a 3D-printed robotic hand via an ESP32. The system tracks your hand movements through a webcam, calculates finger joint angles, and sends these angles to the robotic hand over WebSockets.

## Features
- **Real-time Hand Tracking**: Uses MediaPipe for high-performance hand skeleton tracking.
- **WebSocket Communication**: Communicates with the robotic hand controller (ESP32) over low-latency WebSockets.
- **Angle Calculation**: Maps human hand gestures to robot-specific finger angles (Proximal and Distal).
- **EMA Smoothing**: Applies Exponential Moving Average to reduce jitter in movement.

## Prerequisites

- Python 3.10 or higher
- A webcam
- A robotic hand running a compatible ESP32 WebSocket server

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/agorodet/pyHandMediaPipe.git
   cd pyHandMediaPipe
   ```

2. **Set up a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Before running, open `main.py` and update the configuration variables at the top:

```python
# main.py

ESP_IP = "192.168.1.100"  # Update to your ESP32's actual IP address
WEBCAM_INDEX = 0          # Change if using an external webcam
SEND_RATE_HZ = 15         # Frequency of commands sent to the hand
SMOOTHING_FACTOR = 0.6    # Lower value = more smoothing, more latency
```

## Running the Application

Ensure your ESP32-based robotic hand is powered on and connected to the same network as your computer.

```bash
python main.py
```

### Controls
- **'q'**: Quit the application.
- **'c'**: Manually trigger auto-calibration on the robotic hand.
- **'s'**: Stop all motors immediately.

## Project Structure

- `main.py`: The entry point. Coordinates vision tracking, control logic, and UI.
- `vision.py`: Handles MediaPipe initialization and angle calculation from the hand landmarks.
- `controller.py`: Manages the WebSocket connection and protocol for the robotic hand.
- `requirements.txt`: List of Python dependencies.

## Angle Mapping
The system maps four fingers (Index, Middle, Ring, Pinky). For each finger, it calculates:
- **Proximal Angle**: The bend at the base joint (MCP).
- **Distal Angle**: The combined bend of the middle joint (PIP).

Angles are normalized between 0° (straight) and 90° (fully bent) before being sent to the robot.

## License
[MIT](LICENSE)
