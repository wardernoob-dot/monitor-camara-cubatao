# Skills de terceiros: de onde vieram

As 5 skills do projeto (`conferir-coleta-do-dia`, `revisar-regra-de-voto`, `validar-painel`, `conferir-fonte`, `clareza-pro-leitor`) são nossas. As outras abaixo são copiadas de repositórios públicos, fixadas no commit indicado. Instaladas em 2026-11-22.

## Regras

1. Nada de atualização automática. Atualizar = copiar a pasta de novo de um commit novo, ler o diff inteiro e trocar o commit nesta tabela.
2. Toda pasta mantém a licença original (`LICENSE` ou `LICENSE.txt`).
3. Antes de subir skill nova ou atualizada: `skill-scanner scan-all .claude/skills --use-behavioral` (pacote `cisco-ai-skill-scanner`) e leitura humana do SKILL.md e dos scripts.
4. Skill de terceiro não roda em workflow do Actions com secret ou `contents: write`.
5. Quando uma skill de terceiro disser algo que contraria o `CLAUDE.md` (regras de voto, imparcialidade, fonte), vale o `CLAUDE.md`.

## Origem

| Pasta | Repositório | Commit | Licença | Observação |
|---|---|---|---|---|
| `web-quality-audit`, `accessibility`, `seo`, `performance`, `core-web-vitals`, `best-practices` | [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) | `afa8da9` (2026-08-24) | MIT | 1 script, sem rede. O guia de SEO pressupõe rotas indexáveis; o `HashRouter` limita o ganho |
| `fact-check-workflow`, `source-verification`, `data-journalism`, `web-archiving`, `page-monitoring`, `newsletter-publishing`, `visual-explainer` | [jamditis/claude-skills-journalism](https://github.com/jamditis/claude-skills-journalism) | `a6383bd` (2026-11-11) | MIT | Escritas para redação dos EUA. `visual-explainer` traz o mermaid 11.16.0 empacotado em `templates/vendor/` (sha256 confere com `SHA256SUMS`). **Modificado:** removidos `commands/share-page.md` e `scripts/share.sh` e a seção que os descrevia no SKILL.md, porque publicavam a página gerada numa URL pública da Vercel |
| `property-based-testing`, `supply-chain-risk-auditor`, `differential-review`, `audit-context-building` | [trailofbits/skills](https://github.com/trailofbits/skills) | `149d7b2` (2026-11-12) | CC-BY-SA 4.0 | Modificar = compartilhar sob a mesma licença. `supply-chain-risk-auditor` usa `gh` e `pip-audit` |
| `webapp-testing`, `skill-creator`, `frontend-design` | [anthropics/skills](https://github.com/anthropics/skills) | `e4bb5d9` (2026-11-16) | Apache-2.0 (LICENSE.txt de cada pasta) | `skill-creator` roda `claude -p` em subprocesso |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `b49177d` (2026-11-18) | Apache-2.0 | O lançador baixa um binário do GitHub Releases e confere o sha256 em `scripts/engine-checksums.txt`. O hook de detector só liga com `/impeccable hooks on` |
| `design-taste-frontend` | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) `skills/taste-skill` | `952435f` (2026-11-27) | MIT (LICENSE copiado da raiz do repo) | Instalada em 2026-12-10 a pedido do dono do projeto. 40 MB e 1.631 arquivos (fotos, ícones e componentes de exemplo em `assets/`). Declara um hook `Stop` no SKILL.md que roda `scripts/gate.mjs` ao fim de cada resposta; sem `.taste-skill/build.json` na pasta, o gate sai na hora (exit 0). Precisa de Node 22+ e Chrome. Os scripts só acessam CDN do jsdelivr, Wikimedia, Picsum, Unsplash e Overpass (mapas). Feita para site comercial: as regras dela ("o que é vendido", foto de banco) não valem contra o `CLAUDE.md` |
| `huashu-design` | [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design) (raiz) | `43dc901` (2026-12-11) | MIT | Instalada em 2026-12-10 a pedido do dono do projeto, pros posts do Insta: tem módulo de carrossel de imagem e texto (`references/modules/xiaohongshu.md`), regra de mostrar 3 direções antes de executar e guia de crítica (`references/critique-guide.md`). Em chinês. Copiada **sem** os 43 arquivos de áudio e vídeo (`*.mp3`, `*.wav`, `*.mp4`, trilha e efeitos de vídeo), que baixariam de 89 MB pra 22 MB; o que depende deles (narração, vídeo) não funciona aqui. Scripts opcionais chamam serviços externos só com chave do usuário (OpenAI e Together pra imagem, ByteDance/Volcengine pra voz) |
| `hallmark` | [Nutlope/hallmark](https://github.com/Nutlope/hallmark) `skills/hallmark` | `04977e1` (2026-11-11) | MIT (LICENSE copiado da raiz) | Instalada em 2026-12-10 a pedido do dono do projeto. Anti-cara-de-IA: sorteia uma direção de tipo e cor por trabalho e tem um linter de "slop". Feita pra página web; vale como piso de tipografia nos posts. Sem hook. `imagegen.mjs` só chama a Together com chave do usuário |
| `banner-design` | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) `.claude/skills/banner-design` | `95b29e8` (2026-12-10) | MIT (LICENSE copiado da raiz) | Instalada em 2026-12-10 a pedido do dono do projeto: banner e post de rede social (Instagram incluso) com várias direções de arte. Só texto, sem script |
| `grill-me`, `grilling`, `grill-with-docs`, `improve-codebase-architecture`, `codebase-design`, `prototype`, `diagnosing-bugs` | [mattpocock/skills](https://github.com/mattpocock/skills) | `abeeaf9` (2026-11-19) | MIT | `grill-me` depende de `grilling`; `improve-codebase-architecture` usa `codebase-design` |
| `break-ui`, `review-animations`, `remove-animations`, `find-animation-opportunities`, `emil-design-eng`, `learn-taste`, `choreograph` | [emilkowalski/skills](https://github.com/emilkowalski/skills) | `64eb3de` (2026-11-15) | MIT | Só markdown |
| `scrollytelling-and-parallax-data-visualization`, `visualization-strategy-and-critique`, `statistical-and-uncertainty-visualization`, `accessibility-and-inclusive-visualization`, `testing-data-visualizations`, `react-and-nextjs-data-visualization`, `_dataviz-compartilhado/` | [openai/plugins](https://github.com/openai/plugins) `plugins/build-web-data-visualization` | `981b02c` (2026-11-18) | MIT (declarado no `plugin.json`; o repo não tem arquivo LICENSE) | Escritas para o Codex. **Modificado:** os caminhos `../../references/` e `../../assets/` viraram `../_dataviz-compartilhado/...`. Citam outras skills do plugin que não instalamos; essas referências ficam soltas |

## Scan de 2026-11-22

`cisco-ai-skill-scanner` com análise estática e comportamental em cada pasta. No `visual-explainer` a análise estourou o tempo por causa do mermaid de 3,5 MB, então foi conferido à mão. 35 de 41 skills saíram limpas ou só com INFO. Os 5 achados HIGH/CRITICAL foram lidos no código e nenhum é malicioso:

| Skill | Achado | Leitura |
|---|---|---|
| `skill-creator` | CRITICAL `COMMAND_INJECTION_OS_SYSTEM` em `eval-viewer/generate_review.py:291` | Falso positivo: `subprocess.run(["lsof", "-ti", f":{port}"])` em lista, sem shell |
| `webapp-testing` | HIGH `shell=True` em `scripts/with_server.py:69` | Real, mas por design: roda o comando de servidor que a própria pessoa passa (`--server "npm run dev"`). Nunca passar texto vindo de documento ou página |
| `page-monitoring`, `web-archiving` | HIGH `ACTIVE_DYNAMIC_EXECUTION` | Exemplos de código no markdown (`twarc2`, `archivebox`) com `subprocess` em lista. Nada roda sozinho |
| `impeccable` | HIGH `PROMPT_INJECTION_CONCEALMENT` em `reference/craft.md:5` | A frase manda não dizer ao usuário que ele precisa chamar `craft` (roteamento de comando), não esconde ação. Os 22 MEDIUM de rede são `fetch` para `localhost` com token no modo live |

## Avaliadas e não instaladas

- `Leonxlnx/taste-skill`: avaliada aqui em 2026-11-22 e deixada de fora; instalada depois, em 2026-12-10 (ver tabela e scan abaixo).
- `coreyhaines31/marketingskills`, `vercel-labs/agent-skills`, `nextlevelbuilder/ui-ux-pro-max`, `hardikpandya/stop-slop`: aproveitar adaptando, não copiar cru.
- `promptfoo`: scripts do plugin ainda não auditados.

## Scan de 2026-12-10 (`design-taste-frontend`)

`skill-scanner scan` deu 439 achados (251 CRITICAL, 43 MEDIUM, 144 LOW). Lidos por amostra no código, nenhum é malicioso:

| Achado | Leitura |
|---|---|
| 231 CRITICAL `COMMAND_INJECTION_EVAL` (quase todos em `scripts/consistency.mjs`) | Falso positivo: é `tab.eval(...)`, que roda JavaScript dentro da página aberta no Chrome headless pra medir layout, não `eval` no Node |
| 20 CRITICAL `COMMAND_INJECTION_JS_CHILD_PROCESS` | Por design: `spawn`/`execFileSync` em lista, pra abrir o Chrome headless e o próprio Node do gate. Sem shell |
| 11 MEDIUM `prompt_injection_unicode_steganography` | Falso positivo: bytes aleatórios dentro de fotos `.jpg`/`.webp` |
| 2 MEDIUM `ASSET_PROMPT_INJECTION` em `assets/ui/ui.js` | Falso positivo: comentário de código com "from now on" |
| `UNDECLARED_NETWORK_DESTINATION` | Fontes públicas de mapa e foto (Overpass, Wikimedia, Unsplash) |

## Scan de 2026-12-10 (`huashu-design`, `hallmark`, `banner-design`)

| Skill | Resultado do `skill-scanner` | Leitura |
|---|---|---|
| `banner-design` | 0 achados | Só markdown |
| `huashu-design` | 6 CRITICAL, 74 MEDIUM | CRITICAL: `execFileSync`/`spawnSync` em lista pra rodar ffmpeg e a própria narração, sem shell. MEDIUM: binários (fotos e fontes), bytes de imagem lidos como "esteganografia", e requisições de rede dos scripts opcionais de imagem e voz, que só rodam com chave do usuário. Nenhum envio pra servidor do autor (o site dele aparece só no User-Agent do baixador de imagens) |
| `hallmark` | 20 CRITICAL, 3 MEDIUM | `spawnSync(process.execPath, ...)` rodando o próprio linter, `npm root -g` pra achar o Playwright, `page.$eval` no Chrome headless. Rede: Together (imagem, com chave do usuário) e GitHub (tema). Nada malicioso |
