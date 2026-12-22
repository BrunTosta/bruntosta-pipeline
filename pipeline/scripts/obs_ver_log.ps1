# Copia o log mais recente do OBS e o user.ini reais para conferência
$o = Join-Path $env:APPDATA 'obs-studio'
$dst = 'C:\Users\brunn\Videos\bruntosta-pipeline\_backups\obs_real'
$l = Get-ChildItem "$o\logs" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Copy-Item $l.FullName "$dst\ultimo_log.txt" -Force
Copy-Item "$o\user.ini" "$dst\user_agora.ini" -Force
Copy-Item "$o\basic\scenes\Lives_Pro.json" "$dst\Lives_Pro.json" -Force
Get-ChildItem "$o\basic\scenes" | Select-Object Name, Length, LastWriteTime | Out-String | Set-Content "$dst\lista2.txt" -Encoding utf8
Write-Host "log: $($l.Name) | OBS aberto: $([bool](Get-Process obs64 -ErrorAction SilentlyContinue))"
