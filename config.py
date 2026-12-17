import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./autopatch.db")
AD_MODE = os.getenv("AD_MODE", "simulated")
DNS_MODE = os.getenv("DNS_MODE", "simulated")
LDAP_URI = os.getenv("LDAP_URI", "")
LDAP_BIND_DN = os.getenv("LDAP_BIND_DN", "")
LDAP_BIND_PASSWORD = os.getenv("LDAP_BIND_PASSWORD", "")
LDAP_BASE_DN = os.getenv("LDAP_BASE_DN", "")
DNS_SERVER = os.getenv("DNS_SERVER", "")
DNS_ZONE = os.getenv("DNS_ZONE", "corp.example.com")
ANSIBLE_ENABLED = os.getenv("ANSIBLE_ENABLED", "false").lower() == "true"
ANSIBLE_DIR = os.getenv("ANSIBLE_DIR", os.path.join(os.path.dirname(__file__), "..", "ansible"))
COMPLIANCE_TARGET = float(os.getenv("COMPLIANCE_TARGET", "0.95"))
