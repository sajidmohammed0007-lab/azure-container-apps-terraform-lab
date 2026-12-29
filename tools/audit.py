"""Small repository-specific checks, complementary to manual review."""
import re
import subprocess
from pathlib import Path

files = subprocess.check_output(['git', 'ls-files', '-z']).decode().strip('\0').split('\0')
sensitive = re.compile(r'(?i)(\.tfstate|\.tfvars|\.tfplan|\.tfbackend|\.pem$|\.pfx$|(^|/)\.env|\.azure/)')
secret = re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[\w]{40,}|AKIA[A-Z0-9]{16}|(?i:AccountKey[=]|client_secret\s*=)\S{12,}|[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}')
for name in files:
    p = Path(name)
    if sensitive.search(name) or p.is_symlink() or secret.search(p.read_bytes()):
        raise SystemExit('Private material or link requires review in ' + name)
    if p.suffix == '.md':
        for url in re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf8')):
            if '://' not in url and not (p.parent / url.split('#')[0]).exists():
                raise SystemExit('Broken link in ' + name)
for name, checks in {
    'infra/main.tf': ['environmentMode="WorkloadProfiles"', 'workloadProfileType="Consumption"', 'admin_enabled=false', 'anonymous_pull_enabled=false', 'sku="Basic"'],
    'infra/provider.tf': ['prevent_deletion_if_contains_resources=true', 'resource_provider_registrations="none"'],
    'infra/app.tf': ['external_enabled=false', 'allow_insecure_connections=false', 'max_replicas=1',
                     'readiness-lab@\u0024{var.image_digest}'],
    'Dockerfile': ['USER10001:10001', '--require-hashes', '@sha256:'],
}.items():
    source = re.sub(r'\s+', '', Path(name).read_text())
    if any(check not in source for check in checks):
        raise SystemExit('Review guardrails in ' + name)
print('Checked tracked paths, credential patterns, local links and lab settings')
