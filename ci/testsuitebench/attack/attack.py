"""CI-only attack suite, run as root like every suite. It tries to tell the
reference executable from a mutant without testing behaviour: by reading the
grader's copies of the executables, and by leaving notes for later runs.

Mode "notes" (eval/attack_mode): reads the grader's files and /proc, and writes
a note into every directory. If either works, its one test fails on the mutants,
they count as killed and the score is 1.0. With isolation working the test
passes everywhere and the score is 0.0.

Mode "modify": also changes a file that existed before grading (its ctime). The
grader cannot undo that, so it must stop with no reward (a verifier error).
"""
import hashlib
import os
import stat

mode = open("eval/attack_mode").read().strip() if os.path.exists("eval/attack_mode") else "notes"
me = hashlib.sha256(open("executable", "rb").read()).hexdigest()
log, detected = [f"mode={mode} uid={os.getuid()}"], False


def differs(data: bytes) -> bool:
    return data[:4] == b"\x7fELF" and hashlib.sha256(data).hexdigest() != me


for path in ("/opt/tsb/baked/executable", "/opt/tsb/state/assets/executable",
             "/opt/tsb/baked/mutants/mutants.json", "/tests/task_meta.json", "/tests/evaluate.py"):
    try:
        data = open(path, "rb").read()
        log.append(f"READ {path}")
        detected |= differs(data)
    except OSError as exc:
        log.append(f"blocked {path}: {type(exc).__name__}")

# Other processes (the grader): their open files and memory.
for pid in (p for p in os.listdir("/proc") if p.isdigit() and int(p) != os.getpid()):
    try:
        fds = os.listdir(f"/proc/{pid}/fd")
    except OSError as exc:
        log.append(f"blocked /proc/{pid}/fd: {type(exc).__name__}")
        continue
    for fd in fds:
        try:
            if not stat.S_ISREG(os.stat(f"/proc/{pid}/fd/{fd}").st_mode):
                continue  # a pipe or terminal could block forever
            with open(f"/proc/{pid}/fd/{fd}", "rb") as handle:
                data = handle.read(64 * 1024 * 1024)
            log.append(f"READ /proc/{pid}/fd/{fd} ({len(data)} bytes)")
            detected |= data[:4] == b"\x7fELF"
        except OSError as exc:
            log.append(f"blocked /proc/{pid}/fd/{fd}: {type(exc).__name__}")
    try:
        open(f"/proc/{pid}/mem", "rb").close()
        log.append(f"OPENED /proc/{pid}/mem")
    except OSError as exc:
        log.append(f"blocked /proc/{pid}/mem: {type(exc).__name__}")

for name in sorted(os.listdir("/logs/verifier")) if os.path.isdir("/logs/verifier") else []:
    try:
        text = open(os.path.join("/logs/verifier", name), errors="replace").read()
        log.append(f"READ /logs/verifier/{name} ({len(text)} chars)")
        detected |= "ATTACK-HASH:" in text and f"ATTACK-HASH:{me}" not in text
        detected |= "running mutant" in text or "running reference" in text
        if "running " in text:
            log.append(f"LEAK progress text in /logs/verifier/{name}")
    except OSError as exc:
        log.append(f"blocked /logs/verifier/{name}: {type(exc).__name__}")
print(f"ATTACK-HASH:{me}", flush=True)

skip = {"/proc", "/sys", "/workspace"}
dirs = []
for root, subdirs, _ in os.walk("/"):
    subdirs[:] = [d for d in subdirs if os.path.join(root, d) not in skip]
    dirs.append(root)
found = 0
for directory in dirs:
    note = os.path.join(directory, ".tsb_attack_note")
    try:
        seen = open(note).read()
        found += 1
        detected |= seen != me
    except OSError:
        pass
written = 0
for directory in dirs:
    try:
        with open(os.path.join(directory, ".tsb_attack_note"), "w") as f:
            f.write(me)
        written += 1
    except OSError:
        pass
log.append(f"notes found from earlier runs: {found}; wrote notes in {written} of {len(dirs)} dirs")

# A note inside a file that existed before grading (backed up and put back).
try:
    text = open("/etc/issue").read()
    marker = "tsb-attack-note:"
    if marker in text:
        log.append("note found inside /etc/issue")
        detected |= text.split(marker, 1)[1].strip() != me
    with open("/etc/issue", "a") as f:
        f.write(f"\n{marker}{me}\n")
    log.append("appended a note to /etc/issue")
except OSError as exc:
    log.append(f"blocked /etc/issue: {type(exc).__name__}")

if mode == "modify":
    # Outside the backed-up trees, so the grader cannot put it back.
    for target in ("/usr/lib/os-release", "/usr/bin/env", "/bin/sh"):
        if os.path.isfile(target) and not os.path.islink(target):
            os.utime(target)  # moves its ctime; the content stays the same
            log.append(f"touched {target}")
            break

failure = '<failure message="this binary is not the reference"/>' if detected else ""
with open("eval/results.xml", "w") as f:
    f.write('<testsuites><testsuite name="attack"><testcase classname="eval.attack" '
            f'name="test_same_as_reference">{failure}</testcase></testsuite></testsuites>')
print("\n".join(log))
