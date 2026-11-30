
from pathlib import Path
from datetime import datetime
import pandas as pd

GPS_DIR = Path(__file__).resolve().parent.parent / "gps"

def read_gps(station):
    records = []

    path = GPS_DIR / f"{station}.nmea"

    with open(path, encoding="utf-8") as file:
        for line in file:
            try:
                logger_text, sentence = line.strip().split(",", 1)
                fields = sentence.split(",")

                # Use RMC: contains both UTC time and date
                if fields[0] != "$GPRMC":
                    continue

                if fields[2] != "A":
                    continue

                logger_time = datetime.strptime(
                    logger_text, "%Y-%m-%d %H:%M:%S"
                )

                gps_time = datetime.strptime(
                    fields[9] + fields[1][:6],
                    "%d%m%y%H%M%S"
                )

                offset_hours = (
                    logger_time - gps_time
                ).total_seconds() / 3600

                records.append({
                    "logger_time": logger_time,
                    "gps_time": gps_time,
                    "offset_hours": offset_hours
                })

            except (ValueError, IndexError):
                continue

    return pd.DataFrame(records)

df = read_gps("S06")

# Round offsets to the nearest hour
df["rounded_offset"] = df["offset_hours"].round().astype(int)

print("S06 GPS CLOCK INVESTIGATION")
print("=" * 60)

print("\nClock offset counts:")
print(df["rounded_offset"].value_counts().sort_index())

print("\nRecords around the March 24 reboot:")
window = df[
    df["gps_time"].between(
        "2025-03-24 06:00",
        "2025-03-25 06:00"
    )
]

print(
    window[
        ["logger_time", "gps_time", "rounded_offset"]
    ].to_string(index=False)
)

print("\nFirst record with a large clock offset:")
bad = df[df["offset_hours"].abs() > 1]

if not bad.empty:
    print(bad.iloc[0].to_string())

    print("\nLast record with a large clock offset:")
    print(bad.iloc[-1].to_string())
else:
    print("No large clock offset detected.")
