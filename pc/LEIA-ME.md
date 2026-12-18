# Script do PC

O YouTube bloqueia servidores em nuvem (GitHub Actions) na página do vídeo, mas libera as
miniaturas. Este script roda no PC (IP residencial), pega só o "spec" do storyboard de cada
sessão nova (1 requisição por sessão) e manda pro repositório. O GitHub faz o resto.

## Instalação (uma vez)

1. Crie um token em https://github.com/settings/personal-access-tokens/new
   - Repository access: **Only select repositories** → `monitor-camara-cubatao`
   - Permissions → Repository: **Contents: Read and write** e **Actions: Read and write**
   - Expiration: 1 ano
2. Abra o PowerShell nesta pasta e rode:
   `powershell -ExecutionPolicy Bypass -File .\instalar.ps1`
3. Copie o token (Ctrl+C) e aperte Enter quando pedir: o instalador lê da área de transferência, testa no GitHub e guarda criptografado pelo Windows (`token.sec`), legível só pelo seu usuário.

A tarefa "MonitorCamaraCubatao" roda todo dia às 12:40 e 21:40. Se o PC estiver desligado,
roda quando ligar. O que aconteceu fica em `log.txt`.

## Dados Abertos da Câmara (`documentos.ps1`)

Roda sozinho, sem clique: de hora em hora confere os Dados Abertos e manda pro GitHub o número e o autor dos projetos
novos (`data/projetos_camara.json`). Com isso o voto do painel entra no site sem precisar da pauta.

O PDF (resumo oficial, texto do projeto) é opcional. Pra receber aviso na tela e baixar à mão, instale com `-Avisar`:

Desde 15/12/2026 o site da Câmara pede captcha pro GitHub. Este script **não passa pelo captcha**: ele consulta os
[Dados Abertos da Câmara](https://www.cubatao.sp.leg.br/DadosAbertos), que são oferecidos para consulta automatizada, e
deixa o download do PDF com você. Não usa IA nem gasta token.

1. Sai resumo, pauta, projeto ou veto novo: com `-Avisar`, aparece um aviso na tela do Windows (até 5 por vez). Clicar nele abre a página do documento.
2. Você clica em **Texto Principal** e salva o PDF em Downloads, com o nome que já vem.
3. O script espera até 20 minutos, reconhece o arquivo pelo nome, manda pro branch `entrada` e dispara a coleta.
   Se você baixar depois, ele pega na hora seguinte. Sem baixar, o aviso volta no outro dia.

Só olha em Downloads os arquivos com o nome exato do documento esperado. Ele confere de hora em hora se a Câmara
atualizou a lista, mas ela diz que atualiza só uma vez por semana: o aviso sai até 1 hora depois da lista, não do documento. Notícia não vem por aqui.

Instalar (precisa do `token.sec` do passo acima): `powershell -ExecutionPolicy Bypass -File .\instalar_documentos.ps1`
Testar (mostra um aviso e não envia nada): `powershell -ExecutionPolicy Bypass -File .\documentos.ps1 -Teste`

Pra remover: `Unregister-ScheduledTask -TaskName VotoAVotoDocumentos`

## Remover o script do YouTube

Pra remover: `Unregister-ScheduledTask -TaskName MonitorCamaraCubatao` e apagar a pasta.
