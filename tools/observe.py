"""Query only the lab workspace, retaining raw diagnostic evidence privately."""
from datetime import datetime, timezone
import json
import re
import sys
from urllib.parse import urlencode

from live import PRIVATE, session, cli, require
from plan import APP, ROOT


def collect(label):
    require(re.fullmatch('[a-z0-9-]+', label), 'Invalid evidence label')
    a, code, state, elapsed = session()
    require(0 < elapsed < 4800, 'Prioritise cleanup')

    def get(path):
        return cli('rest', '--method', 'get', '--url', 'https://management.azure.com' + path,
                   '--subscription', a['id'])

    folder = PRIVATE / (label + '-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    folder.mkdir()
    ws = get(state['azurerm_log_analytics_workspace.lab'] + '?api-version=2023-09-01')['properties']['customerId']

    def query(text):
        url = 'https://api.loganalytics.azure.com/v1/workspaces/' + ws + '/query?' + urlencode(
            {'query': text, 'timespan': 'PT30M'})
        result = cli('rest', '--method', 'get', '--url', url, '--resource', 'https://api.loganalytics.io',
                     '--subscription', a['id'])
        return result['tables'][0]

    if APP in state:
        app = get(state[APP] + '?api-version=2025-01-01')
        props = app['properties']
        ingress = props['configuration']['ingress']
        template = props['template']
        container, = template['containers']
        print('App', props['provisioningState'], 'external', ingress['external'],
              'insecure', ingress['allowInsecure'], 'target', ingress['targetPort'],
              'cpu', container['resources']['cpu'], 'memory', container['resources']['memory'],
              'scale', template['scale']['minReplicas'], template['scale']['maxReplicas'])
        require(container['image'].endswith('@' + (PRIVATE / 'verified.digest').read_text().strip())
                and props['configuration']['registries'][0]['identity'].lower() ==
                state['azurerm_user_assigned_identity.pull'] and not ingress['external'], 'App mismatch')
        revisions = get(state[APP] + '/revisions?api-version=2025-01-01')['value']
        for r in revisions:
            p = r['properties']
            print('latest', r['name'] == props['latestRevisionName'], 'ready', r['name'] == props.get('latestReadyRevisionName') if props.get('latestReadyRevisionName') else 'unreported',
                  *(p.get(k) for k in ['createdTime', 'active', 'trafficWeight', 'healthState', 'runningState', 'replicas']))
        (folder / 'revisions.json').write_text(json.dumps(revisions))
        (folder / 'app.json').write_text(json.dumps(app))
    for table in ['ContainerAppSystemLogs_CL', 'ContainerAppConsoleLogs_CL']:
        data = query(table + ' | getschema')
        columns = {x[0] for x in data['rows']}
        print(table, len(columns), 'columns')
        suffix = '_s' if table.endswith('_CL') else ''
        require({'TimeGenerated', 'RevisionName' + suffix, 'Log' + suffix} <= columns, 'Different schema')
        (folder / (table + '.json')).write_text(json.dumps(data))
    for name in ['console', 'events', 'requests', 'recovery']:
        data = query((ROOT / 'monitoring' / (name + '.kql')).read_text())
        (folder / (name + '.json')).write_text(json.dumps(data))
        print(name, len(data['rows']), 'rows')


if __name__ == '__main__':
    collect(sys.argv[1])
