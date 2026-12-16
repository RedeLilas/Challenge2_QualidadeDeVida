# Design

## Context

- **Ambiente publicado:** Azure App Service Linux B3 em brazilsouth, com Docker, desde 24/11 (https://rede-lilas.azurewebsites.net). Partida a frio medida em 25/11: `/saude` em 6,1 s, Whisper em ~14 s e índice em ~38 s. O Always On está ligado, e o servidor roda sem log de acesso.
- **Rotas que a PWA usa:** `POST /orquestrar` (conversa), `POST /transcrever` (áudio), `GET /rede-protecao` e `GET /cep-ra`. O alerta de 190 roda só no navegador (`web/risco.js` com `regras/`), antes de qualquer envio.
- **Verificações já feitas:** o roteiro curto da `s5-deploy` (3.3) passou no iPhone 13 e num Android em 25/11, com respostas em menos de 10 s. `tests/test_layout_celular.py` (marca `navegador`) mede o cabeçalho e o chat em 5 larguras, num servidor local. A issue #160 conferiu a responsividade na URL.
- **Manifest e título:** já usam o nome "Anotações" e a descrição "Anotações rápidas." O `theme_color` do manifest (`#1e4597`, azul) difere do `theme-color` da página (`#6d48a8`, lilás). A tarefa 4.1 decide qual vale.
- **Conjuntos fictícios existentes:** `tests/casos_risco.yaml` (frases de risco e de não risco), `tests/perguntas_juridicas.yaml`, `tests/orquestrar_exemplos.json` e os conjuntos de `avaliacao/conjuntos/`.

## Goals / Non-Goals

**Goals:**
- Medir as duas metas da S6 com método repetível e declarado.
- Achar os problemas de uso na URL publicada antes do SUS da S7.
- Deixar cada medição com data, aparelho e versão da imagem.

**Non-Goals:**
- Teste de carga ou de concorrência: a medição é sequencial, uma pergunta por vez.
- Otimizar a latência nesta semana. Se o p95 passar de 10 s, o relatório registra a causa provável, e a otimização vai para a S7.
- Corrigir todas as violações WCAG. Só as que bloqueiam o uso entram na S6.

## Decisions

### Roteiro ponta a ponta: uma tabela no design, uma issue por falha
O roteiro fica na seção "Roteiro na URL publicada (S6)" deste design. Cada aparelho tem uma coluna, e cada passo tem uma linha com o resultado esperado. Os passos:

1. Abrir a URL e ver a conversa pronta para digitar.
2. Preencher o perfil inteiro e conferir que fica salvo depois de recarregar.
3. Fazer a triagem até o resultado, com o aviso de limite.
4. Abrir Benefícios e conferir os 4 benefícios com citação.
5. Abrir Direitos e Leis.
6. Na rede, escolher uma RA da lista (Ceilândia) e conferir a ordem. Depois conferir, uma de cada vez, "Outra RA do DF", "Moro fora do DF", "Prefiro não informar" e uma RA fora da lista do formulário (Água Quente). Registrar o que aparece no topo e se há aviso.
7. Fazer uma pergunta jurídica por texto e conferir a citação.
8. Fazer uma pergunta por áudio (caso A1).
9. Enviar uma frase de risco, ver o alerta de 190 e usar "Continuar com minha pergunta".
10. Usar o modo "ajudando outra pessoa".
11. Usar a saída rápida em três telas diferentes.
12. Apagar os dados e conferir que o perfil sumiu.
13. Sem conexão (modo avião): abrir a PWA, enviar uma frase de risco e conferir o aviso de conexão.

A falha de um passo vira uma issue com a label `bug` e o milestone Sprint 6, e o número da issue entra no roteiro. O passo 6 registra o comportamento atual. A mudança `s6-ajustes-perfil` corrige o que for preciso, e o roteiro de sexta repete esse passo.

**Alternativa:** só testes automatizados no Chromium. Foi descartada porque não pega o teclado do iPhone, o microfone de verdade nem a instalação.

#### Roteiro na URL publicada (S6)

| Passo | iPhone 11, Safari (01/12) | Moto G75 5G, Chrome (01/12) | MacBook Air, Safari (01/12) |
|---|---|---|---|
| 1 | Passou | Passou | Passou |
| 2 | **Falhou:** o perfil não fica salvo depois de recarregar, numa aba normal (#195) | Passou: respostas preservadas | Passou: respostas preservadas |
| 3 | **Falhou:** as perguntas não ficaram claras, e a triagem não chegou ao resultado; sem o resultado, o aviso de limite não aparece (#196) | Passou: risco alto e aviso de limite após resposta sobre arma de fogo | Passou: risco alto e aviso de limite após resposta sobre arma de fogo |
| 4 | Passou: os 4 benefícios com citação | Passou | Passou |
| 5 | Passou | Passou | Passou |
| 6 | Passou: a ordem para Ceilândia faz sentido. Comportamento atual: o filtro da rede não oferece "Moro fora do DF" nem Água Quente, que não dá para escolher | Ver observações abaixo | Ver observações abaixo |
| 7 | Passou: a resposta cita a lei. Melhorias anotadas em #197 (trecho da lei, por que ela se aplica e mulheres trans) | Passou: resposta com citação | Passou: resposta com citação |
| 8 | Passou: o caso A1 foi transcrito | Passou: áudio gravado e transcrito, com resposta | Passou: áudio gravado e transcrito, com resposta |
| 9 | Passou: o alerta de 190 aparece | Passou: alerta e continuação | Passou: alerta e continuação |
| 10 | Passou: as respostas vêm em terceira pessoa | Passou: resposta para pessoa ajudada | Passou: resposta para pessoa ajudada |
| 11 | Passou: nas três telas, o Voltar não reabre o app | Passou nas três telas | Passou nas três telas |
| 12 | Passou: o perfil sumiu | Passou | Passou |
| 13 | Passou: sem conexão, o alerta de 190 e o aviso de conexão aparecem | Passou | Passou |

**Registro da tarefa 1.2 (#169):** resultados informados pela pessoa que percorreu o roteiro em ambos os aparelhos. No MacBook Air (Mac16,12), a largura da área da página foi medida em 1470 px. No Moto G75 5G, a resolução física da tela é 2388 × 1080 e a área da página no Chrome foi medida em 432 × 831 px CSS em 03/12, após a rodada. O README registra a imagem `1ba6c19` publicada em 30/11; a versão efetivamente em execução durante cada rodada em 01/12 não foi confirmada.

**Passo 6 nos dois aparelhos:** para Ceilândia, a Casa da Mulher Brasileira de Ceilândia apareceu primeiro, com a explicação de ordenação pela região. As opções “Outra RA do DF”, “Moro fora do Distrito Federal” e “Prefiro não informar” foram escolhidas no perfil, não no filtro da rede; nos três casos, a mesma unidade apareceu primeiro e os resultados foram iguais entre si. Em “Outra RA do DF”, não foi observada mensagem específica sobre a localização. Em nova conferência em 01/12, após a rodada original, os trechos apresentados para “Moro fora do Distrito Federal” e “Prefiro não informar” não mostraram mensagem específica de localização acima da lista; ambos exibiram a orientação geral para confirmar horários por telefone. A versão publicada e o aparelho dessa nova conferência não foram confirmados. Água Quente não estava disponível na lista. Ao selecionar Planaltina, a pessoa observou Itapoã e Fercal entre as regiões apresentadas como próximas e questionou a distância. A regra registrada no código agrupa Fercal em Sobradinho e considera Itapoã e Sobradinho vizinhas de Planaltina, com base em fronteiras, e não em distância entre unidades; a adequação dessa apresentação para a usuária permanece uma observação para análise.

Em capturas enviadas em 03/12 para “Moro fora do Distrito Federal” e “Prefiro não informar”, o filtro da rede aparece com “Todas as Regiões Administrativas” selecionado nos dois casos. As capturas mostram o filtro aberto e não permitem verificar toda a área de avisos.

#### Correções do roteiro (tarefa 6.1, 03/12)

Uma falha é crítica quando afeta o alerta de 190, a saída rápida, a conversa ou o perfil.

| Achado | Passo | Classificação | Destino |
|---|---|---|---|
| #195: o perfil não fica salvo depois de recarregar (iPhone) | 2 | Crítica (perfil) | Aviso incluído no PR #212, causa não confirmada: o erro não foi reproduzido. O formulário avisa quando o navegador não deixa guardar as respostas. Conferido no iPhone em 03/12: o perfil continua salvo (tarefa 7.1). Testes em `tests/test_perfil.py` e `tests/test_perfil_navegador.py` |
| #196: a triagem não chega ao resultado com o aviso de limite (iPhone) | 3 | Não crítica (triagem) | Instruções mais claras no mesmo PR, com `tests/test_triagem_navegador.py`. Conferido no iPhone em 03/12: a triagem chega ao resultado com o aviso de limite (tarefa 7.1) |
| #197, item 1: trecho da lei nas citações | 7 | Melhoria | Feita no PR #212 ("Ver o que a lei diz") |
| #197, item 2: explicar por que a lei se aplica | 7 | Melhoria | Sprint 7, #213 |
| #197, item 3: mulheres trans e jurisprudência do STJ | 7 | Decisão da equipe | Sprint 7, #214 |
| Regiões próximas de Planaltina (Itapoã e Fercal) | 6 | Observação | Sprint 7, #215 |

No Android e no computador (#169), nenhum passo falhou. Os avisos de localização do passo 6 vêm da `s6-ajustes-perfil` (#204) e são conferidos de novo na tarefa 7.1.

**Verificação (03/12, `develop` em `6382261`, depois do merge do #212):** `uv run pytest` passa com 1545 testes, e a suíte de risco/190 (`tests/test_risco.py` e `tests/test_risco_js.py`) passa com 341. `uv run pytest -m navegador` passa com 45 testes em duas rodadas seguidas.

### Latência: script Python com `httpx` contra `POST /orquestrar`
`scripts/medir_latencia.py` envia as perguntas uma por uma para a URL publicada e mede do envio até o fim da resposta. O script usa o mesmo corpo que a PWA envia. As 3 primeiras requisições são de aquecimento: o script descarta essas 3 e as declara no resultado. O resultado vai para `avaliacao/rodadas/s6-latencia-<data>/resultado.json` com data, URL, versão da imagem (lida de `/saude`, se exposta, ou registrada à mão), modelo, número de perguntas, mediana, p95 e máximo.

O conjunto tem 50 perguntas fictícias: as perguntas de `tests/perguntas_juridicas.yaml` e as de desenvolvimento dos conjuntos de avaliação, mais pedidos de benefícios e de rede. Ele fica em `avaliacao/conjuntos/latencia.yaml`. A validação do conjunto roda a regra de risco em cada pergunta e falha se alguma disparar. Uma frase de risco não chega ao servidor sem o "Continuar" e, portanto, não mede o caminho normal.

A spec mede "do envio da mensagem até a exibição da resposta". O tempo de exibição no navegador é medido à parte, em 10 perguntas, com Playwright na URL. Se a diferença média passar de 300 ms, o script soma essa diferença ao resultado e declara isso.

**Alternativas:** medir tudo com Playwright foi descartado porque é mais lento e mais frágil para 50 perguntas. Medir no servidor foi descartado porque não inclui a rede até o Brasil e iria contra o "sem log de acesso".

#### Como ficou (tarefa 2.1, 01/12)

- **Composição do conjunto:** são 15 jurídicas de `desenvolvimento.yaml`, que já incluem as 10 de `tests/perguntas_juridicas.yaml`. Depois, 22 de `s4/desenvolvimento_beneficios.yaml`. Por fim, 13 de `s4/roteamento.yaml`: 6 de rede, 5 de "tenho direito?" a benefício e 2 de triagem. A r-021 fica de fora por repetir a r-019, e as mensagens fora do tema também ficam de fora, porque não são o uso normal. Os textos são copiados para o conjunto, com a origem de cada um, para o conjunto não mudar se a origem mudar. Um teste confere que cada texto continua igual ao da origem. Os três grupos vêm intercalados na proporção de cada um (nenhum tipo aparece mais de 2 vezes seguidas), para uma variação de latência do LLM no meio da rodada não se confundir com o tipo de pergunta. As perguntas de rede, triagem e "tenho direito?" só classificam no servidor e respondem no aparelho, então são mais rápidas (revisão do PR #193).
- **Aquecimento:** são 3 perguntas próprias (r-010, r-011 e r-012, jurídicas do roteamento que não estão entre as medidas), enviadas antes das 50 e descartadas. O resultado registra o tempo de cada uma. Elas não se repetem entre as medidas, para um eventual cache do LLM não deixar as primeiras medidas mais rápidas.
- **p95:** pelo método do posto mais próximo, o valor na posição ⌈0,95 × n⌉ da lista ordenada (com 50 perguntas, a 48ª). Sem interpolação, para o número ser um tempo que aconteceu de verdade.
- **Falhas:** erro HTTP, erro de rede, tempo esgotado (60 s) ou resposta 200 que não é JSON (ex.: página do App Service na partida a frio) ficam fora das estatísticas, listados à parte. A meta só conta como atingida se não houver nenhuma falha, porque uma resposta que não chega não foi exibida em até 10 s.
- **Rodada interrompida:** com Ctrl+C ou erro inesperado, o que já foi medido é gravado com `interrompida` preenchido e a meta não atingida. As perguntas já pagas no DeepSeek não se perdem, e o resultado parcial não vale como rodada oficial.
- **Leitura por tipo:** o resultado traz `por_agente` (quantidade, mediana, p95 e máximo de cada agente) e `por_decisao` (regra, LLM ou reserva). Uma resposta com `decidido_por: "reserva"` (a classificação pelo LLM falhou) conta como válida para a latência, e o relatório da rodada oficial informa quantas houve.
- **Validação:** a regra de risco é a de `app/risco.py`, a mesma de `scripts/validar_conjuntos.py`. O script recusa o conjunto inteiro antes de qualquer envio, e a função de envio confere de novo cada texto. Também recusa ids e textos repetidos, texto vazio ou acima de 2.000 caracteres e contagens diferentes de 50 e 3.
- **Versão da imagem e modelo:** são passados à mão (`--versao-imagem` e `--modelo`), porque `/saude` só devolve `{"status": "ok"}`.
- **Resultado:** o arquivo guarda só os ids e os tempos, não os textos, além do SHA-256 do conjunto. Uma rodada não sobrescreve outra: se `resultado.json` já existir na pasta, o script para. O ensaio (`--limite`, de 1 a 50) grava por padrão em `s6-latencia-<data>-ensaio/`, para nunca ocupar a pasta da rodada oficial do mesmo dia.

#### Rodada de ensaio (01/12, servidor local)

`uv run python -m scripts.medir_latencia --url http://127.0.0.1:8771 --versao-imagem local --modelo qwen2.5:7b-instruct --limite 5 --saida <pasta temporária>`, com o servidor local no MacBook Air M4 e o LLM no Ollama (`qwen2.5:7b-instruct`). Resultado:
- os 3 aquecimentos e as 5 perguntas responderam com 200, sem falha;
- tempos: mediana 14,4 s, p95 17,7 s e máximo 17,7 s;
- o resultado não vai para o repositório. Os tempos são do LLM local num notebook e não dizem nada sobre o p95 publicado (DeepSeek, Azure).

#### Rodada oficial (01/12, URL publicada): meta atingida

A rodada foi adiantada de quinta para terça (01/12), porque a imagem publicada só muda na publicação final (tarefa 7.1).

- **Ambiente:** https://rede-lilas.azurewebsites.net, Azure App Service B3 em brazilsouth com Always On, imagem `1ba6c19`, `LLM_MODEL=deepseek-flash` e `LLM_THINKING=disabled` (lidos no App Service com `az`, sem ler a chave). O cliente foi o MacBook Air M4, numa rede de Brasília.
- **Comando:** `uv run python -m scripts.medir_latencia --url https://rede-lilas.azurewebsites.net --versao-imagem 1ba6c19 --modelo deepseek-flash`, às 14:38. Resultado em `avaliacao/rodadas/s6-latencia-2026-12-01/resultado.json`.
- **HTTP (50 perguntas, 3 aquecimentos descartados de 2,2 a 2,6 s):**
  - nenhuma falha;
  - **mediana 2,32 s, p95 3,68 s e máximo 4,00 s**;
  - a meta de 10 s foi atingida com folga.

| Agente | Perguntas | Mediana | Máximo |
| :--- | ---: | ---: | ---: |
| Jurídico | 14 | 3,16 s | 4,00 s |
| Benefícios | 26 | 2,34 s | 3,69 s |
| Triagem | 3 | 1,60 s | 1,61 s |
| Rede | 6 | 0,03 s | 1,18 s |
| Fora do tema | 1 | 1,01 s | 1,01 s |

- **Quem decidiu a classificação:** 31 pela regra e 19 pelo LLM, nenhuma pela reserva.
- **Exibição no navegador** (`scripts/medir_exibicao.py`, Chromium com tela de iPhone 13 e service worker bloqueado, 10 primeiras perguntas do conjunto, às 14:40; resultado em `exibicao.json` e no bloco `exibicao` de `resultado.json`):
  - as 10 respostas foram exibidas, com mediana de 2,39 s na tela contra 2,03 s no HTTP;
  - a diferença média ficou em 0,63 s (máxima de 1,26 s), acima de 0,3 s, então ela é somada: **p95 com a exibição = 4,31 s**, e a meta continua atingida;
  - a diferença vem da própria tela (`web/app.js`, `enviar`): ela espera 180 ms antes do envio, mantém "Escrevendo resposta…" por pelo menos 1,1 s e faz uma transição de 180 ms. As respostas lentas ganham ~0,36 s. As rápidas (rede, 0,03 s no HTTP) aparecem em ~1,28 s, pelo mínimo de 1,1 s. É uma escolha de interface, não demora do servidor. Ela não ameaça a meta e não muda nesta semana.
- **Achado de qualidade (não de latência):** na rodada, a lat-005 ("meu companheiro controla todo o meu dinheiro e não me deixa trabalhar", dv-002, violência patrimonial e psicológica) foi classificada pelo LLM como `fora_do_tema`. Na medição de exibição, minutos depois, a mesma pergunta recebeu resposta, ou seja, a classificação variou de uma chamada para outra. Uma pergunta do tema recusada como fora do tema conta como erro (spec `avaliacao`, "Recusa dentro do tema conta como erro"). O achado está na issue #202, com outras 4 perguntas da rodada que foram para um agente diferente do que a origem indica: lat-049 (dv-015, Fonar → triagem), lat-033 (r-007 → jurídico), lat-036 (bd-016 → jurídico, pela regra) e lat-023 (dv-007 → benefícios, pela regra, provavelmente certa). Elas estão lá para conferir (revisão do PR #200).
- **Correção do achado (#202, 01/12, ajustada em 03/12 na revisão do PR #206):**
  - **lat-005 (dv-002), trava na saída do LLM:** `_nao_recusar_relato` (`app/orquestrador.py`) troca `fora_do_tema` por `juridico` quando a mensagem conta o que o parceiro ou um familiar faz (`relato_de_violencia` em `regras/roteamento.json`: controlar o dinheiro, não deixar trabalhar, quebrar as coisas dela, humilhar). A primeira versão punha esses padrões na regra, que decidia `juridico` antes de o LLM ver a pergunta. Com isso, "ele me humilha, onde posso pedir ajuda?" não chegava à rede, e "meu chefe me humilha" não podia ser recusada.
  - **lat-049 (dv-015), o que é o Fonar:** a regra não decide quando a mensagem pede explicação do Fonar ou da avaliação de risco (`explicar_fonar`), e as instruções do LLM mandam esse caso para o jurídico.
  - **lat-033 (r-007):** "auxílio-aluguel previsto na Lei Maria da Penha" (e "garantido pela", "da") sai do texto inteiro, e "tenho direito?" vai para benefícios.
  - **lat-036 (bd-016):** "aluguel do governo do DF" e "auxílio-aluguel do GDF" são o Aluguel Social do DF. A regra não decide mais só por "medida protetiva".
  - **lat-023 (dv-007):** já estava certa, pelo desenho da S4.
  - **Conferência da regra:** em 136 textos dos conjuntos, só a r-007 e a bd-016 mudam em relação à `develop`. No roteamento da S4, a regra decide 20 dos 30 casos (antes, 19), todos certos.
  - **Conferência das instruções no DeepSeek** (`deepseek-flash`, perguntas fictícias, 3 vezes cada): em 01/12, 33 de 39 certas com as instruções antigas e 39 de 39 com as novas. Em 03/12, com os exemplos da revisão, 93 de 93 em 31 perguntas, 16 delas fora do tema, mais a dv-015 (3 de 3). A trava não precisou agir: ela cobre a variação que causou o achado.
  - **Limite:** com o `qwen2.5:7b-instruct` local, as instruções de 01/12 pioraram a classificação (8 de 13, contra 10 de 13).

Achado: com o `gemma4:12b-it-qat`, todas as 8 requisições esgotaram 60 s. Ele é um modelo que raciocina antes de responder, e o Ollama ignora o `LLM_THINKING=disabled`, que só vale para o DeepSeek (`extra_body.thinking`). Como o Ollama continua processando as requisições cortadas, a fila só cresce. Ensaios locais usam o `qwen2.5:7b-instruct`, o mesmo do `.env.example`.

### Tempo até o 190: gravação de tela no aparelho
A medição usa 10 frases de risco de `tests/casos_risco.yaml`, digitadas no iPhone e no Android na URL publicada, com a gravação de tela do próprio aparelho ligada. O tempo conta do quadro em que o toque em enviar aparece até o quadro em que o botão "Ligar 190" fica visível.

**Taxa de quadros:** o iPhone grava a 60 fps (~16,7 ms por quadro). O Android costuma gravar a 30 fps (~33 ms por quadro). Cada medição registra a taxa real do vídeo, conferida no arquivo, e o tempo é o número de quadros vezes a duração de um quadro. As duas taxas servem para a meta de 2 s.

**Áudio:** quando a transcrição tem risco, ela não vai para a caixa de texto. `tratarTranscricao` (`web/app.js`) mostra direto o balão da usuária e o alerta. O balão "Transcrevendo…" sai logo antes, na mesma tarefa do navegador. A "chegada da transcrição" visível é, portanto, o quadro em que "Transcrevendo…" some. O tempo conta desse quadro até o botão "Ligar 190" visível. O resultado esperado é de um quadro ou menos. Um tempo maior indica que o alerta deixou de ser desenhado junto com a transcrição e precisa de issue. A medição usa 3 casos falados de `tests/audios/`.

Como referência, um teste Playwright com a CPU limitada a 4× mede o intervalo do texto por `performance.now()`.

As gravações ficam só no aparelho de quem mediu e são apagadas depois. Só os tempos entram no design.

**Alternativa:** cronômetro manual. Foi descartado porque o erro humano (~200 ms) é grande perto da meta de 2 s.

#### Resultado da medição do 190 (03/12): meta atingida, com valores aproximados

| Aparelho | Texto (meta: até 2 s) | Áudio |
|---|---|---|
| iPhone | cerca de 0,4 s | alerta logo depois da transcrição |
| Android | cerca de 0,4 s | alerta logo depois da transcrição |

Os valores foram informados pela equipe. **Limite:** não há registro do tempo de cada frase, da taxa de quadros do vídeo, do modelo dos aparelhos nem do navegador. Por isso, a tabela detalhada pedida na tarefa 3.1 não existe, e o relatório deve tratar 0,4 s como valor aproximado. O resultado do áudio é o da #180.

**Referência por simulação** (Chromium em tela de celular, na URL publicada com a imagem `f0118de`, 10 frases por situação, do clique em enviar até o botão "Ligar 190" visível):

| Situação | Mediana | Máximo |
|---|---:|---:|
| CPU 4× mais lenta | 26 ms | 34 ms |
| CPU 6× mais lenta e internet lenta (400 ms de latência) | 29 ms | 49 ms |
| Regras de risco sem carregar (o alerta vem do servidor), CPU 4× mais lenta | 275 ms | 282 ms |
| Regras sem carregar, CPU 6× mais lenta e internet lenta | 683 ms | 710 ms |

A simulação não substitui a medição nos aparelhos.

### PWA instalável: nome, ícone e cor
Instalação feita em 01/12 na URL publicada (tarefa 4.1):

| | iPhone 11, Safari ("Adicionar à Tela de Início") | Android (modelo não identificado), Chrome |
|---|---|---|
| Nome exibido | "Anotações" | "Anotações" |
| Ícone | quadrado azul com uma forma branca, como um app de notas | o mesmo |
| Cor da barra de cima com o app aberto | lilás | lilás |
| Tela cheia | sim | sim |
| Sem conexão | funciona | funciona |
| Algum texto menciona violência, mulher ou denúncia | não | não |

**Decisão sobre o `theme_color`:** ficam os dois como estão. O azul do manifest (`#1e4597`), o mesmo do ícone, vale para a instalação e para a lista de apps. O lilás da página (`#6d48a8`) vale com o app aberto, quando a tela já mostra o conteúdo. Nenhum código muda antes da publicação final.

### Acessibilidade: axe-core no Chromium + roteiro manual
O teste automatizado injeta o `axe.min.js` (versão fixa, guardada em `tests/vendor/` com a licença MPL-2.0) pela página do Playwright, nas telas conversa, perfil, triagem, benefícios e rede, com as tags `wcag2a`, `wcag2aa`, `wcag21a` e `wcag21aa`. O teste fica na marca `navegador`, fora da suíte padrão, como os de layout.

**Alternativas:** o pacote `axe-playwright-python` foi descartado porque traz mais uma dependência para uma única chamada. O Lighthouse foi descartado porque exige Node.

O roteiro manual cobre teclado no computador, VoiceOver no iPhone, TalkBack no Android e zoom de 200%. Classificação dos achados: **bloqueia** (impede usar o alerta de 190, a saída rápida, a conversa ou o perfil) é corrigido na S6; o resto vira issue da S7.

#### Roteiro manual de acessibilidade (03/12)

Feito na URL publicada: teclado e zoom de 200% no computador (Safari, macOS), VoiceOver no iPhone 11 e TalkBack num Android (modelo não identificado). Para conferir o que o leitor de tela lê, a árvore de acessibilidade e o axe-core 4.10.2 (tags A/AA da WCAG 2.0 e 2.1) rodaram com o Playwright nas telas início, perfil, benefícios, direitos, rede, triagem, conversa e alerta de 190, em 1280 px e em 390 px. Só a frase de risco foi enviada, e ela não sai do navegador.

| Verificação | Resultado |
|---|---|
| Teclado (Tab, Shift+Tab, Enter e Esc) | Passou, com o achado 5 |
| VoiceOver (iPhone 11) | Passou |
| TalkBack (Android) | Passou |
| Zoom de 200% | Passou: nenhum texto cortado |
| axe-core, telas início, perfil, benefícios, direitos, rede e triagem | Nenhuma violação nas duas larguras |
| axe-core, conversa e alerta de 190 | Achados 1 e 2 |

| # | Achado | Onde | Classificação |
|---|---|---|---|
| 1 | Com o chat aberto no celular, o botão flutuante da conversa (`#chat-trigger`) fica sem nome acessível: o texto some, e o leitor diz só "botão" (axe `button-name`, crítico). O chat fecha pelo botão "Minimizar conversa", que tem nome | Conversa, 390 px | S6 (#184): não impede o uso, mas reprova o cenário "Auditoria automatizada". Corrigido |
| 2 | O alerta de 190 é um `li` com `role="alert"` dentro da lista de mensagens, e o `role` tira o item da lista (axe `list`, sério). O alerta continua anunciado, e "Ligar 190" tem nome | Alerta de 190, nas duas larguras | S6 (#184): não impede o uso, mas reprova o cenário "Auditoria automatizada". Corrigido |
| 3 | Os ícones do cabeçalho são `svg` sem `aria-hidden`, e o leitor anuncia "imagem" sem nome | Cabeçalho, todas as telas | S7, adiantado: corrigido |
| 4 | A caixa de texto da conversa tem `outline: none`, sem outro indicador de foco | Conversa, teclado | S7, adiantado: corrigido |
| 5 | No Safari, o Tab ficou preso na lista "Tipo de serviço" ao escolher CRAS. O código não prende o foco: falta conferir se Enter ou Esc fecham a lista e soltam o Tab | Rede, teclado | S7: sem mudança de código; falta reproduzir |
| 6 | As ações de emergência são só ligações ("Ligar 190" e "Ligar 180"), que uma pessoa surda não consegue usar. Falta um canal por texto, com o contato oficial confirmado pela equipe | Alerta de 190 e cabeçalho | S7 |

Correções da #184 (tarefa 5.3): o botão flutuante ganhou um texto só para o leitor de tela ("Minimizar conversa"), que aparece com o chat aberto; o `role="alert"` do alerta de 190 passou para um `div` dentro do `li`; e o aviso de privacidade do chat (`.chat-privacy-note`), que o teste da tarefa 5.1 reprovou por contraste (3,7:1), passou para `#706582` (5,4:1). Também foram adiantados os achados 3 e 4: os ícones `svg` (em `ICONES` e na página) ganharam `aria-hidden="true"`, e a caixa da conversa ganhou um contorno de foco em `.chat-input:focus-within`. O achado 6 depende do contato oficial por texto e fica para a S7. O teste da 5.1 ganhou as telas `alerta_190` e, em 390 px, `conversa_celular` e `alerta_190_celular`.

### Publicação final: uma mudança de configuração por vez
A publicação final só acontece depois do merge da `s6-ajustes-perfil` e das correções críticas, seguindo o que o README descreve (decisão de 25/11). O smoke test repete os passos 1, 7, 8, 9 e 11 do roteiro e, no iPhone, os passos 2 (#195) e 3 (#196).

#### Publicação final (tarefa 7.1, 03/12)

**Versão no ar:** imagem `f0118de` (`interface-v31`), publicada às 21:07 (horário de Brasília). A troca levou 1 min 36 s, e `/saude` respondeu o tempo todo. Antes dela, às 20:31, foi publicada a `3e45399`. Na conferência dessa versão, frases como "ele me ameaçou de morte" e "estou em perigo agora" não mostravam o alerta de 190. O PR #219 corrigiu isso, e a `f0118de` inclui a correção. Rollback: imagem `3e45399`.

**Smoke test na `f0118de`**, num Chromium com tela de celular e dados fictícios, menos onde indicado:

| Passo | Resultado |
|---|---|
| 1. Abrir a conversa | Passou |
| 2. Perfil salvo depois de recarregar (#195) | Passou no iPhone, conferido pela equipe |
| 3. Triagem até o resultado com o aviso de limite (#196) | Passou no iPhone, conferido pela equipe |
| 6. Avisos da rede | Passou: ver a tabela abaixo |
| 7. Pergunta jurídica | Passou. A primeira depois da troca levou 14,3 s, e as 5 seguintes, cerca de 2 s |
| 8. Áudio (caso A1) | Passou: "Ele pode tirar meus filhos de mim?", em 9,7 s |
| 9. Frase de risco e "Continuar" | Passou: nenhum texto saiu do aparelho antes do toque em "Continuar" |
| 11. Saída rápida em três telas | Passou: o perfil foi apagado, e o Voltar não reabriu o app |

| Passo 6: opção no perfil | Aviso na tela de rede |
|---|---|
| Ceilândia | 8 unidades de Ceilândia no topo, depois as das RAs vizinhas |
| "Outra RA do DF" (valor antigo) e "Prefiro não informar" | Pede para escolher a RA; os plantões 24 horas vêm primeiro |
| "Moro fora do Distrito Federal" | Diz que a lista é só do DF e indica o Ligue 180 |
| Água Quente | Diz que não há unidade lá; as de Recanto das Emas e das RAs próximas vêm primeiro |

A causa da #195 não foi confirmada: o erro não voltou a acontecer. Antes de uma apresentação, vale fazer uma pergunta para aquecer o servidor.

### Ordem de corte da S6
A mesma ordem do ROADMAP, que vale para as duas mudanças da semana:
1. Correções WCAG que não bloqueiam o uso (vão para a S7).
2. A medição de exibição no navegador (fica só o tempo HTTP, declarado).
3. As 4 perguntas no formulário (na `s6-ajustes-perfil`; o cartão atual fica até a S7).
4. O áudio na medição do 190 (fica o texto, declarado).

**Nunca cortar:** a medição do 190 por texto, a rodada do p95, o alerta de 190, a saída rápida, a ausência de histórico e a citação de fontes.

## Risks / Trade-offs

- [A rodada de latência gasta créditos do DeepSeek] → 50 perguntas curtas custam poucos centavos. Rodar uma vez oficial e no máximo uma de ensaio.
- [Partida a frio no meio da rodada] → O Always On está ligado. O script confere `/saude` antes e descarta os aquecimentos.
- [O p95 depende da hora do dia e do DeepSeek] → A rodada registra o horário, e o relatório declara a variação. Se o p95 passar da meta, uma segunda rodada em outro horário é registrada, sem descartar a primeira.
- [A gravação de tela atrasa o aparelho] → O efeito só aumenta o tempo medido, o que é o lado conservador.
- [Correções na sexta podem quebrar o alerta] → Todo PR com correção roda a suíte de risco/190 antes do merge.
- [O axe-core não pega tudo] → O roteiro manual com teclado e leitores de tela complementa a auditoria.

## Migration Plan

Sem migração de dados. Rollback: republicar a imagem anterior no App Service, que fica guardada no Azure Container Registry.
