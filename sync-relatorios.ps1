# D:\Scripts\sync-relatorios.ps1
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Server = "72.61.25.133"
$User   = "logtudo"
$Key    = "$env:USERPROFILE\.ssh\id_ed25519_logtudo"

$Scp    = "C:\Program Files\Git\usr\bin\scp.exe"

if (-not (Test-Path -LiteralPath $Scp)) {
    throw "Executável SCP não encontrado: $Scp"
}
if (-not (Test-Path -LiteralPath $Key)) {
    throw "Chave SSH não encontrada: $Key"
}

# Pasta base remota (no container/app)
$RemoteBase = "/data/coolify/applications/qws00wsgs08kw0k84s8s0sos/downloads"

# Mapeamento pasta remota -> pasta local
$pastas = @(
    @{
        NomeRemoto  = "Cancelados"
        Local       = "D:\PASTA_BI_COTACOES\CANCELADOS"
        NomeDestino = "relatorio.xls"
    },
    @{
        NomeRemoto  = "Faturados"
        Local       = "D:\PASTA_BI_COTACOES\FATURADOS"
        NomeDestino = "relatorio.xls"
    },
    @{
        NomeRemoto  = "Nao_Faturados"
        Local       = "D:\PASTA_BI_COTACOES\NAO_FATURADOS"
        NomeDestino = "relatorio.xls"
    },
    @{
        NomeRemoto  = "PASTA_BI_OCORRENCIAS"
        Local       = "D:\PASTA_BI_COTACOES\PASTA_BI_OCORRENCIAS"
        NomeDestino = $null
    }
)

# (Opcional) webhook do Make para iniciar atualização do BI após os downloads
$MakeWebhookUrl = "https://hook.us2.make.com/8wow7g5ojos5m233opr8y9olda2gmtqm"

$ErrorActionPreference = "Stop"

Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Iniciando sync..." 

foreach ($item in $pastas) {
    $pastaRemota = $item.NomeRemoto
    $pastaLocal  = $item.Local
    $nomeDestino = $item.NomeDestino

    # Garante que a pasta local exista
    if (-not (Test-Path $pastaLocal)) {
        Write-Host "Criando pasta local: $pastaLocal"
        New-Item -ItemType Directory -Force -Path $pastaLocal | Out-Null
    }

    $remotePath = "$RemoteBase/$pastaRemota"

    Write-Host "Sincronizando '$remotePath' -> '$pastaLocal'"

    # SCP moderno usa SFTP; os caminhos remotos não precisam de aspas embutidas.
    $remoteArg = "${User}@${Server}:$remotePath/*"

    if ($nomeDestino) {
        # Usa pasta temporária para evitar sobrescrever relatorio.xls histórico antes da junção
        $tempLocal = Join-Path $pastaLocal "_sync_temp"
        if (Test-Path $tempLocal) { Remove-Item -Path $tempLocal -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $tempLocal | Out-Null

        try {
            & $Scp -i $Key -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=2 -r $remoteArg "$tempLocal"
            if ($LASTEXITCODE -ne 0) {
                throw "SCP falhou ao baixar '$remotePath' (código $LASTEXITCODE)."
            }

            # Localiza o arquivo baixado e renomeia/move para o nome de destino esperado para a junção
            $arquivosBaixados = Get-ChildItem -Path $tempLocal -File | Sort-Object LastWriteTime -Descending
            if ($arquivosBaixados.Count -gt 0) {
                $arquivoOrigem = $arquivosBaixados[0].FullName
                $arquivoFinal = Join-Path $pastaLocal $nomeDestino
                Move-Item -LiteralPath $arquivoOrigem -Destination $arquivoFinal -Force
                Write-Host "Arquivo renomeado com sucesso: '$arquivoFinal'"
            } else {
                Write-Warning "Nenhum arquivo encontrado no download de '$remotePath'."
            }
        } finally {
            if (Test-Path $tempLocal) {
                Remove-Item -Path $tempLocal -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    } else {
        # -r: recursivo. Sobrescreve arquivos com mesmo nome.
        & $Scp -i $Key -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=2 -r $remoteArg "$pastaLocal"
        if ($LASTEXITCODE -ne 0) {
            throw "SCP falhou ao baixar '$remotePath' (código $LASTEXITCODE)."
        }
    }
}

Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Sync concluido."

# Se houver webhook configurado, avisa o Make para rodar o fluxo do BI
if ($MakeWebhookUrl) {
    try {
        Write-Host "Notificando Make via webhook..."
        $payload = @{
            status    = "downloads_ok"
            timestamp = (Get-Date).ToString("o")
        }
        Invoke-RestMethod -Method Post -Uri $MakeWebhookUrl `
            -Body ($payload | ConvertTo-Json) `
            -ContentType "application/json" `
            -TimeoutSec 30
        Write-Host "Webhook enviado com sucesso."
    } catch {
        Write-Warning "Falha ao enviar webhook para Make: $($_.Exception.Message)"
    }
}

Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Script finalizado."
exit 0