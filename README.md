# Exoskeleton Glove Rehabilitation System

A complete rehabilitation system with **3 control modes** and **real-time sensor monitoring** for an ESP32-powered motorized glove.

## System Architecture

```
ESP32 (Sensors + Servos)
        ↓ WiFi
    Flask Server (WebSocket)
        ↓
   Web Dashboard (Browser)
```

---

## Features

### 🎯 3 Control Modes

1. **Manual Control** — Sliders to move each finger independently
2. **Auto-Rehab** — Pre-defined slow flexion/extension cycles (configurable)
3. **Bio-Feedback** — Glove responds to patient's motion detected by MPU6050

### 📊 Real-Time Monitoring

- **Finger Extension Angles** — Visual gauges for each finger (0-180°)
- **Tremor Score** — Calculated from MPU6050 gyroscope (Hz)
- **Skin Temperature** — DHT11 sensor reading
- **Moisture Index** — Water level / humidity sensor
- **Motion Intent** — Patient's attempted movement magnitude
- **Acceleration Data** — X, Y, Z axes from MPU6050

---

## Hardware Components

| Component | Purpose | Pin | Protocol |
|-----------|---------|-----|----------|
| **DHT11** | Temperature & Humidity | GPIO 4 | 1-Wire |
| **MPU6050** | Accelerometer & Gyroscope | SDA=21, SCL=22 | I2C |
| **Water Level Sensor** | Moisture | GPIO 34 | Analog |
| **Servo (Thumb)** | Finger Movement | GPIO 12 | PWM |
| **Servo (Index)** | Finger Movement | GPIO 13 | PWM |
| **Servo (Middle)** | Finger Movement | GPIO 14 | PWM |
| **Servo (Ring)** | Finger Movement | GPIO 15 | PWM |
| **Servo (Pinky)** | Finger Movement | GPIO 25 | PWM |

---

## Setup Instructions

### Part 1: Python Backend Setup

**Step 1 — Install Dependencies**
```bash
pip install -r requirements.txt
```

**Step 2 — Run Flask Server**
```bash
python app.py
```

You should see:
```
============================================================
  EXOSKELETON GLOVE REHAB SYSTEM
  Open: http://127.0.0.1:5000
============================================================
```

**Step 3 — Open Dashboard**
Open your browser and go to:
```
http://127.0.0.1:5000
```

The dashboard will show "Disconnected" until ESP32 connects.

---

### Part 2: ESP32 Firmware Setup

**Step 1 — Install Arduino IDE**
Download from: https://www.arduino.cc/en/software

**Step 2 — Add ESP32 Board**
1. In Arduino IDE → **Preferences**
2. Add Board Manager URL: `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
3. Go to **Tools → Board Manager** → search "ESP32" → install

**Step 3 — Install Required Libraries**
In Arduino IDE → **Sketch → Include Library → Manage Libraries**, search and install:
- `DHT sensor library` by Adafruit
- `MPU6050` by Electronic Cats
- `ArduinoJson` by Benoit Blanchon
- `WebSocketsClient` by Markus Sattler

**Step 4 — Configure ESP32 Code**
Open `esp32_code.ino` and update these lines with YOUR values:

```cpp
const char* SSID = "your_wifi_ssid";           // Your WiFi network name
const char* PASSWORD = "your_wifi_password";   // Your WiFi password
const char* SERVER_IP = "192.168.x.x";         // Your computer's IP address
const int SERVER_PORT = 5000;
```

**How to find your computer's IP:**
- **Windows**: Open Command Prompt, type `ipconfig`, look for "IPv4 Address"
- **Mac/Linux**: Open Terminal, type `ifconfig` or `hostname -I`

Example:
```cpp
const char* SSID = "MyHomeWiFi";
const char* PASSWORD = "MyWiFiPassword123";
const char* SERVER_IP = "192.168.1.100";   // Your computer IP on same network
const int SERVER_PORT = 5000;
```

**Step 5 — Upload to ESP32**
1. Connect ESP32 to computer via USB
2. Select **Tools → Board → ESP32 Dev Module**
3. Select correct **COM port** under Tools
4. Click **Upload** (arrow icon)
5. Open **Tools → Serial Monitor** to see debug messages

---

## Wiring Diagram

### DHT11 (Temperature/Humidity)
```
DHT11:
  VCC → ESP32 3.3V
  GND → ESP32 GND
  DATA → ESP32 GPIO 4
```

### MPU6050 (I2C)
```
MPU6050:
  VCC → ESP32 3.3V
  GND → ESP32 GND
  SDA → ESP32 GPIO 21
  SCL → ESP32 GPIO 22
  ADO → GND (slave address 0x68)
```

### Water Level Sensor (Analog)
```
Water Level Sensor:
  VCC → ESP32 5V
  GND → ESP32 GND
  SIGNAL → ESP32 GPIO 34 (ADC input)
```

### Servo Motors (PWM)
```
Each Servo:
  RED (5V) → ESP32 5V (through buck converter if needed)
  BLACK (GND) → ESP32 GND
  YELLOW (PWM) → GPIO 12, 13, 14, 15, 25 (one per servo)
```

⚠️ **IMPORTANT**: Servo motors draw significant current. Use a **separate 5V power supply** (2A+) and connect GND to ESP32 GND.

---

## Usage

### Manual Mode
1. Select **Manual Control** button
2. Use sliders to move each finger from 0-180°
3. "All Fingers" slider moves all digits together

### Auto-Rehab Mode
1. Select **Auto Rehab** button
2. Set number of cycles (5-50)
3. Click **Start Auto-Rehab**
4. System runs slow flexion/extension cycles automatically
5. Progress bar shows completion

### Bio-Feedback Mode
1. Select **Bio-Feedback** button
2. Patient attempts to move their hand/fingers
3. MPU6050 detects motion intent
4. Glove responds proportionally to patient's effort
5. Visual indicator shows when motion is detected

---

## Troubleshooting

### ESP32 won't connect to WiFi
- Check SSID and password spelling (case-sensitive)
- Ensure ESP32 and computer are on the same WiFi network
- Some networks don't allow IoT devices — try a different WiFi

### Sensors not reading
- Check I2C connections (SDA/SCL)
- In Arduino IDE: **Tools → Serial Monitor** to see debug output
- Verify DHT11 is not dry (moisture sensors need moisture)

### Servos not moving
- Check PWM pin connections
- Use separate 5V power supply (not ESP32 3.3V)
- Verify common GND between servo power and ESP32

### Dashboard shows "Disconnected"
- Check Python server is running: `python app.py`
- Verify ESP32 connected to WiFi (check Serial Monitor)
- Firewall: Allow Python (flask) on port 5000
- Update SERVER_IP in esp32_code.ino to correct IP

### Web dashboard freezes
- Check network latency between ESP32 and computer
- Reduce WiFi interference (move away from microwaves, etc.)
- Increase SENSOR_READ_INTERVAL in esp32_code.ino

---

## Performance

- **Sensor Update Rate**: 1 Hz (configurable)
- **Servo Response Time**: <50ms
- **Web Dashboard Refresh**: Real-time via WebSocket
- **Max Concurrent Devices**: 1 (for medical application)

---

## Safety Notes

⚠️ **Before clinical use:**
- Test all servos under load
- Verify emergency stop mechanism
- Test tremor detection threshold
- Validate patient comfort during motion
- Have medical supervisor review operation

---

## Future Enhancements

- [ ] Data logging to CSV
- [ ] Patient progress analytics
- [ ] Multiple patient profiles
- [ ] Customizable rehab cycles
- [ ] Bluetooth connectivity
- [ ] Mobile app interface
- [ ] ML-based tremor prediction
- [ ] Force feedback sensors

---

## License

This project is for educational and medical research purposes.

## Support

For issues or questions, check:
1. Serial Monitor output (ESP32 debug messages)
2. Browser console (F12 → Console tab)
3. Flask server terminal output
4. WiFi signal strength at ESP32 location

---

**Developed for Hand Rehabilitation Exoskeleton Project**
