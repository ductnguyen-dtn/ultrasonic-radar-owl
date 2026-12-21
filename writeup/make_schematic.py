"""Draw the complete MP3 owl circuit schematic to schematic.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

AMBER, RED, BLUE, BLACK = "#B45F06", "#B3261E", "#1A5FB4", "#14181D"

fig, ax = plt.subplots(figsize=(13, 8.6))
ax.set_xlim(0, 12.8)
ax.set_ylim(-0.6, 8.4)
ax.axis("off")


def box(x, y, w, h, title, sub=None, dashed=False, lw=1.8, tx=None):
    tx = x + w / 2 if tx is None else tx
    ax.add_patch(Rectangle((x, y), w, h, fill=False, lw=lw, ec=BLACK, ls="--" if dashed else "-"))
    ax.text(tx, y + h - 0.2, title, ha="center", va="top", fontsize=10, weight="bold")
    if sub:
        ax.text(tx, y + h - 0.5, sub, ha="center", va="top", fontsize=8, color="#55606B")


def wire(pts, color=BLACK, lw=1.8, dot_first=False, dot_last=False):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="butt")
    if dot_first:
        ax.plot(*pts[0], "o", color=color, ms=4)
    if dot_last:
        ax.plot(*pts[-1], "o", color=color, ms=4)


def label(x, y, s, size=8, ha="left", color=BLACK):
    ax.text(x, y, s, fontsize=size, ha=ha, va="center", color=color)


def ground(x, y):
    ax.plot([x, x], [y, y - 0.12], color=BLACK, lw=1.6)
    for i, w in enumerate([0.16, 0.10, 0.04]):
        ax.plot([x - w, x + w], [y - 0.12 - 0.06 * i] * 2, color=BLACK, lw=1.6)


# ---- power sources -----------------------------------------------------------
box(0.1, 6.0, 2.5, 1.5, "DC wall adapter", "motor supply", tx=1.2)
label(2.45, 7.1, "+", 11, "right")
label(2.45, 6.4, "-", 11, "right")
wire([(2.6, 7.1), (2.9, 7.1), (2.9, 5.3), (7.2, 5.3)], AMBER, dot_first=True)
wire([(2.6, 6.4), (2.9, 6.4)], BLACK)
ground(2.9, 6.4)

box(0.2, 1.0, 1.9, 1.2, "USB cable", "5 V logic power")
wire([(2.1, 1.6), (3.2, 1.6)], RED, dot_first=True)

# ---- Arduino -----------------------------------------------------------------
box(3.2, 0.5, 3.0, 4.3, "Arduino Uno R4 WiFi", "stacked under the shield")
pins = {"SCL": 4.3, "SDA": 3.95, "D10": 3.6, "5V": 3.2, "GND": 2.8, "D4": 1.2, "D5": 0.9}
for name, y in pins.items():
    label(6.1, y + 0.02, name, 8.5, "right")
    wire([(6.2, y), (6.4, y)], BLACK)
label(3.35, 1.6, "USB", 8.5)

# ---- motor shield ------------------------------------------------------------
box(7.0, 4.0, 2.85, 4.0, "Adafruit Motor Shield v2", dashed=True)
box(7.2, 6.4, 2.45, 1.0, "PCA9685", "PWM driver, I2C 0x60")
box(7.2, 4.2, 2.45, 1.5, "TB6612 H-bridge", "channel M1")
wire([(8.4, 6.4), (8.4, 5.7)], BLUE)
ax.annotate("", xy=(8.4, 5.7), xytext=(8.4, 6.4), arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.6))
label(8.5, 6.05, "PWM, IN1, IN2", 7.5, color=BLUE)
label(7.25, 5.15, "VM", 8)
label(7.0, 5.55, "EXT PWR", 7.5, "right", AMBER)

# I2C from the Arduino
wire([(6.4, 4.3), (6.6, 4.3), (6.6, 7.2), (7.2, 7.2)], BLUE, dot_first=True)
wire([(6.4, 3.95), (6.8, 3.95), (6.8, 6.8), (7.2, 6.8)], BLUE, dot_first=True)
label(7.25, 7.2, "SCL", 7.5)
label(7.25, 6.8, "SDA", 7.5)

# ---- DC motor ----------------------------------------------------------------
ax.add_patch(Circle((11.3, 5.0), 0.45, fill=False, lw=1.8, ec=BLACK))
ax.text(11.3, 5.0, "M", ha="center", va="center", fontsize=12, weight="bold")
wire([(9.65, 5.6), (11.3, 5.6), (11.3, 5.45)], AMBER)
wire([(9.65, 4.6), (11.3, 4.6), (11.3, 4.55)], AMBER)
label(11.3, 6.05, "DC gearmotor (M1)", 8.5, "center")
label(11.3, 5.8, "turns the snail cam", 7.5, "center", "#55606B")

# ---- servo (SERVO1 header, D10) ----------------------------------------------
box(10.5, 2.55, 2.1, 1.4, "3-wire servo", "SERVO1 header", tx=11.85)
for y, name in [(3.6, "SIG"), (3.2, "V+"), (2.8, "GND")]:
    label(10.6, y, name, 8)
wire([(6.4, 3.6), (10.5, 3.6)], BLACK)
wire([(6.4, 3.2), (10.5, 3.2)], RED)
wire([(6.4, 2.8), (10.5, 2.8)], BLACK)
label(8.4, 3.72, "D10 (Servo library)", 7.5, "center")
label(8.4, 3.07, "5 V", 7.5, "center", RED)

# ---- HC-SR04 -----------------------------------------------------------------
box(10.5, 0.2, 2.1, 1.5, "HC-SR04", "on the head", tx=11.85)
for y, name in [(1.5, "VCC"), (1.2, "TRIG"), (0.9, "ECHO"), (0.6, "GND")]:
    label(10.6, y, name, 8)
wire([(6.4, 1.2), (10.5, 1.2)], BLACK)
wire([(6.4, 0.9), (10.5, 0.9)], BLACK)
wire([(10.2, 3.2), (10.2, 1.5), (10.5, 1.5)], RED, dot_first=True)
wire([(10.0, 2.8), (10.0, 0.6), (10.5, 0.6)], BLACK, dot_first=True)

# ---- legend and notes --------------------------------------------------------
ax.text(6.4, 8.25, "MP3 owl: complete circuit schematic", ha="center", fontsize=13, weight="bold")
for i, (c, s) in enumerate([(AMBER, "motor power (wall adapter)"), (RED, "logic 5 V (USB)"),
                            (BLUE, "I2C"), (BLACK, "signal / ground")]):
    ax.plot([0.3, 0.8], [-0.1 - 0.0 * i, -0.1], color=c, lw=0)  # keep axes tidy
x0 = 0.3
for c, s in [(AMBER, "motor power (wall adapter)"), (RED, "logic 5 V (from USB)"),
             (BLUE, "I2C"), (BLACK, "signal / ground")]:
    ax.plot([x0, x0 + 0.5], [-0.15, -0.15], color=c, lw=2.5)
    label(x0 + 0.6, -0.15, s, 8)
    x0 += 2.7
label(0.3, -0.45, "Wires that cross without a dot are not connected. All grounds are common. "
      "The motor supply and the logic 5 V are separate; the shield's power jumper is removed while the Uno runs on USB.", 7.5)

plt.savefig("writeup/schematic.png", dpi=150, bbox_inches="tight")
print("wrote writeup/schematic.png")
