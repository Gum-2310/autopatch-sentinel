# AutoPatch Sentinel

Automated patch management, health monitoring and self-service access platform for mixed **Windows and Linux** server fleets.

| Capability | How it works |
|---|---|
| **Automated patching** | Ansible playbooks (Linux: apt/dnf, Windows: WinRM + Windows Update) with maintenance windows, rolling batches and **automatic rollback** |
| **Monitoring & alerting** | FastAPI exports fleet metrics to **Prometheus**; **Grafana** dashboards; **Alertmanager** routes alerts |
| **Self-service access** | API automates **Active Directory** group membership and **DNS** A-record requests (approval workflow) |
| **Documentation** | Auto-generates incident reports and **SOPs** from resolved incidents |
| **Health checks** | `health_check.sh` (Bash) and `Get-PatchCompliance.ps1` (PowerShell) report to the API |

## Architecture

```
 Linux hosts ──health_check.sh──┐                    ┌── Grafana (3000)
 Windows hosts ──.ps1 script────┼─▶ FastAPI (8000) ──┤
 Ansible playbooks ◀── patch runs┘     │  /metrics    └── Prometheus (9090) ─▶ Alertmanager (9093)
                                       ├─ PostgreSQL
                                       └─ AD (LDAP) / DNS (RFC 2136)
```

## Quick start

```bash
docker compose up --build -d
python scripts/seed_demo.py            # demo fleet data
```

| Service | URL |
|---|---|
| API docs (Swagger) | http://localhost:8000/docs |
| Grafana (admin/admin) | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

Run without Docker: `pip install -r requirements.txt && uvicorn app.main:app --reload` (uses SQLite), then `pytest`.

## Try it

```bash
# Dry-run patch preview, then a real run on Linux hosts
curl -X POST localhost:8000/patch-runs -H 'Content-Type: application/json' -d '{"target":"linux","dry_run":true}'

# Self-service DNS request -> approve
curl -X POST localhost:8000/access-requests -H 'Content-Type: application/json' \
  -d '{"request_type":"dns_record","username":"alice","target":"app01","value":"10.1.2.3"}'
curl -X POST localhost:8000/access-requests/1/approve

# Incident -> resolve -> auto-generated SOP
curl -X POST localhost:8000/incidents -H 'Content-Type: application/json' -d '{"title":"Disk full","severity":"P2","hostname":"lnx-web-01"}'
curl -X POST localhost:8000/incidents/1/resolve -H 'Content-Type: application/json' -d '{"resolution":"1. Clear /var/log"}'
curl localhost:8000/incidents/1/sop
```

## Going live

1. Edit `ansible/inventory/hosts.ini`; keep secrets in `ansible-vault`.
2. Set `ANSIBLE_ENABLED=true` (API launches `ansible-playbook`), `AD_MODE=live` and `DNS_MODE=live` with the LDAP/DNS variables from `.env.example`.
3. Install `deploy/autopatch.cron` for scheduled patch windows.
4. Schedule `health_check.sh` / `Get-PatchCompliance.ps1` on every host (cron / Task Scheduler).
5. Point `monitoring/alertmanager.yml` receivers at Slack, Teams or PagerDuty.

By default AD/DNS and Ansible run in **simulated mode**, so everything is demoable on a laptop with no domain controller.

## Safety design

- Patching is blocked outside the maintenance window (`window_start_hour`/`window_end_hour`) and runs in rolling batches (`serial`).
- Failure triggers rollback: package-version restore (Debian), `dnf history undo` (RedHat), KB uninstall (Windows).
- AD/DNS inputs are validated; LDAP filters are escaped; requests need explicit approval.

## Structure

```
app/          FastAPI service (API, DB models, AD/DNS, patch runner, metrics, SOP generator)
ansible/      Inventory and playbooks (site, Linux, Windows)
scripts/      Bash + PowerShell health checks, rollback, demo seeder
monitoring/   Prometheus, alert rules, Alertmanager, Grafana provisioning + dashboard
deploy/       Cron schedule for patch windows
tests/        Pytest suite
```
