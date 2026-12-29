"""Windows student lab scope check. Never display CLI output or identifiers."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path(os.environ['LOCALAPPDATA']) / 'AzureLabs' / 'readiness-lab'
ROUTE = os.environ.get('READINESS_RUN') == 'route'
if ROUTE:
    PRIVATE = PRIVATE / 'route'
CLI = Path(shutil.which('az.cmd')).resolve().parents[1] / 'python.exe'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def cli(*args, group=None):
    p = subprocess.run([CLI, '-IBm', 'azure.cli', *args, '--only-show-errors', '-o', 'json'],
                       capture_output=True, timeout=90,
                       env=dict(os.environ, AZURE_DEFAULTS_GROUP=group) if group else None)
    if p.returncode:
        codes = re.findall(rb'AADSTS\d+|AuthorizationFailed|Forbidden|InvalidApiVersionParameter|NoRegisteredProviderFound|BadRequest|ResourceNotFound|az login', p.stderr)
        raise RuntimeError(f'Azure {args[0]} failed {codes[:2]}')
    return json.loads(p.stdout or b'null')


def account():
    raise RuntimeError('Cloud operations disabled in the public source edition')


def preflight():
    a = account()
    s = a['id']

    def read(*args):
        return cli(*args, '--subscription', s)

    require(not read('group', 'list') and not read('rest', '--method', 'get', '--url', f'https://management.azure.com/subscriptions/{s}/resources?api-version=2021-04-01')['value'], 'Reconcile existing inventory')
    print('Student context verified, empty inventory')
    roles = read('role', 'assignment', 'list', '--scope', '/subscriptions/' + s, '--assignee', a['user']['name'], '--include-groups')
    require(any(x['roleDefinitionName'] == 'Owner' and x['scope'].lower() == '/subscriptions/' + s.lower()
                for x in roles), 'Owner unconfirmed')
    print('Owner verified')
    for provider, types in [('App', ['managedEnvironments', 'containerApps']),
                            ('ContainerRegistry', ['registries']), ('ManagedIdentity', ['userAssignedIdentities']),
                            ('OperationalInsights', ['workspaces'])]:
        data = read('provider', 'show', '-n', 'Microsoft.' + provider)
        require(data['registrationState'] == 'Registered', 'Registration missing')
        for name in types:
            require(any(t['resourceType'].lower() == name.lower() and 'France Central' in t['locations']
                        for t in data['resourceTypes']), 'Region unsupported')
        print(provider, 'registered and available')
    quota = read('rest', '--method', 'get', '--url',
                 f'https://management.azure.com/subscriptions/{s}/providers/Microsoft.App/locations/francecentral/usages?api-version=2025-01-01')
    q = next(x for x in quota['value'] if x['name']['value'].lower() == 'managedenvironmentcount')
    require(q['currentValue'] < q['limit'], 'Environment quota exhausted')
    print('Environment quota', q['currentValue'], '/', q['limit'])


if __name__ == '__main__':
    preflight()
