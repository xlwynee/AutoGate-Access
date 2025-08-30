# -*- coding: utf-8 -*-
import argparse
import sys
import time
import re
from typing import Optional, Tuple

import cv2
import numpy as np
import pytesseract
import serial
import serial.tools.list_ports


# ----------------------------
# Helpers
# ----------------------------
def list_serial_ports() -> list:
    return list(serial.tools.list_ports.comports())


def pick_arduino_port() -> Optional[str]:
    """
    Try to auto-detect an Arduino-like port. Fallback to the first available serial port.
    """
    ports = list_serial_ports()
    if not ports:
        return None
    # Prefer ports whose description hints at Arduino/USB Serial
    for p in ports:
        desc = f"{p.description}".lower()
        if "arduino" in desc or "usb serial" in desc or "ch340" in desc or "silicon labs" in desc:
            return p.device
    # Fallback: first port
    return ports[0].device


def open_serial(port: str, baud: int, timeout: float = 1.0) -> serial.Serial:
    try:
        ser = serial.Serial(port, baud, timeout=timeout)
        time.sleep(2.0)  # Allow time for the board to reset the serial interface
        print(f"[INFO] Connected to serial port: {port} @ {baud} baud")
        return ser
    except serial.SerialException as e:
        print(f"[ERROR] Could not open serial port {port}: {e}")
        sys.exit(1)


def normalize_text(s: str) -> str:
    """
    Keep only alphanumeric chars (Latin digits/letters). Uppercase for consistency.
    You can expand this to map Arabic-Indic digits to Latin if needed.
    """
    # Map Arabic-Indic digits to ASCII digits
    arabic_digit_map = {
        "٠":"0","١":"1","٢":"2","٣":"3","٤":"4","٥":"5","٦":"6","٧":"7","٨":"8","٩":"9"
    }
    for k,v in arabic_digit_map.items():
        s = s.replace(k, v)

    # Remove anything non-alphanumeric (keep A-Z and 0-9)
    s = re.sub(r"[^A-Za-z0-9]", "", s)
    return s.upper()


def load_allowlist(path: Path) -> set:
    if not path.exists():
        print(f"[WARN] Allow-list file not found at {path}. Using empty set.")
        return set()
    allowed = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = normalize_text(line.strip())
        if line:
            allowed.add(line)
    print(f"[INFO] Loaded {len(allowed)} allowed plates from {path}")
    return allowed


def preprocess_for_plate(frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Preprocess frame and try to find a plate-like region. Return (display_frame, roi_for_ocr).
    If no plate is found, fall back to the full frame.
    """
    display = frame.copy()

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)  # preserve edges
    edged = cv2.Canny(blur, 30, 200)

    # Find contours and sort by area
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:20]

    plate_roi = None
    h, w = gray.shape[:2]
    for cnt in contours:
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)

        # Candidate plate often looks like a quadrilateral (4 points)
        if len(approx) == 4:
            x, y, cw, ch = cv2.boundingRect(approx)
            area = cw * ch
            aspect = cw / float(ch) if ch > 0 else 0
            # Heuristics: reasonable area & aspect ratio for plates
            if area > (w * h * 0.01) and 2.0 <= aspect <= 6.5:
                plate_roi = gray[y:y+ch, x:x+cw]
                # draw rectangle for visualization
                cv2.rectangle(display, (x, y), (x+cw, y+ch), (0, 255, 0), 2)
                break

    if plate_roi is None:
        # Fallback to full frame
        plate_roi = gray

    # Further preprocessing for OCR
    plate_roi = cv2.resize(plate_roi, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    plate_roi = cv2.GaussianBlur(plate_roi, (3, 3), 0)
    _, plate_roi_bin = cv2.threshold(plate_roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    return display, plate_roi_bin


def ocr_text(img: np.ndarray, tesseract_cmd: Optional[str] = None) -> str:
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    # Try English + Arabic data files if available; fallback to eng only
    config = "--oem 3 --psm 7"
    try:
        text = pytesseract.image_to_string(img, lang="eng+ara", config=config)
        if not text.strip():
            text = pytesseract.image_to_string(img, lang="eng", config=config)
    except pytesseract.TesseractError:
        text = pytesseract.image_to_string(img, lang="eng", config=config)
    return text


def validate_plate(plate: str, allowed: set) -> str:
    norm = normalize_text(plate)
    print(f"[DEBUG] OCR raw: {plate!r} -> normalized: {norm!r}")
    return "valid" if norm and norm in allowed else "invalid"


# ----------------------------
# Main
# ----------------------------
def main():
    parser = argparse.ArgumentParser(description="LPR + Arduino Gate Controller")
    parser.add_argument("--port", type=str, default=None, help="Serial port (e.g., COM4 or /dev/ttyUSB0). If omitted, tries to auto-detect.")
    parser.add_argument("--baud", type=int, default=9600, help="Serial baud rate")
    parser.add_argument("--camera", type=int, default=0, help="Camera index (default 0)")
    parser.add_argument("--tess", type=str, default=None, help="Path to Tesseract executable if needed")
    parser.add_argument("--allowlist", type=str, default="python/allowed_plates.txt", help="Path to allowed plates file")
    parser.add_argument("--show", action="store_true", help="Show live camera feed window")
    args = parser.parse_args()

    # Serial port
    port = args.port or pick_arduino_port()
    if not port:
        print("[ERROR] No serial ports found. Connect your Arduino and try again.")
        sys.exit(1)

    ser = open_serial(port, args.baud, timeout=1.0)

    # Camera
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"[ERROR] Could not open camera index {args.camera}")
        ser.close()
        sys.exit(1)
    print(f"[INFO] Camera index {args.camera} opened")

    # Allow-list
    allowed = load_allowlist(Path(args.allowlist))

    print("[INFO] Ready. Waiting for 'capture' commands from Arduino. Press 'q' to quit.")
    try:
        while True:
            # If Arduino asks to capture
            if ser.in_waiting > 0:
                command = ser.readline().decode(errors="ignore").strip().lower()
                if command == "capture":
                    print("[INFO] 'capture' received from Arduino")

                    # Grab a frame
                    ok, frame = cap.read()
                    if not ok:
                        print("[WARN] Failed to read from camera. Sending 'invalid'.")
                        ser.write(b"invalid\n")
                        continue

                    disp, roi = preprocess_for_plate(frame)

                    # OCR
                    text = ocr_text(roi, args.tess)
                    status = validate_plate(text, allowed)

                    # Send result
                    ser.write((status + "\n").encode("utf-8"))
                    print(f"[INFO] Status sent to Arduino: {status}")

                    # Optional UI
                    if args.show:
                        cv2.imshow("Camera Feed", disp)
                        cv2.imshow("OCR ROI", roi)

            # UI exit
            if args.show:
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("[INFO] Exiting by user request (q)")
                    break
            else:
                # brief sleep to avoid busy loop
                time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n[INFO] Exiting (Ctrl+C)")
    finally:
        cap.release()
        if args.show:
            cv2.destroyAllWindows()
        ser.close()
        print("[INFO] Camera and serial port closed.")


if __name__ == "__main__":
    main()
