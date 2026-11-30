
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR = Path(__file__).resolve().parent / "plots"
OUTPUT_DIR.mkdir(exist_ok=True)

def load(station):
    df = pd.read_csv(DATA_DIR / f"{station}.csv")
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], utc=True
    )
    return df.drop_duplicates("timestamp_utc").set_index(
        "timestamp_utc"
    ).sort_index()

def plot_comparison(station, reference, column, event, title):
    target = load(station)[column]
    control = load(reference)[column]

    df = pd.concat(
        [target.rename(station), control.rename(reference)],
        axis=1
    )

    event = pd.Timestamp(event, tz="UTC")

    df = df.loc[
        event - pd.Timedelta(days=5):
        event + pd.Timedelta(days=5)
    ]

    daily = df.resample("1D").mean()

    plt.figure(figsize=(11, 5))
    plt.plot(daily.index, daily[station],
             marker="o", label=station)
    plt.plot(daily.index, daily[reference],
             marker="o", label=reference)

    plt.axvline(event, color="red",
                linestyle="--", label="Maintenance")

    plt.title(title)
    plt.xlabel("Date (UTC)")
    plt.ylabel(column)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.xticks(rotation=30)
    plt.tight_layout()

    filename = f"{station}_{column}.png"
    plt.savefig(OUTPUT_DIR / filename, dpi=150)
    plt.close()

    print(f"Saved: plots/{filename}")

plot_comparison(
    "S02", "S03", "pressure_hpa",
    "2025-03-21 11:00",
    "S02 Pressure - Board Replacement"
)

plot_comparison(
    "S04", "S05", "temp_c",
    "2025-03-15",
    "S04 Temperature - Repainting"
)

plot_comparison(
    "S07", "S03", "wind_kmh",
    "2025-03-26",
    "S07 Wind - Anemometer Replacement"
)

print("All graphs generated successfully!")
