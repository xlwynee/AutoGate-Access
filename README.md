# AutoGate-Access 

A smart gate access control system that combines **Arduino hardware** with **Python (OpenCV + Tesseract OCR)** 
to detect vehicles, capture license plates, validate them against an allow-list, and control the gate accordingly.

- If the license plate is **valid** → the **servo motor** opens the gate and the **green LED** lights up.  
- If the license plate is **invalid** → the **red LED** lights up and access is denied.  

---

## Features
- Vehicle detection using **HC-SR04 ultrasonic sensor**.  
- License plate capture and recognition with **OpenCV + Tesseract OCR**.  
- Validation against a stored list of allowed license plates.  
- Smooth servo motor control to open/close the gate gradually.  
- Visual feedback using **green/red LEDs**.  
- Real-time **Serial communication** between Arduino and Python.  

---

## Hardware Requirements
- Arduino board (e.g., Uno)  
- HC-SR04 Ultrasonic Sensor  
- Servo Motor (e.g., SG90)  
- Green and Red LEDs + resistors  
- Jumper wires and breadboard  

---

## Software Requirements
- Arduino IDE  
- Python 3.x  
- Required Python libraries:
  ```bash
  pip install -r requirements.txt
  ```
- Tesseract OCR (installed separately, set the correct path in Python if needed)  

---

## How It Works
1. **Arduino** continuously measures distance using the ultrasonic sensor.  
2. When a vehicle is detected within the threshold distance, Arduino sends a **"capture"** command to Python.  
3. **Python** captures an image from the camera, extracts the license plate text using OCR, and checks against the allow-list.  
4. Python responds with either **"valid"** or **"invalid"**.  
5. Based on the response:  
   - Arduino opens the gate and turns on the green LED (valid).  
   - Or turns on the red LED (invalid).  

---

## Project Structure
```
.
├── arduino/
│   └── gate_controller.ino
├── python/
│   ├── app.py               # Python script for OCR + validation
│   └── allowed_plates.txt   # List of valid license plates
├── requirements.txt
└── README.md
```

---

## Wiring (Example)
- **Ultrasonic Sensor**: VCC → 5V, GND → GND, TRIG → D9, ECHO → D8  
- **Servo**: VCC → 5V, GND → GND, Signal → D7  
- **Green LED**: Anode → D5 (through resistor), Cathode → GND  
- **Red LED**: Anode → D6 (through resistor), Cathode → GND  

*(Update pin numbers in the code to match your setup.)*  

---

## Demo
Watch the demo video here: [AutoGate-Access Demo](https://youtube.com/shorts/tChC3RCMtCo?si=UJVTncwdUt8NpFwP)  

---

## Troubleshooting
- If **no response from Python** → check the correct COM port and baud rate (9600).  
- If **OCR is inaccurate** → improve lighting, preprocess image (grayscale, thresholding).  
- If **servo jitter** → ensure stable power supply and smooth step movement.  

---

## Contributors
Developed as part of a group project.  
**My role**: implemented Arduino integration, Python OCR pipeline, and full system testing.  

---

## 👩‍💻 Author
Developed by [Leena Alotaibi](https://github.com/xlwynee)

---

## License
MIT License
