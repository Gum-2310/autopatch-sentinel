from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HostReport(BaseModel):
    hostname: str
    os_family: Literal["linux", "windows"]
    pending_updates: int = Field(0, ge=0)
    pending_security: int = Field(0, ge=0)
    disk_used_pct: float = Field(0.0, ge=0, le=100)
    uptime_seconds: int = Field(0, ge=0)
    reboot_required: bool = False
    patched_now: bool = False


class HostOut(ORM):
    hostname: str
    os_family: str
    pending_updates: int
    pending_security: int
    disk_used_pct: float
    uptime_seconds: int
    reboot_required: bool
    compliant: bool
    last_patched: Optional[datetime]
    last_seen: Optional[datetime]


class PatchRunCreate(BaseModel):
    target: str = "all"  # all | linux | windows | <hostname>
    dry_run: bool = True


class PatchRunOut(ORM):
    id: int
    target: str
    status: str
    dry_run: bool
    started_at: datetime
    finished_at: Optional[datetime]
    log: str


class AccessRequestCreate(BaseModel):
    request_type: Literal["ad_group", "dns_record"]
    username: str
    target: str
    value: str = ""


class AccessRequestOut(ORM):
    id: int
    request_type: str
    username: str
    target: str
    value: str
    status: str
    requested_at: datetime
    detail: str


class IncidentCreate(BaseModel):
    title: str
    severity: Literal["P1", "P2", "P3", "P4"] = "P3"
    hostname: str = ""
    description: str = ""


class IncidentResolve(BaseModel):
    resolution: str


class IncidentOut(ORM):
    id: int
    title: str
    severity: str
    hostname: str
    description: str
    status: str
    resolution: str
    created_at: datetime
    resolved_at: Optional[datetime]
