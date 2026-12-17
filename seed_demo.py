"""Populates the API with demo hosts so dashboards have data. Usage: python scripts/seed_demo.py [api_url]"""
import json
import random
import sys
import urllib.request

API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
HOSTS = [("lnx-web-01", "linux"), ("lnx-web-02", "linux"), ("lnx-db-01", "linux"),
         ("win-app-01", "windows"), ("win-dc-01", "windows")]


def post(path, payload):
    req = urllib.request.Request(API + path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return urllib.request.urlopen(req).read()


for name, os_family in HOSTS:
    sec = random.choice([0, 0, 0, 2, 5])
    post("/hosts/report", {"hostname": name, "os_family": os_family,
                           "pending_updates": sec + random.randint(0, 8), "pending_security": sec,
                           "disk_used_pct": round(random.uniform(35, 92), 1),
                           "uptime_seconds": random.randint(3600, 90 * 86400),
                           "reboot_required": random.random() < 0.2})
post("/incidents", {"title": "Patch failure on lnx-db-01", "severity": "P2", "hostname": "lnx-db-01",
                    "description": "apt upgrade failed with held broken packages."})
print("Seeded demo data ->", API)
