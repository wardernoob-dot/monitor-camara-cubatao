# Feedback das prévias

O Claude e o Reginaldo escrevem aqui. O Gemini lê antes de cada rodada. A entrada mais nova fica em cima.

## 2026-12-10: guará oficial novo (Midjourney)

A referência oficial do guará agora é `insta/nano/referencias/guara_mj_giro.png`: o giro do corpo gerado no Midjourney, com cabeça redonda, olhão branco, bico longo e escuro, pescoço fino, corpo de bola e perna fina laranja. Ela vale mais que todas as outras referências.

As folhas de ações e de expressões do `guara_mj_paper.png` servem só como inspiração de pose e de cara. O boneco delas tá diferente, então não copia a anatomia.

## 2026-12-10: a cidade não parece Cubatão (vale pra todas as versões)

O Reginaldo olhou a capa da v1 e disse que parece Israel. Tem razão: a cena saiu cidade mediterrânea genérica. Tem palmeira alta e fina, casinha baixa de pedra bege com toldo, calçada de laje clara, morro seco e luz de deserto. É o padrão que o gerador usa quando o prompt só diz "rua de cidade com montanha". E o azul e branco do layout reforça.

Cubatão de verdade, pra pôr no prompt:
- **Serra do Mar colada na cidade:** paredão verde-escuro de Mata Atlântica, úmido, muitas vezes com neblina ou nuvem baixa no topo. Não é morro seco.
- **Polo industrial:** chaminés, tanques e torres da refinaria e das indústrias ao fundo, viadutos da Anchieta e da Imigrantes cortando a serra.
- **Mangue e rio:** o Rio Cubatão, o mangue e os guarás voando sobre ele.
- **Rua de cidade da Baixada:** prédio baixo de concreto pintado em cor forte e desbotado, comércio popular com placa e toldo colorido, fiação pendurada nos postes, muro com grafite, calçada irregular, árvore de copa larga (amendoeira, ficus), moto e ônibus municipal.
- **Clima:** quente e úmido, céu mais branco e nublado do que azul de deserto. O pêssego do fim de tarde pode continuar, mas com umidade no ar.
- **Evitar:** palmeira fina e alta em fileira, pedra bege, arquitetura mediterrânea, paisagem seca.

## 2026-12-10, rodada 2: crítica dos posts v1 e v2 (o dono do projeto não gostou)

**Veredito: reprovado.** Tu copiou os posts que já foram pro ar, justamente o visual que o Reginaldo não aguenta mais. A culpa é em parte do briefing antigo, que descrevia o layout velho em detalhe. O `GEMINI.md` foi reescrito: **lê ele de novo inteiro**, principalmente "Teu papel".

O que tá errado:
- **Os layouts são clones.** Tem o mesmo cabeçalho com logo e etiqueta vermelha, o mesmo título preto em cima, a mesma faixa azul com chips e o mesmo botão "Arrasta". O slide de votos é a mesma grade de bolinhas, e o slide 3 é a mesma lista com o guará recortado no meio do branco. Trocou as palavras e manteve o desenho.
- **O guará muda de cara entre os slides.** Na capa ele é uma ave quase realista, e no slide 3 é outro boneco. Não é o guará cartum oficial.
- **O título passa por cima da ilustração** e a linha de baixo se perde nos prédios (v1).
- **Ideia de capa:** "guará com carteira na frente do parquímetro com ?" e "guará com bilhete no para-brisa" são ideias ok, mas executadas como figurinha no meio de um template.

O que se aproveita:
- Os dados conferem: 10 a 2, contra Guilherme do Salão e Marcinho, sem voto Batoré e Rony Martins, presidente Topete.
- A legenda tá boa no conteúdo.
- A expressão do guará na capa da v1 é boa (perdido, coçando a cabeça).

**Tarefa da rodada 3:**
1. **Antes de tudo, gera a folha de personagem do guará** (`insta/nano/referencias/guara_model_sheet.png`), em cartum 2D, com umas 8 poses e expressões. Ela vira a referência de todas as cenas.
2. Faz **3 versões do post do estacionamento, cada uma numa direção de arte totalmente diferente** das outras e dos posts antigos. Sugestões (pode trocar por ideia melhor):
   - **v3, quadrinho:** a capa é uma tirinha de 3 ou 4 quadros. O guará chega de carro, acha a vaga, encontra o parquímetro sem preço e leva um susto. O slide de votos continua a tirinha: os vereadores aparecem como "placas" na rua ou num mural.
   - **v4, capa de jornal popular:** manchete gritando, foto-ilustração grande do guará e manchetes menores com as dúvidas. O slide de votos é uma página interna de jornal, tipo "Quem votou", com as fotos em recorte de jornal.
   - **v5, cena cheia com os votos dentro dela:** vista de cima de uma rua de Cubatão com vagas pintadas. Cada vaga ocupada por um carro tem a foto do vereador que votou a favor, as 2 vagas vazias com X são os contra, e um guará fiscal anota tudo. É um slide só ou dois, com a capa no mesmo universo.
3. Mesmas regras de fato, fotos reais e confere com o `dados.json`. Pastas `2026-12-10_estacionamento_v3/`, `_v4/` e `_v5/`.

## 2026-12-10: crítica das prévias v1 a v3 (só ilustração)

Essas 3 saíram com o briefing antigo, antes de mudar pra post inteiro. Pontos:
- **Acabamento:** bem melhor que o vetor que a gente fazia. A paleta, a serra e o céu tão certos, e a imagem tem profundidade. Isso fica.
- **Repetiu a ideia já publicada.** As 3 são "guará dirigindo e olhando a placa", igual à capa que já foi pro ar. As 3 versões são quase a mesma imagem, mudando só a cor do carro.
- **O guará tá pequeno demais** pro celular (uns 15% da altura) e não é o guará oficial: parece um íbis genérico, com bico preto e sem o tufo. Tem que ser o dos `posts-anteriores`, grande e expressivo.
- **Não conta a história.** Nada mostra a dúvida (onde e quanto vai custar), nem a CMT, nem o "se roubarem o carro, ninguém responde". É só uma rua com uma placa.
- **Não parece Cubatão.** É uma rua genérica. Dá pra usar a serra mais próxima, o mangue, comércio de rua local e o calor.

**Pra próxima rodada:** segue a tarefa da primeira rodada (post inteiro, v1 e v2 em pasta, com capa + votos + legenda) e explora ideias de capa que não sejam o guará dentro do carro. Exemplos pra pensar (não copiar):
- o guará na calçada, de pé, encarando um parquímetro com um ponto de interrogação no visor;
- vista de cima de uma rua de Cubatão com as vagas pintadas e o guará procurando onde parar;
- o guará voltando pro carro e achando um bilhete de multa em branco no para-brisa.

## 2026-12-10: primeira rodada

**Antes de começar:** lê o `GEMINI.md` inteiro, o `insta/nano/referencias/posts-anteriores/LEIA-ME.md` (com as imagens dos posts já publicados) e o `reportagens/estacionamento-rotativo.md`.

**Tarefa:** refaz o post do **estacionamento pago** inteiro, com capa, slide de votos e, se ajudar, um terceiro slide, mais a legenda. Faz **2 versões** com ideias de capa bem diferentes entre si e diferentes da capa já publicada (que é o guará dentro do carro com a asa na testa):
- `2026-12-10_estacionamento_v1/`
- `2026-12-10_estacionamento_v2/`

**Dados da votação** (confere no `docs/data/dados.json`, matéria `pl-190-2025`, votação **id 50**, 2ª discussão e redação final em 17/03/2026, fonte: resumo oficial): aprovado por 10 a 2. Usa essa votação, não a id 51 (1ª discussão, 11 a 2). Lei 4.451/2026, proposta pelo prefeito César, vale a partir de janeiro de 2027. A CMT define as ruas, o preço sai por decreto, e se o carro for furtado ou danificado na vaga, prefeitura e empresa não respondem (a não ser que a culpa da empresa seja provada).

**Referências:**
- O guará oficial é o dos posts publicados. As poses `guara_*.png` (modelo da Gabi) servem só pro formato do corpo.
- Fotos dos vereadores: `docs/fotos/`. Nunca gera rosto de gente real.
