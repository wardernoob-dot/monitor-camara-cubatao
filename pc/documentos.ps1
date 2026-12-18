# monitor-camara-cubatao :: roda no PC, sem IA e sem token de modelo
# 1) le os Dados Abertos da Camara (feitos pra consulta automatizada) e acha documento que o site ainda nao tem
# 2) abre a pagina do documento no navegador; QUEM BAIXA O PDF E A PESSOA
# 3) manda o PDF baixado pro branch 'entrada' e dispara a coleta no GitHub
# Se a Camara responder com captcha, para. Nao tenta passar por ele.
param([switch]$Teste)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Repo      = 'wardernoob-dot/monitor-camara-cubatao'
$Camara    = 'https://www.cubatao.sp.leg.br'
$Pasta     = Split-Path -Parent $MyInvocation.MyCommand.Path
$Log       = Join-Path $Pasta 'log-documentos.txt'
$Estado    = Join-Path $Pasta 'documentos-avisados.json'
$Downloads = Join-Path $env:USERPROFILE 'Downloads'
$UA        = 'monitor-camara-cubatao/0.1 (projeto civico de transparencia; github.com/wardernoob-dot/monitor-camara-cubatao)'
$MaxAbas   = 5
$EsperaMin = 20
$MaxBytes  = 25MB

function Log($m) {
    $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $([string]$m -replace '[\x00-\x1F\x7F]', ' ')"
    Write-Host $l
    if (-not $Teste) { Add-Content -Path $Log -Value $l -Encoding UTF8 }
}

function Planilha($nome, $colunas) {
    $r = Invoke-WebRequest -UseBasicParsing -UserAgent $UA -TimeoutSec 60 -Uri "$Camara/DadosAbertos/download/$nome"
    if ($r.BaseResponse.ResponseUri.AbsolutePath -like '/captcha*') { throw 'a Camara pediu captcha; parei por aqui' }
    if ([string]$r.Headers['Content-Type'] -notlike 'text/csv*') { throw "$nome nao veio em CSV" }
    $txt = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()).TrimStart([char]0xFEFF)
    return @($txt | ConvertFrom-Csv -Delimiter ';' -Header $colunas | Select-Object -Skip 1)
}

# arquivo em Downloads com o nome que o site da Camara da ao PDF: "projeto-de-lei-ordinaria-107-2026.pdf" (ou " (1)")
function Baixado($doc) {
    $re = '^' + [regex]::Escape($doc.arquivo) + '( ?\(\d+\))?\.pdf$'
    $f = Get-ChildItem -Path $Downloads -File -Filter "$($doc.arquivo)*.pdf" | Where-Object { $_.Name -match $re -and $_.Length -gt 0 -and $_.Length -le $MaxBytes } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $f) { return $null }
    try {
        $b = [IO.File]::ReadAllBytes($f.FullName)
        if ([Text.Encoding]::ASCII.GetString($b, 0, [Math]::Min(1024, $b.Length)) -notlike '*%PDF-*') { return $null }
        return , $b
    } catch { return $null }   # ainda baixando
}

try {
    $ano = (Get-Date).Year
    $docs = Planilha "documentos-$ano.csv" @('titulo', 'tipo', 'subtipo', 'numero', 'ano', 'data', 'situacao', 'autores', 'ids', 'protocolo', 'link')
    $sess = Planilha "sessoes-$ano.csv" @('titulo', 'data', 'tipo', 'ano', 'link')
    $indice = (Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/$Repo/main/data/indice.json").Content

    $pend = @()
    foreach ($d in $docs) {
        if ($d.subtipo -notmatch '^(Resumo da Sess|Pauta|Projeto|Veto)') { continue }
        if ($d.protocolo -notmatch '^\d+$') { continue }   # veio do site antigo: ja coletado na epoca
        if ($d.link -notmatch '^https://www\.cubatao\.sp\.leg\.br/documento/([a-z0-9-]+)-no-0*(\d+)-(\d{4})-(\d+)$') { continue }
        $slug, $num, $aa, $id = $Matches[1], $Matches[2], $Matches[3], $Matches[4]
        if ($indice.Contains('"' + $d.link + '"')) { continue }
        $data = ''
        if ($d.subtipo -match '^Resumo') {
            $extra = $d.subtipo -match 'Extraordin'
            $s = $sess | Where-Object { $_.titulo -match "^$num\D" -and (($_.tipo -match 'Extraordin') -eq $extra) } | Select-Object -First 1
            if (-not $s -or $s.data -notmatch '^\d{4}-\d{2}-\d{2}') { Log "  sem data da sessao: $($d.titulo)"; continue }
            $data = $s.data.Substring(0, 10)
        }
        $pend += [pscustomobject]@{ id = $id; titulo = $d.titulo; arquivo = "$slug-$num-$aa"
            ficha = @{ url = $d.link; subtipo = $d.subtipo; numero = $num; ano = $aa; data_sessao = $data } }
    }
    Log "dados abertos: $($docs.Count) documentos; $($pend.Count) que o site ainda nao tem"
    foreach ($p in $pend) { Log "  - $($p.titulo) [$($p.arquivo).pdf] $(if (Baixado $p) { 'ja baixado' })" }
    if ($Teste) { Log 'teste: nada foi aberto nem enviado'; exit 0 }
    if ($pend.Count -eq 0) { exit 0 }

    # o que ja foi aberto ou enviado (nao repete a aba antes de 3 dias nem o envio antes de 2)
    $est = @{}
    if (Test-Path $Estado) { (Get-Content $Estado -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $est[$_.Name] = [datetime]$_.Value } }
    $pend = @($pend | Where-Object { -not $est.ContainsKey("enviado-$($_.id)") -or $est["enviado-$($_.id)"] -lt (Get-Date).AddDays(-2) })
    $abrir = @($pend | Where-Object { -not (Baixado $_) -and (-not $est.ContainsKey("aberto-$($_.id)") -or $est["aberto-$($_.id)"] -lt (Get-Date).AddDays(-3)) } | Select-Object -First $MaxAbas)
    foreach ($p in $abrir) {
        Start-Process $p.ficha.url
        $est["aberto-$($p.id)"] = Get-Date
        Log "  aberto no navegador: $($p.titulo). Clique em 'Texto Principal' e salve em Downloads."
        Start-Sleep -Seconds 2
    }
    $fim = (Get-Date).AddMinutes($EsperaMin)
    while ($abrir.Count -gt 0 -and (Get-Date) -lt $fim -and @($abrir | Where-Object { -not (Baixado $_) }).Count -gt 0) { Start-Sleep -Seconds 15 }

    $prontos = @($pend | Where-Object { Baixado $_ })
    if ($prontos.Count -gt 0) {
        $sec = Get-Content (Join-Path $Pasta 'token.sec') | ConvertTo-SecureString
        $token = (New-Object Net.NetworkCredential('', $sec)).Password
        $gh = @{ Authorization = "Bearer $token"; Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28'; 'User-Agent' = 'monitor-camara-pc' }
        $token = $null
        $api = "https://api.github.com/repos/$Repo"
        try { Invoke-RestMethod -Uri "$api/git/ref/heads/entrada" -Headers $gh | Out-Null }
        catch {
            if ([int]$_.Exception.Response.StatusCode -ne 404) { throw }
            $main = (Invoke-RestMethod -Uri "$api/git/ref/heads/main" -Headers $gh).object.sha
            Invoke-RestMethod -Method Post -Uri "$api/git/refs" -Headers $gh -Body (@{ ref = 'refs/heads/entrada'; sha = $main } | ConvertTo-Json) -ContentType 'application/json' | Out-Null
        }
        $enviados = 0
        foreach ($p in $prontos) {
            # o PDF vai primeiro: ficha sem PDF seria recusada na importacao
            $partes = @(@{ nome = "$($p.id).pdf"; bytes = (Baixado $p) }, @{ nome = "$($p.id).json"; bytes = [Text.Encoding]::UTF8.GetBytes(($p.ficha | ConvertTo-Json)) })
            foreach ($x in $partes) {
                $corpo = @{ message = "entrada: $($x.nome) (PC)"; branch = 'entrada'; content = [Convert]::ToBase64String($x.bytes) }
                try { $corpo.sha = (Invoke-RestMethod -Uri "$api/contents/entrada/$($x.nome)?ref=entrada" -Headers $gh).sha } catch { }
                Invoke-RestMethod -Method Put -Uri "$api/contents/entrada/$($x.nome)" -Headers $gh -Body ($corpo | ConvertTo-Json) -ContentType 'application/json; charset=utf-8' -TimeoutSec 300 | Out-Null
            }
            $est["enviado-$($p.id)"] = Get-Date
            $enviados++
            Log "  enviado: $($p.titulo)"
        }
        Invoke-RestMethod -Method Post -Uri "$api/actions/workflows/coleta.yml/dispatches" -Headers $gh -Body '{"ref":"main"}' -ContentType 'application/json' | Out-Null
        Log "enviados: $enviados; coleta disparada no GitHub"
    }
    $sai = @{}
    foreach ($k in $est.Keys) { $sai[$k] = $est[$k].ToString('s') }
    $sai | ConvertTo-Json | Set-Content -Path $Estado -Encoding UTF8
}
catch {
    Log "ERRO: $($_.Exception.Message)"
    exit 1
}
