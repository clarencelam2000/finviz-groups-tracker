"""feature_library.py + analyze_feature_split.py (FEATURE-LIBRARY, WINNERS-LOSERS)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_feature_split as s  # noqa: E402
import feature_library as fl  # noqa: E402

N, K, CUT = 420, 12, 380


def bars(n=N):
    rng = np.random.default_rng(1)
    ix = pd.bdate_range("2023-01-02", periods=N)
    C = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(.0008, .02, (N, K + 2)), 0)), index=ix, columns=[*"ABCDEFGHIJKL", "SPY", "QQQ"])
    O = C.shift(1).fillna(C) * (1 + rng.normal(0, .005, C.shape))
    H, L = np.maximum(O, C) * 1.01, np.minimum(O, C) * .99
    V = pd.DataFrame(rng.uniform(1e6, 5e6, C.shape), index=ix, columns=C.columns)
    F = {"open": O, "high": H, "low": L, "close": C, "volume": V}
    F = {k: v.iloc[:n] for k, v in F.items()}
    ix_ = [pd.DataFrame({k: v[t] for k, v in F.items()}) for t in ("SPY", "QQQ")]
    stocks = {k: v[list("ABCDEFGHIJKL")] for k, v in F.items()}
    return fl.context(stocks, *ix_, {"one": list("ABCDEF"), "two": list("GHIJKL")}, {"t1": list("ABCGH"), "t2": list("CDEFI")})


@pytest.fixture(scope="module")
def full():
    return {n: (fam, text, v) for fam, n, text, v in fl.catalog(bars())}


def test_every_feature_has_one_name_and_a_definition(full):
    names = [n for _, n, _, _ in fl.catalog(bars())]
    assert len(names) == len(set(names)) and len(names) > 140
    assert all(len(t) > 5 for _, t, _ in full.values())


def test_no_feature_sees_later_bars(full):
    cut = {n: v for _, n, _, v in fl.catalog(bars(CUT))}
    for n, v in cut.items():
        a, b = (np.asarray(z.iloc[CUT - 1], float) for z in (v, full[n][2]))
        assert np.allclose(a, b, equal_nan=True, rtol=1e-6, atol=1e-6), n


def test_weekly_features_read_finished_weeks_only(full):
    for end in range(CUT, CUT + 5):                     # every weekday as the last bar
        x = bars(end)
        for _, n, _, v in fl.catalog(x, ["weekly"]):
            assert np.allclose(np.asarray(v.iloc[-1], float), np.asarray(full[n][2].iloc[end - 1], float), equal_nan=True), (n, end)
    x, c = bars(), "A"
    v = {n: z[c] for _, n, _, z in fl.catalog(x, ["weekly"])}
    wed = np.nonzero(x.C.index.dayofweek == 2)[0][-3]
    wk = x.V[c].iloc[wed - 7:wed - 2]                   # Monday to Friday of the week before
    assert wk.index[0].dayofweek == 0 and wk.index[-1].dayofweek == 4
    ten = np.mean([x.V[c].iloc[wed - 2 - 5 * k:wed + 3 - 5 * k].mean() for k in range(1, 11)])
    assert v["wtd_vol"].iloc[wed] == pytest.approx(x.V[c].iloc[wed - 2:wed + 1].mean() / ten)
    assert v["wtd_ret"].iloc[wed] == pytest.approx((x.C[c].iloc[wed] / x.C[c].iloc[wed - 3] - 1) * 100)
    assert v["w_vol10"].iloc[wed] == v["w_vol10"].iloc[wed - 3] != v["w_vol10"].iloc[wed - 4]


def test_features_are_not_empty(full):
    last = lambda fam: 100 if fam == "spy pair" else 1      # noqa: E731  a pair is blank by design while SPY hasn't broken a low
    assert [n for n, (fam, _, v) in full.items() if not np.isfinite(np.asarray(v.iloc[-last(fam):], float)).any()] == []


def test_read_uses_the_day_before_except_for_entry_day_facts():
    x = bars()
    v, _ = fl.read(x, "volume", np.array([400]), np.array([2]))
    assert v["price"][0] == pytest.approx(x.C.iloc[399, 2])
    v, _ = fl.read(x, "entry day", np.array([400]), np.array([2]))
    assert v["d_change"][0] == pytest.approx((x.C.iloc[400, 2] - x.C.iloc[399, 2]) / x.A.iloc[399, 2])


def test_price_is_the_one_on_the_screen_before_a_later_split():
    C = pd.DataFrame({"A": [10., 10, 11]}, index=pd.bdate_range("2024-01-01", periods=3))
    f = fl.unsplit(C, {"A": [(C.index[2], 4.0)]})
    assert (C * f).A.tolist() == [40, 40, 11]


def test_since_and_streak():
    on = pd.DataFrame({"a": [False, True, True, False]})
    assert fl.since(on).a.tolist()[1:] == [0, 0, 1] and np.isnan(fl.since(on).a[0])
    assert fl.streak(on).a.tolist() == [0, 1, 2, 0]


def test_sides_cut_inside_each_year_and_split_yes_no():
    year = np.repeat([2020, 2021], 50)
    hi, lo = s.sides(np.r_[np.arange(50.), 1000 + np.arange(50.)], year)
    assert hi[:50].sum() == hi[50:].sum() == 10 and lo[:50].sum() == lo[50:].sum() == 10
    hi, lo = s.sides(np.r_[np.zeros(45), np.ones(5), np.ones(45), np.zeros(5)], year)
    assert hi.sum() == 50 and lo.sum() == 50


def test_split_finds_a_planted_feature_and_not_the_noise():
    rng = np.random.default_rng(0)
    year = np.repeat(np.arange(2018, 2026), 150)
    X = rng.normal(size=(len(year), 30))
    r = rng.normal(size=len(year)) + .5 * X[:, 3]
    HL = [s.sides(X[:, i], year) for i in range(30)]
    g, own, al = s.split_all(r, year, np.stack([h for h, _ in HL]), np.stack([l for _, l in HL]), runs=5000)
    assert g[3] > .8 and al[3] < .01 and (np.delete(al, 3) < .05).sum() <= 1 and (al >= own - 1e-9).all()


def test_auc():
    x = np.array([1., 2, 3, 4])
    assert s.auc(x, x > 2, x <= 2) == 1.0


def test_blind_picks_on_earlier_years_only():
    rng = np.random.default_rng(2)
    year = np.repeat(np.arange(2017, 2022), 400)
    X = rng.normal(size=(len(year), 6))
    r = X[:, 0] + rng.normal(size=len(year))
    names = list("abcdef")
    a, kept, tested = s.blind(X, r, year, names, names, k=1)
    assert a[0][1] == "+a" and a[0][3] > a[0][4]
    r2 = r.copy()
    r2[year == 2021] = 0          # changing the last year can't change what was picked for it
    assert s.blind(X, r2, year, names, names, k=1)[0][-1][1] == a[-1][1]


def test_log_replaces_its_own_rows_and_keeps_other_studies(tmp_path):
    res, lib = tmp_path / "f/results.csv", tmp_path / "lib.md"
    lib.write_text("top\n<!-- table:start -->old<!-- table:end -->\nbottom\n")
    row = {"study": "A", "trades": "off", "exit": "eng_no2c", "family": "volume", "feature": "price", "n": 9, "gap": .5, "luck_own": .01}
    meta = pd.DataFrame([("volume", "price", "Share price"), ("volume", "new", "Untested")], columns=["family", "name", "text"])
    s.log(pd.DataFrame([row]), meta, res, lib)
    s.log(pd.DataFrame([{**row, "study": "B", "gap": -.2, "luck_own": .5}]), meta, res, lib)
    s.log(pd.DataFrame([{**row, "study": "B", "gap": -.3, "luck_own": .5}]), meta, res, lib)
    assert pd.read_csv(res).gap.tolist() == [.5, -.3]
    t = lib.read_text()
    assert "old" not in t and "bottom" in t and "+0.50 (1.0%) | no |" in t and "not tested" in t


def test_library_page_lists_every_feature(full):
    page = (Path(__file__).resolve().parent.parent / "knowledge/feature-library.md").read_text()
    assert [n for n in full if f"`{n}`" not in page] == [], "rerun analyze_feature_split.py report --log, or add the row by hand as `not tested`"


def test_heaviest_day_is_found_after_an_older_record_leaves_the_window():
    V = pd.DataFrame({"A": [9.0, 1, 5, 2, 1, 1]})
    up = pd.DataFrame({"A": [1.0, 0, 0, 1, 1, 1]})
    got = fl.at_heaviest(up, V, n=3, least=2)["A"].tolist()
    assert np.isnan(got[0]) and got[1:] == [1, 1, 0, 0, 1]     # windows: 9 | 9 | 5 | 5 | 2
