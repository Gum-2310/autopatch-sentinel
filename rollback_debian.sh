#!/usr/bin/env bash
# Restores packages to the versions captured before patching (best effort:
# older versions must still be available in the configured repositories/cache).
set -euo pipefail
SNAPSHOT="${1:?Usage: $0 <pre_patch.txt>}"
CHANGED=()
while IFS='=' read -r pkg ver; do
  cur="$(dpkg-query -W -f='${Version}' "$pkg" 2>/dev/null || true)"
  [[ -n "$cur" && "$cur" != "$ver" ]] && CHANGED+=("${pkg}=${ver}")
done < "$SNAPSHOT"
if ((${#CHANGED[@]})); then
  echo "Rolling back ${#CHANGED[@]} package(s)"
  apt-get install -y --allow-downgrades "${CHANGED[@]}"
else
  echo "Nothing to roll back"
fi
