# GEMINI.md: posts do Instagram do Voto a voto

Este arquivo vale só para o branch `artes-nano`. O resto do repositório (site, coletor, dados) segue o `CLAUDE.md` e não é teu trabalho aqui.

## Contexto: entende isso antes de fazer qualquer coisa

**O que é o Voto a voto.** É um projeto independente de transparência que acompanha a Câmara Municipal de Cubatão (SP): o que foi votado, como cada vereador votou e o que aquilo muda na vida de quem mora lá. A Câmara e a Prefeitura divulgam pouco, e o morador quase nunca fica sabendo. O site é https://votoavoto.surge.sh e o Instagram é @votoavoto_cubatao.

**Pra quem é o post.** Pro morador comum de Cubatão, rolando o feed no celular. Ele não lê PDF de lei nem acompanha sessão da Câmara. O post tem que fazer ele parar, entender o assunto em 2 segundos, querer arrastar pro lado pra ver quem votou como e comentar.

**O guará.** O guará-vermelho é a ave símbolo de Cubatão, que voltou pro mangue depois que a poluição diminuiu. No projeto ele é o morador da cidade: é ele que sente no bolso o que a Câmara decide. Quando a história é sobre o prefeito, o guará faz o papel dele com uma faixa verde e amarela escrita PREFEITO.

**O tom.** Chamada de jornal popular, com curiosidade e crítica ("não pode ser algo bananão"). O post mostra o impacto no dia a dia (pagar pra estacionar, dinheiro de empréstimo saindo, obra que não aparece) e termina com uma pergunta direta pro morador. Nunca é panfleto: a crítica é ao fato, sem adjetivo contra vereador.

**De onde sai cada post.** Cada post corresponde a um texto da seção "O que muda" do site, em `reportagens/<id>.md`. **Antes de cada post, lê o texto inteiro do tema** e entende o que mudou, pra quem, quando e o que ainda tá em aberto. Exemplo: em `reportagens/estacionamento-rotativo.md`, a lei cria estacionamento pago na rua a partir de janeiro de 2027, a CMT decide quais ruas e o preço sai por decreto. Ou seja, o morador vai pagar e ainda não sabe onde nem quanto. Essa dúvida é o coração do post.

**Os posts que já foram pro ar** estão em `insta/nano/referencias/posts-anteriores/`, com as imagens originais e o `LEIA-ME.md` explicando cada slide e trazendo a legenda completa. **Lê esse LEIA-ME inteiro.** Ali tá a ideia, a estrutura e o que deu errado. Não é pra copiar: a gente tá refazendo porque o dono do projeto não gostou do resultado artístico.

## Teu papel

Tu faz **o post inteiro do Instagram**, não só a ilustração. É um carrossel com todos os slides prontos pra publicar, mais a legenda.

**Estrutura do carrossel (mínimo 2 slides, até 4):**
1. **Capa.** Uma ilustração que conta a história, com o guará fazendo alguma coisa ligada ao tema. Tem chapéu (ex.: "Mexe no bolso"), título grande com a palavra-chave em destaque, pergunta provocativa pro morador, os fatos-chave curtos (quem propôs, quando começa, o que falta) e a chamada pra arrastar ("Arrasta e vê quem votou").
2. **Votos.** "Como cada um votou", com a foto e o nome de **todos** os vereadores: a favor, contra, sem voto registrado e o presidente. Contra e a favor têm que ficar bem separados. Leva a fonte do voto.
3. **Extras (opcional).** "E agora?", linha do tempo, o que já se sabe e o que falta. Só entra se ajudar a contar a história.

**Legenda:** segue o modelo das legendas do `LEIA-ME.md`. Abre com uma pergunta ou chamada, conta o que aconteceu em linguagem simples, diz quem propôs e o placar, cita quem votou contra (ou a favor, conforme a história), faz uma pergunta pros comentários, põe a fonte e o link "Entenda o que muda: votoavoto.surge.sh/#/o-que-muda/<id>" e as hashtags. Pouco emoji.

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
- **Paleta do site:** fundo claro com céu de fim de tarde em pêssego (#fbeadf, #f8d2b4, #f3b78f), Serra do Mar e guarás voando. Azul #1f6a96 (escuro #154e70, claro #e0eef5), vermelho de destaque #d03b3b, verde #1f8f3a, amarelo #e8a21a.
- **O guará oficial** é o dos posts já publicados: escarlate vivo (sem tom de flamingo), bico avermelhado na base escurecendo até a ponta, pele rosada entre o olho e o bico, tufo na nuca, desenho animado 2D. As poses em `insta/nano/referencias/guara_*.png` (modelo da Gabi) servem pro formato do corpo. Ele tem que ser o mesmo personagem em todos os slides e posts; se sair diferente, descarta e gera de novo.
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
