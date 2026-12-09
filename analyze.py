import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
CSV = sys.argv[1] if len(sys.argv) > 1 else "parkinglog.csv"

df = pd.read_csv(CSV, parse_dates = ['timestamp']).set_index('timestamp')
df = df.sort_index()
df = df[~df.index.duplicated(keep="last")]
slots = [c for c in df.columns if c.startswith('s')]
grid = df[slots].resample('1min').ffill().dropna().astype(int)
grid['total'] = grid[slots].sum(axis=1)

occ_rate = grid[slots].mean() *100
print("== Occupancy Rate per slot (%) ==")
print(occ_rate.round(1).to_string())
print(f"\nTotal occupied  mean={grid['total'].mean():.2f}  "
      f"std={grid['total'].std():.2f}  max={grid['total'].max()}")
print(f"Time when lot is FULL: {(grid['total'] == len(slots)).mean()*100:.1f}%")

stays = []
for s in slots:
    x = grid[s].astype(int)
    run_id = (x != x.shift()).cumsum()
    for _, seg in x.groupby(run_id):
        if seg.iloc[0] == 1 and seg.index[0] > grid.index[0] and seg.index[-1] < grid.index[-1]:
            stays.append(len(seg))
stays = np.array(stays)
if len(stays) < 2:
    sys.exit("ข้อมูลยังน้อยเกินไป: ยังไม่มีรอบจอดที่จบสมบูรณ์ (เข้า-ออก) อย่างน้อย 2 รอบ เก็บข้อมูลเพิ่มแล้วรันใหม่")
print(f"\n== Stay duration (min), n={len(stays)} ==")
print(f"mean={stays.mean():.1f}  median={np.median(stays):.1f}  "
      f"std={stays.std(ddof=1):.1f}  p95={np.percentile(stays, 95):.0f}")

def cpk(data, lsl=None, usl=None):
    m, s = np.mean(data), np.std(data, ddof=1)
    vals = []
    if usl is not None: vals.append((usl - m) / (3 * s))
    if lsl is not None: vals.append((m - lsl) / (3 * s))
    return min(vals)

USL = 30
print(f"Cpk (USL={USL} min) = {cpk(stays, usl=USL):.2f}")

hourly = grid["total"].resample("1h").mean()
mr_bar = hourly.diff().abs().mean()
sigma = mr_bar / 1.128
cl, ucl, lcl = hourly.mean(), hourly.mean() + 3 * sigma, hourly.mean() - 3 * sigma
out = hourly[(hourly > ucl) | (hourly < lcl)]
print(f"\nI-chart: CL={cl:.2f} UCL={ucl:.2f} LCL={lcl:.2f}  out-of-control points={len(out)}")

fig, ax = plt.subplots(2, 2, figsize=(12, 8))
ax[0, 0].bar(occ_rate.index, occ_rate.values)
ax[0, 0].set(title="Occupancy rate per slot", ylabel="% of time occupied")

by_hour = grid["total"].groupby(grid.index.hour).mean()
ax[0, 1].plot(by_hour.index, by_hour.values, marker="o")
ax[0, 1].set(title="Average occupied slots by hour of day", xlabel="hour", ylabel="slots")

ax[1, 0].hist(stays, bins=25, edgecolor="black")
ax[1, 0].axvline(stays.mean(), color="r", ls="--", label="mean")
ax[1, 0].axvline(USL, color="k", ls=":", label="USL")
ax[1, 0].set(title="Stay duration distribution", xlabel="minutes", ylabel="count")
ax[1, 0].legend()

ax[1, 1].plot(hourly.index, hourly.values, marker=".", lw=0.8)
for y, lab, c in [(cl, "CL", "g"), (ucl, "UCL", "r"), (lcl, "LCL", "r")]:
    ax[1, 1].axhline(y, color=c, ls="--", label=lab)
ax[1, 1].set(title="Control chart (hourly mean occupied)")
ax[1, 1].tick_params(axis="x", rotation=30)
ax[1, 1].legend(fontsize=8)

fig.suptitle("Smart Parking statistics (simulated data)" if "parking_log" in CSV else "Smart Parking statistics")
fig.tight_layout()
fig.savefig("parking_stats.png", dpi=130)
print("\nsaved parking_stats.png")