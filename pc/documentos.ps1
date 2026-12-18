# monitor-camara-cubatao :: roda no PC, sem IA e sem token de modelo
# 1) le os Dados Abertos da Camara (feitos pra consulta automatizada) e acha documento que o site ainda nao tem
# 2) -Listar: so mostra os documentos que faltam, com o id e o link
#    -Baixar id1,id2: baixa SO esses, depois que a pessoa autorizou a lista. A tarefa agendada nunca usa isto.
#    -Avisar: mostra tambem um aviso na tela do Windows
# 3) manda o PDF baixado pro branch 'entrada' e dispara a coleta no GitHub
# Se a Camara responder com captcha, para. Nao tenta passar por ele.
# Roda de hora em hora: so baixa as planilhas de novo quando a Camara atualiza os Dados Abertos.
param([switch]$Teste, [switch]$Avisar, [switch]$Listar, [string]$Baixar)
if ($Listar) { $Teste = $true }   # -Listar nunca grava nem envia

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
$Versao    = Join-Path $Pasta 'documentos-versao.txt'
$MaxAvisos = 5
$EsperaMin = 20
$MaxBytes  = 25MB

function Log($m) {
    $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $([string]$m -replace '[\x00-\x1F\x7F]', ' ')"
    Write-Host $l
    if (-not $Teste) { Add-Content -Path $Log -Value $l -Encoding UTF8 }
}

function DadosAbertos($nome, $tipo) {
    $r = Invoke-WebRequest -UseBasicParsing -UserAgent $UA -TimeoutSec 60 -Uri "$Camara/DadosAbertos/download/$nome"
    if ($r.BaseResponse.ResponseUri.AbsolutePath -like '/captcha*') { throw 'a Camara pediu captcha; parei por aqui' }
    if ([string]$r.Headers['Content-Type'] -notlike "$tipo*") { throw "$nome nao veio no formato esperado" }
    return [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()).TrimStart([char]0xFEFF)
}

function Planilha($nome, $colunas, $mudou) {
    $arq = Join-Path $Pasta "cache-$nome"
    if (-not $mudou -and (Test-Path $arq)) { $txt = [IO.File]::ReadAllText($arq, [Text.Encoding]::UTF8) }
    else {
        $txt = DadosAbertos $nome 'text/csv'
        if (-not $Teste) { [IO.File]::WriteAllText($arq, $txt, [Text.Encoding]::UTF8) }
    }
    return @($txt | ConvertFrom-Csv -Delimiter ';' -Header $colunas | Select-Object -Skip 1)
}

function Salvar($est) {
    $sai = @{}
    foreach ($k in $est.Keys) { $sai[$k] = $est[$k].ToString('s') }
    $sai | ConvertTo-Json | Set-Content -Path $Estado -Encoding UTF8
}

# aviso do Windows que fica na tela ate a pessoa fechar; clicar abre a pagina do documento
function Aviso($titulo, $linha, $url) {
    [void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
    [void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
    $e = { param($s) [Security.SecurityElement]::Escape([string]$s) }
    $u = & $e $url
    $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
    $xml.LoadXml("<toast scenario=`"reminder`" activationType=`"protocol`" launch=`"$u`"><visual><binding template=`"ToastGeneric`"><text>$(& $e $titulo)</text><text>$(& $e $linha)</text></binding></visual><actions><action content=`"Abrir`" activationType=`"protocol`" arguments=`"$u`"/><action content=`"Depois`" activationType=`"system`" arguments=`"dismiss`"/></actions></toast>")
    $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
}

# baixa um documento autorizado pela pessoa. Captcha para tudo; o link do PDF tem token e nao vai pro log
function BaixarDoc($doc) {
    $p = Invoke-WebRequest -UseBasicParsing -UserAgent $UA -TimeoutSec 60 -Uri $doc.ficha.url
    if ($p.BaseResponse.ResponseUri.AbsolutePath -like '/captcha*') { throw 'a Camara pediu captcha; parei por aqui' }
    $u = [Net.WebUtility]::HtmlDecode([regex]::Match($p.Content, 'https://api\.ad\.sistemalegislativo\.com\.br/api/documento-para-impressao[^"]+').Value)
    if (-not $u) { Log "  sem PDF na pagina: $($doc.titulo)"; return }
    $doc.ficha.ementa = [Net.WebUtility]::HtmlDecode([regex]::Match($p.Content, '>Ementa</span>\s*<p>([^<]+)</p>').Groups[1].Value).Trim()
    $destino = Join-Path $Downloads "$($doc.arquivo).pdf"
    $tmp = "$destino.parcial"
    try { Invoke-WebRequest -UseBasicParsing -UserAgent $UA -TimeoutSec 180 -Uri $u -OutFile $tmp }
    catch { Remove-Item $tmp -ErrorAction SilentlyContinue; Log "  nao baixou: $($doc.titulo)"; return }
    Move-Item -Force $tmp $destino
    Log "  baixado: $($doc.titulo)"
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
    $atual = [regex]::Match((DadosAbertos 'dados-abertos.json' 'application/json'), '"ultima_atualizacao"\s*:\s*"([^"]+)"').Groups[1].Value
    if (-not $atual) { throw 'o indice dos Dados Abertos veio sem data' }
    $mudou = $Teste -or -not (Test-Path $Versao) -or (Get-Content $Versao -Raw).Trim() -ne "$ano $atual"
    $docs = Planilha "documentos-$ano.csv" @('titulo', 'tipo', 'subtipo', 'numero', 'ano', 'data', 'situacao', 'autores', 'ids', 'protocolo', 'link') $mudou
    $sess = Planilha "sessoes-$ano.csv" @('titulo', 'data', 'tipo', 'ano', 'link') $mudou
    if ($mudou -and -not $Teste) { Set-Content -Path $Versao -Value "$ano $atual" }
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
            ficha = @{ url = $d.link; subtipo = $d.subtipo; numero = $num; ano = $aa; data_sessao = $data; autor = $d.autores; ementa = '' } }
    }
    if ($mudou) { Log "dados abertos de ${atual}: $($docs.Count) documentos; $($pend.Count) que o site ainda nao tem" }
    if ($mudou) { foreach ($p in $pend) { Log "  - $($p.titulo) [$($p.arquivo).pdf] $(if (Baixado $p) { 'ja baixado' })" } }
    if ($Listar) {
        foreach ($p in $pend) { if (-not (Baixado $p)) { "FALTA $($p.id) | $($p.titulo) | $($p.ficha.url)" } }
        "FIM: $(@($pend | Where-Object { -not (Baixado $_) }).Count) para baixar"
        exit 0
    }
    if ($Teste) {
        if ($pend.Count -gt 0) { Aviso "TESTE: $($pend[0].titulo)" 'E assim que o aviso aparece.' $pend[0].ficha.url }
        Log 'teste: mostrou um aviso; nada foi enviado'
        exit 0
    }
    if ($pend.Count -eq 0) { exit 0 }
    if ($Baixar) {
        $ids = @($Baixar -split '[,\s]+' | Where-Object { $_ -match '^\d{1,12}$' })
        foreach ($p in @($pend | Where-Object { $ids -contains $_.id -and -not (Baixado $_) } | Select-Object -First 10)) { BaixarDoc $p; Start-Sleep -Seconds 3 }
    }

    # o que ja foi avisado ou enviado (nao repete o aviso antes de 1 dia nem o envio antes de 2)
    $est = @{}
    if (Test-Path $Estado) { (Get-Content $Estado -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $est[$_.Name] = [datetime]$_.Value } }
    $pend = @($pend | Where-Object { -not $est.ContainsKey("enviado-$($_.id)") -or $est["enviado-$($_.id)"] -lt (Get-Date).AddDays(-2) })
    $abrir = @($pend | Where-Object { $Avisar -and -not (Baixado $_) -and (-not $est.ContainsKey("avisado-$($_.id)") -or $est["avisado-$($_.id)"] -lt (Get-Date).AddDays(-1)) } | Select-Object -First $MaxAvisos)
    foreach ($p in $abrir) {
        Aviso "Camara: $($p.titulo)" "Clique, aperte 'Texto Principal' e salve em Downloads sem mudar o nome." $p.ficha.url
        $est["avisado-$($p.id)"] = Get-Date
        Log "  avisado: $($p.titulo)"
    }
    if ($abrir.Count -gt 0) { Salvar $est }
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
    Salvar $est
}
catch {
    Log "ERRO: $($_.Exception.Message)"
    exit 1
}
