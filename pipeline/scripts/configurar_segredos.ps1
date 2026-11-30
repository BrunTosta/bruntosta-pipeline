# Configura os segredos do pipeline NO SEU PC, sem colar nada no chat (30/11).
# Uso (no PowerShell, na pasta do pipeline):
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 youtube
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 riot
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 gemini
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 testar
# Nada daqui imprime o valor de uma chave.
param([Parameter(Mandatory = $true)][ValidateSet('youtube', 'riot', 'gemini', 'testar')][string]$o_que)

$raiz = Split-Path $PSScriptRoot -Parent
$py = Join-Path $raiz '.venv\Scripts\python.exe'
$cfg = Join-Path $raiz 'config'
Set-Location $raiz

function Ler-Segredo($pergunta) {
    $s = Read-Host $pergunta -AsSecureString
    $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { return ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)).Trim() }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}

function Testar-YouTube {
    & $py -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import processar; processar.checar_youtube()"
}

switch ($o_que) {
    'youtube' {
        $destino = Join-Path $cfg 'client_secret.json'
        if (-not (Test-Path $destino)) {
            $baixado = Get-ChildItem "$env:USERPROFILE\Downloads" -Filter 'client_secret*.json' -EA SilentlyContinue |
                Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if (-not $baixado) { Write-Host 'Não achei client_secret*.json em Downloads. Baixe no Google Cloud (ver instruções) e rode de novo.'; exit 1 }
            Move-Item $baixado.FullName $destino
            Write-Host "client_secret movido de Downloads para config\client_secret.json"
        }
        & $py -X utf8 scripts\auth_youtube.py   # abre o navegador: entre na conta do canal e autorize
        if ($LASTEXITCODE -eq 0) { Testar-YouTube }
    }
    'riot' {
        $k = Ler-Segredo 'Cole a chave da Riot (RGAPI-...) e Enter (não aparece na tela)'
        if ($k -notlike 'RGAPI-*') { Write-Host 'Não parece uma chave da Riot (começa com RGAPI-). Nada gravado.'; exit 1 }
        [IO.File]::WriteAllText((Join-Path $cfg 'riot_key.txt'), $k, (New-Object Text.UTF8Encoding $false))
        & $py -X utf8 -c "import requests,pathlib; k=pathlib.Path('config/riot_key.txt').read_text().strip(); r=requests.get('https://br1.api.riotgames.com/lol/status/v4/platform-data',headers={'X-Riot-Token':k},timeout=30); print('Riot API:', 'OK' if r.status_code==200 else f'HTTP {r.status_code} (chave inválida ou vencida)')"
    }
    'gemini' {
        $k = Ler-Segredo 'Cole a chave do Gemini (do AI Studio) e Enter (não aparece na tela)'
        if ($k.Length -lt 30) { Write-Host 'Chave curta demais. Nada gravado.'; exit 1 }
        [Environment]::SetEnvironmentVariable('GEMINI_API_KEY', $k, 'User')
        $env:GEMINI_API_KEY = $k
        & $py -X utf8 scripts\agentes.py status
    }
    'testar' {
        $env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
        & $py -X utf8 scripts\agentes.py status
        if (Test-Path (Join-Path $cfg 'token.json')) { Testar-YouTube } else { Write-Host 'YouTube: falta config\token.json (rode a opção youtube)' }
        if (Test-Path (Join-Path $cfg 'riot_key.txt')) { Write-Host 'Riot: riot_key.txt existe (a chave de desenvolvimento vence em 24 h)' } else { Write-Host 'Riot: falta config\riot_key.txt (rode a opção riot)' }
    }
}
