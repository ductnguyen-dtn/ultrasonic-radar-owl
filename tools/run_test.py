"""Guided HC-SR04 test: walks through each condition and distance, logs it,
then writes the table and plot.

Upload the firmware with SENSOR_TEST_ONLY set to 1 first. Then, from the
Mini Project 3 folder:

    python3 tools/run_test.py                      # conditions: hand jacket
    python3 tools/run_test.py hand jacket board45  # your own condition names

For each one it tells you where to put the target. Press Enter when it is in
place; it logs for a few seconds. Appends to sensor_log.csv, then runs
analyze_sensor.py. Close the serial monitor first.
"""
import subprocess
import sys
import time

import serial

PORT = "/dev/ttyACM0"
BAUD = 9600
DISTANCES_CM = [10, 20, 30, 45, 61, 70, 100]
SECONDS = 8.0   # per distance


def log_run(ser, condition, true_cm):
    ser.reset_input_buffer()
    n = 0
    end = time.time() + SECONDS
    with open("sensor_log.csv", "a") as f:
        while time.time() < end:
            parts = ser.readline().decode(errors="ignore").strip().split(",")
            if len(parts) != 3:
                continue
            try:
                _, raw, median = (float(p) for p in parts)
            except ValueError:
                continue
            f.write(f"{time.time():.2f},{condition},{true_cm},{raw},{median}\n")
            n += 1
    return n


conditions = sys.argv[1:] or ["hand", "jacket"]
ser = serial.Serial(PORT, BAUD, timeout=2)
time.sleep(2.0)

for condition in conditions:
    print(f"\n=== condition: {condition} ===")
    for cm in DISTANCES_CM:
        input(f"Put the {condition} target {cm} cm from the sensor, then press Enter... ")
        n = log_run(ser, condition, cm)
        if n == 0:
            print("No readings. Is the firmware in SENSOR_TEST_ONLY mode, and is the monitor closed?")
            sys.exit(1)
        print(f"  logged {n} readings")

ser.close()
print("\nAnalyzing...")
subprocess.run([sys.executable, "tools/analyze_sensor.py"], check=False)
