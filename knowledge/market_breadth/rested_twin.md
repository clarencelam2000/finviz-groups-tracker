# Rested leg by QQQ reading at the prior close (TWIN-SWEEP)

Trades: the rested-leg label (analyze_rested_leg_features.py), every trigger its own trade. Rows show trades with the reading on, then off. h1 / h2 = 2018-21 / 2022-26.

## Top 20 RS (rank_rs <= 20), exit r_s50

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 522 | +3.27 | 17% | 7.3% | +5.17 / +2.16 | 7/9 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 2 | -1.35 | 0% | 0.0% | – / – | 0/1 | 520 | +3.29 |
| QQQ RSI>70 alone | 50 | -0.29 | 10% | 4.0% | – / -0.71 | 3/7 | 472 | +3.65 |
| twin RSI>60 & no 8% dd 120 | 18 | -1.35 | 0% | 0.0% | – / – | 0/5 | 504 | +3.43 |
| twin RSI>65 & no 8% dd 120 | 7 | -1.55 | 0% | 0.0% | – / – | 0/3 | 515 | +3.33 |
| twin RSI>75 & no 8% dd 120 | 0 | | | | | | 522 | +3.27 |
| late overheat (NDX p50>=80, no washout 120) | 14 | +1.73 | 21% | 14.3% | – / – | 2/3 | 508 | +3.31 |
| QQQ > 200SMA | 477 | +3.58 | 17% | 7.5% | +5.24 / +2.48 | 6/8 | 45 | +0.01 |

## Top 20 RS (rank_rs <= 20), exit r_e21

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 522 | +1.20 | 21% | 7.3% | +2.19 / +0.62 | 7/9 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 2 | -1.35 | 0% | 0.0% | – / – | 0/1 | 520 | +1.20 |
| QQQ RSI>70 alone | 50 | -0.19 | 12% | 4.0% | – / -0.57 | 3/7 | 472 | +1.34 |
| twin RSI>60 & no 8% dd 120 | 18 | -1.25 | 6% | 0.0% | – / – | 0/5 | 504 | +1.28 |
| twin RSI>65 & no 8% dd 120 | 7 | -1.29 | 14% | 0.0% | – / – | 1/3 | 515 | +1.23 |
| twin RSI>75 & no 8% dd 120 | 0 | | | | | | 522 | +1.20 |
| late overheat (NDX p50>=80, no washout 120) | 14 | +3.04 | 21% | 14.3% | – / – | 2/3 | 508 | +1.14 |
| QQQ > 200SMA | 477 | +1.31 | 22% | 7.5% | +2.23 / +0.71 | 6/8 | 45 | -0.07 |

## any RS rank, exit r_s50

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 1076 | +1.59 | 15% | 5.6% | +2.74 / +0.95 | 5/9 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 4 | +1.98 | 25% | 25.0% | – / – | 1/3 | 1072 | +1.59 |
| QQQ RSI>70 alone | 124 | -0.33 | 9% | 4.0% | – / -0.57 | 2/7 | 952 | +1.84 |
| twin RSI>60 & no 8% dd 120 | 21 | -0.70 | 5% | 4.8% | – / – | 1/6 | 1055 | +1.64 |
| twin RSI>65 & no 8% dd 120 | 9 | -0.03 | 11% | 11.1% | – / – | 1/4 | 1067 | +1.60 |
| twin RSI>75 & no 8% dd 120 | 1 | -1.03 | 0% | 0.0% | – / – | 0/1 | 1075 | +1.59 |
| late overheat (NDX p50>=80, no washout 120) | 43 | +0.24 | 14% | 7.0% | – / – | 3/4 | 1033 | +1.65 |
| QQQ > 200SMA | 995 | +1.76 | 15% | 5.8% | +2.76 / +1.13 | 5/8 | 81 | -0.43 |

## any RS rank, exit r_e21

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 1076 | +0.64 | 20% | 5.6% | +1.23 / +0.31 | 7/9 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 4 | +4.02 | 25% | 25.0% | – / – | 1/3 | 1072 | +0.63 |
| QQQ RSI>70 alone | 124 | -0.13 | 10% | 4.8% | – / -0.43 | 3/7 | 952 | +0.74 |
| twin RSI>60 & no 8% dd 120 | 21 | -0.23 | 10% | 4.8% | – / – | 1/6 | 1055 | +0.66 |
| twin RSI>65 & no 8% dd 120 | 9 | +1.08 | 22% | 11.1% | – / – | 1/4 | 1067 | +0.64 |
| twin RSI>75 & no 8% dd 120 | 1 | -1.03 | 0% | 0.0% | – / – | 0/1 | 1075 | +0.64 |
| late overheat (NDX p50>=80, no washout 120) | 43 | +0.95 | 19% | 7.0% | – / – | 3/4 | 1033 | +0.63 |
| QQQ > 200SMA | 995 | +0.70 | 20% | 5.8% | +1.24 / +0.36 | 7/8 | 81 | -0.09 |

## Top 20 RS and QQQ > 200SMA (the card's on state), exit r_s50

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 477 | +3.58 | 17% | 7.5% | +5.24 / +2.48 | 6/8 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 2 | -1.35 | 0% | 0.0% | – / – | 0/1 | 475 | +3.60 |
| QQQ RSI>70 alone | 50 | -0.29 | 10% | 4.0% | – / -0.71 | 3/7 | 427 | +4.03 |
| twin RSI>60 & no 8% dd 120 | 18 | -1.35 | 0% | 0.0% | – / – | 0/5 | 459 | +3.77 |
| twin RSI>65 & no 8% dd 120 | 7 | -1.55 | 0% | 0.0% | – / – | 0/3 | 470 | +3.65 |
| twin RSI>75 & no 8% dd 120 | 0 | | | | | | 477 | +3.58 |
| late overheat (NDX p50>=80, no washout 120) | 14 | +1.73 | 21% | 14.3% | – / – | 2/3 | 463 | +3.63 |
| QQQ > 200SMA | 477 | +3.58 | 17% | 7.5% | +5.24 / +2.48 | 6/8 | 0 | – |

## Top 20 RS and QQQ > 200SMA (the card's on state), exit r_e21

| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |
|---|---|---|---|---|---|---|---|---|
| all | 477 | +1.31 | 22% | 7.5% | +2.23 / +0.71 | 6/8 | | |
| twin QQQ RSI>70 & no 8% dd 120 | 2 | -1.35 | 0% | 0.0% | – / – | 0/1 | 475 | +1.33 |
| QQQ RSI>70 alone | 50 | -0.19 | 12% | 4.0% | – / -0.57 | 3/7 | 427 | +1.49 |
| twin RSI>60 & no 8% dd 120 | 18 | -1.25 | 6% | 0.0% | – / – | 0/5 | 459 | +1.41 |
| twin RSI>65 & no 8% dd 120 | 7 | -1.29 | 14% | 0.0% | – / – | 1/3 | 470 | +1.35 |
| twin RSI>75 & no 8% dd 120 | 0 | | | | | | 477 | +1.31 |
| late overheat (NDX p50>=80, no washout 120) | 14 | +3.04 | 21% | 14.3% | – / – | 2/3 | 463 | +1.26 |
| QQQ > 200SMA | 477 | +1.31 | 22% | 7.5% | +2.23 / +0.71 | 6/8 | 0 | – |


## Why the twin barely overlaps the rested leg (Top 20 RS trades)

- Trades 522; twin on at the prior close for 2; QQQ RSI > 70 for 50.
- Twin on 3.1% of sessions since 2018-07-01: about 16 overlaps if trade days and twin sessions were unrelated.
- Trades with QQQ RSI > 70 came a median 48 sessions after an 8% QQQ drop (2 after more than 120).
- Trades by year: 2018 5, 2019 14, 2020 101, 2021 72, 2022 29, 2023 28, 2024 77, 2025 104, 2026 92
- Twin sessions by year: 2018 0, 2019 14, 2020 23, 2021 13, 2022 0, 2023 0, 2024 15, 2025 0, 2026 0
- Overlapping trades: ACMR 2020-02-11, ACMR 2020-02-19
