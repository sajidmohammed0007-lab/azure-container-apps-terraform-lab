"""Review the exact app-only change. Apply only a matching saved plan."""
import copy
import json
import re
import sys
import time
import uuid

from guard import inventory
from plan import APP, CLIENT, ROUTE, PRIVATE, context, names, require, tf


def check_app(app, image, value, identity, environment):
    require(app['revision_mode'] == 'Single' and app['container_app_environment_id'].lower() == environment,
            'Wrong environment or revision mode')
    auth, = app['identity']
    registry, = app['registry']
    require(auth['type'] == 'UserAssigned' and [x.lower() for x in auth['identity_ids']] == [identity]
            and registry['identity'].lower() == identity and registry['server'] == image.split('/')[0],
            'Wrong pull configuration')
    ingress, = app['ingress']
    require(ingress['external_enabled'] is False and ingress['allow_insecure_connections'] is False
            and ingress['target_port'] == 8000, 'Unsafe ingress')
    template, = app['template']
    container, = template['container']
    require(template['min_replicas'] == template['max_replicas'] == 1 and container['cpu'] == 0.25
            and container['memory'] == '0.5Gi' and container['image'] == image, 'Image or sizing mismatch')
    setting, = container['env']
    require(setting['name'] == 'LAB_READY' and setting['value'] == value, 'Unexpected flag')
    probe, = container['readiness_probe']
    require(probe['path'] == '/health' and probe['port'] == 8000 and probe['transport'] == 'HTTP',
            'Wrong readiness probe')


def check_normalisation(data):
    for row in data.get('resource_drift', []):
        change = row['change']
        require(row['change']['actions'] == ['update'], 'Inspect resource drift')
        require('before' in change and 'after' in change, 'Incomplete drift')
        before = copy.deepcopy(change['before'])
        after = change['after']
        if before.get('tags') is None and after.get('tags') == {}:
            before['tags'] = {}
        if row['address'] not in (APP, CLIENT):
            require(row['address'] in ('azurerm_resource_group.lab', 'azurerm_container_registry.lab',
                    'azurerm_user_assigned_identity.pull', 'azurerm_log_analytics_workspace.lab',
                    'azapi_resource.environment') and before == after, 'Unexpected foundation drift')
            continue
        for key in ('args', 'command'):
            old = before['template'][0]['container'][0]
            new = after['template'][0]['container'][0]
            if old[key] is None and new[key] == []:
                old[key] = []
        require(before == after, 'Unexplained state drift')


def check_defaults(before, after):
    # ARM returned null scaling intervals, an omitted HTTP scheme and no explicit
    # weight on the single healthy revision. Permit only the original defaults.
    old, new = before['template'][0], after['template'][0]
    for key, value in [('polling_interval_in_seconds', 30), ('cooldown_period_in_seconds', 300)]:
        if old[key] == 0 and new[key] == value:
            old[key] = value
    probe = old['container'][0]['readiness_probe'][0]
    if probe['transport'] == '':
        probe['transport'] = 'HTTP'
    weight, = after['ingress'][0]['traffic_weight']
    require(weight['latest_revision'] and weight['percentage'] == 100 and not weight.get('label')
            and not weight.get('revision_suffix'), 'Unexpected routing')
    if before['ingress'][0]['traffic_weight'] == []:
        before['ingress'][0]['traffic_weight'] = [weight]


def review_changes(data, state, code, mode, image):
    expected = names(code)
    require(data['complete'] and data['applyable'], 'Invalid plan')
    check_normalisation(data)
    changes = [r for r in data['resource_changes'] if r['change']['actions'] != ['no-op']]
    if ROUTE:
        client, = [r for r in changes if r['address'] == CLIENT]
        require(client['change']['actions'] == ['create'], 'Unexpected client change')
        target = client['change']['after']
        template, = target['template']
        container, = template['container']
        identity = state['azurerm_user_assigned_identity.pull']
        require(not target.get('ingress') and target['name'] == names(code)[CLIENT]
                and target['resource_group_name'] == expected['azurerm_resource_group.lab']
                and target['container_app_environment_id'].lower() == state['azapi_resource.environment']
                and target['registry'][0]['identity'].lower() == identity
                and target['identity'][0]['identity_ids'][0].lower() == identity
                and container['image'] == image and container['cpu'] == 0.25 and container['memory'] == '0.5Gi'
                and container['command'] == ['python', '-c', 'import time; time.sleep(7200)']
                and template['min_replicas'] == template['max_replicas'] == 1, 'Invalid client')
        changes.remove(client)
        print('Verified isolated client addition')
    row, = changes
    change = row['change']
    require(row['address'] == APP and change['actions'] == (['create'] if mode == 'baseline' else ['update']),
            'Unexpected actions')
    app = change['after']
    require(app['name'] == names(code)[APP] and app['resource_group_name'] == expected['azurerm_resource_group.lab'],
            'Wrong application')
    check_app(app, image, '0' if mode == 'fault' else '1', state['azurerm_user_assigned_identity.pull'],
              state['azapi_resource.environment'])
    if mode != 'baseline':
        before = copy.deepcopy(change['before'])
        before['template'][0]['container'][0]['env'][0]['value'] = '0' if mode == 'fault' else '1'
        for key in change['after_unknown']:
            if key not in app and key in ('latest_revision_name', 'latest_revision_fqdn', 'outbound_ip_addresses'):
                before.pop(key, None)
        check_defaults(before, app)
        require(before == app, 'Additional changes')
    print(mode, change['actions'], 'review passed', flush=True)


def run(mode, plan_only=False):
    require(mode in ('baseline', 'fault', 'recover'), 'Unknown mode')
    a, code = context()
    ticket = json.loads((PRIVATE / 'session.json').read_text())
    require((a['id'], a['tenantId'], code) == (ticket['subscription'], ticket['tenant'], ticket['code']),
            'Session mismatch')
    require(not ROUTE or mode == 'baseline', 'No fault in route session')
    state = inventory(a, code)
    expected = names(code)
    if mode == 'baseline':
        expected.pop(APP)
        expected.pop(CLIENT, None)
    require(state.keys() == expected.keys(), 'Incomplete inventory')
    digest = (PRIVATE / 'verified.digest').read_text().strip()
    require(re.fullmatch('sha256:[0-9a-f]{64}', digest), 'Invalid manifest')
    image = names(code)['azurerm_container_registry.lab'] + '.azurecr.io/readiness-lab@' + digest
    inputs = dict(lab_code=code, region='francecentral', stage='app', image_digest=digest,
                  simulate_failure=mode == 'fault')
    if ROUTE:
        inputs['verify_route'] = True
    variables = PRIVATE / 'app.tfvars.json'
    if variables.exists():
        previous = json.loads(variables.read_text())
        require({**previous, 'simulate_failure': inputs['simulate_failure']} == inputs, 'Changed inputs')
    temp = PRIVATE / (uuid.uuid4().hex + '.tfvars.json')
    temp.write_text(json.dumps(inputs))
    if not plan_only:
        temp.replace(variables)
    else:
        variables = temp
    path = PRIVATE / (mode + '-' + uuid.uuid4().hex + '.tfplan')
    tf(a, 'plan', '-input=false', '-no-color', '-var-file=' + str(variables), '-out=' + str(path))
    data = json.loads(tf(a, 'show', '-json', path))
    review_changes(data, state, code, mode, image)
    if plan_only:
        return
    require(time.time() - ticket['start'] < {'baseline': 2700, 'fault': 3300, 'recover': 4050}[mode],
            'Prioritise closure')
    tf(a, 'apply', '-input=false', '-no-color', path)
    require(len(inventory(a, code)) == (7 if ROUTE else 6), 'Incomplete app inventory')


if __name__ == '__main__':
    require(sys.argv[2:] in ([], ['--plan-only']), 'Unexpected options')
    run(sys.argv[1], '--plan-only' in sys.argv)
