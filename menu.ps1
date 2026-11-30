$ErrorActionPreference = "Stop"
$ProjDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjDir
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$PY = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $PY) { $PY = (Get-Command py -ErrorAction SilentlyContinue).Source }
if (-not $PY) { Write-Host "Python nao encontrado. Instale em python.org e marque 'Add to PATH'." -ForegroundColor Red; Read-Host "Enter para sair"; exit 1 }

function Ensure-Deps {
    & $PY -c "import docx, pypdf" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Instalando dependencias (python-docx, pypdf)..." -ForegroundColor Yellow
        & $PY -m pip install python-docx pypdf --quiet
    }
}

function Is-FirstRun {
    $p = Join-Path $ProjDir "data\profile.json"
    if (-not (Test-Path $p)) { return $true }
    try {
        $j = Get-Content $p -Raw -Encoding UTF8 | ConvertFrom-Json
        if (-not $j.nome -or $j.nome -eq "Seu Nome") { return $true }
    } catch { return $true }
    return $false
}

function Abrir-Painel {
    $html = Join-Path $ProjDir "out\painel.html"
    if (Test-Path $html) { Start-Process $html }
    else { Write-Host "Ainda nao ha painel. Rode a varredura primeiro." -ForegroundColor Yellow }
}

function Rodar-Varredura {
    Write-Host ""
    Write-Host "Buscando vagas e gerando curriculos..." -ForegroundColor Cyan
    & $PY "radar.py" "--abrir"
    Write-Host ""
    Write-Host "Pronto. O painel foi aberto no navegador." -ForegroundColor Green
}

Clear-Host
Write-Host "===========================================================" -ForegroundColor DarkCyan
Write-Host "                 RADAR DE ESTAGIOS"                          -ForegroundColor Cyan
Write-Host "===========================================================" -ForegroundColor DarkCyan

Ensure-Deps

if (Is-FirstRun) {
    Write-Host ""
    Write-Host "Primeira vez por aqui! Vamos montar o SEU curriculo," -ForegroundColor Yellow
    Write-Host "para os ajustes sairem de acordo com o seu perfil e as vagas." -ForegroundColor Yellow
    Write-Host ""
    & $PY "meu_curriculo.py"
    Write-Host ""
    $cfg = Read-Host "Quer ajustar as REGRAS de busca agora (bolsa, area, modalidade)? (s/n)"
    if ($cfg -match '^[sS]') { & $PY "configurar.py" }
}

Write-Host ""
$go = Read-Host "Rodar a varredura de vagas agora? (S/n)"
if ($go -notmatch '^[nN]') {
    Rodar-Varredura
}

while ($true) {
    Write-Host ""
    Write-Host "-----------------------------------------------------------"
    Write-Host "  [1] Rodar varredura agora (e abrir o painel)"
    Write-Host "  [2] Abrir o painel de vagas"
    Write-Host "  [3] Ajustar minhas REGRAS de busca"
    Write-Host "  [4] Editar meu CURRICULO"
    Write-Host "  [5] Ligar o modo 24/7 (a cada 3h)"
    Write-Host "  [6] Desligar o modo 24/7"
    Write-Host "  [7] Status do agendamento"
    Write-Host "  [0] Sair"
    Write-Host "-----------------------------------------------------------"
    $op = Read-Host "Opcao"
    switch ($op) {
        "1" { Rodar-Varredura }
        "2" { Abrir-Painel }
        "3" { & $PY "configurar.py" }
        "4" { & $PY "meu_curriculo.py" }
        "5" { powershell -ExecutionPolicy Bypass -File (Join-Path $ProjDir "instalar_agendador.ps1") }
        "6" { try { Unregister-ScheduledTask -TaskName RadarEstagios -Confirm:$false; Write-Host "Modo 24/7 desligado." -ForegroundColor Yellow } catch { Write-Host "Nao estava ligado." } }
        "7" { try { Get-ScheduledTask -TaskName RadarEstagios | Get-ScheduledTaskInfo | Format-List TaskName,LastRunTime,NextRunTime,LastTaskResult } catch { Write-Host "Modo 24/7 desligado." -ForegroundColor Yellow } }
        "0" { break }
        default { Write-Host "Opcao invalida." -ForegroundColor Red }
    }
}
