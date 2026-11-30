
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load(station):
    df = pd.read_csv(DATA_DIR / f"{station}.csv")
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    return df.sort_values("timestamp_utc")

def inspect(station, column, event, hours=3):
    df = load(station)
    event = pd.Timestamp(event, tz="UTC")

    window = df[
        (df["timestamp_utc"] >= event - pd.Timedelta(hours=hours)) &
        (df["timestamp_utc"] <= event + pd.Timedelta(hours=hours))
    ]

    print(f"\n{station} - {column}")
    print(f"Event reference: {event}")
    print(window[
        ["timestamp_utc", column]
    ].to_string(index=False))

print("MAINTENANCE EVENT READINGS")
print("=" * 50)

inspect("S02", "pressure_hpa", "2025-03-21 11:00")
inspect("S04", "temp_c", "2025-03-15 12:00")
inspect("S07", "wind_kmh", "2025-03-26 12:00")
