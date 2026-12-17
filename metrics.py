from prometheus_client import CollectorRegistry, Counter, Gauge, generate_latest

from . import config
from .db import SessionLocal
from .models import Host, PatchRun

registry = CollectorRegistry()
PENDING = Gauge("autopatch_pending_updates", "Pending updates per host", ["host", "os"], registry=registry)
SECURITY = Gauge("autopatch_pending_security_updates", "Pending security updates per host", ["host", "os"], registry=registry)
DISK = Gauge("autopatch_disk_used_percent", "Root disk usage percent", ["host", "os"], registry=registry)
UPTIME = Gauge("autopatch_host_uptime_seconds", "Host uptime", ["host", "os"], registry=registry)
LAST_SEEN = Gauge("autopatch_host_last_seen_timestamp", "Last report time (unix)", ["host", "os"], registry=registry)
REBOOT = Gauge("autopatch_reboot_required", "1 if reboot pending", ["host", "os"], registry=registry)
COMPLIANCE = Gauge("autopatch_patch_compliance_ratio", "Share of hosts with no pending security updates", registry=registry)
TARGET = Gauge("autopatch_patch_compliance_target", "Compliance target", registry=registry)
RUNS = Gauge("autopatch_patch_runs", "Patch runs by status", ["status"], registry=registry)


def render() -> bytes:
    db = SessionLocal()
    try:
        for g in (PENDING, SECURITY, DISK, UPTIME, LAST_SEEN, REBOOT, RUNS):
            g.clear()
        hosts = db.query(Host).all()
        for h in hosts:
            lbl = dict(host=h.hostname, os=h.os_family)
            PENDING.labels(**lbl).set(h.pending_updates or 0)
            SECURITY.labels(**lbl).set(h.pending_security or 0)
            DISK.labels(**lbl).set(h.disk_used_pct or 0)
            UPTIME.labels(**lbl).set(h.uptime_seconds or 0)
            REBOOT.labels(**lbl).set(1 if h.reboot_required else 0)
            if h.last_seen:
                LAST_SEEN.labels(**lbl).set(h.last_seen.timestamp())
        COMPLIANCE.set(sum(h.compliant for h in hosts) / len(hosts) if hosts else 1.0)
        TARGET.set(config.COMPLIANCE_TARGET)
        for status in ("queued", "running", "success", "failed", "rolled_back"):
            RUNS.labels(status=status).set(db.query(PatchRun).filter(PatchRun.status == status).count())
        return generate_latest(registry)
    finally:
        db.close()
