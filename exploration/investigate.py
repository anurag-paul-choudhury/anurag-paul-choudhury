
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load(station):
    df = pd.read_csv(DATA_DIR / f"{station}.csv")
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    return df.sort_values("timestamp_utc")

print("=" * 60)
print("DETAILED ANOMALY INVESTIGATION")
print("=" * 60)

# S03: Frozen temperature
df = load("S03")
start = pd.Timestamp("2025-03-18 06:00", tz="UTC")
end = pd.Timestamp("2025-03-21 14:00", tz="UTC")
period = df[df["timestamp_utc"].between(start, end)]

print("\nS03 - FROZEN TEMPERATURE")
print("Temperature values:", period["temp_c"].unique())
print("Other channels during the same period:")
print(period[["rh_pct", "pressure_hpa", "wind_kmh"]].agg(
    ["min", "max"]
).to_string())

# S05: Invalid humidity
df = load("S05")
bad = df[(df["rh_pct"] < 0) | (df["rh_pct"] > 100)]

print("\nS05 - INVALID HUMIDITY")
print("Count:", len(bad))
print("Minimum:", bad["rh_pct"].min())
print("Maximum:", bad["rh_pct"].max())
print("First:", bad["timestamp_utc"].min())
print("Last:", bad["timestamp_utc"].max())
print(bad[["timestamp_utc", "rh_pct"]].head(10).to_string(index=False))

# S06: Duplicate timestamps
df = load("S06")
dups = df[df.duplicated("timestamp_utc", keep=False)]

print("\nS06 - DUPLICATE TIMESTAMPS")
print("Duplicate rows:", len(dups))
print("First duplicate:", dups["timestamp_utc"].min())
print("Last duplicate:", dups["timestamp_utc"].max())
print("Exact full-row duplicates:", dups.duplicated().sum())
print(dups.head(8).to_string(index=False))

# S08: Missing intervals and duplicate records
df = load("S08")
expected = pd.date_range(
    df["timestamp_utc"].min(),
    df["timestamp_utc"].max(),
    freq="10min"
)
missing = expected.difference(df["timestamp_utc"])

print("\nS08 - MISSING TIMESTAMPS")
print("Total missing:", len(missing))

if len(missing):
    groups = (missing.to_series().diff()
              != pd.Timedelta(minutes=10)).cumsum()
    intervals = missing.to_series().groupby(groups).agg(
        ["min", "max", "count"]
    )
    print(intervals.to_string(index=False))

print("\nS08 - DUPLICATE TIMESTAMPS")
dups = df[df.duplicated("timestamp_utc", keep=False)]
print("Duplicate rows:", len(dups))
print("First:", dups["timestamp_utc"].min())
print("Last:", dups["timestamp_utc"].max())
print("Exact full-row duplicates:", dups.duplicated().sum())
print(dups.head(8).to_string(index=False))

print("\nINVESTIGATION COMPLETE")
