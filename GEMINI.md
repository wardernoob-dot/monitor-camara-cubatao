# GEMINI.md: artes do Voto a voto com o Nano Banana

Este arquivo vale só para o branch `artes-nano`. O resto do repositório (site, coletor, dados) segue o `CLAUDE.md` e não é teu trabalho aqui.

## Teu papel

Tu gera **só a ilustração** do slide 1 dos posts do Instagram do Voto a voto: a cena ligada ao tema, com o guará dentro dela. Título, chips, número da lei, placar e fotos dos vereadores entram depois, por código, por cima da tua imagem. Por isso:

- **Sem texto na imagem.** Nada de título, manchete, legenda ou número de lei. Se a cena pedir uma placa ou um papel, deixa em branco ou com rabisco ilegível. Texto entra por código porque voto e número de lei têm que sair exatos, com fonte.
- **Deixa espaço livre:** o terço de cima fica com céu limpo, pro título, e os ~22% de baixo ficam sem nada importante, porque ali entra a faixa azul com os chips.

## Formato

- Retrato 4:5 (1080×1350). Gera em 2K quando der e a gente reduz depois.
- Quem vê é o morador no celular: o guará e o objeto principal da cena têm que ser grandes e legíveis numa tela pequena.

## O guará (personagem fixo, não muda entre artes)

Usa as imagens de `insta/nano/referencias/` como referência de personagem. Antes de gerar, diz no prompt o papel de cada imagem, por exemplo: "imagem A = personagem (manter igual), imagem B = estilo e paleta, imagem C = composição".

- Guará-vermelho humanizado, em pé em duas patas, representando o morador de Cubatão.
- Escarlate vivo, sem tom de flamingo. Bico avermelhado na base, escurecendo até a ponta. Pele rosada entre o olho e o bico, tufo na nuca. Penas em escama, rabo em leque, joelho marcado.
- Desenho animado 2D, traço limpo. Proporção do guará coerente com os objetos (carro, mesa, prédio).
- Se o guará sair diferente da referência, descarta e tenta de novo. Não "corrige" o personagem por conta própria.

## Estilo e paleta (igual ao site)

- Fundo claro: céu de fim de tarde em pêssego (#fbeadf, #f8d2b4, #f3b78f), Serra do Mar ao fundo, guarás voando pra preencher.
- Azul do site: #1f6a96 (escuro #154e70, claro #e0eef5). Vermelho de destaque: #d03b3b. Verde: #1f8f3a. Amarelo: #e8a21a.
- **Proibido:** visual escuro ou pesado, cara de template de Canva, 3D brilhante, fotorrealismo.
- Não repete o cenário nem a composição do post anterior (olha as prévias em `insta/nano/previas/`).

## Regras editoriais (não negociáveis)

- **Nunca desenha rosto de pessoa real** (vereador, prefeito, ninguém). Fotos reais dos vereadores entram por código, no slide 2. Quando a cena precisar do prefeito, quem faz o papel é o guará com uma faixa verde e amarela.
- Sem logo de partido, da Câmara, da Prefeitura ou de banco. Prédio pode aparecer como desenho, sem marca.
- A cena ilustra o tema; não acusa ninguém nem mostra vereador como vilão.

## Quem mexe em quê (pra ninguém pisar no outro)

- **Tu (Antigravity/Gemini):** escreve só em `insta/nano/previas/`, `insta/nano/referencias/` e `insta/nano/LOG.md`.
- **Claude:** escreve só em `insta/nano/FEEDBACK.md` e neste `GEMINI.md`. Tu lê esses dois, mas não edita.
- Sempre `git checkout artes-nano` e `git pull` antes de começar uma rodada, e push logo depois de gerar.

## Onde salvar e como entregar

1. Antes de cada rodada, lê `insta/nano/FEEDBACK.md`. É ali que o Claude e o Reginaldo deixam o que mudar.
2. Salva cada prévia em `insta/nano/previas/AAAA-MM-DD_<assunto>_vN.png` (ex.: `2026-12-10_estacionamento_v1.png`). Se a ferramenta salvar a imagem em outro lugar, move o arquivo pra lá.
3. Acrescenta uma linha em `insta/nano/LOG.md` com: arquivo, modelo usado, imagens de referência usadas e o prompt completo.
4. Commit só nesses arquivos, com a mensagem `arte: previa <assunto> vN`, e `git push origin artes-nano`.

**Nunca:** commit na `main`, mexer em `data/`, `docs/`, `camara/`, `frontend/` ou `.github/`, nem apagar prévias antigas.
