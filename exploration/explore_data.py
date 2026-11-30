
from pathlib import Path
import pandas as pd

# Original data is one folder above aeron-assignment
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

print("AERON WEATHER STATION DATA ANALYSIS")
print("=" * 50)

for station_number in range(1, 9):
    station_id = f"S{station_number:02d}"
    file_path = DATA_DIR / f"{station_id}.csv"

    if not file_path.exists():
        print(f"{station_id}: File not found!")
        continue

    df = pd.read_csv(file_path)

    print(f"\nStation: {station_id}")
    print(f"Total rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    print(f"Missing values: {df.isna().sum().sum()}")
    print("\nFirst 3 readings:")
    print(df.head(3).to_string(index=False))
    print("-" * 50)
