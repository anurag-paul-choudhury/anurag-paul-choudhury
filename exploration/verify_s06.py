
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

df = pd.read_csv(DATA_DIR / "S06.csv")
original = pd.to_datetime(df["timestamp_utc"])

# Find where the logger clock jumped backward
time_changes = original.diff()
reset_positions = [
    i for i in range(1, len(df))
    if time_changes.iloc[i] < pd.Timedelta(0)
]

print("S06 TIMESTAMP CORRECTION VERIFICATION")
print("=" * 55)
print("Detected backward clock jumps:", len(reset_positions))

if len(reset_positions) != 1:
    raise ValueError(
        "Expected one clock reset. Manual review needed."
    )

reset = reset_positions[0]

print("Reset at row:", reset + 1)
print("Before reset:", original.iloc[reset - 1])
print("After reset:", original.iloc[reset])

# GPS investigation established a -6 hour logger offset.
corrected = original.copy()
corrected.iloc[reset:] += pd.Timedelta(hours=6)

# Verify the result
duplicates = corrected.duplicated().sum()
intervals = corrected.diff().dropna()
bad_intervals = (
    intervals != pd.Timedelta(minutes=10)
).sum()

print("\nAFTER CORRECTION")
print("Duplicate timestamps:", duplicates)
print("Incorrect time intervals:", bad_intervals)
print("First timestamp:", corrected.iloc[0])
print("Last timestamp:", corrected.iloc[-1])

if duplicates == 0 and bad_intervals == 0:
    print("\nSUCCESS: S06 timestamps are continuous.")
else:
    print("\nWARNING: Further investigation needed.")

# Original CSV remains unchanged.
