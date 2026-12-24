"""chart_model.py — walk-forward chart readers (leader-greens next/chart, 2026-12-24). All choices OURS.

Variants:
  img120   : rendered chart image of the last 120 sessions, 2 channels x 64 x 120 (ch0 = OHLC bars, 1 px a bar: high-low
             line 0.5, open tick 0.75, close tick 1.0, on a log scale normalised to the window's low..high, 48 px price
             panel + 16 px volume panel below, bars scaled to the window's max volume; ch1 = 21EMA 0.4 / 50SMA 0.7 /
             200SMA 1.0 lines) -> small 2D CNN.
  img120rs : img120 + ch2 = RS line (close / QQQ) normalised to its own window range, drawn in the price panel.
  img250   : last 250 sessions as 125 two-day bars, same layout (ch0-ch2).
  seq120 / seq250 : the same window as a normalised multichannel sequence (O/H/L/C log return vs prior close in units of
             the window's mean daily range, range / mean range, log volume vs the 50-day average at t, close minus
             21EMA / 50SMA / 200SMA in mean ranges, position in the window's range, RS line, bar-present mask) -> 1D CNN.
Neither reader sees absolute scale (ATR %, price, dollar volume): a chart is normalised to its own range.
Targets (multitask, generic set): y_nh60, y_race, y_rs90_at63 (BCE) and y_rank60 (MSE). Walk-forward by test year
blocks (2020-21, 2022-23, 2024-25, 2026; retrained every two years to fit the shared CPU; ours): train on generic rows
with t <= first session of the block minus 63 (label horizon purge), early stopping on the last 15% (by date) of those
training rows (patience 1), test on the block's rows of generic, ev15 and ev10.
Rerun: python3 -I chart_model.py --variant img120 --seeds 0,1,2     (outputs out/preds_<variant>_s<seed>.parquet)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/chart_model.py ...`; data
is read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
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
import argparse, time
from pathlib import Path
import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F

torch.set_num_threads(2)
ROOT = Path(f"{LG}/next/chart")
BIG = Path(f"{SCRATCH}/chartdata")
HEADS = ["y_nh60", "y_race", "y_rs90_at63", "y_rank60"]
HP, HV = 48, 16
FOLDS = [(2020, 2021), (2022, 2023), (2024, 2025), (2026, 2026)]


def prep(xb, variant):
    """xb: float32 tensor B x 250 x 9 (log O,H,L,C,e21,s50,s200 vs C_t; logV vs V50_t; RS line)."""
    W = 250 if variant.endswith("250") else 120
    x = xb[:, -W:, :]
    if variant.endswith("250"):  # 2-day bars (first window bar dropped to make pairs)
        x = x[:, 0:, :].reshape(x.shape[0], W // 2, 2, 9)
        o = x[:, :, 0, 0]; h = torch.fmax(x[:, :, 0, 1], x[:, :, 1, 1]); l = torch.fmin(x[:, :, 0, 2], x[:, :, 1, 2])
        rest = x[:, :, 1, 3:]
        v = torch.logsumexp(torch.stack([x[:, :, 0, 7], x[:, :, 1, 7]], -1), -1) - np.log(2)
        x = torch.cat([o[..., None], h[..., None], l[..., None], rest], -1)
        x[:, :, 7] = v
    if variant.startswith("img"):
        return render(x, rs=variant != "img120")
    return seqfeat(x)


def render(x, rs=True):
    B, W, _ = x.shape
    present = torch.isfinite(x[:, :, 3])
    H, L = x[:, :, 1], x[:, :, 2]
    hi = torch.where(present, H, torch.full_like(H, -1e9)).amax(1, keepdim=True)
    lo = torch.where(present, L, torch.full_like(L, 1e9)).amin(1, keepdim=True)
    span = (hi - lo).clamp_min(1e-6)
    def y(p):
        return ((hi - p) / span * (HP - 1)).round()
    rows = torch.arange(HP, dtype=torch.float32).view(1, HP, 1)
    yH, yL, yO, yC = (y(x[:, :, k]).unsqueeze(1) for k in (1, 2, 0, 3))
    pm = present.unsqueeze(1)
    ch0p = torch.where((rows >= yH) & (rows <= yL) & pm, 0.5, 0.0)
    ch0p = torch.where((rows == yO) & pm, 0.75, ch0p)
    ch0p = torch.where((rows == yC) & pm, 1.0, ch0p)
    v = torch.exp(torch.nan_to_num(x[:, :, 7], nan=-20.0))
    v = v / v.amax(1, keepdim=True).clamp_min(1e-9)
    vh = (v * HV).round().unsqueeze(1)
    vrows = torch.arange(HV, dtype=torch.float32).view(1, HV, 1)
    ch0v = torch.where((vrows >= HV - vh) & pm, 0.6, 0.0)
    ch0 = torch.cat([ch0p, ch0v], 1)
    ch1p = torch.zeros(B, HP, W)
    for k, val in ((6, 1.0), (5, 0.7), (4, 0.4)):
        ym = y(torch.nan_to_num(x[:, :, k], nan=1e9)).unsqueeze(1)
        ch1p = torch.where(rows == ym, torch.tensor(val), ch1p)
    ch1 = torch.cat([ch1p, torch.zeros(B, HV, W)], 1)
    chans = [ch0, ch1]
    if rs:
        r = x[:, :, 8]
        rhi = torch.where(present & torch.isfinite(r), r, torch.full_like(r, -1e9)).amax(1, keepdim=True)
        rlo = torch.where(present & torch.isfinite(r), r, torch.full_like(r, 1e9)).amin(1, keepdim=True)
        yr = ((rhi - torch.nan_to_num(r, nan=1e9)) / (rhi - rlo).clamp_min(1e-6) * (HP - 1)).round().unsqueeze(1)
        ch2 = torch.cat([torch.where(rows == yr, 1.0, 0.0), torch.zeros(B, HV, W)], 1)
        chans.append(ch2)
    return torch.stack(chans, 1)


def seqfeat(x):
    present = torch.isfinite(x[:, :, 3])
    o, h, l, c = x[:, :, 0], x[:, :, 1], x[:, :, 2], x[:, :, 3]
    pc = torch.cat([o[:, :1], c[:, :-1]], 1)
    pc = torch.where(torch.isfinite(pc), pc, o)
    rng = (h - l)
    mr = torch.nanmean(torch.where(present, rng, torch.nan), 1, keepdim=True).clamp_min(1e-4)
    lo = torch.where(present, l, torch.full_like(l, 1e9)).amin(1, keepdim=True)
    hi = torch.where(present, h, torch.full_like(h, -1e9)).amax(1, keepdim=True)
    ch = [(o - pc) / mr, (h - pc) / mr, (l - pc) / mr, (c - pc) / mr, rng / mr, x[:, :, 7],
          (c - x[:, :, 4]) / mr / 3, (c - x[:, :, 5]) / mr / 5, (c - x[:, :, 6]) / mr / 10,
          (c - lo) / (hi - lo).clamp_min(1e-6), x[:, :, 8] * 5, present.float()]
    s = torch.stack(ch, 1)
    s = torch.nan_to_num(s, nan=0.0, posinf=0.0, neginf=0.0).clamp(-10, 10)
    return s * present.unsqueeze(1)


class CNN2D(nn.Module):
    def __init__(self, cin):
        super().__init__()
        def blk(a, b, k):
            return nn.Sequential(nn.Conv2d(a, b, k, padding=(k[0] // 2, k[1] // 2)), nn.BatchNorm2d(b), nn.ReLU())
        self.f = nn.Sequential(nn.Conv2d(cin, 12, (5, 3), stride=2, padding=(2, 1)), nn.BatchNorm2d(12), nn.ReLU(),
                               blk(12, 16, (3, 3)), nn.MaxPool2d(2), blk(16, 32, (3, 3)), nn.MaxPool2d(2), blk(32, 48, (3, 3)))
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(96, 4))

    def forward(self, z):
        a = self.f(z)
        return self.head(torch.cat([a.mean((2, 3)), a.amax((2, 3))], 1))


class CNN1D(nn.Module):
    def __init__(self, cin):
        super().__init__()
        def blk(a, b, k):
            return nn.Sequential(nn.Conv1d(a, b, k, padding=k // 2), nn.BatchNorm1d(b), nn.ReLU())
        self.f = nn.Sequential(blk(cin, 32, 5), blk(32, 32, 5), nn.MaxPool1d(2), blk(32, 64, 5), nn.MaxPool1d(2),
                               blk(64, 64, 5))
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(128, 4))

    def forward(self, z):
        a = self.f(z)
        return self.head(torch.cat([a.mean(2), a.amax(2)], 1))


def make(variant):
    if variant.startswith("img"):
        return CNN2D(2 if variant == "img120" else 3)
    return CNN1D(12)


def loss_fn(out, y):
    m = torch.isfinite(y)
    yz = torch.nan_to_num(y)
    bce = F.binary_cross_entropy_with_logits(out[:, :3], yz[:, :3], reduction="none")
    mse = (torch.sigmoid(out[:, 3]) - yz[:, 3]) ** 2 * 4
    l = torch.cat([bce, mse[:, None]], 1) * m
    return l.sum() / m.sum().clamp_min(1)


def predict(model, X, idx, variant, bs=1024):
    model.eval()
    out = []
    with torch.no_grad():
        for s in range(0, len(idx), bs):
            xb = torch.from_numpy(X[idx[s:s + bs]].astype(np.float32))
            out.append(model(prep(xb, variant)).numpy())
    o = np.concatenate(out) if out else np.zeros((0, 4))
    o[:, :3] = 1 / (1 + np.exp(-o[:, :3]))
    o[:, 3] = 1 / (1 + np.exp(-o[:, 3]))
    return o


def train(X, Y, tr_idx, va_idx, variant, seed, epochs, bs=256, lr=2e-3, log=None):
    torch.manual_seed(seed); np.random.seed(seed)
    model = make(variant)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    steps = epochs * (len(tr_idx) // bs)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=max(steps, 1))
    best, best_state, bad = 1e9, None, 0
    rng = np.random.default_rng(seed)
    for ep in range(epochs):
        model.train()
        perm = rng.permutation(tr_idx)
        tl, nb = 0.0, 0
        for s in range(0, len(perm) - bs + 1, bs):
            b = np.sort(perm[s:s + bs])
            xb = torch.from_numpy(X[b].astype(np.float32))
            yb = torch.from_numpy(Y[b])
            loss = loss_fn(model(prep(xb, variant)), yb)
            opt.zero_grad(); loss.backward(); opt.step(); sch.step()
            tl += loss.item(); nb += 1
        model.eval()
        with torch.no_grad():
            vl, vn = 0.0, 0
            for s in range(0, len(va_idx), 1024):
                b = va_idx[s:s + 1024]
                out = model(prep(torch.from_numpy(X[b].astype(np.float32)), variant))
                vl += loss_fn(out, torch.from_numpy(Y[b])).item() * len(b); vn += len(b)
        vl /= max(vn, 1)
        if log:
            log(f"  ep{ep} train {tl / max(nb, 1):.4f} val {vl:.4f}")
        if vl < best - 1e-4:
            best, bad = vl, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= 1:
                break
    model.load_state_dict(best_state)
    return model, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="img120")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--years", default="2020-2026")
    ap.add_argument("--cap", type=int, default=15000)
    ap.add_argument("--epochs", type=int, default=3)
    a = ap.parse_args()
    y0, y1 = map(int, a.years.split("-"))
    t0 = time.time()
    logf = open(ROOT / "out" / f"log_{a.variant}.txt", "a")
    def log(s):
        line = f"[{time.time() - t0:7.0f}s] {s}"
        print(line, flush=True); logf.write(line + "\n"); logf.flush()
    Xg = np.load(BIG / "win_generic.npy", mmap_mode="r")
    Xg = np.asarray(Xg)
    mg = pd.read_parquet(ROOT / "data" / "meta_generic.parquet", columns=["t", "j", "date"] + HEADS)
    Yg = mg[HEADS].to_numpy(np.float32)
    ev = {k: (np.load(BIG / f"win_{k}.npy"), pd.read_parquet(ROOT / "data" / f"meta_{k}.parquet")) for k in ("ev15", "ev10")}
    yr_g = pd.to_datetime(mg.date).dt.year.to_numpy()
    tg = mg.t.to_numpy()
    for seed in map(int, a.seeds.split(",")):
        rows = []
        for Y, Y2 in FOLDS:
            tY = tg[yr_g == Y].min()
            tr_all = np.where((tg <= tY - 63) & np.isfinite(Yg[:, 0]))[0]
            rng = np.random.default_rng(100 + seed + Y)
            if len(tr_all) > a.cap:
                tr_all = np.sort(rng.choice(tr_all, a.cap, replace=False))
            cut = np.quantile(tg[tr_all], 0.85)
            tr, va = tr_all[tg[tr_all] < cut], tr_all[tg[tr_all] >= cut]
            log(f"{a.variant} seed {seed} year {Y}: train {len(tr)} val {len(va)}")
            model, best = train(Xg, Yg, tr, va, a.variant, seed, a.epochs, log=log)
            te = np.where((yr_g >= Y) & (yr_g <= Y2))[0]
            p = predict(model, Xg, te, a.variant)
            rows.append(pd.DataFrame({"set": "generic", "i": te, "year": yr_g[te], **{f"p_{h}": p[:, k] for k, h in enumerate(HEADS)}}))
            for k, (Xe, me) in ev.items():
                ye = pd.to_datetime(me.date).dt.year.to_numpy()
                ie = np.where((ye >= Y) & (ye <= Y2))[0]
                if len(ie):
                    p = predict(model, Xe, ie, a.variant)
                    rows.append(pd.DataFrame({"set": k, "i": ie, "year": ye[ie], **{f"p_{h}": p[:, q] for q, h in enumerate(HEADS)}}))
            if Y == 2024:
                torch.save(model.state_dict(), BIG / f"model_{a.variant}_s{seed}_{Y}.pt")
            gi = rows[-3] if len(rows) >= 3 and rows[-3]["set"].iloc[0] == "generic" else None  # noqa: F841 (repo lint; kept as run)
            log(f"  done year {Y} val {best:.4f}")
        out = pd.concat(rows)
        out.to_parquet(ROOT / "out" / f"preds_{a.variant}_s{seed}.parquet")
        log(f"saved seed {seed}")


if __name__ == "__main__":
    main()
