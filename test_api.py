import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def report(name, sec=0, os_family="linux"):
    return client.post("/hosts/report", json={"hostname": name, "os_family": os_family,
                                               "pending_updates": sec + 3, "pending_security": sec,
                                               "disk_used_pct": 50, "uptime_seconds": 1000})


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_compliance_and_metrics():
    report("a", 0)
    report("b", 4, "windows")
    c = client.get("/compliance").json()
    assert c["total_hosts"] == 2 and c["compliance_ratio"] == 0.5 and c["non_compliant_hosts"] == ["b"]
    m = client.get("/metrics").text
    assert 'autopatch_pending_security_updates{host="b",os="windows"} 4.0' in m
    assert "autopatch_patch_compliance_ratio 0.5" in m


def test_patch_run_simulated():
    r = client.post("/patch-runs", json={"target": "linux", "dry_run": True})
    assert r.status_code == 202
    run = client.get(f"/patch-runs/{r.json()['id']}").json()
    assert run["status"] == "success" and "--check" in run["log"]


def test_dns_request_flow():
    r = client.post("/access-requests", json={"request_type": "dns_record", "username": "alice",
                                              "target": "app01", "value": "10.1.2.3"}).json()
    done = client.post(f"/access-requests/{r['id']}/approve").json()
    assert done["status"] == "completed" and "10.1.2.3" in done["detail"]
    assert client.post(f"/access-requests/{r['id']}/approve").status_code == 409


def test_invalid_input_rejected():
    r = client.post("/access-requests", json={"request_type": "ad_group", "username": "bob; rm -rf /",
                                              "target": "VPN-Users"}).json()
    assert client.post(f"/access-requests/{r['id']}/approve").json()["status"] == "failed"
    bad = client.post("/access-requests", json={"request_type": "dns_record", "username": "x", "target": "h", "value": "999.1.1.1"}).json()
    assert client.post(f"/access-requests/{bad['id']}/approve").json()["status"] == "failed"


def test_incident_report_and_sop():
    i = client.post("/incidents", json={"title": "Disk full", "severity": "P2", "hostname": "lnx-web-01"}).json()
    client.post(f"/incidents/{i['id']}/resolve", json={"resolution": "1. Clear /var/log\n2. Rotate logs"})
    assert "Incident Report" in client.get(f"/incidents/{i['id']}/report").text
    assert "Clear /var/log" in client.get(f"/incidents/{i['id']}/sop").text
