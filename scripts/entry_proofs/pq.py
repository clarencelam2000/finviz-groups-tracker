"""pq.py: read a parquet file with polars and hand it back as pandas (works where pyarrow isn't installed).
"""
import numpy as np, pandas as pd, polars as pl
def read(path, columns=None):
    d = pl.read_parquet(path, columns=columns)
    out = {}
    for c in d.columns:
        s = d[c]
        if s.dtype.is_numeric(): out[c] = s.to_numpy()
        elif s.dtype == pl.Boolean:
            out[c] = s.to_numpy() if s.null_count()==0 else np.array(s.to_list(),object)
        elif s.dtype.is_temporal(): out[c] = pd.to_datetime(s.dt.replace_time_zone(None).cast(pl.Datetime("ns")).to_numpy()) if s.dtype==pl.Datetime else pd.to_datetime(s.cast(pl.Datetime("ns")).to_numpy())
        else: out[c] = np.array(s.to_list(), object)
    df = pd.DataFrame(out)
    for i in ("__index_level_0__","date","Date"):
        if i=="__index_level_0__" and i in df: return df.set_index(i).rename_axis(None)
    return df
