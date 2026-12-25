"""saliency.py — look inside the image model (ours): gradient x input maps and occlusion, averaged over the top-scored
test charts, plus example PNGs (chart on top, saliency heat below) and mean top-vs-bottom charts.
Model: model_<V>_s0_2024.pt (the 2024-25 block: trained on rows up to early 2024 minus 63 sessions), applied to
test year 2025 generic rows (out of sample). Score = the rank60 head logit (60-session return rank) and nh60 head.
Rerun: python3 -I saliency.py   -> img/*.png, out/saliency.json
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/saliency.py ...`; data is
read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import sys, json
sys.path.insert(0, str(_HERE))
from pathlib import Path  # noqa: F401 (repo lint; kept as run)
import numpy as np, pandas as pd, torch
from PIL import Image
import chart_model as cm

torch.set_num_threads(2)
ROOT = cm.ROOT
BIG = cm.BIG
V = sys.argv[1] if len(sys.argv) > 1 else "img120"
YEAR = 2025
MODEL_BLOCK = 2024  # the model of the 2024-25 block (trained on rows up to early 2024 minus 63 sessions)
HEAD = {"rank60": 3, "nh60": 0}


def to_rgb(z):
    """z: C x H x W in 0..1 -> RGB uint8 (bars white, MAs green, RS blue)."""
    C, H, W = z.shape
    r = z[0]; gch = np.maximum(z[0], z[1]); b = np.maximum(z[0], z[2] if C > 2 else 0 * z[0])
    return (np.stack([r, gch, b], -1) * 255).astype(np.uint8)


def heat(s):
    s = s / (np.percentile(s, 99.5) + 1e-12)
    s = np.clip(s, 0, 1)
    return (np.stack([s, s * 0.3, s * 0.0], -1) * 255).astype(np.uint8)


def main():
    X = np.load(BIG / "win_generic.npy", mmap_mode="r")
    mg = pd.read_parquet(ROOT / "data/meta_generic.parquet", columns=["t", "j", "date", "ticker", "y_nh60", "y_rank60", "y_fwd60"])
    yr = pd.to_datetime(mg.date).dt.year.to_numpy()
    te = np.where(yr == YEAR)[0]
    model = cm.make(V)
    model.load_state_dict(torch.load(BIG / f"model_{V}_s0_{MODEL_BLOCK}.pt"))
    model.eval()
    P = cm.predict(model, X, te, V)
    res = {}
    for hn, hk in HEAD.items():
        sc = P[:, hk]
        order = np.argsort(-sc)
        top, bot = te[order[:300]], te[order[-300:]]
        res[hn] = dict(top_fwd60_med=float(np.nanmedian(mg.y_fwd60.to_numpy()[top])), bot_fwd60_med=float(np.nanmedian(mg.y_fwd60.to_numpy()[bot])),
                       top_nh60=float(np.nanmean(mg.y_nh60.to_numpy()[top])), bot_nh60=float(np.nanmean(mg.y_nh60.to_numpy()[bot])))
        for grp, ids in (("top", top), ("bottom", bot)):
            z = cm.prep(torch.from_numpy(np.asarray(X[np.sort(ids)]).astype(np.float32)), V)
            z.requires_grad_(True)
            out = model(z)[:, hk].sum()
            out.backward()
            gi = (z.grad * z).abs().detach().numpy()  # B x C x H x W
            zz = z.detach().numpy()
            m = gi.mean(0)  # C x H x W
            tot = m.sum()
            Wd = m.shape[2]
            colsum = m.sum((0, 1))
            res[hn][grp] = dict(
                share_last5=float(colsum[-5:].sum() / tot), share_last10=float(colsum[-10:].sum() / tot),
                share_last20=float(colsum[-20:].sum() / tot), share_first60=float(colsum[:60].sum() / tot),
                uniform_last10=10 / Wd, share_volume_panel=float(m[:, cm.HP:, :].sum() / tot),
                share_ma_channel=float(m[1].sum() / tot), share_rs_channel=float(m[2].sum() / tot) if m.shape[0] > 2 else None,
                share_top_third_price=float(m[:, :16, :].sum() / tot), share_bottom_third_price=float(m[:, 32:48, :].sum() / tot),
                by_decile_of_window=[float(x) for x in np.add.reduceat(colsum, np.linspace(0, Wd, 11).astype(int)[:-1]) / tot])
            # occlusion (logit change when a part is blanked)
            with torch.no_grad():
                base = model(z.detach())[:, hk].numpy()
                occ = {}
                for nm, fn in (("last5_bars", lambda a: a[..., -5:].zero_()), ("last20_bars", lambda a: a[..., -20:].zero_()),
                               ("first60_bars", lambda a: a[..., :60].zero_()), ("volume_panel", lambda a: a[:, :, cm.HP:, :].zero_()),
                               ("ma_channel", lambda a: a[:, 1].zero_()), ("rs_channel", lambda a: a[:, 2].zero_() if a.shape[1] > 2 else a)):
                    a = z.detach().clone(); fn(a)
                    occ[nm] = float((model(a)[:, hk].numpy() - base).mean())
                blk = []
                for s in range(0, Wd, 10):
                    a = z.detach().clone(); a[..., s:s + 10] = 0
                    blk.append(float((model(a)[:, hk].numpy() - base).mean()))
                occ["by_10bar_block"] = blk
            res[hn][grp]["occlusion_logit_change"] = occ
            # mean chart and mean saliency as PNG
            meanimg = to_rgb(np.clip(zz.mean(0) * 3, 0, 1))
            mh = heat(m.sum(0))
            Image.fromarray(np.kron(np.concatenate([meanimg, mh], 0), np.ones((4, 4, 1), np.uint8))).save(ROOT / "img" / f"{V}_{hn}_{grp}300_mean_chart_and_saliency.png")
            if grp == "top" or grp == "bottom":
                for e in range(4):
                    k = e * 7
                    pic = np.concatenate([to_rgb(zz[k]), heat(gi[k].sum(0))], 0)
                    ii = np.sort(ids)[k]
                    nm = f"{V}_{hn}_{grp}_ex{e}_{mg.ticker.iloc[ii]}_{str(mg.date.iloc[ii])[:10]}_fwd60_{mg.y_fwd60.iloc[ii]:+.0f}pct.png"
                    Image.fromarray(np.kron(pic, np.ones((4, 4, 1), np.uint8))).save(ROOT / "img" / nm)
    json.dump(res, open(ROOT / "out" / f"saliency_{V}.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
