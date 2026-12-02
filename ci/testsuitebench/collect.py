"""Copy one job's verifier outputs into out/ and write result.json for the summary."""

import json
import re
import shutil
import sys
from pathlib import Path

jobs, out, agent, task, start, end = Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:7]
out.mkdir(parents=True, exist_ok=True)
result = {"agent": agent, "task": task, "start": start, "end": end,
          "reward": None, "details": None, "harbor_exception": None, "run_seconds": []}
trials = sorted(p for p in jobs.glob("*/*") if p.is_dir()) if jobs.is_dir() else []
for trial in trials:
    for name in ("verifier",):
        if (trial / name).is_dir():
            shutil.copytree(trial / name, out / name, dirs_exist_ok=True)
    for name in ("result.json", "trial.log", "exception.txt"):
        if (trial / name).is_file():
            shutil.copy(trial / name, out / name)
for job_file in jobs.glob("*/result.json") if jobs.is_dir() else []:
    shutil.copy(job_file, out / "job_result.json")
if (out / "verifier" / "reward.json").is_file():
    result["reward"] = json.loads((out / "verifier" / "reward.json").read_text())
eval_json = out / "verifier" / "testsuitebench_eval.json"
if eval_json.is_file():
    d = json.loads(eval_json.read_text())
    result["details"] = {k: v for k, v in d.items() if not isinstance(v, (list, dict))}
stdout = out / "verifier" / "test-stdout.txt"
if stdout.is_file():
    result["run_seconds"] = [float(x) for x in re.findall(r"passed \(([\d.]+)s\)", stdout.read_text())]
if (out / "exception.txt").is_file():
    result["harbor_exception"] = (out / "exception.txt").read_text()[-2000:]
(out / "ci_result.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
