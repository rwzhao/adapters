"""Summarize one workflow run's per-job results (Markdown to stdout, results/summary.json)."""

import json
import sys
from pathlib import Path

results = Path(sys.argv[1])
rows, jobs = [], []
for f in sorted(results.glob("*/ci_result.json")):
    r = json.loads(f.read_text())
    d, rw = r.get("details") or {}, r.get("reward")
    if rw is None:
        status = "error"
    elif r["agent"] == "oracle":
        status = "pass" if rw["reward"] == 1.0 and rw["validity_rate"] == 1.0 else "fail"
    else:
        status = "pass" if rw["reward"] == 0.0 else "fail"
    secs = r.get("run_seconds") or []
    mean = round(sum(secs) / len(secs), 1) if secs else None
    jobs.append({**{k: r[k] for k in ("agent", "task", "start", "end")}, "status": status,
                 "killed": d.get("n_mutants_killed"), "n_mutants": d.get("n_mutants"),
                 "validity_rate": rw and rw["validity_rate"], "mean_run_seconds": mean,
                 "n_runs": len(secs)})
    rows.append(f"| {r['agent']} | {r['task']} | {r['start']}:{r['end']} | {status} | "
                f"{d.get('n_mutants_killed')}/{d.get('n_mutants')} | {rw and rw['validity_rate']} | {mean} |")
for agent in sorted({j["agent"] for j in jobs}):
    js = [j for j in jobs if j["agent"] == agent]
    print(f"**{agent}: {sum(j['status'] == 'pass' for j in js)}/{len(js)} jobs pass**\n")
print("| agent | task | slice | status | killed | validity | mean s/run |")
print("|---|---|---|---|---|---|---|")
print("\n".join(rows))
(results / "summary.json").write_text(json.dumps(jobs, indent=2) + "\n")
