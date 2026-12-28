"""Read-only Cost Management query filtered to the single exercise group."""
from datetime import datetime, timezone
import json
import uuid

from plan import PRIVATE, context, names, require
from scope import cli


def check():
    a, code = context()
    t = json.loads((PRIVATE / 'session.json').read_text())
    require((a['id'], a['tenantId'], code) == (t['subscription'], t['tenant'], t['code']), 'Wrong session')
    now = datetime.now(timezone.utc)
    body = {
        'type': 'ActualCost', 'timeframe': 'Custom',
        'timePeriod': {'from': t['startUTC'][:10] + 'T00:00:00Z', 'to': now.strftime('%Y-%m-%dT23:59:59Z')},
        'dataset': {
            'granularity': 'Daily',
            'aggregation': {'totalCost': {'name': 'PreTaxCost', 'function': 'Sum'}},
            'filter': {'dimensions': {'name': 'ResourceGroup', 'operator': 'In',
                                      'values': [names(code)['azurerm_resource_group.lab']]}},
        },
    }
    file = PRIVATE / ('cost-query-' + uuid.uuid4().hex + '.json')
    file.write_text(json.dumps(body))
    url = ('https://management.azure.com/subscriptions/' + a['id']
           + '/providers/Microsoft.CostManagement/query?api-version=2025-03-01')
    result = cli('rest', '--method', 'post', '--url', url, '--subscription', a['id'],
                 '--headers', 'Content-Type=application/json', '--body', '@' + str(file))
    rows = result['properties']['rows']
    stamp = now.strftime('%Y%m%dT%H%M%SZ')
    (PRIVATE / ('cost-result-' + stamp + '.json')).write_text(json.dumps(result))
    print(stamp, len(rows), 'daily billing rows. Reconcile against final invoice.')


if __name__ == '__main__':
    check()
