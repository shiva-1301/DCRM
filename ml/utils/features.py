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


def extract_features(df):
    """
    Extracts statistical features from a DCRM dataframe.
    Expects clean columns after normalization.
    """
    features = []
    
    # Define channels we care about for features
    channels = {
        'coil': ['coil', 'c1'],
        'travel': ['travel', 't1'],
        'res': ['res', 'ch1'],
        'current': ['current', 'ch1']
    }
    
    for key, keywords in channels.items():
        # Find matching column
        col = None
        for c in df.columns:
            c_low = c.lower()
            if all(k in c_low for k in keywords):
                col = c
                break
        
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
