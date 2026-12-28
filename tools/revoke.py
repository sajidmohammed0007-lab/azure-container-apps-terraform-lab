"""Revoke only the lab-created registry grant identified by the saved receipt."""
import json

from live import MI, REG, PRIVATE, session, cli, require


def revoke():
    a, _, state, _ = session()
    role = json.loads((PRIVATE / 'role.json').read_text())
    scope = state[REG]
    require(role['scope'].lower() == scope and role['id'].lower().startswith(
        scope + '/providers/microsoft.authorization/roleassignments/'), 'Wrong scope')
    principal = cli('rest', '--method', 'get', '--url', 'https://management.azure.com' + state[MI]
                    + '?api-version=2023-01-31', '--subscription', a['id'])['properties']['principalId']
    require(principal == role['principalId'], 'Principal mismatch')

    def existing():
        return [r for r in cli('role', 'assignment', 'list', '--scope', scope, '--subscription', a['id'])
                if r['id'].lower() == role['id'].lower()]

    rows = existing()
    if rows:
        grant, = rows
        require(grant['roleDefinitionName'] == 'AcrPull' and grant['principalId'] == principal
                and grant['scope'].lower() == scope, 'Unexpected grant')
        cli('role', 'assignment', 'delete', '--ids', grant['id'], '--subscription', a['id'])
    require(not existing(), 'Grant still visible')
    print('Lab pull grant absent')


if __name__ == '__main__':
    revoke()
