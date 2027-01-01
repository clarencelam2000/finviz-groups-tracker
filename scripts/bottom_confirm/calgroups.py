"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# Calendar clusters: episodes from any market whose date spans overlap are one group (review of PR 797: folds must not split one selloff).
def cal_groups(d):
    sp=d.groupby("ep_id").agg(a=("low_date","min"),b=("date","max")).sort_values("a"); cid={}; cur=-1; end=None
    for ep,r in sp.iterrows():
        if end is None or r.a>end: cur+=1; end=r.b
        else: end=max(end,r.b)
        cid[ep]=cur
    return d.ep_id.map(cid)
