# monitor-camara-cubatao :: agenda o documentos.ps1 (rodar uma vez, depois do instalar.ps1)
param([switch]$Avisar)
$ErrorActionPreference = 'Stop'
$Pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path (Join-Path $Pasta 'token.sec'))) { Write-Host 'Falta o token.sec. Rode antes o instalar.ps1.' -ForegroundColor Red; exit 1 }
$acao = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Pasta\documentos.ps1`"$(if ($Avisar) { ' -Avisar' })"
# de hora em hora, sem data pra acabar; se o PC estava desligado, roda quando ligar
$hora = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Hours 1)
$cfg = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 40)
Register-ScheduledTask -TaskName 'VotoAVotoDocumentos' -Action $acao -Trigger $hora -Settings $cfg -Description 'Avisa quando sai documento novo da Camara de Cubatao e manda o PDF baixado pro GitHub' -Force | Out-Null
Write-Host 'Tarefa agendada: de hora em hora, a partir de agora.'
