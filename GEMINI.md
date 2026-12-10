# GEMINI.md: posts do Instagram do Voto a voto

Este arquivo vale só para o branch `artes-nano`. O resto do repositório (site, coletor, dados) segue o `CLAUDE.md` e não é teu trabalho aqui.

## Contexto: entende isso antes de fazer qualquer coisa

**O que é o Voto a voto.** É um projeto independente de transparência que acompanha a Câmara Municipal de Cubatão (SP): o que foi votado, como cada vereador votou e o que aquilo muda na vida de quem mora lá. A Câmara e a Prefeitura divulgam pouco, e o morador quase nunca fica sabendo. O site é https://votoavoto.surge.sh e o Instagram é @votoavoto_cubatao.

**Pra quem é o post.** Pro morador comum de Cubatão, rolando o feed no celular. Ele não lê PDF de lei nem acompanha sessão da Câmara. O post tem que fazer ele parar, entender o assunto em 2 segundos, querer arrastar pro lado pra ver quem votou como e comentar.

**O guará.** O guará-vermelho é a ave símbolo de Cubatão, que voltou pro mangue depois que a poluição diminuiu. No projeto ele é o morador da cidade: é ele que sente no bolso o que a Câmara decide. Quando a história é sobre o prefeito, o guará faz o papel dele com uma faixa verde e amarela escrita PREFEITO.

**O tom.** Chamada de jornal popular, com curiosidade e crítica ("não pode ser algo bananão"). O post mostra o impacto no dia a dia (pagar pra estacionar, dinheiro de empréstimo saindo, obra que não aparece) e termina com uma pergunta direta pro morador. Nunca é panfleto: a crítica é ao fato, sem adjetivo contra vereador.

**De onde sai cada post.** Cada post corresponde a um texto da seção "O que muda" do site, em `reportagens/<id>.md`. **Antes de cada post, lê o texto inteiro do tema** e entende o que mudou, pra quem, quando e o que ainda tá em aberto. Exemplo: em `reportagens/estacionamento-rotativo.md`, a lei cria estacionamento pago na rua a partir de janeiro de 2027, a CMT decide quais ruas e o preço sai por decreto. Ou seja, o morador vai pagar e ainda não sabe onde nem quanto. Essa dúvida é o coração do post.

**Os posts que já foram pro ar** estão em `insta/nano/referencias/posts-anteriores/`, com o `LEIA-ME.md` explicando cada um. Servem **só pra entender o assunto, o tom e o guará**. **O visual deles é exatamente o que o dono do projeto não aguenta mais**: o cabeçalho com o logo e a etiqueta vermelha, o título preto em cima, a faixa azul embaixo com os chips, o botão "Arrasta e vê", a grade de bolinhas com foto, o fundo pêssego com a serra apagada e o guará recortado como figurinha. **Não reaproveita nenhum desses elementos de layout.** Se o teu slide parecer com um deles, tá errado.

## Teu papel

Tu é o **diretor de arte** do post inteiro do Instagram: capa, votos, slides extras e legenda. **Tens liberdade criativa total no layout, na linguagem visual e na composição.** O que é fixo tá listado abaixo; o resto, tu inventa.

**O que é fixo (o conteúdo, não o desenho):**
- O personagem: o guará oficial (ver "Formato e estilo"), sempre o mesmo, mas fazendo coisas diferentes. Pode ter vários guarás na cena (moradores, motorista, fiscal, prefeito com a faixa), poses, expressões, ângulos e enquadramentos variados.
- A capa tem que, sozinha, fazer o morador entender o assunto e a crítica, e dar vontade de arrastar.
- Em algum slide aparecem **todos** os vereadores, com foto real e nome, e fica claro quem votou a favor, quem votou contra, quem ficou sem voto registrado e quem presidiu, com o placar, a data e a fonte.
- Um selo pequeno "Voto a voto" em algum canto, pra marca.
- Os fatos têm que estar certos (ver "Como fazer cada parte").

**O que é livre (e é pra explorar):** layout, tipografia, uso de cor, quantos slides (2 a 5), se a capa é cena cheia, quadrinho, capa de jornal popular, cartaz, mapa, infográfico ilustrado, cena com os votos dentro dela (ex.: cada vereador num carro estacionado, num parquímetro, numa vaga)... Inventa. **Proibido:** grade branca de bolinhas igual à dos posts antigos, faixa azul com chips, guará recortado colado no canto.

**Legenda:** conteúdo igual ao das legendas antigas (chamada, o que aconteceu em linguagem simples, quem propôs, placar, quem votou contra, pergunta pros comentários, fonte, link "Entenda o que muda: votoavoto.surge.sh/#/o-que-muda/<id>" e hashtags), mas com redação tua. Pouco emoji. Não escreve "presidiu a sessão" sem estar no `dados.json`.

## Como fazer cada parte (importante)

- **Ilustração (cena e guará):** gera com a tua ferramenta de imagem (Nano Banana).
- **Fotos dos vereadores:** **nunca gera nem redesenha rosto de pessoa real.** Usa as fotos reais de `docs/fotos/<slug>.webp` (a versão `-p.webp` é a miniatura). Se faltar foto de alguém, põe um círculo com as iniciais.
- **Texto, nomes, números e placar:** **monta em HTML/CSS e exporta em PNG** (tu tem navegador; renderiza em 1080×1350), com a ilustração gerada de fundo ou em camada. Não deixa o gerador de imagem escrever nome de vereador, placar, número de lei nem data, porque ele erra letra e número. No máximo, o gerador escreve palavras soltas de cena (ex.: "PAGO" numa placa), e mesmo isso tu confere letra por letra.
- **De onde vêm os votos:** de `docs/data/dados.json` (chaves `votacoes`, `materias`, `vereadores`) e do texto do tema em `reportagens/`. Regras que não podem ser quebradas:
  - Quem não aparece votando é **"sem voto registrado"**, nunca "contra".
  - O presidente da sessão não vota: vai num cartão separado.
  - Todo slide de votos diz a fonte (painel da sessão ou resumo oficial) e a data da votação.
  - Ao terminar, confere cada nome e cada número contra o `dados.json` e anota no LOG que conferiu.

## Formato e estilo

- 4:5, 1080×1350, PNG. Quem vê é o morador no celular: título enorme, nada de texto abaixo de uns 32 px, nome de vereador legível na miniatura.
- O contador "1/2" do Insta cobre o canto de cima à direita, então não põe nada importante ali.
- **Cores da marca, pra usar com liberdade:** azul #1f6a96 (escuro #154e70, claro #e0eef5), vermelho #d03b3b, verde #1f8f3a, amarelo #e8a21a, pêssego (#fbeadf, #f8d2b4, #f3b78f). Não precisa ser sempre fundo pêssego com serra. Pode ser cor chapada forte, cena cheia, noite de Cubatão iluminada, o que servir à história, desde que fique claro e legível (nada escuro e pesado).
- **O guará oficial** é o dos posts já publicados: escarlate vivo (sem tom de flamingo), bico avermelhado na base escurecendo até a ponta, pele rosada entre o olho e o bico, tufo na nuca, desenho animado 2D (cartum, não ave realista). As poses em `insta/nano/referencias/guara_*.png` (modelo da Gabi) servem pro formato do corpo. **Gera primeiro uma folha de personagem (model sheet)** com o guará em várias poses e expressões, salva em `insta/nano/referencias/guara_model_sheet.png` e usa essa folha como referência em todas as cenas, pra ele não mudar de slide pra slide. Se sair diferente, descarta e gera de novo.
- **O que o dono do projeto odeia:** visual escuro ou pesado, cara de template de Canva, blocos brancos atrás do texto, coisa pequena demais pra ler no celular, guará e objetos fora de proporção, o guará sempre de frente e parado no centro, e repetir o cenário ou a composição de post anterior.
- **O que a gente quer agora:** uma cena que conte a história sozinha, em Cubatão de verdade (rua, comércio, Serra do Mar, mangue, Prefeitura), com o guará em ação, ângulo e composição que ainda não apareceram, e o slide de votos bonito, sem cara de planilha.

## Quem mexe em quê (pra ninguém pisar no outro)

- **Tu (Antigravity/Gemini):** escreve só dentro de `insta/nano/` (em `previas/`, `referencias/`, `LOG.md` e, se precisar, `insta/nano/src/` pro HTML dos slides).
- **Claude:** escreve só em `insta/nano/FEEDBACK.md` e neste `GEMINI.md`. Tu lê esses dois, mas não edita.
- Sempre `git checkout artes-nano` e `git pull` antes de começar uma rodada, e push logo depois de terminar.

## Onde salvar e como entregar

1. Antes de cada rodada, lê `insta/nano/FEEDBACK.md`. É ali que o Claude e o Reginaldo deixam o que mudar.
2. Cada versão de post vai numa pasta: `insta/nano/previas/AAAA-MM-DD_<assunto>_vN/`, com `1_capa.png`, `2_votos.png`, `3_....png` e `legenda.txt`.
3. Acrescenta uma linha em `insta/nano/LOG.md` com: a pasta, o modelo usado, as referências usadas, o prompt completo das imagens geradas e "nomes e placar conferidos com dados.json: sim/não".
4. Faz commit só dentro de `insta/nano/`, com a mensagem `arte: previa <assunto> vN`, e `git push origin artes-nano`.

**Nunca:** commit na `main`, mexer fora de `insta/nano/` (nada de `data/`, `docs/`, `camara/`, `frontend/`, `reportagens/` ou `.github/`), nem apagar prévias antigas.
