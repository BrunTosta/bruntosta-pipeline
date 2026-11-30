# Configura os segredos do pipeline NO SEU PC, sem colar nada no chat (30/11).
# Uso (no PowerShell, na pasta do pipeline):
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 youtube -Json "C:\caminho\client_secret_....json"
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 riot
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 gemini
#   powershell -ExecutionPolicy Bypass -File scripts\configurar_segredos.ps1 testar
# Nada daqui imprime o valor de uma chave.
# YouTube (30/11, pedido do Bruno): o caminho do JSON OAuth é OBRIGATÓRIO e explícito. O script não procura nem move
# arquivos de Downloads; ele confere que é um cliente OAuth do tipo "Computador" e COPIA para config\client_secret.json.
param(
    [Parameter(Mandatory = $true, Position = 0)][ValidateSet('youtube', 'riot', 'gemini', 'testar')][string]$o_que,
    [string]$Json
)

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

function Testar-Riot {
    & $py -X utf8 scripts\testar_riot.py
}

switch ($o_que) {
    'youtube' {
        if (-not $Json) { Write-Host 'Informe o arquivo: ... youtube -Json "C:\caminho\client_secret_....json"'; exit 1 }
        if (-not (Test-Path -LiteralPath $Json -PathType Leaf)) { Write-Host "Arquivo não encontrado: $Json"; exit 1 }
        # Confere a forma do JSON sem mostrar nenhum valor secreto.
        & $py -X utf8 -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); i=d.get('installed'); ok=bool(i and i.get('client_id') and i.get('client_secret') and i.get('redirect_uris')); print('JSON OAuth tipo Computador: OK (projeto ' + str(i.get('project_id')) + ')' if ok else 'NÃO é um cliente OAuth do tipo Computador (falta a chave installed). Nada gravado.'); sys.exit(0 if ok else 1)" $Json
        if ($LASTEXITCODE -ne 0) { exit 1 }
        $destino = Join-Path $cfg 'client_secret.json'
        if (Test-Path $destino) { Copy-Item $destino "$destino.anterior" -Force; Write-Host 'client_secret.json anterior guardado como client_secret.json.anterior' }
        Copy-Item -LiteralPath $Json $destino -Force
        Write-Host "Copiado para config\client_secret.json. O original continua em: $Json (pode apagar depois)."
        & $py -X utf8 scripts\auth_youtube.py   # abre o navegador: entre na conta do canal e autorize
        if ($LASTEXITCODE -eq 0) { Testar-YouTube }
    }
    'riot' {
        $k = Ler-Segredo 'Cole a chave da Riot (RGAPI-...) e Enter (não aparece na tela)'
        if ($k -notlike 'RGAPI-*') { Write-Host 'Não parece uma chave da Riot (começa com RGAPI-). Nada gravado.'; exit 1 }
        [IO.File]::WriteAllText((Join-Path $cfg 'riot_key.txt'), $k, (New-Object Text.UTF8Encoding $false))
        Write-Host 'Chave gravada em config\riot_key.txt.'
        Testar-Riot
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
        if (Test-Path (Join-Path $cfg 'riot_key.txt')) { Testar-Riot } else { Write-Host 'Riot: falta config\riot_key.txt (rode a opção riot)' }
    }
}
