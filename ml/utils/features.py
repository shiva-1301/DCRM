import csv
import re

import numpy as np
import pandas as pd

# How far down the file to look for the data header (full exports have ~45 metadata lines)
HEADER_SEARCH_LINES = 200


def find_header_row(path):
    """Return the 0-based line number of the data header row, or None.

    DCRM exports put a varying amount of metadata (substation, settings,
    velocities, ...) above the data. The data header is the first line that
    names both the coil current and the contact travel columns.
    """
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for i, line in enumerate(f):
            if i >= HEADER_SEARCH_LINES:
                break
            low = line.lower()
            if "coil current" in low and "travel" in low:
                return i
    return None


def read_dcrm_csv(path):
    """Read the data table of a DCRM export, whatever metadata sits above it.

    Returns a DataFrame with numeric columns, empty spacer columns dropped and
    column names stripped. Raises ValueError if no data header is found.
    """
    header_row = find_header_row(path)
    if header_row is None:
        raise ValueError("Could not find the DCRM data header (Coil Current / Contact Travel columns) in this file")
    df = pd.read_csv(path, engine="python", on_bad_lines="skip", skiprows=header_row, header=0)
    df.columns = [str(c).strip().replace("\t", " ") for c in df.columns]
    df = df.loc[:, [c and not c.startswith("Unnamed") for c in df.columns]]
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.dropna(axis=1, how="all")
    return df


def read_channel_map(path):
    """Read which DCRM channels the test used, from the metadata above the data.

    Multi-channel exports put rows above the data header that line up with the
    "DCRM Res CHn" columns: one row names the travel sensor wired to each
    channel (e.g. "TR4") and one labels each channel with its break
    ("RBreak1", "BBreak2", ...) or "NA" when the channel was not used.

    Returns {"used": [channel numbers in order], "travel": {channel: travel number}}.
    Both are empty when the file has no such metadata.
    """
    result = {"used": [], "travel": {}}
    header_row = find_header_row(path)
    if not header_row:
        return result
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = [next(f, "") for _ in range(header_row + 1)]
    rows = list(csv.reader(lines))
    header = rows[header_row]
    res_cols = {}
    for j, name in enumerate(header):
        m = re.search(r"res\s*ch\s*([1-6])\b", name.lower())
        if m:
            res_cols[int(m.group(1))] = j
    for row in rows[:header_row]:
        for ch, j in res_cols.items():
            cell = row[j].strip() if j < len(row) else ""
            tr = re.fullmatch(r"TR\s*([1-6])", cell, flags=re.IGNORECASE)
            if tr:
                result["travel"][ch] = int(tr.group(1))
            elif re.search(r"break", cell, flags=re.IGNORECASE) and ch not in result["used"]:
                result["used"].append(ch)
    return result


# A channel counts as recorded when its signal moves at least this much.
MIN_RANGE = {"coil": 0.2, "travel": 5.0, "current": 10.0}


def _numbered_columns(df, pattern, require):
    cols = {}
    for c in df.columns:
        low = c.lower()
        m = re.search(pattern, low)
        if m and all(word in low for word in require):
            cols.setdefault(int(m.group(1)), c)
    return cols


def _signal_range(df, col):
    s = df[col].fillna(0)
    return float(s.max() - s.min()) if len(s) else 0.0


def _pick(df, cols, preferred, min_range):
    """First preferred channel that was recorded, else the most active one."""
    for ch in preferred:
        if ch in cols and _signal_range(df, cols[ch]) >= min_range:
            return ch
    if not cols:
        return None
    return max(cols, key=lambda ch: _signal_range(df, cols[ch]))


def select_channels(df, channel_map=None):
    """Choose the coil, travel, resistance and DCRM current columns to use.

    Channel 1 is used whenever it holds a real signal, so files recorded on
    channel 1 give the same features as before. Otherwise the channels named
    in the file's metadata are used, then the most active channel.
    """
    channel_map = channel_map or {"used": [], "travel": {}}
    coil = _numbered_columns(df, r"\bc\s*([1-6])\b", ["coil"])
    travel = _numbered_columns(df, r"\bt\s*([1-6])\b", ["travel"])
    res = _numbered_columns(df, r"\bch\s*([1-6])\b", ["res"])
    current = _numbered_columns(df, r"\bch\s*([1-6])\b", ["dcrm", "current"])

    dcrm_ch = _pick(df, current, [1] + channel_map["used"], MIN_RANGE["current"])
    travel_pref = [1]
    if dcrm_ch in channel_map["travel"]:
        travel_pref.append(channel_map["travel"][dcrm_ch])
    travel_ch = _pick(df, travel, travel_pref, MIN_RANGE["travel"])
    coil_ch = _pick(df, coil, [1], MIN_RANGE["coil"])

    return {
        "coil": coil.get(coil_ch),
        "travel": travel.get(travel_ch),
        "res": res.get(dcrm_ch) if dcrm_ch in res else res.get(1),
        "current": current.get(dcrm_ch),
    }


def signature_from_file(path):
    """Read a DCRM export and return (feature vector, chosen columns)."""
    df = read_dcrm_csv(path)
    channels = select_channels(df, read_channel_map(path))
    return extract_features(df, channels), channels


def extract_features(df, channels=None):
    """
    Extracts statistical features from a DCRM dataframe.
    `channels` maps coil/travel/res/current to column names (see select_channels).
    """
    features = []
    if channels is None:
        channels = select_channels(df)

    for key in ('coil', 'travel', 'res', 'current'):
        col = channels.get(key)

        if col is not None:
            series = df[col].fillna(0).values
            if len(series) > 0:
                # Basic Stats (5 features)
                features.append(np.mean(series))
                features.append(np.std(series))
                features.append(np.max(series))
                features.append(np.min(series))
                features.append(np.percentile(series, 75) - np.percentile(series, 25))
                
                # Signal Specifics (1 feature)
                if key == 'coil':
                    features.append(np.argmax(series)) # Peak time index
                elif key == 'res':
                    # Average resistance during 'closed' state
                    closed_vals = series[series < 7000]
                    features.append(np.mean(closed_vals) if len(closed_vals) > 0 else 8000)
                elif key == 'travel':
                    features.append(series[-1] - series[0]) # Total displacement
                else: # current
                    features.append(np.sum(series > 1)) # Duration of activity
            else:
                features.extend([0] * 6)
        else:
            features.extend([0] * 6)
            
    return np.array(features)
