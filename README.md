# MP3 owl

An owl whose head sweeps back and forth like a radar. When something comes inside
2 feet (61 cm) it stops, locks on, and bobs its head faster the closer it gets.

![The finished owl, with the ultrasonic sensor as its eyes](writeup/owl.png)

*Photo sharpened with an AI enhancer.*

## Hardware

| Part | Connection |
|---|---|
| Arduino Uno R4 WiFi | USB for logic power |
| Adafruit Motor/Stepper/Servo Shield v2 | stacked on the Uno, talks I2C (SDA A4, SCL A5) |
| HC-SR04 ultrasonic sensor | TRIG D4, ECHO D5, 5V, GND; mounted on the swiveling head |
| 3-wire hobby servo (swivel) | shield SERVO1 header, which is D10 |
| DC gearmotor (head bob, snail cam) | shield M1 terminals |
| DC wall adapter | shield EXT PWR terminal (motor power) |

The circuit schematic is in `writeup/schematic.png`.

## Build and run

```bash
pio run                 # build
pio run -t upload       # upload to the Uno R4 WiFi
pio device monitor      # serial output at 9600 baud
```

## How the code works (`src/main.cpp`)

- Every 60 ms it pings the HC-SR04 and converts the echo time to cm (echo us / 58).
  A median of the last 5 pings removes single bad readings.
- IDLE: the servo steps 2 degrees per ping across a 30 to 150 degree arc.
- ALERT: after 3 pings in a row under 61 cm the servo stops (locks on) and the DC motor
  runs at a speed from 90 (at 61 cm) rising in a straight line to 255 (at 10 cm).
- The owl goes back to IDLE after about 1.5 s with nothing under 70 cm, and sweeps again.
- Set `SENSOR_TEST_ONLY` to 1 to print raw and filtered distance with the motors off.
- Set `HOLD_ON_TARGET` to 0 to keep sweeping in ALERT instead of locking on.

## Sensor test tools (`tools/`)

1. Upload with `SENSOR_TEST_ONLY` set to 1.
2. With the target at a tape-measured distance, run `python3 tools/log_sensor.py <true_cm> <condition>`.
3. `python3 tools/analyze_sensor.py` writes `sensor_table.csv` and `sensor_response.png`.

## Credits

The owl shell is based on "Cute Low Poly Owl" by Matthias L, licensed
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
