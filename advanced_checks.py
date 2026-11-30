"""Conservative, maintenance-guided cross-station quality checks.

These checks are *screeners*, not proof of the underlying failure mechanism.
They require contemporaneous independent-station evidence and avoid assigning
numerical calibration corrections without field calibration.
"""
from __future__ import annotations
import math
import re
from pathlib import Path
import pandas as pd


def _distance_km(lat1, lon1, lat2, lon2):
    r1, r2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((r2-r1)/2)**2 + math.cos(r1)*math.cos(r2)*math.sin(math.radians(lon2-lon1)/2)**2
    return 6371 * 2 * math.asin(min(1, math.sqrt(a)))


def _read_events(path):
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        m = re.match(r'^\s*(\d{4}-\d\d-\d\d)\s+(\S+)\s+(.*)$', line)
        if m:
            events.append((pd.Timestamp(m.group(1), tz='UTC'), m.group(2), m.group(3).lower()))
    return events


def _aligned_diff(a, b, column):
    return a[column].sub(b[column]).dropna()


def _daily_median_change(s, event, before_days=5, after_days=5):
    before = s[(s.index >= event-pd.Timedelta(days=before_days)) & (s.index < event)].resample('1D').median().dropna()
    after = s[(s.index >= event+pd.Timedelta(days=1)) & (s.index < event+pd.Timedelta(days=after_days+1))].resample('1D').median().dropna()
    if len(before)<3 or len(after)<3:
        return None
    return float(before.median()), float(after.median())


def evaluate_cross_station(pack: Path, metadata: pd.DataFrame, flags: list, add):
    """Append selective station-comparison flags using events identified by *content*, not IDs."""
    if not {'station_id','lat','lon'}.issubset(metadata.columns):
        return
    station_info = metadata.set_index('station_id')
    data = {}
    for sid in station_info.index:
        p = pack / 'data' / f'{sid}.csv'
        if not p.exists():
            continue
        try:
            d = pd.read_csv(p, usecols=['timestamp_utc','pressure_hpa','wind_kmh','rain_mm'])
            d['timestamp_utc'] = pd.to_datetime(d['timestamp_utc'], utc=True, errors='coerce')
            d = d.dropna(subset=['timestamp_utc']).sort_values('timestamp_utc')
            # Conflicting duplicate times are left out of cross-station comparisons;
            # a separate GPS check handles clock shifts.
            d = d.loc[~d['timestamp_utc'].duplicated(keep=False)].set_index('timestamp_utc')
            data[sid] = d
        except (ValueError, OSError, KeyError, pd.errors.ParserError):
            continue

    def neighbours(sid, count=3):
        if sid not in station_info.index:
            return []
        home=station_info.loc[sid]
        neighbours=[]
        for other in data:
            if other==sid: continue
            pos=station_info.loc[other]
            dist=_distance_km(float(home.lat),float(home.lon),float(pos.lat),float(pos.lon))
            neighbours.append((dist,other))
        return [sid2 for _,sid2 in sorted(neighbours)[:count]]

    for event, sid, note in _read_events(pack/'maintenance_log.md'):
        if sid not in data: continue
        near=neighbours(sid,3)
        if not near: continue
        day=event
        # Pressure board replacement: look for a *relative* persistent level shift.
        if 'pressure' in note and any(k in note for k in ('swap','replac','board','calibrat')):
            ref=near[0]
            delta=_aligned_diff(data[sid],data[ref],'pressure_hpa')
            change=_daily_median_change(delta,day)
            if change:
                b,a=change
                if abs(a-b)>=4.0:
                    add(flags,sid,'pressure_hpa',day,delta.index.max(),
                        'Possible pressure calibration shift','exclude',
                        f'After pressure-board work, median {sid}-{ref} pressure difference changed from {b:+.1f} to {a:+.1f} hPa (5-day windows); hold post-work pressure pending calibration, not a guessed offset.')

        # A different-brand replacement may alter pulse scaling. Compare target
        # and nearby weather reference in matched 5-day windows, skip repair day.
        if any(k in note for k in ('anemometer','wind sensor','wind gauge')) and any(k in note for k in ('replace','fitt','swapp','new')):
            ref=near[0]
            pair=pd.concat([data[sid]['wind_kmh'].rename('target'),data[ref]['wind_kmh'].rename('ref')],axis=1).dropna()
            before=pair[(pair.index>=day-pd.Timedelta(days=5))&(pair.index<day)]
            after=pair[(pair.index>=day+pd.Timedelta(days=1))&(pair.index<day+pd.Timedelta(days=6))]
            if len(before)>=300 and len(after)>=300 and min(before.ref.mean(),after.ref.mean())>=3:
                b=before.target.mean()/before.ref.mean()
                a=after.target.mean()/after.ref.mean()
                if b>0.4 and a/b<0.55 and a<0.7:
                    add(flags,sid,'wind_kmh',day,pair.index.max(),
                        'Possible wind sensor under-reading','exclude',
                        f'After anemometer replacement, mean wind ratio to {ref} fell {b:.2f} to {a:.2f} (matched 5-day windows); verify wiring/pulse scaling before using later wind speeds.')

        # Blocked rain gauge: its zero readings during a peer-observed wet spell
        # preceding maintenance are suspicious; don't interpolate local rainfall.
        if 'rain' in note and any(k in note for k in ('clean','block','leav','nest','funnel')):
            start=day-pd.Timedelta(days=4)
            end=day-pd.Timedelta(minutes=10)
            own=data[sid]['rain_mm'].loc[start:end]
            peer_totals=[float(data[n]['rain_mm'].loc[start:end].sum()) for n in near]
            wet_peers=sum(x>=5.0 for x in peer_totals)
            if len(own)>=400 and float(own.fillna(0).sum())<=0.2 and wet_peers>=2:
                add(flags,sid,'rain_mm',start,end,
                    'Rain gauge likely obstructed','exclude',
                    f'Gauge cleaning noted; {sid} recorded {own.sum():.1f} mm over 4 days while {wet_peers} nearby stations each recorded at least 5 mm; do not reconstruct rainfall.')
