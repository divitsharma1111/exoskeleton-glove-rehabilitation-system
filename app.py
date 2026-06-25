"""
Exoskeleton Glove Rehabilitation System - Flask Backend with WebSocket
Modes: Manual (sliders), Auto-Rehab (cycles), Bio-Feedback (MPU6050 triggered)
ESP32 integration via WebSocket & HTTP
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import threading
import time
import math

app = Flask(__name__)
app.config['SECRET_KEY'] = 'exoskeleton-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*")

# ─────────────────────────────────────────────
# Global System State
# ─────────────────────────────────────────────
system_state = {
    "mode": "Manual",  # Manual, Auto-Rehab, Bio-Feedback
    "connected": False,
    "servo_angles": {"index": 0, "middle": 0, "ring": 0, "pinky": 0},
    "sensors": {
        "tremor_hz": 0,
        "skin_temp": 0,
        "moisture": 0,
        "motion_intent": 0,  # rad/s from MPU6050
        "acc_x": 0,
        "acc_y": 0,
        "acc_z": 0,
    },
    "auto_rehab": {
        "running": False,
        "cycle_count": 0,
        "target_cycles": 20,
    },
    "bio_feedback": {
        "motion_detected": False,
        "threshold": 0.3,  # rad/s threshold to trigger movement
    }
}

session_start = time.time()
auto_rehab_thread = None
state_lock = threading.Lock()


def emit_servo_update():
    """Send the current servo angles to every connected dashboard."""
    with state_lock:
        angles = system_state["servo_angles"].copy()
    socketio.emit("servo_update", angles)


def emit_auto_rehab_status(cycle, total, running):
    """Send auto-rehab progress to every connected dashboard."""
    socketio.emit("auto_rehab_status", {
        "cycle": cycle,
        "total": total,
        "running": running
    })


# ─────────────────────────────────────────────
# Auto-Rehab Cycles (Predefined finger movements)
# ─────────────────────────────────────────────
def auto_rehab_sequence():
    """Run predefined slow flexion/extension cycles"""
    global system_state, auto_rehab_thread
    
    with state_lock:
        system_state["auto_rehab"]["running"] = True
        target = system_state["auto_rehab"]["target_cycles"]
    
    for cycle in range(target):
        with state_lock:
            running = system_state["auto_rehab"]["running"]
        if not running:
            break
            
        # Slow sine wave: flex/extend all fingers in sync
        for step in range(0, 181, 5):
            with state_lock:
                running = system_state["auto_rehab"]["running"]
            if not running:
                break
                
            angle = step  # 0 to 180 degrees
           
            with state_lock:
                system_state["servo_angles"]["index"] = angle
                system_state["servo_angles"]["middle"] = angle
                system_state["servo_angles"]["ring"] = angle
                system_state["servo_angles"]["pinky"] = angle
            
            emit_servo_update()
            time.sleep(0.05)  # 50ms per step = slow movement
        
        # Return to rest
        for step in range(180, -1, -5):
            with state_lock:
                running = system_state["auto_rehab"]["running"]
            if not running:
                break
            angle = step
            
            with state_lock:
                system_state["servo_angles"]["index"] = angle
                system_state["servo_angles"]["middle"] = angle
                system_state["servo_angles"]["ring"] = angle
                system_state["servo_angles"]["pinky"] = angle
            
            emit_servo_update()
            time.sleep(0.05)
        
        with state_lock:
            system_state["auto_rehab"]["cycle_count"] = cycle + 1
        emit_auto_rehab_status(cycle + 1, target, True)
        time.sleep(0.2)  # Rest between cycles
    
    with state_lock:
        system_state["auto_rehab"]["running"] = False
        final_cycle = system_state["auto_rehab"]["cycle_count"]
    emit_auto_rehab_status(final_cycle, target, False)


# ─────────────────────────────────────────────
# Simulated Sensor Data (Replace with real ESP32 data)
# ─────────────────────────────────────────────
def read_simulated_sensors():
    """Simulate sensor data — replace with real ESP32 in production"""
    elapsed = time.time() - session_start
    
    tremor = 3.5 + math.sin(elapsed * 0.05) * 0.8
    temp = 34.0 + math.sin(elapsed * 0.08) * 1.2
    moisture = 360 + math.sin(elapsed * 0.1) * 50
    motion = abs(math.sin(elapsed * 0.3)) * 2.0
    
    return {
        "tremor_hz": round(tremor, 2),
        "skin_temp": round(temp, 1),
        "moisture": int(moisture),
        "motion_intent": round(motion, 2),
        "acc_x": round(math.sin(elapsed * 0.2) * 9.8, 2),
        "acc_y": round(math.cos(elapsed * 0.15) * 9.8, 2),
        "acc_z": 9.8,
    }


# ─────────────────────────────────────────────
# Flask Routes
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    """Current system status endpoint"""
    with state_lock:
        data = {
            "mode": system_state["mode"],
            "connected": system_state["connected"],
            "servo_angles": system_state["servo_angles"].copy(),
            "sensors": system_state["sensors"].copy(),
            "auto_rehab": system_state["auto_rehab"].copy(),
            "bio_feedback": system_state["bio_feedback"].copy(),
        }

    # Use simulated values only before the ESP32 starts posting real data.
    if not data["connected"]:
        data["sensors"] = read_simulated_sensors()

    return jsonify(data)


@app.route("/api/esp32/data", methods=["POST"])
def esp32_data():
    """
    ESP32 posts sensor data here.
    Expected JSON: {
        "tremor_hz": 3.5,
        "skin_temp": 34.2,
        "moisture": 380,
        "motion_intent": 0.5,
        "acc_x": 0.1,
        "acc_y": 0.2,
        "acc_z": 9.8
    }
    """
    try:
        data = request.get_json()
        if not isinstance(data, dict):
            return jsonify({"error": "Expected JSON object"}), 400

        allowed_sensor_keys = {
            "tremor_hz",
            "skin_temp",
            "moisture",
            "motion_intent",
            "acc_x",
            "acc_y",
            "acc_z",
        }
        sensor_update = {
            key: data[key]
            for key in allowed_sensor_keys
            if key in data and isinstance(data[key], (int, float))
        }

        with state_lock:
            system_state["sensors"].update(sensor_update)
            system_state["connected"] = True
            current_mode = system_state["mode"]
            threshold = system_state["bio_feedback"]["threshold"]
        
        # Bio-Feedback: if motion detected above threshold, trigger movement
        if current_mode == "Bio-Feedback":
            motion = sensor_update.get("motion_intent", 0)
            if motion > threshold:
                with state_lock:
                    system_state["bio_feedback"]["motion_detected"] = True
                # Simple response: move fingers proportionally to motion intent
                move_amount = min(int(motion * 90), 180)
                with state_lock:
                    system_state["servo_angles"]["index"] = move_amount
                    system_state["servo_angles"]["middle"] = move_amount
                emit_servo_update()
            else:
                with state_lock:
                    system_state["bio_feedback"]["motion_detected"] = False
        
        with state_lock:
            sensors = system_state["sensors"].copy()
        socketio.emit("sensor_update", sensors)
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        print(f"Error processing ESP32 data: {e}")
        with state_lock:
            system_state["connected"] = False
        return jsonify({"error": str(e)}), 400


# ─────────────────────────────────────────────
# WebSocket Events
# ─────────────────────────────────────────────
@socketio.on("connect")
def handle_connect():
    print(f"Client connected")
    emit("connection_response", {
        "data": "Connected to exoskeleton glove system",
        "status": system_state
    })


@socketio.on("set_mode")
def handle_set_mode(data):
    """Switch between Manual, Auto-Rehab, Bio-Feedback"""
    global auto_rehab_thread
    mode = data.get("mode")
    
    if mode in ["Manual", "Auto-Rehab", "Bio-Feedback"]:
        with state_lock:
            system_state["mode"] = mode
            
            # Stop auto-rehab if switching away
            if mode != "Auto-Rehab" and system_state["auto_rehab"]["running"]:
                system_state["auto_rehab"]["running"] = False
        
        emit("mode_changed", {"mode": mode}, broadcast=True)
        print(f"Mode changed to: {mode}")


@socketio.on("start_auto_rehab")
def handle_start_auto_rehab(data):
    """Start Auto-Rehab cycles"""
    global auto_rehab_thread
    
    target_cycles = int(data.get("cycles", 20))
    target_cycles = max(1, min(100, target_cycles))

    with state_lock:
        if system_state["auto_rehab"]["running"]:
            emit("auto_rehab_started", {
                "cycles": system_state["auto_rehab"]["target_cycles"],
                "already_running": True
            })
            return

        system_state["mode"] = "Auto-Rehab"
        system_state["auto_rehab"]["target_cycles"] = target_cycles
        system_state["auto_rehab"]["cycle_count"] = 0
    
    # Run in background thread so it doesn't block
    auto_rehab_thread = threading.Thread(target=auto_rehab_sequence, daemon=True)
    auto_rehab_thread.start()
    emit("auto_rehab_started", {"cycles": target_cycles}, broadcast=True)


@socketio.on("stop_auto_rehab")
def handle_stop_auto_rehab():
    """Stop Auto-Rehab cycles"""
    with state_lock:
        system_state["auto_rehab"]["running"] = False
    emit("auto_rehab_stopped", {}, broadcast=True)


@socketio.on("manual_servo_move")
def handle_manual_servo_move(data):
    """Manual mode: move servo to specific angle"""
    finger = data.get("finger")  # thumb, index, middle, ring, pinky
    angle = int(data.get("angle", 0))
    angle = max(0, min(180, angle))  # Clamp to 0-180
    
    with state_lock:
        if finger not in system_state["servo_angles"]:
            return

        system_state["servo_angles"][finger] = angle
        angles = system_state["servo_angles"].copy()

    emit("servo_update", angles, broadcast=True)


@socketio.on("move_all_fingers")
def handle_move_all_fingers(data):
    """Manual mode: move all fingers at once"""
    angle = int(data.get("angle", 0))
    angle = max(0, min(180, angle))
    
    with state_lock:
        for finger in system_state["servo_angles"]:
            system_state["servo_angles"][finger] = angle
        angles = system_state["servo_angles"].copy()
    
    emit("servo_update", angles, broadcast=True)


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  EXOSKELETON GLOVE REHAB SYSTEM")
    print("  Open: http://127.0.0.1:5000")
    print("=" * 60)
    socketio.run(app, debug=True, host="0.0.0.0", port=5000)
