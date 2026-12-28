"""Independent post-teardown checks. Print counts only."""
import json

from guard import PRIVATE, inventory
from plan import context, names, tf, require
from scope import cli


a, code = context()
ticket = json.loads((PRIVATE / 'session.json').read_text())
require((a['id'], a['tenantId'], code) == (ticket['subscription'], ticket['tenant'], ticket['code']),
        'Wrong session')
require(not inventory(a, code), 'Nonempty inventory')
require(not tf(a, 'state', 'list').strip(), 'State not empty')
print('Empty managed state, no active resource groups or resources')
receipt = json.loads((PRIVATE / 'role.json').read_text())
scope = '/subscriptions/' + a['id']
result = cli('rest', '--method', 'get', '--url', 'https://management.azure.com' + scope
             + '/providers/Microsoft.Authorization/roleAssignments?api-version=2022-04-01', '--subscription', a['id'])
require(not result.get('nextLink'), 'Check remaining role pages')
roles = result['value']
require(not any(r['id'].lower() == receipt['id'].lower() for r in roles), 'Residual grant')
print('Temporary role absent')
workspaces = cli('rest', '--method', 'get', '--url', 'https://management.azure.com' + scope
                 + '/providers/Microsoft.OperationalInsights/deletedWorkspaces?api-version=2023-09-01',
                 '--subscription', a['id'])
print('Recoverable workspace matches', sum(x['name'] == names(code)['azurerm_log_analytics_workspace.lab']
                                          for x in workspaces['value']))
