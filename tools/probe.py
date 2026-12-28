"""Bounded internal GET checks using the Windows Azure CLI console transport."""
import json
import re
import subprocess
import sys

from plan import PRIVATE, APP, context, names, require
from scope import CLI, cli

# Run in the installed Azure CLI interpreter. Its console API is version-specific.
CONSOLE = """
import json,sys,shlex,re
from types import SimpleNamespace
from azure.cli.core import get_default_cli
from azure.cli.core.commands.client_factory import get_subscription_id
from azure.cli.command_modules.containerapp._ssh_utils import WebSocketConnection,SSH_INPUT_PREFIX
cfg=json.load(sys.stdin)
ctx=get_default_cli()
if get_subscription_id(ctx)!=cfg['subscription']:
    raise RuntimeError('Wrong subscription')
conn=WebSocketConnection(SimpleNamespace(cli_ctx=ctx),cfg['group'],cfg['app'],cfg['revision'],cfg['replica'],'api','sh')
try:
    conn._socket.settimeout(20)
    script='''import http.client as h,json
for label,client in [('loopback',h.HTTPConnection('127.0.0.1',8000,timeout=5)),('internal',h.HTTPSConnection(HOST,timeout=5))]:
 for path in ('/health','/version'):
  client.request('GET',path)
  r=client.getresponse()
  body=json.loads(r.read())
  print('CHECK',label,path,r.status,body.get('status',body.get('version')))
'''.replace('HOST',repr(cfg['host']))
    conn.send(SSH_INPUT_PREFIX+('python -c '+shlex.quote(script)+'; exit'+chr(13)).encode())
    while True:
        packet=conn.recv()
        if not packet: break
        if isinstance(packet,bytes):
            sys.stdout.buffer.write(packet[2:])
            sys.stdout.buffer.flush()
finally:
    conn.disconnect()
"""


def probe(label):
    a, code = context()
    app = json.loads((PRIVATE / 'lab.tfstate').read_bytes())
    attrs, = [r['instances'][0]['attributes'] for r in app['resources'] if r['type'] == 'azurerm_container_app']
    require(attrs['name'] == names(code)[APP] and attrs['id'].lower().startswith('/subscriptions/' + a['id'].lower() + '/')
            and not attrs['ingress'][0]['external_enabled'], 'Wrong app')
    host = attrs['ingress'][0]['fqdn']
    domain, = [r['instances'][0]['attributes']['default_domain'] for r in app['resources'] if r['type'] == 'azurerm_container_app_environment']
    require(host in (attrs['name'] + '.' + domain, attrs['name'] + '.internal.' + domain) and host.endswith('.azurecontainerapps.io'), 'Wrong host')
    cfg = dict(subscription=a['id'], group=attrs['resource_group_name'], app=attrs['name'],
               host=host, revision=attrs['latest_revision_name'])
    if label.startswith('candidate'):
        live = cli('rest', '--method', 'get', '--url', 'https://management.azure.com' + attrs['id']
                   + '?api-version=2025-01-01', '--subscription', a['id'])['properties']
        require(live['template']['containers'][0]['env'][0]['value'] == '0', 'Candidate not active')
        cfg['revision'] = live['latestRevisionName']
    url = 'https://management.azure.com' + attrs['id'] + '/revisions/' + cfg['revision'] + '/replicas?api-version=2025-01-01'
    replica, = cli('rest', '--method', 'get', '--url', url, '--subscription', a['id'])['value']
    cfg['replica'] = replica['name']
    proc = subprocess.run([CLI, '-IB', '-c', CONSOLE], input=json.dumps(cfg).encode(), capture_output=True, timeout=85)
    rows = re.findall(rb'CHECK (loopback|internal) (/(?:health|version)) (\d+) ([.\w]+)', proc.stdout)
    if len(rows) != 4:
        print('Probe incomplete', re.findall(rb'\w+Error|\w+Exception', proc.stderr + proc.stdout)[-4:])
        (PRIVATE / (label + '-probe.log')).write_bytes(proc.stdout + proc.stderr)
        raise RuntimeError('Inspect private probe output')
    safe = {b'ok', b'not_ready', b'1.0.0', b'None'}
    require(all(row[-1] in safe for row in rows), 'Unexpected response')
    print(rows)
    (PRIVATE / (label + '-probe.txt')).write_text(str(rows))


if __name__ == '__main__':
    require(re.fullmatch('[a-z0-9-]+', sys.argv[1]), 'Unexpected label')
    probe(sys.argv[1])
