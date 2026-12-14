"""AI-MODEL-AUDIT: send every TASK_SPECS prompt for the latest data to each model given
on the command line (paid Vertex calls, ~$0.02-0.09 per model) and save text, usage,
latency and figure checks to exports/ai_bakeoff_<model>.json. Usage:
  python scripts/dev/ai_model_bakeoff.py gemini-3.8-flash gemini-4-hydrogen
"""
import sys, os, json, time
sys.path.insert(0, "" + str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "")
import generate_ai as g, ai_brief, ai_cost
from google import genai
client = genai.Client(vertexai=True, api_key=os.environ["GOOGLE_API_KEY"])
models = sys.argv[1:]
snaps = {gt: g.load_latest_snapshot(gt) for gt in ("sector","industry")}
deltas = {gt: g.load_latest_delta(gt) for gt in ("sector","industry")}
date = g._snap_date(snaps["industry"])
g._INTER_CALL_DELAY = 1
out = {"date": date, "runs": {}}
for m in models:
    g.GEMINI_MODEL = m; g._api_call_count = 0
    res = {}
    for spec in g.TASK_SPECS:
        for gt in spec["group_types"]:
            ib = g._build_input_blocks(spec, gt, snaps[gt], deltas[gt])
            p = g._build_prompt(spec, gt, snaps[gt], deltas[gt], date)
            try:
                r = g._call_api(client, p, generation_config=spec.get("generation_config"), max_retries=1)
                fc = ai_brief.figure_check(r.text, p)
                bp = ai_brief.brief_problems(r.text, ib) if spec.get("check") else None
                res[f"{gt}.{spec['name']}"] = dict(text=r.text, usage=r.usage, latency=round(r.latency,1), figure_check=fc, brief_problems=bp)
            except Exception as e:
                res[f"{gt}.{spec['name']}"] = dict(error=str(e)[:300])
            print(m, gt, spec["name"], "ok" if "text" in res[f"{gt}.{spec['name']}"] else res[f"{gt}.{spec['name']}"]["error"][:120], flush=True)
    out["runs"][m] = res
    json.dump(out, open(f"exports/ai_bakeoff_{m}.json","w"), indent=1, default=str)
