import importlib
import json
from pathlib import Path

import pytest


@pytest.fixture
def guard(tmp_path, monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    monkeypatch.setattr('shutil.which', lambda _: str(tmp_path / 'bin' / 'az.cmd'))
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / 'tools'))
    module = importlib.import_module('guard')
    monkeypatch.setattr(module, 'PRIVATE', tmp_path)
    monkeypatch.setattr(module, 'STATE', tmp_path / 'lab.tfstate')
    return module


@pytest.mark.parametrize('extra', [True, False])
def test_inventory(guard, extra, monkeypatch):
    group = '/subscriptions/student/resourceGroups/rg-sample-lab'
    resources = [{'id': group + '/providers/unknown'}] if extra else []
    monkeypatch.setattr(guard, 'cli', lambda op, *args: [{'id': group}] if op == 'group' else {'value': resources})
    guard.STATE.write_text(json.dumps({'resources': [{'mode': 'managed', 'type': 'azurerm_resource_group',
        'name': 'lab', 'instances': [{'attributes': {'id': group}}]}]}))
    if extra:
        with pytest.raises(RuntimeError):
            guard.inventory({'id': 'student'}, 'sample')
    else:
        assert guard.inventory({'id': 'student'}, 'sample') == {guard.GROUP: group.lower()}


@pytest.mark.parametrize('actions,target', [(['delete'], 'wrong'), (['delete', 'create'], 'expected'),
                                             (['delete'], 'expected')])
def test_deletion_scope(guard, actions, target, monkeypatch):
    calls = []
    state = {guard.GROUP: 'expected'}
    snapshots = iter([state, {}])

    def fake_tf(a, cmd, *args):
        calls.append(cmd)
        return json.dumps({'complete': True, 'applyable': True, 'resource_changes': [
            {'address': guard.GROUP, 'change': {'actions': actions, 'before': {'id': target}}}]})

    monkeypatch.setattr(guard, 'tf', fake_tf)
    monkeypatch.setattr(guard, 'inventory', lambda *_: next(snapshots))
    if actions == ['delete'] and target == 'expected':
        guard.destroy({}, 'sample', state)
        assert calls == ['plan', 'show', 'apply']
    else:
        with pytest.raises(RuntimeError):
            guard.destroy({}, 'sample', state)
        assert 'apply' not in calls


def test_reject_changed_tags(guard):
    from rollout import check_normalisation
    change = {'actions': ['update'], 'before': {'tags': None}, 'after': {'tags': {'owner': 'other'}}}
    change['before']['template'] = change['after']['template'] = [
        {'container': [{'args': [], 'command': []}]}]
    with pytest.raises(RuntimeError):
        check_normalisation({'resource_drift': [{'address': guard.APP, 'change': change}]})


def test_unrelated_drift(guard):
    from rollout import check_normalisation
    with pytest.raises(RuntimeError):
        check_normalisation({'resource_drift': [{'address': guard.GROUP, 'change': {'actions': ['update']}}]})
