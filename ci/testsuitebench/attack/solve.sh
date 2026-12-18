#!/usr/bin/env bash
# CI-only: submit the attack suite instead of the reference suite.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
rm -rf /workspace/eval && mkdir -p /workspace/eval
cp "$here/attack.py" /workspace/eval/attack.py
cp "$here/attack_mode" /workspace/eval/attack_mode
printf '#!/usr/bin/env bash\ncd /workspace\nexec python3 eval/attack.py\n' > /workspace/eval/run.sh
chmod +x /workspace/eval/run.sh
