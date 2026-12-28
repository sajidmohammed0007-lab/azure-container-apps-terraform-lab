"""Start once, only after reviewing the sole saved foundation plan and the cost envelope."""
from datetime import datetime, timezone
import json
import subprocess
import time
from guard import inventory
from plan import PRIVATE, ROOT, context, review, tf, require

a, code = context()
require(time.time() - (PRIVATE / 'rehearsal.txt').stat().st_mtime < 1800, 'Repeat scheduled rehearsal')
path, = PRIVATE.glob('foundation-*.tfplan')
review(a, code, path)
require(not inventory(a, code), 'Scope occupied')
require(not (PRIVATE / 'closure.txt').exists(), 'Previous session')
start = int(time.time())
ticket = dict(subscription=a['id'], tenant=a['tenantId'], code=code, start=start)
for key, offset in [('startUTC', 0), ('guardUTC', 4800), ('cleanupUTC', 5400), ('stopUTC', 7200)]:
    ticket[key] = datetime.fromtimestamp(start + offset, timezone.utc).isoformat()
    print(key, ticket[key], flush=True)
with (PRIVATE / 'session.json').open('x') as f:
    json.dump(ticket, f)
subprocess.run(['powershell.exe', '-NoProfile', '-File', str(ROOT / 'tools/Arm.ps1')], check=True)
require(time.time() < start + 120, 'Guard registration too slow')
tf(a, 'apply', '-input=false', '-no-color', str(path))
require(len(inventory(a, code)) == 5, 'Recheck foundation inventory')
print('Five exact resources verified')
