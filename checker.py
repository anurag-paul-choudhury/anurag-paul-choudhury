"""Aeron station data-quality checker.

Run: python checker.py PATH_TO_DATA_PACK
Writes flags.csv to the current working directory. Source data is never modified.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
from advanced_checks import evaluate_cross_station

COLUMNS = ["station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"]
MEASUREMENTS = ["temp_c", "rh_pct", "pressure_hpa", "wind_kmh", "wind_dir_deg", "rain_mm", "ghi_wm2"]
LIMITS = {
    "rh_pct": (0, 100),
    "wind_kmh": (0, None),
    "wind_dir_deg": (0, 360),
    "rain_mm": (0, None),
    "ghi_wm2": (0, None),
}


def fmt(value) -> str:
    if pd.isna(value):
        return ""
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M")


def add(flags, station, channel, start, end, issue, action, note):
    flags.append(dict(zip(COLUMNS, [station, channel, fmt(start), fmt(end), issue, action, note])))


def mask_runs(df, mask, maximum_gap_minutes=10):
    """Return clusters of marked rows; a gap breaks a cluster."""
    picked = df.loc[mask].sort_values("timestamp_utc")
    if picked.empty:
        return []
    times = picked["timestamp_utc"]
    groups = times.diff().gt(pd.Timedelta(minutes=maximum_gap_minutes)).cumsum()
    return [group for _, group in picked.groupby(groups, sort=False)]


def parse_rmc_offsets(path: Path):
    """Read dated GPS RMC fixes, comparing logger time to GPS UTC.

    Seconds-level clock discrepancies are tolerated; output is a list of
    (gps UTC timestamp, offset in seconds). Checksum validation is not done.
    """
    fixes = []
    if not path.exists():
        return fixes
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                logger_stamp, nmea = line.rstrip("\r\n").split(",", 1)
                fields = nmea.split(",")
                if not fields[0].endswith("RMC") or fields[2] != "A":
                    continue
                logger = datetime.strptime(logger_stamp, "%Y-%m-%d %H:%M:%S")
                gps = datetime.strptime(fields[9] + fields[1][:6], "%d%m%y%H%M%S")
                offset = (logger - gps).total_seconds()
                fixes.append((pd.Timestamp(gps, tz="UTC"), offset))
            except (ValueError, IndexError):
                continue
    return sorted(fixes)


def detect_clock_shift(df, gps_path, station, flags, interval):
    """Find backward jump in original file order and corroborate against GPS.

    Never modify the original data. Only suggest correction if GPS agrees with
    inferred displacement and corrected timestamps become strictly regular.
    """
    recorded = df["timestamp_utc"]
    backward_positions = recorded.diff().loc[lambda s: s < pd.Timedelta(0)].index.tolist()
    if not backward_positions:
        return df
    if len(backward_positions) != 1:
        add(flags, station, "metadata", recorded.min(), recorded.max(),
            "Multiple clock reversals", "exclude",
            "Logger timestamps reverse more than once; resolve using raw GPS and logger order before use.")
        return df

    reset = backward_positions[0]
    # A retransmitted block appended at the end can also reverse timestamps.
    # If every appended row is an exact copy of an earlier complete row,
    # this is a duplication issue, not a logger clock error.
    earlier = set(map(tuple, df.iloc[:reset][["timestamp_utc"] + MEASUREMENTS].itertuples(index=False, name=None)))
    appended = list(map(tuple, df.iloc[reset:][["timestamp_utc"] + MEASUREMENTS].itertuples(index=False, name=None)))
    if appended and all(row in earlier for row in appended):
        return df
    old_t, new_t = recorded.iloc[reset - 1], recorded.iloc[reset]
    inferred = (old_t + pd.Timedelta(minutes=interval)) - new_t
    seconds = inferred.total_seconds()
    gps = parse_rmc_offsets(gps_path)
    prior = [offset for gps_t, offset in gps if gps_t <= old_t]
    after = [offset for gps_t, offset in gps if gps_t >= old_t + pd.Timedelta(minutes=interval)]
    # GPS offset before/after should be measured independently of logger clock.
    if prior and after:
        prior_median = float(pd.Series(prior[-24:]).median())
        after_median = float(pd.Series(after[:24]).median())
        supported = abs(prior_median) <= 120 and abs(after_median + seconds) <= 120
    else:
        supported = False

    corrected = recorded.copy()
    corrected.iloc[reset:] = corrected.iloc[reset:] + inferred
    intervals_ok = bool((corrected.diff().iloc[1:] == pd.Timedelta(minutes=interval)).all())
    if supported and intervals_ok:
        sign = "+" if seconds >= 0 else ""
        add(flags, station, "metadata", new_t, recorded.iloc[-1],
            "Logger clock offset", "correct",
            f"GPS confirms a {seconds/3600:+g}-hour logger offset after a backward jump; {sign}{seconds/3600:g} hours to timestamps after the reset in original row order (not to weather values).")
    else:
        add(flags, station, "metadata", new_t, recorded.iloc[-1],
            "Unresolved clock reversal", "exclude",
            "Timestamps reverse in source row order; GPS or 10-minute continuity does not securely validate a correction.")
    if supported and intervals_ok:
        fixed = df.copy()
        fixed["timestamp_utc"] = corrected
        return fixed
    return df


def evaluate_station(path, station, gps_dir, start, end, interval, flags):
    df = pd.read_csv(path)
    needed = ["timestamp_utc"] + MEASUREMENTS
    missing_cols = [c for c in needed if c not in df.columns]
    if missing_cols:
        add(flags, station, "metadata", start, end, "Missing CSV columns", "exclude",
            "Required columns absent: " + ", ".join(missing_cols))
        return
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], errors="coerce", utc=True)
    if df["timestamp_utc"].isna().any():
        count = int(df["timestamp_utc"].isna().sum())
        add(flags, station, "metadata", start, end, "Invalid timestamps", "exclude",
            f"{count} rows have unreadable timestamps and need manual identification.")
    df = df.dropna(subset=["timestamp_utc"]).reset_index(drop=True)
    if df.empty:
        return
    for channel in MEASUREMENTS:
        df[channel] = pd.to_numeric(df[channel], errors="coerce")
        nulls = df[channel].isna()
        for run in mask_runs(df, nulls):
            add(flags, station, channel, run.timestamp_utc.iloc[0], run.timestamp_utc.iloc[-1],
                "Missing measurement", "exclude", f"{len(run)} readings have no numeric {channel} value.")

    df = detect_clock_shift(df, gps_dir / f"{station}.nmea", station, flags, interval)

    sorted_df = df.sort_values("timestamp_utc").reset_index(drop=True)
    duplicated = sorted_df.duplicated(subset=["timestamp_utc"], keep=False)
    for run in mask_runs(sorted_df, duplicated, maximum_gap_minutes=interval):
        duplicate_times = run["timestamp_utc"].nunique()
        identical = all(len(g.drop_duplicates(subset=MEASUREMENTS)) == 1
                        for _, g in run.groupby("timestamp_utc"))
        # A verified reset should not be treated as deletable duplicate data.
        issue = "Identical duplicate records" if identical else "Conflicting duplicate timestamps"
        action = "correct" if identical else "exclude"
        note = (f"{duplicate_times} timestamps repeat with identical measurements; retain one row per timestamp."
                if identical else
                f"{duplicate_times} timestamps have conflicting readings; do not choose a record without validating GPS and original row order.")
        add(flags, station, "metadata", run.timestamp_utc.iloc[0], run.timestamp_utc.iloc[-1], issue, action, note)

    observed = pd.DatetimeIndex(sorted_df["timestamp_utc"].unique())
    expected = pd.date_range(start, end, freq=f"{interval}min", tz="UTC")
    gaps = expected.difference(observed)
    if len(gaps):
        gap_series = pd.Series(gaps)
        group_ids = gap_series.diff().gt(pd.Timedelta(minutes=interval)).cumsum()
        for _, block in gap_series.groupby(group_ids):
            add(flags, station, "all", block.iloc[0], block.iloc[-1],
                "Missing logger intervals", "exclude",
                f"{len(block)} expected {interval}-minute timestamps absent; do not invent measurements.")

    for channel, (lower, upper) in LIMITS.items():
        invalid = sorted_df[channel].lt(lower)
        if upper is not None:
            invalid |= sorted_df[channel].gt(upper)
        for run in mask_runs(sorted_df, invalid, maximum_gap_minutes=interval):
            add(flags, station, channel, run.timestamp_utc.iloc[0], run.timestamp_utc.iloc[-1],
                "Outside physical range", "exclude",
                f"{len(run)} readings violate the allowed {channel} range ({lower} to {upper if upper is not None else 'unbounded'}); do not clip to a boundary.")

    # Long EXACTLY constant runs: focus on temperature, pressure and humidity;
    # leave rain=0, wind=0 and nighttime solar=0 unflagged by design.
    for channel in ("temp_c", "pressure_hpa", "rh_pct"):
        s = sorted_df[channel]
        consecutive = sorted_df["timestamp_utc"].diff().eq(pd.Timedelta(minutes=interval))
        runs = (s.ne(s.shift()) | ~consecutive).cumsum()
        for _, group in sorted_df.groupby(runs):
            if len(group) < max(48, round(24*60/interval)) or pd.isna(group[channel].iloc[0]):
                continue
            add(flags, station, channel, group.timestamp_utc.iloc[0], group.timestamp_utc.iloc[-1],
                "Frozen sensor reading", "exclude",
                f"Exactly {group[channel].iloc[0]:g} for {len(group)} consecutive samples (>=24 hours), unlikely to be natural for {channel}.")


def main():
    parser = argparse.ArgumentParser(description="Detect defensible data-quality issues in a weather-station pack")
    parser.add_argument("pack", type=Path, help="Directory containing data/, gps/, stations.csv")
    args = parser.parse_args()
    root = args.pack.expanduser().resolve()
    metadata_path = root / "stations.csv"
    if not metadata_path.is_file() or not (root / "data").is_dir():
        parser.error("Pack needs stations.csv and data/ inside the supplied folder")
    metadata = pd.read_csv(metadata_path)
    if not {"station_id", "logger_interval_min"}.issubset(metadata.columns):
        parser.error("stations.csv needs station_id and logger_interval_min")
    stations = [(str(r.station_id), int(r.logger_interval_min)) for r in metadata.itertuples(index=False)]
    boundaries = []
    for sid, _ in stations:
        filepath = root / "data" / f"{sid}.csv"
        if filepath.is_file():
            times = pd.to_datetime(pd.read_csv(filepath, usecols=["timestamp_utc"])["timestamp_utc"], utc=True, errors="coerce").dropna()
            if len(times):
                boundaries.append((times.min(), times.max()))
    if not boundaries:
        parser.error("No usable station CSV files found")
    # Network-wide interval gives expected coverage even for a station missing data at either end.
    start = min(t[0] for t in boundaries)
    end = max(t[1] for t in boundaries)
    flags = []
    for sid, interval in stations:
        filepath = root / "data" / f"{sid}.csv"
        if not filepath.exists():
            add(flags, sid, "all", start, end, "Missing station file", "exclude", "No CSV found for station in stations.csv.")
            continue
        try:
            evaluate_station(filepath, sid, root / "gps", start, end, interval, flags)
        except (OSError, ValueError, KeyError, pd.errors.ParserError) as e:
            add(flags, sid, "metadata", start, end, "Unreadable station data", "exclude", f"Cannot safely check this file: {type(e).__name__}: {str(e)[:120]}")
    evaluate_cross_station(root, metadata, flags, add)
    flags.sort(key=lambda f: (f["station_id"], f["start_utc"], f["channel"], f["issue"]))
    output = Path.cwd() / "flags.csv"
    with output.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(flags)
    print(f"Created {output} with {len(flags)} flags for {len(stations)} stations.")
    print("This checker reports suspected problems; it does not modify the original data.")


if __name__ == "__main__":
    main()
