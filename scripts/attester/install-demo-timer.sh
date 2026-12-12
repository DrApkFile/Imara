#!/usr/bin/env bash
# Install units only. Starting the service/enabling the timer is a separate command.
set -euo pipefail
imara_repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
imara_unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
python3 - "$imara_repo" "$imara_unit_dir" <<'PY'
from pathlib import Path
import os
import sys
root, units = map(Path, sys.argv[1:])
units.mkdir(parents=True, exist_ok=True)
escaped = str(root).replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%')
if '\n' in escaped:
    raise SystemExit('Repository path must not contain a newline')
for name in ['imara-demo-refresh.service', 'imara-demo-refresh.timer']:
    source = root / 'scripts/systemd' / (name + ('.in' if name.endswith('.service') else ''))
    destination = units / name
    destination.write_text(source.read_text().replace('@REPO_ROOT@', escaped))
    os.chmod(destination, 0o644)
    print('Installed ' + str(destination))
PY
systemd-analyze --user verify "$imara_unit_dir/imara-demo-refresh.service" "$imara_unit_dir/imara-demo-refresh.timer"
systemctl --user daemon-reload
printf '%s\n' 'Units installed; neither service nor timer was started.'
printf '%s\n' 'Starting refresh costs at most 0.035 Onyx GNOT; timer cap 2.52 GNOT/day.'
