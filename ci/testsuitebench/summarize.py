"""Aggregate per-job results into a Markdown summary and results/summary.json."""

import json
import sys
from collections import defaultdict
from pathlib import Path

results, matrix = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
got = {}
for f in results.glob("*/ci_result.json"):
    r = json.loads(f.read_text())
    got[(r["agent"], r["task"], r["shard"])] = r

by_task = defaultdict(list)
for m in matrix:
    by_task[(m["agent"], m["task"])].append(got.get((m["agent"], m["task"], m["shard"])))

rows, summary = [], {"oracle": {}, "nop": {}}
for (agent, task), shards in sorted(by_task.items()):
    missing = sum(s is None or not s.get("reward") for s in shards)
    if missing:
        status, killed, total, validity = "error", None, None, None
    else:
        killed = sum(s["details"].get("n_mutants_killed", 0) if s["details"] else 0 for s in shards)
        total = sum(s["details"].get("n_mutants", 0) if s["details"] else 0 for s in shards)
        validity = min(s["reward"]["validity_rate"] for s in shards)
        rewards = [s["reward"]["reward"] for s in shards]
        if agent == "oracle":
            status = "pass" if all(r == 1.0 for r in rewards) and validity == 1.0 else "fail"
        else:
            status = "pass" if all(r == 0.0 for r in rewards) else "fail"
    summary.setdefault(agent, {})[task] = {"status": status, "killed": killed, "n_mutants": total,
                                          "min_validity_rate": validity, "shards": len(shards),
                                          "shards_missing": missing}
    rows.append(f"| {agent} | {task} | {status} | {killed}/{total} | {validity} | {len(shards)} | {missing} |")

for agent, tasks in summary.items():
    if tasks:
        n_pass = sum(t["status"] == "pass" for t in tasks.values())
        print(f"**{agent}: {n_pass}/{len(tasks)} tasks pass**\n")
print("| agent | task | status | killed | min validity | shards | shards missing |")
print("|---|---|---|---|---|---|---|")
print("\n".join(rows))
(results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
