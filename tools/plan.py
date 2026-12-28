"""Generate a foundation plan or inspect it without emitting plan contents."""
import json
import os
import re
import shutil
import subprocess
import sys
import uuid

from scope import PRIVATE, ROOT, account, cli, require

TF = shutil.which('terraform.exe') or PRIVATE.parent / 'tools/terraform-1.16.6/terraform.exe'
STATE = PRIVATE / 'lab.tfstate'
VARS = PRIVATE / 'foundation.tfvars'
APP = 'azurerm_container_app.lab[0]'


def names(code):
    return {
        'azurerm_resource_group.lab': f'rg-{code}-lab',
        'azurerm_container_registry.lab': f'cr{code}lab',
        'azurerm_user_assigned_identity.pull': f'id-{code}-pull',
        'azurerm_log_analytics_workspace.lab': f'logs-{code}-lab',
        'azurerm_container_app_environment.lab': f'env-{code}-lab',
        APP: f'app-{code}-lab',
    }


def context():
    a = account()
    require(not PRIVATE.is_relative_to(ROOT) and PRIVATE.resolve() == PRIVATE, 'Unsafe private path')
    require(not list((ROOT / 'infra').glob('*.tfstate*')), 'Resolve existing checkout state')
    code = re.search(r'(?m)^lab_code\s*=\s*"([a-z][a-z0-9]{5,12})"', VARS.read_text())[1]
    return a, code


def tf(a, *args):
    env = dict(os.environ, ARM_SUBSCRIPTION_ID=a['id'], ARM_TENANT_ID=a['tenantId'],
               ARM_USE_CLI='true', TF_DATA_DIR=str(PRIVATE / 'backend'), TF_IN_AUTOMATION='1')
    p = subprocess.run([TF, '-chdir=infra', *args], cwd=ROOT, capture_output=True, env=env)
    if p.returncode:
        path = PRIVATE / (uuid.uuid4().hex + '.log')
        path.write_bytes(p.stderr + p.stdout)
        raise RuntimeError(f'Failed {args[0]}, inspect private {path.name}')
    return p.stdout


def initialise(a):
    tf(a, 'init', '-input=false', '-lockfile=readonly', '-no-color',
       '-backend-config=path=' + STATE.as_posix(),
       '-backend-config=workspace_dir=' + (PRIVATE / 'workspaces').as_posix())
    require(tf(a, 'workspace', 'show').strip() == b'default', 'Unexpected workspace')


def review(a, code, path):
    data = json.loads(tf(a, 'show', '-json', path))
    expected = names(code)
    expected.pop(APP)
    rows = data['resource_changes']
    require(data['applyable'] and data['complete'] and not data.get('resource_drift')
            and len(rows) == 5 and {r['address'] for r in rows} == set(expected), 'Unexpected plan')
    for r in rows:
        after = r['change']['after']
        require(r['change']['actions'] == ['create'] and after['name'] == expected[r['address']]
                and after['location'] == 'francecentral', 'Unexpected resource')
        if r['type'] != 'azurerm_resource_group':
            require(after['resource_group_name'] == expected['azurerm_resource_group.lab'], 'Wrong group')
        if r['type'] == 'azurerm_container_registry':
            require(after['sku'] == 'Basic' and after['admin_enabled'] is False
                    and after['anonymous_pull_enabled'] is False
                    and after['azuread_authentication_as_arm_policy_enabled'] is True
                    and after['role_assignment_mode'] == 'LegacyRegistryPermissions', 'Registry settings')
        if r['type'] == 'azurerm_log_analytics_workspace':
            require(after['sku'] == 'PerGB2018' and after['retention_in_days'] == 30, 'Workspace settings')
        if r['type'] == 'azurerm_container_app_environment':
            require(after['logs_destination'] == 'log-analytics' and len(after['workload_profile']) == 1
                    and after['workload_profile'][0]['workload_profile_type'] == 'Consumption',
                    'Environment settings')
        print(r['address'], 'create')
    print('Foundation +5 / ~0 / -0')


if __name__ == '__main__':
    a, code = context()
    if sys.argv[1:] == ['review']:
        plan = max(PRIVATE.glob('foundation-*.tfplan'), key=lambda p: p.stat().st_mtime_ns)
    else:
        require(not sys.argv[1:] and not STATE.exists()
                and not list(PRIVATE.glob('*.tfstate*')), 'Reconcile prior state')
        require(not cli('group', 'list', '--subscription', a['id']), 'Inventory changed')
        require(cli('acr', 'check-name', '-n', names(code)['azurerm_container_registry.lab'],
                    '--subscription', a['id'])['nameAvailable'], 'Registry name unavailable')
        initialise(a)
        plan = PRIVATE / ('foundation-' + uuid.uuid4().hex + '.tfplan')
        tf(a, 'plan', '-no-color', '-input=false', '-var-file=' + str(VARS), '-out=' + str(plan))
    review(a, code, plan)
