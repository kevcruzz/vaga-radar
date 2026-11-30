$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command py -ErrorAction SilentlyContinue).Source }
if (-not $py) { Write-Error "Python nao encontrado no PATH."; exit 1 }

& $py -c "import docx, pypdf" 2>$null
if ($LASTEXITCODE -ne 0) { & $py -m pip install python-docx pypdf --quiet }

$logDir = Join-Path $here "out"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory $logDir | Out-Null }
$log = Join-Path $logDir "radar.log"
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -Append -Encoding utf8 $log
& $py "radar.py" *>> $log
"ok (exit $LASTEXITCODE)" | Out-File -Append -Encoding utf8 $log
