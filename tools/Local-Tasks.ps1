[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidateSet('Check','Setup','Test','Readiness','Docker','Format','Init','Validate','PlanGuide','Review')][string]$Mode)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root
try {
if (Get-ChildItem Env: | Where-Object Name -Match '^TF_') { throw 'Start with a clean Terraform environment.' }
$tf = 'terraform.exe'
if (!(Get-Command $tf -ErrorAction SilentlyContinue)) {
    $tf = Join-Path $env:LOCALAPPDATA 'AzureLabs\tools\terraform-1.16.6\terraform.exe'
}
function Run([string]$exe, [string[]]$toolArgs) {
    & $exe @toolArgs
    if ($LASTEXITCODE -ne 0) { throw "$exe failed (exit $LASTEXITCODE)" }
}
$python = Join-Path $root '.venv\Scripts\python.exe'
switch ($Mode) {
 Check {
    foreach ($name in @('git','gh','terraform','az','docker','py','code')) {
       $cmd = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
       if ($cmd) { Write-Host "$name : $($cmd.Source)" } else { Write-Warning "$name not on PATH" }
    }
    Write-Host "PowerShell $($PSVersionTable.PSVersion); execution policy $(Get-ExecutionPolicy)"
    Run 'git' @('status','--short','--branch')
 }
 Setup {
    if (!(Test-Path -LiteralPath $python)) { Run 'py' @('-3.12','-m','venv','.venv') }
    Run $python @('-c','import sys; assert sys.version_info[:2] == (3,12), "Existing venv is not Python 3.12"')
    Run $python @('-m','pip','install','--only-binary=:all:','--require-hashes','-r','requirements-test.txt')
 }
 Test { Run $python @('-m','pytest','-q') }
 Readiness { Run $python @('smoke.py') }
 Docker {
    Run 'docker' @('info','--format','{{.ServerVersion}}')
    if (!(docker image ls -q readiness-lab:1.0.0-r2)) {
        if ($LASTEXITCODE) { throw 'Image lookup failed' }
        Run 'docker' @('build','--platform','linux/amd64','-t','readiness-lab:1.0.0-r2','.')
    }
    Run $python @('container_smoke.py')
 }
 Format { Run $tf @('fmt','-check','-recursive','infra') }
 Init {
    if (Get-ChildItem -LiteralPath (Join-Path $root 'infra') -Filter '*.tfstate*' -File) { throw 'State found in infra; inspect before offline initialisation.' }
    Run $tf @('-chdir=infra','init','-backend=false','-input=false','-lockfile=readonly')
 }
 Validate { Run $tf @('-chdir=infra','validate') }
 PlanGuide {
    Write-Host 'Read docs/lab-guide.md. Use tools/plan.py for the private foundation plan.'
 }
 Review {
    Run $python @('tools/plan.py','review')
 }
}
} finally { Pop-Location }
