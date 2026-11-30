
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

EXPECTED_INTERVAL = pd.Timedelta(minutes=10)

print("AERON DATA QUALITY ANALYSIS")
print("=" * 60)

for number in range(1, 9):
    station = f"S{number:02d}"
    path = DATA_DIR / f"{station}.csv"

    df = pd.read_csv(path)
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    df = df.sort_values("timestamp_utc")

    print(f"\nSTATION {station}")
    print("-" * 40)

    # 1. Duplicate timestamps
    duplicates = df["timestamp_utc"].duplicated().sum()
    print(f"Duplicate timestamps: {duplicates}")

    # 2. Missing timestamps within the station's date range
    expected = pd.date_range(
        start=df["timestamp_utc"].min(),
        end=df["timestamp_utc"].max(),
        freq="10min",
        tz="UTC"
    )

    missing = expected.difference(df["timestamp_utc"])
    print(f"Missing timestamps: {len(missing)}")

    if len(missing) > 0:
        print("First missing times:")
        for timestamp in missing[:5]:
            print(" ", timestamp)

    # 3. Basic physical limits
    checks = {
        "rh_pct": (0, 100),
        "wind_kmh": (0, None),
        "wind_dir_deg": (0, 360),
        "rain_mm": (0, None),
        "ghi_wm2": (0, None)
    }

    for column, (minimum, maximum) in checks.items():
        invalid = df[column] < minimum

        if maximum is not None:
            invalid = invalid | (df[column] > maximum)

        count = invalid.sum()

        if count > 0:
            print(f"Invalid {column}: {count}")

    # 4. Detect long runs of exactly repeated values
    for column in [
        "temp_c", "rh_pct", "pressure_hpa",
        "wind_kmh", "ghi_wm2"
    ]:
        group = df[column].ne(df[column].shift()).cumsum()
        runs = df.groupby(group).agg(
            count=(column, "size"),
            start=("timestamp_utc", "min"),
            end=("timestamp_utc", "max")
        )

        suspicious = runs[runs["count"] >= 36]

        if not suspicious.empty:
            longest = suspicious.sort_values(
                "count", ascending=False
            ).iloc[0]

            print(
                f"Repeated {column}: "
                f"{len(suspicious)} runs >= 6 hours; "
                f"longest {int(longest['count'])} readings "
                f"from {longest['start']} to {longest['end']}"
            )

print("\nANALYSIS COMPLETE")
