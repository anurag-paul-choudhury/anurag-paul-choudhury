
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load(station):
    df = pd.read_csv(DATA_DIR / f"{station}.csv")
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    return df

def compare(station, column, date, days=5):
    df = load(station)
    event = pd.Timestamp(date, tz="UTC")

    before = df[
        (df["timestamp_utc"] >= event - pd.Timedelta(days=days)) &
        (df["timestamp_utc"] < event)
    ][column]

    after = df[
        (df["timestamp_utc"] >= event) &
        (df["timestamp_utc"] < event + pd.Timedelta(days=days))
    ][column]

    print(f"\n{station} - {column}")
    print(f"Event: {date}")
    print(f"Before mean: {before.mean():.2f}")
    print(f"After mean: {after.mean():.2f}")
    print(f"Difference: {after.mean() - before.mean():+.2f}")
    print(f"Before median: {before.median():.2f}")
    print(f"After median: {after.median():.2f}")

print("MAINTENANCE EVENT INVESTIGATION")
print("=" * 50)

# S02: Pressure board replacement
compare("S02", "pressure_hpa", "2025-03-21")

# S04: Station repainting
compare("S04", "temp_c", "2025-03-15")

# S07: Anemometer replacement
compare("S07", "wind_kmh", "2025-03-26")
