# 20/12: roda no PowerShell do Bruno (a pasta do OBS de verdade). Backup real + saídas + cenas.
$o = Join-Path $env:APPDATA 'obs-studio'
$p = 'C:\Users\brunn\Videos\bruntosta-pipeline'
if (Get-Process obs64 -ErrorAction SilentlyContinue) { Write-Host 'FECHE O OBS ANTES'; exit 1 }
$z = "$p\_backups\obs_REAL_antes_pro_$(Get-Date -f yyyyMMdd_HHmm).zip"
Compress-Archive -Path "$o\basic", "$o\plugin_config", "$o\global.ini", "$o\user.ini" -DestinationPath $z -Force
Write-Host "backup: $z"
& "$p\.venv\Scripts\python.exe" "$p\scripts\obs_saidas_pro.py"
& "$p\.venv\Scripts\python.exe" "$p\scripts\obs_cenas_pro.py"
