"""Check exact student inventory and state before a saved destruction plan."""
from datetime import datetime, timezone
import json
import sys
import time
import uuid

from plan import CLIENT, APP, PRIVATE, STATE, context, names, require, tf
from scope import cli

TYPES = {
    'azurerm_container_registry.lab': 'Microsoft.ContainerRegistry/registries',
    'azurerm_user_assigned_identity.pull': 'Microsoft.ManagedIdentity/userAssignedIdentities',
    'azurerm_log_analytics_workspace.lab': 'Microsoft.OperationalInsights/workspaces',
    'azapi_resource.environment': 'Microsoft.App/managedEnvironments',
    CLIENT: 'Microsoft.App/containerApps',
    APP: 'Microsoft.App/containerApps',
}
GROUP = 'azurerm_resource_group.lab'


def inventory(a, code):
    n = names(code)
    prefix = '/subscriptions/' + a['id']
    group = prefix + '/resourceGroups/' + n[GROUP]
    ids = {k: f'{group}/providers/{t}/{n[k]}'.lower() for k, t in TYPES.items() if k in n}
    ids[GROUP] = group.lower()
    groups = cli('group', 'list', '--subscription', a['id'])
    items = cli('rest', '--method', 'get', '--url',
                f'https://management.azure.com{prefix}/resources?api-version=2021-04-01',
                '--subscription', a['id'])
    require(not items.get('nextLink'), 'Incomplete inventory')
    live = {x['id'].lower() for x in groups + items['value']}
    require(live <= set(ids.values()), 'Unknown resource')
    state = {}
    if STATE.exists() and STATE.stat().st_size:
        data = json.loads(STATE.read_bytes())
        for r in data['resources']:
            require(r['mode'] == 'managed' and not r.get('module'), 'Unexpected state')
            for i in r['instances']:
                key = r['type'] + '.' + r['name']
                if 'index_key' in i:
                    key += '[' + str(i['index_key']) + ']'
                require(key not in state and i['attributes']['id'].lower() == ids[key], 'Wrong object')
                state[key] = ids[key]
    require(set(state.values()) == live, 'State and inventory differ')
    return state


def destroy(a, code, state):
    require(GROUP in state, 'Missing group')
    path = PRIVATE / ('destroy-' + uuid.uuid4().hex + '.tfplan')
    variables = PRIVATE / ('app.tfvars.json' if APP in state or CLIENT in state else 'foundation.tfvars')
    tf(a, 'plan', '-destroy', '-input=false', '-no-color', '-var-file=' + str(variables), '-out=' + str(path))
    data = json.loads(tf(a, 'show', '-json', path))
    rows = data['resource_changes']
    from rollout import check_normalisation
    check_normalisation(data)
    require(data['complete'] and data['applyable']
            and len(rows) == len(state) and {r['address'] for r in rows} == state.keys(), 'Unexpected destroy')
    for r in rows:
        require(r['change']['actions'] == ['delete']
                and r['change']['before']['id'].lower() == state[r['address']], 'Unexpected deletion')
    require(inventory(a, code) == state, 'Inventory changed')
    tf(a, 'apply', '-input=false', '-no-color', str(path))
    require(not inventory(a, code), 'Residual inventory')


def main(mode):
    a, code = context()
    if mode == 'test':
        require(not inventory(a, code), 'Rehearse before deployment')
        require(tf(a, 'workspace', 'show').strip() == b'default', 'Workspace mismatch')
        (PRIVATE / 'rehearsal.txt').write_text(datetime.now(timezone.utc).isoformat())
        return
    ticket = json.loads((PRIVATE / 'session.json').read_text())
    require(mode in ('close', 'deadline') and ticket['subscription'] == a['id']
            and ticket['tenant'] == a['tenantId'] and ticket['code'] == code, 'Scope mismatch')
    require(ticket['start'] <= time.time() < ticket['start'] + 7200, 'Outside exercise')
    if mode == 'deadline':
        require(time.time() >= ticket['start'] + 4800, 'Early trigger')
    state = inventory(a, code)
    if state:
        destroy(a, code, state)
    (PRIVATE / 'closure.txt').write_text(datetime.now(timezone.utc).isoformat())


if __name__ == '__main__':
    main(sys.argv[1])
