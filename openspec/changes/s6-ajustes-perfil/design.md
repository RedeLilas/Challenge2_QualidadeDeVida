# Design

## Context

- **Bolinha:** `.chat-head-info i` (`web/styles.css`) tem 7 × 7 px declarados, mas o tamanho real depende da largura da tela (medição de 01/12, tarefa 1.1):
  - **Acima de 720 px:** o `span` é flex, e o `<i>` não tem `flex: none`. O botão "Estou ajudando outra pessoa" ocupava uma linha só e espremia o título (2 linhas) e o subtítulo (3 linhas). O flex encolhia a bolinha para 3,5 × 7 px, e ela ficava oval.
  - **Até 720 px:** o `span` vira `display: block`, e o `<i>` vazio fica `inline`, com largura 0. A bolinha não aparecia.
- **CEP hoje:** a etapa "Localização" (`web/dados.js`, `ETAPAS_PERFIL[0]`) aceita RA ou CEP. O CEP fica salvo no campo `ra` do perfil. A tela de rede tem o campo `filtro-cep`. `Rede.cepParaRa` só devolve `dentroDF`, pelas 2 faixas de `dados/cep_ra_df.csv` (`GET /cep-ra`). Na conversa, `Rede.tirarCep` troca o CEP por `[CEP]` antes do envio.
- **RAs hoje:** existem três listas diferentes.
  - O formulário tem 12 RAs mais "Outra RA do DF", "Moro fora do Distrito Federal" e "Prefiro não informar".
  - O filtro da rede (`DadosRedeLilas.RAS_DF`) tem 17 RAs.
  - `web/rede.js` cobre 35: as 17 em `VIZINHAS` e as 18 de `RA_ORDENACAO` (ex.: "Água Quente" → "Recanto das Emas"), conferidas em 17/11 no mapa do IPEDF.
- **RA sem ordem:** `Rede.raDoSite` devolve `null` para "Outra RA do DF" e "Prefiro não informar". A lista sai na ordem do CSV, com os plantões 24 h primeiro e sem aviso. Para "Moro fora do Distrito Federal", a tela de rede também não mostra aviso. Nos benefícios, `Perfil.paraAvaliacaoBeneficios` converte essa opção em `fora_df`, o que está correto.
- **As 4 perguntas:** `PERGUNTAS_ESPECIFICAS_BENEFICIOS` (`web/dados.js`) é desenhada por `renderizarPerguntasEspecificasBeneficios` (`web/app.js`). As respostas ficam só em memória (`respostasEspecificasBeneficios`). `obterEspecificasBeneficios` deriva valores padrão do perfil, e `Beneficios.avaliar(regras, perfil, especificas)` recebe as respostas à parte.
- **Perfil:** chave `anotacoes_preferencias_v1` no `localStorage`. `CAMPOS_SPEC` define o que é obrigatório para abrir Benefícios e Rede.

## Goals / Non-Goals

**Goals:**
- Uma lista de RAs só, usada pelo formulário e pelo filtro, com as 37 RAs ordenáveis.
- Aviso claro em todo caso sem RA ou fora do DF.
- Uma fonte só para as respostas dos benefícios: o perfil.
- Perfis já salvos continuam funcionando, sem pedir o formulário de novo.

**Non-Goals:**
- Achar a RA pelo CEP ou pelo GPS.
- Mudar as regras de `regras/beneficios.json` ou as vizinhas de `web/rede.js`.
- Mudar a rota `/cep-ra` ou o arquivo `dados/cep_ra_df.csv`. A conversa continua usando os dois.

## Decisions

### Bolinha: `inline-block`, `flex: none` e botão de ajuda com largura máxima
- `.chat-head-info i` recebe `display: inline-block` e `flex: none`: fica com 7 × 7 px dentro e fora do flex.
- Até 720 px, a bolinha ganha uma margem à direita, porque o `gap` do flex deixa de valer.
- Acima de 720 px, a bolinha fica alinhada ao centro da primeira linha do subtítulo.
- `.helping-toggle` recebe `flex-shrink: 0` e `max-width: 128px` em todas as larguras, como já tinha no celular. O botão quebra em 2 linhas, e o título "Assistente Rede Lilás" volta a caber numa linha.

**Verificação:** um teste em `tests/test_layout_celular.py` (marca `navegador`) confere, nas 5 larguras de celular e em 768, 1024 e 1440 px, que a bolinha tem pelo menos 6 px, largura igual à altura e o título numa linha só. A alternativa do `aspect-ratio: 1` sozinho foi descartada: não resolve a largura 0 de um `<i>` inline.

### CEP: sai do formulário e da tela de rede, fica na conversa
- A etapa "Localização" passa a perguntar só a RA. O texto de ajuda sobre CEP sai.
- O campo `filtro-cep` e o aviso "O CEP não indica a Região Administrativa" saem da tela de rede.
- `Rede.tirarCep`, `Rede.cepParaRa`, `/cep-ra` e a tabela de faixas continuam, só para a conversa.
- **Conversão de perfil antigo**, feita ao carregar o perfil, no aparelho: se `ra` tem um CEP, o CEP do DF vira `""` (sem RA) e o de fora vira "Moro fora do Distrito Federal". O CEP não fica guardado em lugar nenhum.

**Alternativas** (decisão de 01/12): API externa (ViaCEP/BrasilAPI) foi descartada porque o CEP sairia do aparelho, contra a decisão de 17/11, e ainda exigiria uma tabela bairro → RA. Tabela local por prefixo foi descartada porque não há fonte oficial (consulta de 17/11). Manter o campo foi descartado porque ele não muda nada que a lista de RAs já não faça.

### Lista de RAs: uma lista de 37 em `web/dados.js`
- `DadosRedeLilas.RAS_DF` passa a ter as 37 RAs em ordem alfabética pelo nome por extenso, com os nomes que `web/rede.js` usa (ex.: "Estrutural (SCIA)"). A lista registra a fonte e a data conferidas na tarefa 2.1 (seção "Lista oficial das RAs"). A etapa "Localização" e o filtro da rede usam essa lista.
- O formulário usa um `select` nativo para as 37 RAs, que funciona bem com o teclado do celular e com leitor de tela. "Moro fora do DF" e "Prefiro não informar" ficam como botões abaixo do select.
- "Outra RA do DF" sai da lista. No perfil antigo, `Rede.raDoSite` já devolve `null` para esse valor (tela de rede sem RA). Nos benefícios, `lerMoradiaDF` já devolve `true` (DF). Nenhuma conversão é necessária, e a tarefa 2.3 cobre esse caso com teste.
- O texto salvo da opção de fora do DF continua "Moro fora do Distrito Federal", para não quebrar perfis salvos nem `Perfil.paraAvaliacaoBeneficios`.
- `raValida` (`web/conversa.js`) continua tratando "Outra RA do DF" como sem RA, por causa dos perfis antigos.

**Alternativa:** campo de busca com autocompletar. Foi descartado porque é mais código e mais risco de acessibilidade do que um `select` nativo.

### RAs na conversa e no servidor: as mesmas 37
`RAS_DF` não é usada só pelo formulário. Três lugares dependem dela, e os testes exigem que as listas sejam iguais:
- `RAS_DO_SITE` em `app/orquestrador.py`: as RAs que o LLM pode devolver em `campos.ra`, citadas nas instruções de classificação (`tests/test_orquestrar_contrato.py`, `tests/test_classificacao_llm.py`).
- `ras` em `regras/roteamento.json`: os padrões de texto de cada RA na decisão por regra (`tests/test_roteamento_regra.py`).
- A resposta local da conversa em `web/dados.js`, que procura o nome da RA no texto.

As três passam a ter as 37 RAs. `Rede.ordenar` já traduz cada uma para a RA de ordenação, e "moro em Água Quente" escrito no chat passa a ser reconhecido. Regras para os nomes:
- **Nome mais longo primeiro.** "Riacho Fundo II" é procurado antes de "Riacho Fundo", e "Sobradinho II" antes de "Sobradinho". Na resposta local, a busca percorre as RAs da maior para a menor. No `roteamento.json`, o padrão da RA curta exclui o sufixo, como o de Sobradinho já faz (`(?! ?(ii|2)\b)`).
- **Nomes que também são palavras comuns** ("Água Quente", "Cruzeiro", "Jardim Botânico", "SIA", "Lago Sul", "Lago Norte", "Estrutural", "Gama", "26 de Setembro" e "Ponte Alta") só contam como RA com uma pista de lugar antes: "moro no/na/em", "sou do/da" ou "perto do/da". "Preciso de água quente", "violência estrutural" e "uma gama de serviços" não podem virar RA. "Estrutural" e "Gama" já são reconhecidos sem pista no `roteamento.json` de hoje, e esta mudança corrige isso. O efeito de um erro é pequeno: só muda a ordem da lista de serviços.
- Um teste com frases fictícias cobre cada um desses casos.

**Alternativa:** manter o servidor com 17 RAs e só o formulário com 37. Foi descartada porque o chat não reconheceria as 20 RAs novas, e a regra de lista igual nos testes teria de ser quebrada.

### Avisos da tela de rede
| Situação | Aviso | Ordem |
| :--- | :--- | :--- |
| RA com serviço próprio | "Região selecionada: X" (texto atual) | mesma RA, vizinhas, resto |
| RA sem serviço próprio (ex.: Água Quente) | "Não há unidade em X. No topo, as de Y e das RAs vizinhas" | RA de ordenação, vizinhas, resto |
| "Moro fora do DF" | Lista cobre só o DF + Ligue 180 (mesmo texto do CEP de fora) | plantões 24 h primeiro |
| Sem RA, "Prefiro não informar" ou "Outra RA do DF" | "Escolha sua RA para ver primeiro os locais mais próximos" | plantões 24 h primeiro |

#### Como ficou (tarefa 2.3, 01/12)

- **Quem decide o caso é `Rede.situacao(ra, servicos)`** (`web/rede.js`), com os serviços que a tela vai mostrar, já filtrados pelo tipo. Os quatro casos são `ra_com_servico`, `ra_sem_servico`, `fora_do_df` e `sem_ra`. "Com serviço próprio" vem dos dados (`dados/rede_protecao_df.csv`), não da lista de vizinhas. Assim, 8 RAs que ordenam como outra têm serviço próprio: Arapoanga, Arniqueira, Candangolândia, Fercal, Riacho Fundo, Riacho Fundo II, Sobradinho II e Varjão. E Águas Claras, que tem vizinhas, não tem nenhum. Com o filtro de tipo, o caso vale para o tipo escolhido. Um nome desconhecido e o nome dos dados "SCIA/Estrutural" contam como sem RA.
- **A própria RA vem primeiro na tela de serviços** (`Rede.ordenar` com `propriaRaPrimeiro: true`). Antes, quem morava no Varjão via as 12 unidades do Plano Piloto (a RA de ordenação) antes do CRAS do Varjão. Agora a ordem da tela é a RA escolhida, a RA de ordenação, as que ordenam como ela, as vizinhas e o resto. Para as 17 RAs com vizinhas, nada muda.
- **A conversa mantém a ordem anterior** (revisão do PR #204). Ela mostra só 3 serviços (`ordenarServicosCurta`, em `web/conversa.js`) e não passa a opção. Com a própria RA primeiro, nas 8 RAs acima, um CRAS que só abre em dia útil tiraria da resposta uma unidade da RA de ordenação. Com Riacho Fundo II, por exemplo, os 3 continuam do Recanto das Emas. A tela mostra a lista inteira, então ali a própria RA primeiro não esconde nada. Testes: `test_sem_a_opcao_a_ordem_continua_a_de_antes` (as 8 RAs) e `test_lista_curta_mantem_a_ra_de_ordenacao_primeiro`.
- **Selo dos cartões:** "Na sua Região Administrativa" só para os serviços da própria RA. Os da RA de ordenação, das que ordenam como ela e das vizinhas ganham "Perto de X". Antes, o CRAS do Sol Nascente aparecia como "Na sua Região Administrativa" para quem mora em Ceilândia, e o aviso de Ceilândia contava 9 unidades em vez de 8.
- **Textos** (ajustados na revisão do PR #204):
  - Com serviço próprio, depois da RA vem a RA de ordenação, quando é outra: "No topo, 1 unidade(s) em Varjão. Depois, as de Plano Piloto e das RAs vizinhas e as demais do DF."
  - Sem serviço próprio, o aviso cita a RA do primeiro cartão, a que de fato está no topo, e não a RA de ordenação nem as vizinhas da tabela. Isso porque o topo depende do tipo filtrado. Exemplos: "Não há unidade em Água Quente. No topo, as de Recanto das Emas e das RAs próximas; depois, as demais do DF." e "Não há unidade em Águas Claras. No topo, as de Arniqueira e das RAs próximas…".
  - Se nenhuma unidade do tipo fica perto (ex.: só DEAM, com Água Quente), o aviso diz "Não há unidade em Água Quente nem nas RAs próximas. No topo, os plantões 24 horas; depois, as demais do DF." Sem RA, o aviso diz "Escolha sua RA para ver primeiro os locais mais próximos. Por enquanto, os plantões 24 horas vêm primeiro." O aviso de fora do DF continua o de antes. A RA escolhida no filtro vale mais que a do perfil, e "Todas" volta para o perfil.
- **Sem `web/rede.js`** (falha de rede ou erro num navegador antigo, revisão do PR #204): `situacaoSemRede` conta os serviços da própria RA na lista filtrada, em vez de dizer sempre "com serviço" e "0 unidade(s)". `ordenarLocaisSemRede` e o selo usam `nomeDaRaNoSite`, a mesma troca "SCIA/Estrutural" → "Estrutural (SCIA)" do `Rede.nomeNoSite`. Sem a ordem por vizinhas, os avisos falam só dos plantões 24 horas.
- **Matriz:**
  - `tests/test_rede_js.py` cobre as 40 opções com os serviços reais: o caso, a RA de ordenação e o primeiro serviço da lista.
  - `tests/test_pwa.py` roda a `renderizarLocais` de `web/app.js` num DOM falso, com as 40 opções e o perfil sem RA. Para cada uma, confere o aviso, o primeiro cartão e o Aluguel Social do DF para o caso e-001 da S4. Ele dá "provável" para as 37 RAs e para o valor antigo "Outra RA do DF", "não se aplica" para fora do DF e "faltam informações" sem RA.
  - Cache do service worker: `interface-v25`.

### Quatro perguntas: três etapas novas e uma derivação
| Pergunta atual | Destino no formulário |
| :--- | :--- |
| Deficiência na casa | Nova etapa `deficiencia`: "Sim, eu tenho deficiência" / "Sim, um(a) dependente tem deficiência" / "Não" / "Prefiro não informar". A opção "Sim, filho(a) ou dependente com deficiência" sai de `filhos`, e um perfil antigo com essa opção vira `deficiencia` = dependente. |
| Boletim de ocorrência | Nova etapa `boletim_ocorrencia`: "Sim" / "Não" / "Prefiro não informar". As opções de `medida_protetiva` passam a falar só de medida ("concedida", "pedi e aguardo", "não pedi", "prefiro não informar"). Um perfil antigo com "Já pedi medida protetiva ou fiz Boletim de Ocorrência" fica com o boletim não informado, porque a opção não diz qual dos dois. |
| Acompanhamento psicossocial | Nova etapa `acompanhamento_psicossocial`: "Sim" / "Não" / "Prefiro não informar", explicando o que é (CEAM, Casa da Mulher Brasileira, CRAS/CREAS). |
| Necessidade de moradia | Derivada de `moradia`, com a regra que `obterEspecificasBeneficios` já usa: "Preciso sair", "Já saí" e "Moro em imóvel alugado" contam como sim; "Moro em imóvel próprio" conta como não; os demais casos ficam não informados. |

- As etapas novas entram depois de "Medida Protetiva", com a mesma explicação de "por que perguntamos". O formulário vai de 10 para 13 etapas.
- `CAMPOS_SPEC` não muda: as etapas novas não bloqueiam Benefícios nem Rede.
- `Perfil.paraAvaliacaoBeneficios` passa a devolver também `deficiencia`, `boletim_ocorrencia`, `acompanhamento_psicossocial` e `necessidade_moradia`. A tela de Benefícios chama `Beneficios.avaliar` com essas respostas e não desenha mais o cartão. `PERGUNTAS_ESPECIFICAS_BENEFICIOS`, `renderizarPerguntasEspecificasBeneficios`, `obterEspecificasBeneficios` e o `div` do cartão saem.
- Resultado "faltam informações" ganha um atalho ("Responder no formulário") que abre o formulário na etapa que falta.
- Os textos exatos das etapas novas são escritos e conferidos com as normas (Lei 8.742/1993, art. 20; Lei Distrital 6.623/2020, art. 1º, § 2º; Portaria SMDF 49/2026, art. 5º) na tarefa 3.1, antes do código.

**Alternativa:** manter o cartão e mostrar só as perguntas que mudam o resultado. Foi descartada pela equipe em 01/12: deixaria duas fontes de resposta e duas regras de privacidade para o mesmo tipo de dado.

#### Medição pelo formulário (tarefa 3.4, 03/12/2026)

`scripts/medir_s6_elegibilidade.py` monta cada um dos 20 perfis de `avaliacao/conjuntos/s4/elegibilidade.yaml` como respostas do formulário, com os rótulos de `web/dados.js`: moradia ("Preciso sair de casa com urgência para me proteger" ou "Moro em imóvel próprio em segurança"), deficiência, boletim de ocorrência, acompanhamento psicossocial e medida protetiva. Renda, idade e número de pessoas ficam numéricos, e o CadÚnico fica com o valor do caso, que a conversão já aceita. Morar no DF entra pela RA ("Ceilândia" ou "Moro fora do Distrito Federal"). Campo ausente vira "Prefiro não informar". As respostas passam por `Perfil.paraAvaliacaoBeneficios` e depois por `Beneficios.avaliar`, com o mesmo gabarito.

| Medição | Acertos | Acurácia |
|---|---|---|
| Pelo formulário (`scripts/medir_s6_elegibilidade.py`) | 80/80 | 100% (meta ≥ 90%) |
| Perfil já convertido (`scripts/medir_s4.py`, referência) | 80/80 | 100% |
| Quebra de propósito: rótulo de moradia que a conversão não conhece | 66/80 | 82,5% |
| Quebra de propósito: conversão sem a necessidade de moradia | 65/80 | 81,3% |
| Quebra de propósito: conversão sem o boletim de ocorrência | 77/80 | 96,3% |

As quebras ficam em `tests/test_medir_s6_elegibilidade.py`, junto com um teste que confere se os rótulos usados existem nas opções do formulário. A meta foi atingida, e a medição não bloqueia o merge das 4 perguntas.

#### Renda por faixa e "5 ou mais pessoas" (tarefa 3.5, #217, 03/12/2026)

A conversão trocava a faixa pelo maior valor dela, e "Até R$ 600 por mês" negava o BPC a quem ganha R$ 300. Agora `Perfil.paraAvaliacaoBeneficios` devolve também o menor valor da faixa (`renda_minima`), e `Beneficios.avaliar` só decide quando o menor e o maior dão o mesmo resultado. Se a faixa cruza o limite, o benefício aparece como "faltam informações", com o atalho para a etapa de renda.

- A etapa de renda ganha um campo opcional para digitar o valor aproximado, que substitui a faixa no mesmo campo `renda` do perfil. Sem esse campo, o atalho levaria às mesmas faixas.
- "Acima de 2 salários mínimos" com 5 ou mais pessoas deixa de negar o Aluguel Social: R$ 3.500 para 5 pessoas dá R$ 700 por pessoa, dentro do limite de R$ 810,50.
- "5 ou mais pessoas" contava como 5 e negava o Bolsa Família a uma casa com 7 pessoas e renda de R$ 1.500 (R$ 214 por pessoa). Segue a mesma regra: `pessoas_maximo` é o maior número, e a etapa ganha um campo opcional para digitar quantas são. O resultado pede só o que não é exato: a renda, o número de pessoas ou os dois.

### Privacidade das etapas novas
Deficiência é dado de saúde, sensível pelo art. 5º, II, da LGPD. As etapas novas ficam no mesmo `localStorage` neutro do perfil, com "Prefiro não informar", e saem com "Apagar dados" e com a saída rápida. Nunca vão ao servidor nem ao LLM: `normalizarPerfilParaBeneficios` roda só no navegador, e o envio da conversa não leva o perfil. A tarefa 3.3 cobre isso com teste.

### Textos das novas etapas e ajustes (tarefa 3.1)

Textos conferidos com `dados/leis/lei-8742-1993.jsonl`, `dados/leis/lei-df-6623-2020.jsonl` e `dados/leis/portaria-sm-df-49-2026.jsonl`:

| Etapa | Campos de interface (`web/dados.js`) | Norma conferida |
| :--- | :--- | :--- |
| **`filhos`** *(ajuste)* | **Ajuda:** "Inclua crianças, adolescentes ou outros dependentes que moram com você."<br>**Opções:** `"Sim, crianças de 0 a 6 anos"`, `"Sim, filhos de 7 a 17 anos"`, `"Sim, filhos maiores de 18 anos"`, `"Não tenho filhos ou dependentes"`, `"Prefiro não informar"` *(sai `"Sim, filho(a) ou dependente com deficiência"`)* | Lei 14.601/2023; Lei Distrital 7.009/2021 |
| **`medida_protetiva`** *(ajuste)* | **Pergunta:** "Você já possui Medida Protetiva de Urgência?"<br>**Ajuda:** "Você pode pedir medida protetiva na DEAM ou na Defensoria apenas com o seu depoimento, sem precisar de boletim de ocorrência (Lei 14.550/2023)."<br>**Motivo:** "A medida protetiva dá acesso ao Auxílio-Aluguel da Lei Maria da Penha e ao Aluguel Social do DF (Portaria SMDF 49/2026, art. 5º, I)."<br>**Opções:** `"Sim, já tenho medida protetiva concedida pelo juiz"`, `"Já pedi medida protetiva e aguardo decisão"`, `"Não pedi medida protetiva"`, `"Prefiro não informar"` | Lei 11.340/2006 (art. 19, §§ 4º a 6º, incluídos pela Lei 14.550/2023); Portaria SMDF 49/2026 (art. 5º, I) |
| **`deficiencia`** *(nova)* | **Aba:** "Deficiência"<br>**Pergunta:** "Você ou algum dependente que mora com você tem deficiência?"<br>**Ajuda:** "Considera impedimento de longo prazo (físico, mental, intelectual ou sensorial) que dificulte a participação plena no dia a dia. Informação privada, guardada só neste aparelho."<br>**Motivo:** "Ajuda a verificar elegibilidade ao BPC/LOAS (1 salário mínimo mensal), previsto na Lei 8.742/1993, art. 20, caput e §§ 1º e 2º."<br>**Opções:** `"Sim, eu tenho deficiência"`, `"Sim, um(a) dependente tem deficiência"`, `"Não"`, `"Prefiro não informar"` | Lei 8.742/1993 (LOAS), art. 20, caput e §§ 1º e 2º |
| **`boletim_ocorrencia`** *(nova)* | **Aba:** "Boletim de Ocorrência"<br>**Pergunta:** "Você já registrou Boletim de Ocorrência (BO)?"<br>**Ajuda:** "Se não tiver BO, você ainda pode pedir medida protetiva apenas com o seu depoimento e buscar atendimento de saúde ou acolhimento normalmente."<br>**Motivo:** "A Lei Distrital 6.623/2020 (art. 1º, § 2º) garante o acesso ao Aluguel Social do DF às vítimas de violência doméstica desde o registro do Boletim de Ocorrência."<br>**Opções:** `"Sim"`, `"Não"`, `"Prefiro não informar"` | Lei Distrital 6.623/2020, art. 1º, § 2º (acrescido pela Lei Distrital 7.879/2026) |
| **`acompanhamento_psicossocial`** *(nova)* | **Aba:** "Acompanhamento"<br>**Pergunta:** "Você está em acompanhamento psicossocial na rede de atendimento?"<br>**Ajuda:** "Inclui atendimento com psicóloga ou assistente social no CEAM, Casa da Mulher Brasileira, CRAS ou CREAS."<br>**Motivo:** "O acompanhamento psicossocial em equipamento da Secretaria da Mulher ou da Rede de Proteção é um dos critérios para o Aluguel Social do DF (Portaria SMDF 49/2026, art. 5º, II)."<br>**Opções:** `"Sim"`, `"Não"`, `"Prefiro não informar"` | Portaria SMDF 49/2026, art. 5º, II |

> **Observação para a etapa `idade` (tarefa 3.2):** atualizar também o `motivo` de `idade` em `web/dados.js`, que hoje diz *"A condição de deficiência é perguntada separadamente na tela de Benefícios."*, para indicar que a pergunta foi trazida para o próprio formulário.

## Lista oficial das RAs (tarefa 2.1, 01/12/2026)

**Achado:** o DF tem **37** RAs, e não 35. As RAs XXXVI (26 de Setembro) e XXXVII (Ponte Alta) foram criadas pelas Leis Distritais 7.918 e 7.917, de 03/07/2026, publicadas no DODF nº 67, edição extra A, de 03/07/2026 (https://www.sinj.df.gov.br/sinj/TextoArquivoDiario.aspx?id_file=b6bd66f2-c0f5-3e98-bb04-23d54c2d34f6). A RA de ordenação dessas duas não vem do mapa do IPEDF de 17/11, que é anterior a elas. Ela vem da Administração Regional que transfere o acervo para a RA nova, segundo cada lei: o Gama para Ponte Alta (art. 2º da Lei 7.917) e Vicente Pires para 26 de Setembro (art. 3º da Lei 7.918). Vicente Pires já ordena como Taguatinga.

**Fontes e conferência** (consultadas em 01/12/2026):
- **RAs I a XXXI, fonte oficial:** "Regiões Administrativas do Distrito Federal – Proposta de Limites", das Secretarias de Estado de Gestão do Território e Habitação e das Cidades, publicado pela SEDUH (https://seduh.df.gov.br/documents/8133848/9860240/apresentacao_poligonais_ras.pdf). O documento traz número e nome de cada RA, de "RA I – Plano Piloto" a "RA XXXI – Fercal", e as leis por grupo: Lei 4.545/1964 (as 8 primeiras), Lei Distrital 49/1989 (Ceilândia, Guará, Cruzeiro e Samambaia), as criadas entre 1992 e 1994 e as 12 criadas a partir de 2003. O número de cada lei a partir de 1992 vem da Wikipedia.
- **RAs XXXVI e XXXVII, fonte oficial:** texto das Leis 7.918 e 7.917 no DODF nº 67, acima.
- **RAs XXXII a XXXV, fonte oficial (tarefa 2.4, conferida no SINJ-DF em 01/12/2026):** o artigo 1º de cada lei cria a RA com o número da tabela, e a Administração Regional que transfere o acervo é a mesma RA de ordenação que o site já usava:
  - Sol Nascente/Pôr do Sol – RA XXXII: Lei 6.359, de 14/08/2019 (https://www.sinj.df.gov.br/sinj/Norma/22b8194e32514c60b7bf2680adfbd7d0/Lei_6359_14_08_2019.html). Acervo de Ceilândia (art. 2º).
  - Arniqueira – RA XXXIII: Lei 6.391, de 30/09/2019 (https://www.sinj.df.gov.br/sinj/Norma/cd7a6db8e4234e9799a3a232ecc26b00/Lei_6391_30_09_2019.html). Acervo de Águas Claras (arts. 2º e 3º).
  - Arapoanga – RA XXXIV: Lei 7.190, de 21/12/2022 (https://www.sinj.df.gov.br/sinj/Norma/164ced441f82436993efa9448246e377/Lei_7190_21_12_2022.html). Acervo de Planaltina (art. 3º).
  - Água Quente – RA XXXV: Lei 7.191, de 21/12/2022 (https://www.sinj.df.gov.br/sinj/Norma/ee49b13b3d5443fb8198732f885ca231/Lei_7191_21_12_2022.html). Acervo do Recanto das Emas (art. 3º).
  - Nenhuma das quatro leis nomeia a RA que cedeu território: todas remetem ao Anexo Único com os limites. A ordenação continua a do mapa do IPEDF de 17/11, e o acervo só confirma que ela bate.
- A busca de 01/12 não achou uma página oficial do GDF ou do IPEDF com a lista das 37 em texto: a página da PDAD-A 2024 é um aplicativo sem texto, e o relatório ISU/DF do IPEDF não tem texto extraível.

**Diferença de nome:** a RA XXV se chama oficialmente "SCIA". O site usa "Estrutural (SCIA)", e o `rede.js` já aceita "SCIA/Estrutural" como apelido. O site mantém "Estrutural (SCIA)", porque é o nome que as moradoras usam. Os demais nomes são iguais.

| Nº | RA (nome oficial) | Nome no site | Ordena como | Origem da ordenação | Lei de criação |
| :--- | :--- | :--- | :--- | :--- | :--- |
| I | Plano Piloto | Plano Piloto | Plano Piloto | própria (`VIZINHAS`) | Lei 4.545/1964 |
| II | Gama | Gama | Gama | própria | Lei 4.545/1964 |
| III | Taguatinga | Taguatinga | Taguatinga | própria | Lei 4.545/1964 |
| IV | Brazlândia | Brazlândia | Brazlândia | própria | Lei 4.545/1964 |
| V | Sobradinho | Sobradinho | Sobradinho | própria | Lei 4.545/1964 |
| VI | Planaltina | Planaltina | Planaltina | própria | Lei 4.545/1964 |
| VII | Paranoá | Paranoá | Paranoá | própria | Lei 4.545/1964 |
| VIII | Núcleo Bandeirante | Núcleo Bandeirante | Núcleo Bandeirante | própria | Lei 4.545/1964 |
| IX | Ceilândia | Ceilândia | Ceilândia | própria | Lei 49/1989 |
| X | Guará | Guará | Guará | própria | Lei 49/1989 |
| XI | Cruzeiro | Cruzeiro | Plano Piloto | `RA_ORDENACAO` | Lei 49/1989 |
| XII | Samambaia | Samambaia | Samambaia | própria | Lei 49/1989 |
| XIII | Santa Maria | Santa Maria | Santa Maria | própria | Lei 348/1992 |
| XIV | São Sebastião | São Sebastião | São Sebastião | própria | Lei 467/1993 |
| XV | Recanto das Emas | Recanto das Emas | Recanto das Emas | própria | Lei 510/1993 |
| XVI | Lago Sul | Lago Sul | Plano Piloto | `RA_ORDENACAO` | Lei 643/1994 |
| XVII | Riacho Fundo | Riacho Fundo | Núcleo Bandeirante | `RA_ORDENACAO` | Lei 620/1993 |
| XVIII | Lago Norte | Lago Norte | Plano Piloto | `RA_ORDENACAO` | Lei 641/1994 |
| XIX | Candangolândia | Candangolândia | Núcleo Bandeirante | `RA_ORDENACAO` | Lei 658/1994 |
| XX | Águas Claras | Águas Claras | Águas Claras | própria | Lei 3.153/2003 |
| XXI | Riacho Fundo II | Riacho Fundo II | Recanto das Emas | `RA_ORDENACAO` | Lei 3.153/2003 |
| XXII | Sudoeste/Octogonal | Sudoeste/Octogonal | Plano Piloto | `RA_ORDENACAO` | Lei 3.153/2003 |
| XXIII | Varjão | Varjão | Plano Piloto | `RA_ORDENACAO` | Lei 3.153/2003 |
| XXIV | Park Way | Park Way | Núcleo Bandeirante | `RA_ORDENACAO` | Lei 3.255/2003 |
| XXV | SCIA | Estrutural (SCIA) | Estrutural (SCIA) | própria | Lei 3.315/2004 |
| XXVI | Sobradinho II | Sobradinho II | Sobradinho | `RA_ORDENACAO` | Lei 3.314/2004 |
| XXVII | Jardim Botânico | Jardim Botânico | São Sebastião | `RA_ORDENACAO` | Lei 3.435/2004 |
| XXVIII | Itapoã | Itapoã | Itapoã | própria | Lei 3.527/2005 |
| XXIX | SIA | SIA | Guará | `RA_ORDENACAO` | Lei 3.618/2005 |
| XXX | Vicente Pires | Vicente Pires | Taguatinga | `RA_ORDENACAO` | Lei 4.327/2009 |
| XXXI | Fercal | Fercal | Sobradinho | `RA_ORDENACAO` | Lei 4.745/2012 |
| XXXII | Sol Nascente/Pôr do Sol | Sol Nascente/Pôr do Sol | Ceilândia | `RA_ORDENACAO` | Lei 6.359/2019 |
| XXXIII | Arniqueira | Arniqueira | Águas Claras | `RA_ORDENACAO` | Lei 6.391/2019 |
| XXXIV | Arapoanga | Arapoanga | Planaltina | `RA_ORDENACAO` | Lei 7.190/2022 |
| XXXV | Água Quente | Água Quente | Recanto das Emas | `RA_ORDENACAO` | Lei 7.191/2022 |
| XXXVI | 26 de Setembro | 26 de Setembro | Taguatinga | **nova** (acervo de Vicente Pires, Lei 7.918/2026, art. 3º) | Lei 7.918/2026 |
| XXXVII | Ponte Alta | Ponte Alta | Gama | **nova** (acervo do Gama, Lei 7.917/2026, art. 2º) | Lei 7.917/2026 |

Resultado: 17 RAs com ordenação própria, 18 já em `RA_ORDENACAO` e 2 a acrescentar na tarefa 2.2. Nenhuma RA oficial fica sem ordenação.

**Pistas de lugar:** "26 de Setembro" também é uma data ("fui agredida no dia 26 de setembro"), e "ponte alta" aparece fora de endereço ("ameaçou me jogar de uma ponte alta"). As duas entram na lista de nomes que só contam como RA com uma pista de lugar antes.

**Posição de "26 de Setembro" na lista:** a ordem alfabética comum (`localeCompare`, `sorted`) põe o número antes das letras, e "26 de Setembro" ficaria em primeiro lugar no select. A lista usa o nome por extenso ("Vinte e Seis de Setembro") para ordenar, e por isso "26 de Setembro" fica no fim, depois de "Vicente Pires". A busca por digitação do `select` nativo continua achando a opção ao digitar "2". A lista fica escrita na ordem final em `web/dados.js`, sem ordenação em tempo de execução, e um teste confere essa ordem.

## Risks / Trade-offs

- [13 etapas deixam o formulário mais longo e podem baixar o SUS] → As etapas novas têm 3 ou 4 opções e não são obrigatórias para abrir Benefícios e Rede.
- [Perfis antigos ficam com respostas ambíguas] → As conversões estão definidas acima, e cada caso tem teste. Na dúvida, o valor fica "não informado", e o benefício afetado mostra "faltam informações".
- [Remover o cartão pode mudar resultados de elegibilidade] → A medição atual (`scripts/medir_s4.py`) chama `Beneficios.avaliar` com o perfil já convertido e não testa a conversão do formulário. Na tarefa 3.4, os campos que esta mudança mexe (moradia, deficiência, boletim, acompanhamento psicossocial e medida protetiva) entram como respostas do formulário e passam por `Perfil.paraAvaliacaoBeneficios` antes de `Beneficios.avaliar`, com o mesmo gabarito dos 80 casos. Renda, idade e número de pessoas ficam numéricos: a conversão já aceita número, e as faixas do formulário não representam os valores de limite de 17 dos 20 perfis. Uma queda abaixo de 90% bloqueia o merge.
- [Nomes de RA que são palavras comuns geram RA falsa na conversa] → Pista de lugar obrigatória e teste com frases que não são RA.
- [Lista de 37 RAs com nome diferente da lista do `rede.js`] → Um teste confere que toda RA da lista tem ordenação e que as duas telas usam a mesma lista.
- [A remoção do CEP quebra testes antigos de CEP na tela de rede] → Esses testes são trocados pelos da matriz de RAs. Os testes de CEP na conversa continuam.

## Ordem de corte

É o item 3 da ordem de corte da S6, no ROADMAP. Se a semana apertar, as tarefas 3.2 a 3.4 (as 4 perguntas no formulário) vão para a S7, e o cartão atual da tela de Benefícios fica como está. A tarefa 3.1 (textos) fica pronta para a S7. A bolinha e a parte de RAs e CEP (tarefas 1 e 2) não são cortadas. A remoção do CEP depende dos avisos da tarefa 2.3: sem o aviso do Ligue 180 para "Moro fora do DF", o CEP não sai.

## Migration Plan

A conversão do perfil antigo roda no navegador ao carregar o perfil, sem mudar a chave do `localStorage`. Rollback: republicar a imagem anterior. Um perfil já convertido continua válido na versão anterior, porque "sem RA" e "Moro fora do Distrito Federal" já existiam.
