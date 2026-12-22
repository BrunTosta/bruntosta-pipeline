# Mostra onde o OBS guarda a configuração de verdade (fora da cópia do app) e copia para inspeção, sem chaves
$o = Join-Path $env:APPDATA 'obs-studio'
$dst = 'C:\Users\brunn\Videos\bruntosta-pipeline\_backups\obs_real'
New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem "$o\basic\scenes" | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize | Out-String | Set-Content "$dst\lista.txt"
Copy-Item "$o\basic\scenes\*.json" $dst -Force
Copy-Item "$o\global.ini" $dst -Force
if (Test-Path "$o\user.ini") { Copy-Item "$o\user.ini" $dst -Force }
Copy-Item "$o\basic\profiles\Lives\basic.ini" "$dst\Lives_basic.ini" -Force
Copy-Item "$o\basic\profiles\Lives\service.json" "$dst\Lives_service.json" -Force
Copy-Item "$o\plugin_config\vertical-canvas\config.json" "$dst\vertical_config.json" -Force
Copy-Item "$o\plugin_config\aitum-multistream\config.json" "$dst\aitum_config.json" -Force
Write-Host "copiado para $dst"
