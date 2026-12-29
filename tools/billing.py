"""Read-only Cost Management query filtered to the single exercise group."""
from datetime import datetime, timezone
import json
from decimal import Decimal
import uuid

from plan import PRIVATE, context, names, require
from scope import cli


def summarise(result):
    data = result['properties']
    require(not data.get('nextLink'), 'Incomplete cost data')
    if not data['rows']:
        return 'No daily usage rows posted. The final cost is unknown.'
    keys = [column['name'].lower() for column in data['columns']]
    totals = {}
    for row in data['rows']:
        currency = row[keys.index('currency')]
        require(isinstance(currency, str) and len(currency) == 3 and currency.isalpha(), 'Check currency')
        amount = Decimal(str(row[keys.index('pretaxcost')]))
        require(amount.is_finite(), 'Check amount')
        totals[currency] = totals.get(currency, Decimal(0)) + amount
    return 'Posted pre-tax totals ' + ', '.join(f'{c} {v}' for c, v in sorted(totals.items()))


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
    summary = summarise(result)
    with (PRIVATE / 'billing-ledger.md').open('a', encoding='utf8') as ledger:
        ledger.write(f'- {stamp} UTC | {len(rows)} daily rows | {summary}\n')
    print(stamp, summary, 'Check the final statement separately.')


if __name__ == '__main__':
    check()
