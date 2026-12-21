/**
 * MP3 owl: Uno R4 WiFi + Adafruit Motor Shield v2 + HC-SR04.
 *
 * The head sweeps side to side like a radar. When something comes inside
 * 2 feet it stops and locks on, and the head bobs faster the closer it gets.
 *
 *   servo (SERVO1 header, D10)  swivels the head
 *   DC motor on M1              turns the snail cam, which makes the bob
 *   HC-SR04                     rides on the head, pinged every 60 ms
 *
 * Pins: TRIG D4, ECHO D5, servo D10. The shield talks over I2C (A4 and A5,
 * address 0x60), so there is nothing to wire for it. D9 is the shield's other
 * servo header, so we leave it alone.
 *
 * Two states: IDLE (servo sweeps, bob off) and ALERT (servo holds still, bob
 * speed follows the distance).
 *
 */
#include <Arduino.h>
#include <Wire.h>
#include <Servo.h>
#include <Adafruit_MotorShield.h>

// 1 = only print the distance, with the servo and motor off. Handy for testing
// the sensor by itself first.
#define SENSOR_TEST_ONLY 0

// 0 = turn off the serial printout once everything works.
#define DEBUG_SERIAL 1

// ---- Pins ------------------------------------------------------------------
const uint8_t TRIG_PIN = 4;
const uint8_t ECHO_PIN = 5;
const uint8_t SERVO_PIN = 10;    // SERVO1 header on the shield

// ---- Sensor timing and filtering --------------------------------------------
const unsigned long PING_INTERVAL_MS = 60;   // give the echo time to die out between pings
const unsigned long ECHO_TIMEOUT_US = 25000; // about 430 cm round trip, then we give up
const uint16_t NO_ECHO = 0xFFFF;             // our "nothing came back" marker
const uint16_t MIN_CM = 2;                   // the sensor's range from its datasheet
const uint16_t MAX_CM = 400;
const uint8_t MEDIAN_N = 5;                  // median of the last 5 pings

// ---- Sweep and decision values (starting guesses, tune on the real owl) -----
const int SWEEP_MIN_DEG = 30;    // one end of the sweep
const int SWEEP_MAX_DEG = 150;   // the other end
const int SWEEP_STEP_DEG = 2;    // how far the servo moves each ping

// Pings in one trip across and back: (arc / step) each way, times two.
const uint16_t HISTORY_N = 2 * ((SWEEP_MAX_DEG - SWEEP_MIN_DEG) / SWEEP_STEP_DEG);

const uint16_t ENTER_CM = 61;    // 2 feet. Closer than this for ENTER_PINGS pings in a row starts the bob
const uint16_t LEAVE_CM = 70;    // a bit farther than ENTER_CM so it doesn't flicker at the edge
const uint8_t ENTER_PINGS = 3;
const uint16_t NEAR_CM = 10;     // this close or closer, the bob goes full speed

// 1 = stop sweeping when we find someone and bob while watching them, then go
// back to sweeping once they leave. 0 = keep sweeping like a radar the whole time.
#define HOLD_ON_TARGET 1
const uint8_t LOST_PINGS = 25;   // about 1.5 s of nobody close before we start sweeping again

const uint8_t BOB_MAX_SPEED = 255;
const uint8_t BOB_MIN_SPEED = 90;  // slowest speed that still turns the cam, we need to measure this

enum State { IDLE, ALERT };

Servo swivel;
Adafruit_MotorShield shield = Adafruit_MotorShield();   // default I2C address 0x60
Adafruit_DCMotor *bob = shield.getMotor(1);             // the M1 terminals

State state = IDLE;
unsigned long lastPing = 0;

int angle = SWEEP_MIN_DEG;       // where the servo is now
int stepDir = SWEEP_STEP_DEG;    // +step on the way up, -step on the way back

uint16_t recent[MEDIAN_N];       // the last few pings, for the median
uint8_t recentIdx = 0;

uint16_t history[HISTORY_N];     // filtered readings from one trip across and back
uint16_t historyIdx = 0;

uint8_t closeCount = 0;          // pings in a row closer than ENTER_CM
uint8_t lostCount = 0;           // pings in a row with nobody close, while we're holding
uint16_t heldCm = NO_ECHO;       // last distance we saw while holding on someone
int lastSpeed = -1;              // last speed we sent, so we only use I2C when it changes

/**
 * Run the bob motor. 0 lets it coast to a stop, 255 is full speed.
 */
void setBob(uint8_t speed) {
    if (speed == lastSpeed)
        return;
    lastSpeed = speed;

    if (speed == 0) {
        bob->run(RELEASE);
        return;
    }

    bob->setSpeed(speed);
    bob->run(FORWARD);
}

/**
 * Send one ping and time the echo. Returns the distance in cm, or NO_ECHO if
 * nothing came back or it is out of range.
 *
 * The echo pin stays high for as long as the sound takes to go out and come
 * back. Sound covers about 1 cm every 29 us, and it travels there and back,
 * so cm = echo us / 58.
 */
uint16_t pingCm() {
    digitalWrite(TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);

    unsigned long us = pulseIn(ECHO_PIN, HIGH, ECHO_TIMEOUT_US);
    if (us == 0)
        return NO_ECHO;

    unsigned long cm = us / 58;
    if (cm < MIN_CM || cm > MAX_CM)
        return NO_ECHO;

    return (uint16_t)cm;
}

/**
 * Median of the last few pings, so one bad reading can't throw us off.
 * NO_ECHO is the biggest value, so if most pings are empty the median is empty too.
 */
uint16_t medianRecent() {
    uint16_t sorted[MEDIAN_N];
    for (uint8_t i = 0; i < MEDIAN_N; i++)
        sorted[i] = recent[i];

    // insertion sort
    for (uint8_t i = 1; i < MEDIAN_N; i++) {
        uint16_t key = sorted[i];
        int8_t j = i - 1;
        while (j >= 0 && sorted[j] > key) {
            sorted[j + 1] = sorted[j];
            j--;
        }
        sorted[j + 1] = key;
    }

    return sorted[MEDIAN_N / 2];
}

/**
 * Closest reading from the last trip across and back, or NO_ECHO if there
 * wasn't one.
 */
uint16_t nearestInHistory() {
    uint16_t nearest = NO_ECHO;
    for (uint16_t i = 0; i < HISTORY_N; i++) {
        if (history[i] < nearest)
            nearest = history[i];
    }
    return nearest;
}

/**
 * Turn a distance into a bob speed. Full speed at NEAR_CM or closer, then a
 * straight line down to BOB_MIN_SPEED at ENTER_CM. Farther than that, in the
 * gap before LEAVE_CM, it just stays at BOB_MIN_SPEED.
 */
uint8_t bobSpeed(uint16_t cm) {
    if (cm <= NEAR_CM)
        return BOB_MAX_SPEED;
    if (cm >= ENTER_CM)
        return BOB_MIN_SPEED;

    long span = ENTER_CM - NEAR_CM;
    long into = ENTER_CM - cm;
    return BOB_MIN_SPEED + (long)(BOB_MAX_SPEED - BOB_MIN_SPEED) * into / span;
}

/** Move the servo one step and turn around when it reaches an end. */
void stepSweep() {
    angle += stepDir;
    if (angle >= SWEEP_MAX_DEG) {
        angle = SWEEP_MAX_DEG;
        stepDir = -SWEEP_STEP_DEG;
    } else if (angle <= SWEEP_MIN_DEG) {
        angle = SWEEP_MIN_DEG;
        stepDir = SWEEP_STEP_DEG;
    }
    swivel.write(angle);
}

/** Set up the sensor, the shield and the servo, and clear the filters. */
void setup() {
    pinMode(TRIG_PIN, OUTPUT);
    pinMode(ECHO_PIN, INPUT);

    for (uint8_t i = 0; i < MEDIAN_N; i++)
        recent[i] = NO_ECHO;
    for (uint16_t i = 0; i < HISTORY_N; i++)
        history[i] = NO_ECHO;

    Serial.begin(9600);
    // The R4's USB serial waits for the computer to connect, so give it a moment
    // or the first lines get lost.
    while (!Serial && millis() < 3000) {
    }

#if SENSOR_TEST_ONLY
    Serial.println("SENSOR TEST: servo and motor off");
    Serial.println("ms,raw_cm,median_cm");
#else
    if (!shield.begin()) {
        Serial.println("Motor shield not found on I2C (check the stack and power)");
        while (true)
            ;
    }
    setBob(0);

    swivel.attach(SERVO_PIN);
    swivel.write(angle);
    Serial.println("ms,angle,raw_cm,median_cm,nearest_cm,state,bob_speed");
#endif
}

/** Every 60 ms: ping, update the state, set the bob speed, move the servo. */
void loop() {
    unsigned long now = millis();
    if (now - lastPing < PING_INTERVAL_MS)
        return;
    lastPing = now;

    uint16_t raw = pingCm();
    recent[recentIdx] = raw;
    recentIdx = (recentIdx + 1) % MEDIAN_N;
    uint16_t median = medianRecent();

#if SENSOR_TEST_ONLY
    Serial.print(now);
    Serial.print(",");
    Serial.print(raw == NO_ECHO ? -1 : (int)raw);
    Serial.print(",");
    Serial.println(median == NO_ECHO ? -1 : (int)median);
    return;
#else
    history[historyIdx] = median;
    historyIdx = (historyIdx + 1) % HISTORY_N;
    uint16_t nearest = nearestInHistory();

    // Count pings in a row that look like a person.
    if (median != NO_ECHO && median < ENTER_CM) {
        if (closeCount < 255)
            closeCount++;
    } else {
        closeCount = 0;
    }

#if HOLD_ON_TARGET
    // Found someone: stop sweeping and keep the sensor pointed at them. The bob
    // speed follows their current distance, so it reacts right away. Start
    // sweeping again once nobody has been inside LEAVE_CM for LOST_PINGS pings.
    if (state == IDLE && closeCount >= ENTER_PINGS) {
        state = ALERT;
        lostCount = 0;
        heldCm = median;
    } else if (state == ALERT) {
        if (median != NO_ECHO && median < LEAVE_CM) {
            heldCm = median;
            lostCount = 0;
        } else if (lostCount < 255) {
            lostCount++;
        }
        if (lostCount >= LOST_PINGS) {
            state = IDLE;
            closeCount = 0;
        }
    }
    uint16_t speedCm = heldCm;
#else
    // Keep sweeping the whole time. Bob speed comes from the closest reading of
    // the last trip across and back.
    if (state == IDLE && closeCount >= ENTER_PINGS)
        state = ALERT;
    else if (state == ALERT && (nearest == NO_ECHO || nearest >= LEAVE_CM))
        state = IDLE;
    uint16_t speedCm = nearest;
#endif

    uint8_t speed = 0;
    if (state == ALERT)
        speed = bobSpeed(speedCm);
    setBob(speed);

#if DEBUG_SERIAL
    Serial.print(now);
    Serial.print(",");
    Serial.print(angle);
    Serial.print(",");
    Serial.print(raw == NO_ECHO ? -1 : (int)raw);
    Serial.print(",");
    Serial.print(median == NO_ECHO ? -1 : (int)median);
    Serial.print(",");
    Serial.print(nearest == NO_ECHO ? -1 : (int)nearest);
    Serial.print(",");
    Serial.print(state == ALERT ? "ALERT" : "IDLE");
    Serial.print(",");
    Serial.println(speed);
#endif

#if HOLD_ON_TARGET
    if (state == IDLE)
        stepSweep();   // only sweep while nobody is in range
#else
    stepSweep();       // on to the next angle for the next ping
#endif
#endif
}
