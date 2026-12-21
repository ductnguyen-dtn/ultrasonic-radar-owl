"""Log HC-SR04 readings at a known distance and condition.

Upload the firmware with SENSOR_TEST_ONLY set to 1 first, so it prints
"ms,raw_cm,median_cm" lines (-1 means no echo). Then, with the target at a
tape-measured distance:

    python3 tools/log_sensor.py <true_cm> <condition> [seconds]

Example:  python3 tools/log_sensor.py 61 jacket_motors_on 12

Appends each line to sensor_log.csv as: unix_time,condition,true_cm,raw_cm,median_cm
Close the PlatformIO serial monitor first, since it holds the port.
Run from the Mini Project 3 folder.
"""
import sys
import time

import serial

PORT = "/dev/ttyACM0"
BAUD = 9600

true_cm = float(sys.argv[1])
condition = sys.argv[2]
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0

ser = serial.Serial(PORT, BAUD, timeout=2)
time.sleep(2.0)            # the board may reset when the port opens
ser.reset_input_buffer()

n = 0
end = time.time() + seconds
with open("sensor_log.csv", "a") as f:
    while time.time() < end:
        line = ser.readline().decode(errors="ignore").strip()
        parts = line.split(",")
        if len(parts) != 3:
            continue
        try:
            _, raw, median = (float(p) for p in parts)
        except ValueError:
            continue       # header or message line
        f.write(f"{time.time():.2f},{condition},{true_cm},{raw},{median}\n")
        n += 1
ser.close()
print(f"saved {n} readings for {condition} at {true_cm} cm to sensor_log.csv")
