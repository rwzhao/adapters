"""Restrict a generated TestSuiteBench task to a slice of its mutants.

CI-only: GitHub-hosted jobs stop after 6 hours, and a task's verifier runs the
suite once per mutant. A slice [start, end) of the task's active mutants (sorted
by id, upstream skip list already applied) is kept; every other mutant is added
to skipped_mutants in tests/task_meta.json. Each slice still runs the 3 reference
trials, so every slice is a complete, independently scored oracle check.
"""

import json
import sys
import urllib.request
from pathlib import Path

root, start, end = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
(task,) = [p for p in root.iterdir() if (p / "tests" / "task_meta.json").is_file()]
meta_path = task / "tests" / "task_meta.json"
meta = json.loads(meta_path.read_text())
hf = meta["hf"]
url = (f"https://huggingface.co/datasets/{hf['mutants_repo']}/resolve/"
       f"{hf['mutants_revision']}/{meta['instance_id']}/mutants.json")
with urllib.request.urlopen(url, timeout=120) as resp:
    ids = sorted(m["id"] for m in json.load(resp)["mutants"])
skipped = set(meta["skipped_mutants"])
active = [i for i in ids if i not in skipped]
keep = set(active[start:None if end in ("", "end") else int(end)])
meta["skipped_mutants"] = sorted(skipped | (set(active) - keep))
meta["n_mutants"] = len(keep)
meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
print(f"mutants [{start}:{end}] of {len(active)} active: keeping {len(keep)}")
