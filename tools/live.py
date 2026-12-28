"""Private runtime checks for the active Windows exercise."""
import json
import re
import subprocess
import sys
import tempfile
import time

from guard import inventory, GROUP
from plan import PRIVATE, context, names, require
from scope import cli

REG = 'azurerm_container_registry.lab'
MI = 'azurerm_user_assigned_identity.pull'
ENV = 'azurerm_container_app_environment.lab'


def session():
    a, code = context()
    ticket = json.loads((PRIVATE / 'session.json').read_text())
    require((a['id'], a['tenantId'], code) == (ticket['subscription'], ticket['tenant'], ticket['code']),
            'Scope mismatch')
    state = inventory(a, code)
    return a, code, state, time.time() - ticket['start']


def publish():
    a, code, state, elapsed = session()
    require(len(state) == 5 and 0 < elapsed < 2100, 'Check inventory and clock')
    s = a['id']
    n = names(code)

    def az(*args):
        return cli(*args, '--subscription', s, group=n[GROUP] if args[0] == 'acr' else None)

    def get(key, suffix):
        return az('rest', '--method', 'get', '--url', 'https://management.azure.com' + state[key] + suffix)

    quota = get(ENV, '/usages?api-version=2025-01-01')['value']
    print('Environment usage', [(q['name']['value'], q['currentValue'], q['limit']) for q in quota])
    (PRIVATE / 'quota.json').write_text(json.dumps(quota))
    if not quota:
        print('Consumption quota unreported. Verify capacity separately before rollout.')
    require(not quota or any('consumption' in str(q['name']).lower() and 'core' in str(q['name']).lower()
                and q['limit'] - q['currentValue'] >= 0.5 for q in quota), 'Check consumption quota')
    registry = az('acr', 'show', '-g', n[GROUP], '-n', n[REG])
    print('Registry', registry['sku']['name'], registry.get('roleAssignmentMode'),
          registry['policies']['azureAdAuthenticationAsArmPolicy']['status'])
    require(registry['id'].lower() == state[REG] and not registry['adminUserEnabled']
            and not registry['anonymousPullEnabled'] and registry['sku']['name'] == 'Basic'
            and registry['policies']['azureAdAuthenticationAsArmPolicy']['status'] == 'enabled'
            and registry['roleAssignmentMode'].lower() == 'legacyregistrypermissions', 'ACR policy')
    server = registry['loginServer']
    require(server == n[REG] + '.azurecr.io', 'Unexpected login server')
    identity = get(MI, '?api-version=2023-01-31')['properties']['principalId']
    receipt = PRIVATE / 'role.json'
    if not receipt.exists():
        role = az('role', 'assignment', 'create', '--role', 'AcrPull', '--scope', state[REG],
                  '--assignee-object-id', identity, '--assignee-principal-type', 'ServicePrincipal')
        with receipt.open('x') as f:
            json.dump(role, f)
    role = json.loads(receipt.read_text())
    require(role['scope'].lower() == state[REG] and role['principalId'] == identity, 'Grant mismatch')
    grants = az('role', 'assignment', 'list', '--scope', state[REG])
    require(any(r['id'].lower() == role['id'].lower() and r['roleDefinitionName'] == 'AcrPull'
                and r['principalId'] == identity and r['scope'].lower() == state[REG]
                for r in grants), 'Role not yet visible')
    print('Verified registry-only runtime AcrPull. Publisher uses existing Owner access.')
    version = '1.0.0-r2'
    tag = 'readiness-lab:' + version
    remote = server + '/' + tag
    with tempfile.TemporaryDirectory(dir=PRIVATE) as config:
        def docker(*args, data=None):
            result = subprocess.run(['docker', '--config', config, *args], input=data, capture_output=True,
                                    timeout=300)
            require(result.returncode == 0, 'Docker operation failed: ' + args[0])
            return result.stdout.decode()

        require(docker('image', 'inspect', tag, '--format', '{{.Os}}/{{.Architecture}} {{.Config.User}}').strip()
                == 'linux/amd64 10001:10001', 'Image mismatch')
        token = az('acr', 'login', '--name', n[REG], '--expose-token')['accessToken']
        docker('login', server, '--username', '0' * 8 + '-0000-0000-0000-' + '0' * 12,
               '--password-stdin', data=token.encode())
        try:
            require('readiness-lab' not in az('acr', 'repository', 'list', '-n', n[REG]), 'Repository occupied')
            docker('tag', tag, remote)
            out = docker('push', remote)
            digest = re.search(r'digest: (sha256:[a-f0-9]{64})', out)[1]
            verified = az('acr', 'repository', 'show', '-n', n[REG], '--image', tag)['digest']
            require(digest == verified, 'Manifest mismatch')
            with (PRIVATE / 'verified.digest').open('x') as f:
                f.write(digest)
            print('Version', version, 'push and ACR digest agree')
        finally:
            docker('logout', server)


if __name__ == '__main__':
    require(sys.argv[1:] == ['publish'], 'Specify publish')
    publish()
