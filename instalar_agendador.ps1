$IntervaloHoras = 3

$here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$runPs1 = Join-Path $here "run.ps1"

$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$runPs1`""

$trigger = New-ScheduledTaskTrigger -AtLogOn
$trigger.Delay = "PT2M"
$rep = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) `
    -RepetitionInterval (New-TimeSpan -Hours $IntervaloHoras)

$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
    -DontStopOnIdleEnd -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 20)

Register-ScheduledTask -TaskName "RadarEstagios" `
    -Action $action -Trigger @($trigger, $rep) -Settings $settings `
    -Description "Busca vagas de estagio tech no Gupy, gera curriculo ATS e notifica." `
    -Force | Out-Null

Write-Host "Tarefa 'RadarEstagios' registrada: roda ao logar e a cada $IntervaloHoras horas." -ForegroundColor Green
Write-Host "Testar agora:  Start-ScheduledTask -TaskName RadarEstagios"
Write-Host "Remover:       Unregister-ScheduledTask -TaskName RadarEstagios -Confirm:`$false"
