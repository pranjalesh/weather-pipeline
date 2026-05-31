"""Generate portfolio screenshots from live pipeline data."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import psycopg2
import pandas as pd
from sqlalchemy import create_engine
from pathlib import Path

OUT = Path(__file__).parent / "screenshots"
OUT.mkdir(exist_ok=True)

COLORS = {
    "Montreal":  "#4C9BE8",
    "Toronto":   "#E87C4C",
    "New York":  "#4CE87C",
    "Vancouver": "#C44CE8",
    "Chicago":   "#E8D44C",
}

engine = create_engine("postgresql+psycopg2://airflow:airflow@localhost:5432/weather_db")

daily = pd.read_sql(
    "SELECT city, date::date AS date, avg_temperature, max_temperature, "
    "min_temperature, avg_humidity, total_precipitation, avg_wind_speed "
    "FROM daily_weather_summary ORDER BY city, date",
    engine, parse_dates=["date"]
)
daily["date"] = pd.to_datetime(daily["date"])

raw = pd.read_sql(
    "SELECT city, timestamp, temperature_2m FROM raw_weather ORDER BY city, timestamp",
    engine, parse_dates=["timestamp"]
)

CITIES = daily["city"].unique()

# ── Chart 1: Average daily temperature per city ──────────────────────────────
fig, ax = plt.subplots(figsize=(12, 5))
for city in CITIES:
    d = daily[daily["city"] == city]
    ax.plot(d["date"], d["avg_temperature"], marker="o", markersize=3,
            label=city, color=COLORS.get(city), linewidth=2)
ax.set_title("Daily Average Temperature by City", fontsize=14, fontweight="bold")
ax.set_ylabel("Temperature (°C)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
plt.xticks(rotation=30)
ax.legend(loc="upper left")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "01_avg_temperature.png", dpi=130)
plt.close()

# ── Chart 2: Daily precipitation per city (stacked bar) ──────────────────────
fig, ax = plt.subplots(figsize=(12, 5))
pivot = daily.pivot(index="date", columns="city", values="total_precipitation").fillna(0)
x = range(len(pivot))
width = 0.15
for i, city in enumerate(pivot.columns):
    ax.bar([xi + i * width for xi in x], pivot[city],
           width=width, label=city, color=COLORS.get(city, "#888"), edgecolor="none")
ax.set_title("Total Daily Precipitation by City", fontsize=14, fontweight="bold")
ax.set_ylabel("Precipitation (mm)")
ax.set_xlabel("")
tick_labels = [d.strftime("%b %d") for d in pivot.index]
ax.set_xticks([xi + (len(pivot.columns) - 1) * width / 2 for xi in x])
ax.set_xticklabels(tick_labels, rotation=45, ha="right", fontsize=7)
ax.legend(loc="upper right")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "02_precipitation.png", dpi=130)
plt.close()

# ── Chart 3: Temperature range (min/max band) per city ───────────────────────
fig, axes = plt.subplots(len(CITIES), 1, figsize=(12, 3 * len(CITIES)), sharex=True)
for ax, city in zip(axes, CITIES):
    d = daily[daily["city"] == city]
    c = COLORS.get(city, "#888")
    ax.fill_between(d["date"], d["min_temperature"], d["max_temperature"],
                    alpha=0.25, color=c)
    ax.plot(d["date"], d["avg_temperature"], color=c, linewidth=2, label="avg")
    ax.plot(d["date"], d["max_temperature"], color=c, linewidth=0.8,
            linestyle="--", alpha=0.6)
    ax.plot(d["date"], d["min_temperature"], color=c, linewidth=0.8,
            linestyle=":", alpha=0.6)
    ax.set_ylabel("°C", fontsize=9)
    ax.set_title(city, fontsize=10, fontweight="bold", loc="left")
    ax.grid(alpha=0.2)
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
axes[-1].xaxis.set_major_locator(mdates.DayLocator(interval=2))
plt.xticks(rotation=30)
fig.suptitle("Temperature Range (min / avg / max) per City",
             fontsize=13, fontweight="bold", y=1.01)
fig.tight_layout()
fig.savefig(OUT / "03_temperature_range.png", dpi=130, bbox_inches="tight")
plt.close()

# ── Chart 4: Average humidity per city (horizontal bar) ──────────────────────
fig, ax = plt.subplots(figsize=(8, 4))
avg_hum = daily.groupby("city")["avg_humidity"].mean().sort_values()
bars = ax.barh(avg_hum.index, avg_hum.values,
               color=[COLORS.get(c, "#888") for c in avg_hum.index], edgecolor="none")
ax.bar_label(bars, fmt="%.1f%%", padding=4, fontsize=9)
ax.set_title("Average Humidity by City (7-day period)", fontsize=13, fontweight="bold")
ax.set_xlabel("Relative Humidity (%)")
ax.set_xlim(0, 105)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "04_avg_humidity.png", dpi=130)
plt.close()

# ── Chart 5: Hourly temperature heatmap for Montreal ─────────────────────────
mtl = raw[raw["city"] == "Montreal"].copy()
mtl["date"] = mtl["timestamp"].dt.date
mtl["hour"] = mtl["timestamp"].dt.hour
pivot_h = mtl.pivot_table(index="hour", columns="date",
                           values="temperature_2m", aggfunc="mean")
fig, ax = plt.subplots(figsize=(12, 5))
im = ax.imshow(pivot_h, aspect="auto", cmap="RdYlBu_r", interpolation="nearest")
ax.set_yticks(range(0, 24, 2))
ax.set_yticklabels([f"{h:02d}:00" for h in range(0, 24, 2)])
col_labels = [str(c) for c in pivot_h.columns]
ax.set_xticks(range(len(col_labels)))
ax.set_xticklabels(col_labels, rotation=45, ha="right", fontsize=7)
ax.set_title("Hourly Temperature Heatmap — Montreal (°C)",
             fontsize=13, fontweight="bold")
ax.set_ylabel("Hour of day")
fig.colorbar(im, ax=ax, label="°C", fraction=0.02)
fig.tight_layout()
fig.savefig(OUT / "05_heatmap_montreal.png", dpi=130)
plt.close()

print("All charts saved to", OUT)
