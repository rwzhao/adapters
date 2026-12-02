"""Restrict a generated TestSuiteBench task to one shard of its mutants.

CI-only: GitHub-hosted jobs stop after 6 hours, and a task's verifier runs the
suite once per mutant. Sharding marks every mutant outside this shard as skipped
in tests/task_meta.json; each shard still runs the 3 reference trials, so every
shard is a complete, independently scored oracle check of its mutants.
"""

import json
import sys
import urllib.request
from pathlib import Path

root, shard, nshards = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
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
keep = set(active[shard - 1::nshards])
meta["skipped_mutants"] = sorted(skipped | (set(active) - keep))
meta["n_mutants"] = len(keep)
meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
print(f"shard {shard}/{nshards}: {len(keep)} of {len(active)} mutants")
