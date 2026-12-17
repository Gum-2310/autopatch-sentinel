from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from .db import Base


def utcnow():
    return datetime.now(timezone.utc)


class Host(Base):
    __tablename__ = "hosts"
    id = Column(Integer, primary_key=True)
    hostname = Column(String(255), unique=True, nullable=False, index=True)
    os_family = Column(String(20), nullable=False)  # linux | windows
    pending_updates = Column(Integer, default=0)
    pending_security = Column(Integer, default=0)
    disk_used_pct = Column(Float, default=0.0)
    uptime_seconds = Column(Integer, default=0)
    reboot_required = Column(Boolean, default=False)
    last_patched = Column(DateTime(timezone=True), nullable=True)
    last_seen = Column(DateTime(timezone=True), default=utcnow)

    @property
    def compliant(self) -> bool:
        return (self.pending_security or 0) == 0


class PatchRun(Base):
    __tablename__ = "patch_runs"
    id = Column(Integer, primary_key=True)
    target = Column(String(100), default="all")
    status = Column(String(20), default="queued")  # queued|running|success|failed|rolled_back
    dry_run = Column(Boolean, default=False)
    started_at = Column(DateTime(timezone=True), default=utcnow)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    log = Column(Text, default="")


class AccessRequest(Base):
    __tablename__ = "access_requests"
    id = Column(Integer, primary_key=True)
    request_type = Column(String(20), nullable=False)  # ad_group | dns_record
    username = Column(String(100), nullable=False)
    target = Column(String(255), nullable=False)  # AD group or DNS hostname
    value = Column(String(255), default="")  # IP for DNS records
    status = Column(String(20), default="pending")  # pending|completed|rejected|failed
    requested_at = Column(DateTime(timezone=True), default=utcnow)
    detail = Column(Text, default="")


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    severity = Column(String(10), default="P3")
    hostname = Column(String(255), default="")
    description = Column(Text, default="")
    status = Column(String(20), default="open")
    resolution = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
