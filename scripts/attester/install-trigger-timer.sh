#!/usr/bin/env bash
set -euo pipefail
imara_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
imara_gh="$(command -v gh)"
imara_units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
python3 - "$imara_root" "$imara_gh" "$imara_units" <<'PY'
from pathlib import Path
import sys
root, gh, units = sys.argv[1:]
def escaped(value):
    if '\n' in value:raise ValueError('newline in unit path')
    return value.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%')
units = Path(units);units.mkdir(parents=True, exist_ok=True)
for name in ['imara-attester-trigger.service', 'imara-attester-trigger.timer']:
    source = Path(root) / 'scripts/systemd' / (name + ('.in' if name.endswith('.service') else ''))
    target = units / name
    target.write_text(source.read_text().replace('@REPO_ROOT@', escaped(root)).replace('@GH_PATH@', escaped(gh)))
    target.chmod(0o644)
    print('Installed ' + str(target))
PY
systemd-analyze --user verify "$imara_units/imara-attester-trigger.service" "$imara_units/imara-attester-trigger.timer"
systemctl --user daemon-reload
printf '%s\n' 'Validated units installed. Enable separately after the skip-aware workflow is pushed.'
