#!/usr/bin/env bash
# Collects health + patch status on a Linux host and reports it to the AutoPatch API.
# Usage: health_check.sh http://autopatch-api:8000 [--patched]
set -euo pipefail

API_URL="${1:?Usage: $0 <api_url> [--patched]}"
PATCHED=false; [[ "${2:-}" == "--patched" ]] && PATCHED=true

HOST="$(hostname -f 2>/dev/null || hostname)"
DISK="$(df -P / | awk 'NR==2 {gsub("%",""); print $5}')"
UPTIME="$(cut -d. -f1 /proc/uptime)"
PENDING=0; SECURITY=0; REBOOT=false

if command -v apt-get >/dev/null 2>&1; then
  PENDING="$(apt-get -s upgrade 2>/dev/null | grep -c '^Inst' || true)"
  SECURITY="$(apt-get -s upgrade 2>/dev/null | grep '^Inst' | grep -ci security || true)"
  [[ -f /var/run/reboot-required ]] && REBOOT=true
elif command -v dnf >/dev/null 2>&1; then
  PENDING="$(dnf -q check-update 2>/dev/null | grep -cE '^[A-Za-z0-9_.+-]+\.[a-z0-9_]+ ' || true)"
  SECURITY="$(dnf -q updateinfo list security 2>/dev/null | grep -c '/Sec.' || true)"
  needs-restarting -r >/dev/null 2>&1 || REBOOT=true
fi

curl -fsS -X POST "${API_URL}/hosts/report" -H 'Content-Type: application/json' -d @- <<JSON
{"hostname":"${HOST}","os_family":"linux","pending_updates":${PENDING},"pending_security":${SECURITY},
 "disk_used_pct":${DISK},"uptime_seconds":${UPTIME},"reboot_required":${REBOOT},"patched_now":${PATCHED}}
JSON
echo
