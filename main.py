from datetime import datetime, timezone

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response
from sqlalchemy.orm import Session

from . import metrics, models, schemas
from .db import Base, engine, get_db
from .services import directory, docs, patching

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AutoPatch Sentinel", version="1.0.0",
              description="Patch management, health monitoring and self-service access for Windows & Linux servers.")


def now():
    return datetime.now(timezone.utc)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


@app.get("/metrics", tags=["system"])
def prometheus_metrics():
    return Response(metrics.render(), media_type="text/plain; version=0.0.4")


# ---------- Hosts & compliance ----------
@app.post("/hosts/report", response_model=schemas.HostOut, tags=["hosts"])
def report_host(r: schemas.HostReport, db: Session = Depends(get_db)):
    host = db.query(models.Host).filter_by(hostname=r.hostname).first() or models.Host(hostname=r.hostname)
    for f in ("os_family", "pending_updates", "pending_security", "disk_used_pct", "uptime_seconds", "reboot_required"):
        setattr(host, f, getattr(r, f))
    host.last_seen = now()
    if r.patched_now:
        host.last_patched = now()
    db.add(host)
    db.commit()
    db.refresh(host)
    return host


@app.get("/hosts", response_model=list[schemas.HostOut], tags=["hosts"])
def list_hosts(os_family: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Host)
    if os_family:
        q = q.filter_by(os_family=os_family)
    return q.order_by(models.Host.hostname).all()


@app.get("/compliance", tags=["hosts"])
def compliance(db: Session = Depends(get_db)):
    hosts = db.query(models.Host).all()
    total = len(hosts)
    ok = sum(h.compliant for h in hosts)
    return {"total_hosts": total, "compliant": ok,
            "compliance_ratio": round(ok / total, 4) if total else 1.0,
            "non_compliant_hosts": [h.hostname for h in hosts if not h.compliant]}


# ---------- Patch runs ----------
@app.post("/patch-runs", response_model=schemas.PatchRunOut, status_code=202, tags=["patching"])
def start_patch_run(body: schemas.PatchRunCreate, bg: BackgroundTasks, db: Session = Depends(get_db)):
    run = models.PatchRun(target=body.target, dry_run=body.dry_run)
    db.add(run)
    db.commit()
    db.refresh(run)
    bg.add_task(patching.execute_run, run.id)
    return run


@app.get("/patch-runs", response_model=list[schemas.PatchRunOut], tags=["patching"])
def list_patch_runs(db: Session = Depends(get_db)):
    return db.query(models.PatchRun).order_by(models.PatchRun.id.desc()).limit(50).all()


@app.get("/patch-runs/{run_id}", response_model=schemas.PatchRunOut, tags=["patching"])
def get_patch_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(models.PatchRun, run_id)
    if not run:
        raise HTTPException(404, "Patch run not found")
    return run


# ---------- Access requests (AD / DNS) ----------
@app.post("/access-requests", response_model=schemas.AccessRequestOut, status_code=201, tags=["access"])
def create_access_request(body: schemas.AccessRequestCreate, db: Session = Depends(get_db)):
    if body.request_type == "dns_record" and not body.value:
        raise HTTPException(422, "DNS requests need 'value' (IPv4 address)")
    req = models.AccessRequest(**body.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@app.get("/access-requests", response_model=list[schemas.AccessRequestOut], tags=["access"])
def list_access_requests(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.AccessRequest)
    if status:
        q = q.filter_by(status=status)
    return q.order_by(models.AccessRequest.id.desc()).all()


@app.post("/access-requests/{req_id}/approve", response_model=schemas.AccessRequestOut, tags=["access"])
def approve_access_request(req_id: int, db: Session = Depends(get_db)):
    req = db.get(models.AccessRequest, req_id)
    if not req:
        raise HTTPException(404, "Request not found")
    if req.status != "pending":
        raise HTTPException(409, f"Request already {req.status}")
    try:
        if req.request_type == "ad_group":
            req.detail = directory.add_user_to_group(req.username, req.target)
        else:
            req.detail = directory.create_dns_a_record(req.target, req.value)
        req.status = "completed"
    except Exception as exc:  # noqa: BLE001
        req.status, req.detail = "failed", str(exc)
    db.commit()
    db.refresh(req)
    return req


@app.post("/access-requests/{req_id}/reject", response_model=schemas.AccessRequestOut, tags=["access"])
def reject_access_request(req_id: int, db: Session = Depends(get_db)):
    req = db.get(models.AccessRequest, req_id)
    if not req:
        raise HTTPException(404, "Request not found")
    if req.status != "pending":
        raise HTTPException(409, f"Request already {req.status}")
    req.status = "rejected"
    db.commit()
    db.refresh(req)
    return req


# ---------- Incidents & documentation ----------
@app.post("/incidents", response_model=schemas.IncidentOut, status_code=201, tags=["incidents"])
def create_incident(body: schemas.IncidentCreate, db: Session = Depends(get_db)):
    inc = models.Incident(**body.model_dump())
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return inc


@app.get("/incidents", response_model=list[schemas.IncidentOut], tags=["incidents"])
def list_incidents(db: Session = Depends(get_db)):
    return db.query(models.Incident).order_by(models.Incident.id.desc()).all()


@app.post("/incidents/{inc_id}/resolve", response_model=schemas.IncidentOut, tags=["incidents"])
def resolve_incident(inc_id: int, body: schemas.IncidentResolve, db: Session = Depends(get_db)):
    inc = db.get(models.Incident, inc_id)
    if not inc:
        raise HTTPException(404, "Incident not found")
    inc.status, inc.resolution, inc.resolved_at = "resolved", body.resolution, now()
    db.commit()
    db.refresh(inc)
    return inc


@app.get("/incidents/{inc_id}/report", tags=["incidents"])
def incident_report(inc_id: int, db: Session = Depends(get_db)):
    inc = db.get(models.Incident, inc_id)
    if not inc:
        raise HTTPException(404, "Incident not found")
    return Response(docs.incident_report(inc), media_type="text/markdown")


@app.get("/incidents/{inc_id}/sop", tags=["incidents"])
def incident_sop(inc_id: int, db: Session = Depends(get_db)):
    inc = db.get(models.Incident, inc_id)
    if not inc:
        raise HTTPException(404, "Incident not found")
    return Response(docs.sop_from_incident(inc), media_type="text/markdown")
