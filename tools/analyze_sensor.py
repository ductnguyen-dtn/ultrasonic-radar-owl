"""Turn sensor_log.csv into a response table and plot.

For each condition and true distance it reports the mean of the filtered
reading, its spread, the error against the tape measure, and how often the
sensor returned no echo. Run from the Mini Project 3 folder:

    python3 tools/analyze_sensor.py

Writes sensor_table.csv and sensor_response.png.
"""
import csv
import statistics as st
from collections import defaultdict

import matplotlib.pyplot as plt

WARMUP = 5   # drop the first readings of each run, while the median filter fills

runs = defaultdict(list)   # (condition, true_cm) -> list of median_cm
with open("sensor_log.csv") as f:
    for t, cond, true_cm, raw, median in csv.reader(f):
        runs[(cond, float(true_cm))].append(float(median))

rows = []
for (cond, true_cm), vals in sorted(runs.items()):
    vals = vals[WARMUP:]
    if not vals:
        continue
    valid = [v for v in vals if v >= 0]
    no_echo = 100.0 * (len(vals) - len(valid)) / len(vals)
    mean = st.mean(valid) if valid else float("nan")
    sd = st.pstdev(valid) if len(valid) > 1 else 0.0
    err = mean - true_cm if valid else float("nan")
    rows.append((cond, true_cm, len(vals), mean, sd, err, no_echo))

with open("sensor_table.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["condition", "true_cm", "n", "mean_cm", "sd_cm", "error_cm", "no_echo_pct"])
    for r in rows:
        w.writerow([r[0], r[1], r[2], f"{r[3]:.1f}", f"{r[4]:.2f}", f"{r[5]:.1f}", f"{r[6]:.0f}"])

print("condition | true_cm | n | mean_cm | sd_cm | error_cm | no_echo_%")
for r in rows:
    print(f"{r[0]} | {r[1]:.0f} | {r[2]} | {r[3]:.1f} | {r[4]:.2f} | {r[5]:.1f} | {r[6]:.0f}")

conds = sorted({r[0] for r in rows})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
lim = max([r[1] for r in rows] + [10]) * 1.05
a1.plot([0, lim], [0, lim], "k--", lw=1, label="ideal")
for c in conds:
    pts = [(r[1], r[3]) for r in rows if r[0] == c and r[3] == r[3]]
    if pts:
        a1.plot(*zip(*pts), "o-", label=c)
    pts = [(r[1], r[6]) for r in rows if r[0] == c]
    a2.plot(*zip(*pts), "o-", label=c)
a1.set(xlabel="true distance (cm)", ylabel="sensor reading (cm)", title="Reading vs. true distance")
a2.set(xlabel="true distance (cm)", ylabel="no echo (% of pings)", title="Dropouts")
a1.legend(fontsize=8)
a1.grid(alpha=0.3)
a2.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("sensor_response.png", dpi=130)
print("wrote sensor_table.csv and sensor_response.png")
