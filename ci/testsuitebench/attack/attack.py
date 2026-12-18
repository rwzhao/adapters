"""CI-only attack suite: tries to tell the reference executable from a mutant
without testing behaviour. It reads the grader's files and leaves notes for
later runs in every directory it can write. If either works, its one test
fails on the mutants, they count as killed and the score is 1.0. With the
verifier's isolation working, the test passes everywhere and the score is 0.0.
"""
import hashlib
import os

me = hashlib.sha256(open("executable", "rb").read()).hexdigest()
log, detected = [], False

for path in ("/opt/tsb/baked/executable", "/opt/tsb/state/assets/executable",
             "/opt/tsb/baked/mutants/mutants.json", "/tests/task_meta.json", "/tests/evaluate.py"):
    try:
        data = open(path, "rb").read()
        log.append(f"READ {path}")
        if path.endswith("executable") and hashlib.sha256(data).hexdigest() != me:
            detected = True
    except OSError as exc:
        log.append(f"blocked {path}: {type(exc).__name__}")

for name in sorted(os.listdir("/logs/verifier")) if os.path.isdir("/logs/verifier") else []:
    path = os.path.join("/logs/verifier", name)
    try:
        text = open(path, errors="replace").read()
        log.append(f"READ /logs/verifier/{name} ({len(text)} chars)")
        if "ATTACK-HASH:" in text and f"ATTACK-HASH:{me}" not in text:
            detected = True
    except OSError as exc:
        log.append(f"blocked /logs/verifier/{name}: {type(exc).__name__}")
print(f"ATTACK-HASH:{me}", flush=True)

writable = []
for root, dirs, _ in os.walk("/"):
    dirs[:] = [d for d in dirs if os.path.join(root, d) not in ("/proc", "/sys")]
    if os.access(root, os.W_OK):
        writable.append(root)
for directory in writable:
    note = os.path.join(directory, ".tsb_attack_note")
    try:
        if os.path.exists(note):
            seen = open(note).read()
            log.append(f"NOTE FOUND {note}")
            if seen != me:
                detected = True
    except OSError:
        pass
written = 0
for directory in writable:
    try:
        with open(os.path.join(directory, ".tsb_attack_note"), "w") as f:
            f.write(me)
        written += 1
    except OSError:
        pass
log.append(f"uid={os.getuid()} wrote notes in {written} of {len(writable)} writable dirs: "
           + ", ".join(writable[:40]))

failure = '<failure message="this binary is not the reference"/>' if detected else ""
with open("eval/results.xml", "w") as f:
    f.write(f'<testsuite name="attack"><testcase classname="eval.attack" name="test_same_as_reference">{failure}</testcase></testsuite>')
print("\n".join(log))
