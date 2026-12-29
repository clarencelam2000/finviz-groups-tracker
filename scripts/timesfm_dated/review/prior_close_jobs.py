"""prior_close_jobs.py — job file for the prior-close fan-skew check (TFM-DATED timing check, 2026-12-29). Ours.
Takes the e_logrs256 entry jobs of prior-day-high leader breaks and early leaders and moves the last context row to the day
before the entry (t-1), so the forecast sees nothing from the fill day. Writes $PRIOR/vm_data.npz (series for those names +
jobs, shuffled) and $PRIOR/jobs_prior.parquet (jid2 -> eid). Then, on Colab:
  colab new --gpu T4 -s tfmp; colab upload -s tfmp $PRIOR/vm_data.npz /content/vm_data.npz
  colab upload -s tfmp scripts/timesfm_dated/run_vm.py /content/run_vm.py
  colab exec -s tfmp --timeout 60 -f <launcher that runs: cd /content && BS=256 nohup python3 run_vm.py m3 &>
  (about 8 minutes on a T4 at ~150 forecasts a second), download /content/out/*.npz to $PRIOR/vm_out, colab stop -s tfmp,
  then PRIORRAW=$PRIOR/vm_out PRIORJOBS=$PRIOR/jobs_prior.parquet python3 -I scripts/timesfm_dated/review/prior_close_skew.py
"""
import os
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out")); PRIOR = Path(os.environ.get("PRIOR", "/tmp/tfmdated/prior")); PRIOR.mkdir(exist_ok=True)
J = pd.read_parquet(OUT / "jobs.parquet").merge(pd.read_parquet(OUT / "events.parquet")[["eid", "setup"]], on="eid")
J = J[(J.kind == "e_logrs256") & (J.setup.str.contains("pdh") | (J.setup == "early"))].copy(); J["t"] = J.t - 1
D = np.load(OUT / "vm_data.npz"); used = np.unique(J.jj); remap = {v: i for i, v in enumerate(used)}; J["jj2"] = J.jj.map(remap)
J = J.sample(frac=1.0, random_state=7).reset_index(drop=True); J["jid2"] = np.arange(len(J))
np.savez_compressed(PRIOR / "vm_data.npz", **{k: D[k][:, used] for k in ["logrs", "logatr", "relvol", "ext50"]},
                    jobs=J[["jid2", "ser", "jj2", "t", "ctx", "h", "model"]].to_numpy(np.int32))
J[["jid2", "eid", "setup", "t"]].to_parquet(PRIOR / "jobs_prior.parquet"); print(len(J))
