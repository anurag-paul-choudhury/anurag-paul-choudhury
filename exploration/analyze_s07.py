
from pathlib import Path
import pandas as pd
import numpy as np

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load(station):
    df = pd.read_csv(DATA_DIR / f"{station}.csv")
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    return df.set_index("timestamp_utc").sort_index()

s07 = load("S07")
s03 = load("S03")

df = pd.DataFrame({
    "s07": s07["wind_kmh"],
    "s03": s03["wind_kmh"]
}).dropna()

event = pd.Timestamp("2025-03-26", tz="UTC")

before = df[
    (df.index >= event - pd.Timedelta(days=5)) &
    (df.index < event)
]

after = df[
    (df.index >= event + pd.Timedelta(days=1)) &
    (df.index < event + pd.Timedelta(days=6))
]

def summarize(data):
    target = data["s07"].mean()
    reference = data["s03"].mean()
    return target, reference, target / reference

b_target, b_ref, b_ratio = summarize(before)
a_target, a_ref, a_ratio = summarize(after)

print("S07 WIND SENSOR COMPARISON")
print("=" * 50)

print(f"Before S07 mean: {b_target:.2f} km/h")
print(f"Before S03 mean: {b_ref:.2f} km/h")
print(f"Before ratio: {b_ratio:.3f}")

print()

print(f"After S07 mean: {a_target:.2f} km/h")
print(f"After S03 mean: {a_ref:.2f} km/h")
print(f"After ratio: {a_ratio:.3f}")

print()

change_pct = (a_ratio / b_ratio - 1) * 100
print(f"Relative wind ratio change: {change_pct:+.1f}%")

if change_pct < -40:
    print("RESULT: Strong evidence of wind sensor under-reporting.")
else:
    print("RESULT: No large relative decrease detected.")
