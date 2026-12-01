# Design

## Context

- **Bolinha:** `.chat-head-info i` (`web/styles.css`) tem 7 × 7 px, mas fica dentro de um `span` flex sem `flex: none`. Em tela estreita, o texto ao lado quebra, o flex encolhe a largura do `<i>`, e a bolinha vira oval.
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
- Uma lista de RAs só, usada pelo formulário e pelo filtro, com as 35 RAs ordenáveis.
- Aviso claro em todo caso sem RA ou fora do DF.
- Uma fonte só para as respostas dos benefícios: o perfil.
- Perfis já salvos continuam funcionando, sem pedir o formulário de novo.

**Non-Goals:**
- Achar a RA pelo CEP ou pelo GPS.
- Mudar as regras de `regras/beneficios.json` ou as vizinhas de `web/rede.js`.
- Mudar a rota `/cep-ra` ou o arquivo `dados/cep_ra_df.csv`. A conversa continua usando os dois.

## Decisions

### Bolinha: `flex: none` e proporção fixa
`.chat-head-info i` recebe `flex: none` e `aspect-ratio: 1`. Um teste em `tests/test_layout_celular.py` (marca `navegador`) confere largura igual à altura nas 5 larguras de celular que o arquivo já usa.

### CEP: sai do formulário e da tela de rede, fica na conversa
- A etapa "Localização" passa a perguntar só a RA. O texto de ajuda sobre CEP sai.
- O campo `filtro-cep` e o aviso "O CEP não indica a Região Administrativa" saem da tela de rede.
- `Rede.tirarCep`, `Rede.cepParaRa`, `/cep-ra` e a tabela de faixas continuam, só para a conversa.
- **Conversão de perfil antigo**, feita ao carregar o perfil, no aparelho: se `ra` tem um CEP, o CEP do DF vira `""` (sem RA) e o de fora vira "Moro fora do Distrito Federal". O CEP não fica guardado em lugar nenhum.

**Alternativas** (decisão de 01/12): API externa (ViaCEP/BrasilAPI) foi descartada porque o CEP sairia do aparelho, contra a decisão de 17/11, e ainda exigiria uma tabela bairro → RA. Tabela local por prefixo foi descartada porque não há fonte oficial (consulta de 17/11). Manter o campo foi descartado porque ele não muda nada que a lista de RAs já não faça.

### Lista de RAs: uma lista de 35 em `web/dados.js`
- `DadosRedeLilas.RAS_DF` passa a ter as 35 RAs, em ordem alfabética, com os nomes que `web/rede.js` usa (ex.: "Estrutural (SCIA)"). A lista registra a fonte (lista oficial de RAs do GDF/IPEDF) e a data, conferidas na tarefa 2.1. A etapa "Localização" e o filtro da rede usam essa lista.
- O formulário usa um `select` nativo para as 35 RAs, que funciona bem com o teclado do celular e com leitor de tela. "Moro fora do DF" e "Prefiro não informar" ficam como botões abaixo do select.
- "Outra RA do DF" sai da lista. No perfil antigo, `Rede.raDoSite` já devolve `null` para esse valor (tela de rede sem RA). Nos benefícios, `lerMoradiaDF` já devolve `true` (DF). Nenhuma conversão é necessária, e a tarefa 2.3 cobre esse caso com teste.
- O texto salvo da opção de fora do DF continua "Moro fora do Distrito Federal", para não quebrar perfis salvos nem `Perfil.paraAvaliacaoBeneficios`.
- `raValida` (`web/conversa.js`) continua tratando "Outra RA do DF" como sem RA, por causa dos perfis antigos.

**Alternativa:** campo de busca com autocompletar. Foi descartado porque é mais código e mais risco de acessibilidade do que um `select` nativo.

### RAs na conversa e no servidor: as mesmas 35
`RAS_DF` não é usada só pelo formulário. Três lugares dependem dela, e os testes exigem que as listas sejam iguais:
- `RAS_DO_SITE` em `app/orquestrador.py`: as RAs que o LLM pode devolver em `campos.ra`, citadas nas instruções de classificação (`tests/test_orquestrar_contrato.py`, `tests/test_classificacao_llm.py`).
- `ras` em `regras/roteamento.json`: os padrões de texto de cada RA na decisão por regra (`tests/test_roteamento_regra.py`).
- A resposta local da conversa em `web/dados.js`, que procura o nome da RA no texto.

As três passam a ter as 35 RAs. `Rede.ordenar` já traduz cada uma para a RA de ordenação, e "moro em Água Quente" escrito no chat passa a ser reconhecido. Regras para os nomes:
- **Nome mais longo primeiro.** "Riacho Fundo II" é procurado antes de "Riacho Fundo", e "Sobradinho II" antes de "Sobradinho". Na resposta local, a busca percorre as RAs da maior para a menor. No `roteamento.json`, o padrão da RA curta exclui o sufixo, como o de Sobradinho já faz (`(?! ?(ii|2)\b)`).
- **Nomes que também são palavras comuns** ("Água Quente", "Cruzeiro", "Jardim Botânico", "SIA", "Lago Sul", "Lago Norte", "Estrutural" e "Gama") só contam como RA com uma pista de lugar antes: "moro no/na/em", "sou do/da" ou "perto do/da". "Preciso de água quente", "violência estrutural" e "uma gama de serviços" não podem virar RA. "Estrutural" e "Gama" já são reconhecidos sem pista no `roteamento.json` de hoje, e esta mudança corrige isso. O efeito de um erro é pequeno: só muda a ordem da lista de serviços.
- Um teste com frases fictícias cobre cada um desses casos.

**Alternativa:** manter o servidor com 17 RAs e só o formulário com 35. Foi descartada porque o chat não reconheceria as 18 RAs novas, e a regra de lista igual nos testes teria de ser quebrada.

### Avisos da tela de rede
| Situação | Aviso | Ordem |
| :--- | :--- | :--- |
| RA com serviço próprio | "Região selecionada: X" (texto atual) | mesma RA, vizinhas, resto |
| RA sem serviço próprio (ex.: Água Quente) | "Não há unidade em X. No topo, as de Y e das RAs vizinhas" | RA de ordenação, vizinhas, resto |
| "Moro fora do DF" | Lista cobre só o DF + Ligue 180 (mesmo texto do CEP de fora) | plantões 24 h primeiro |
| Sem RA, "Prefiro não informar" ou "Outra RA do DF" | "Escolha sua RA para ver primeiro os locais mais próximos" | plantões 24 h primeiro |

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

## Risks / Trade-offs

- [13 etapas deixam o formulário mais longo e podem baixar o SUS] → As etapas novas têm 3 ou 4 opções e não são obrigatórias para abrir Benefícios e Rede.
- [Perfis antigos ficam com respostas ambíguas] → As conversões estão definidas acima, e cada caso tem teste. Na dúvida, o valor fica "não informado", e o benefício afetado mostra "faltam informações".
- [Remover o cartão pode mudar resultados de elegibilidade] → A medição atual (`scripts/medir_s4.py`) chama `Beneficios.avaliar` com o perfil já convertido e não testa a conversão do formulário. Na tarefa 3.4, os campos que esta mudança mexe (moradia, deficiência, boletim, acompanhamento psicossocial e medida protetiva) entram como respostas do formulário e passam por `Perfil.paraAvaliacaoBeneficios` antes de `Beneficios.avaliar`, com o mesmo gabarito dos 80 casos. Renda, idade e número de pessoas ficam numéricos: a conversão já aceita número, e as faixas do formulário não representam os valores de limite de 17 dos 20 perfis. Uma queda abaixo de 90% bloqueia o merge.
- [Nomes de RA que são palavras comuns geram RA falsa na conversa] → Pista de lugar obrigatória e teste com frases que não são RA.
- [Lista de 35 RAs com nome diferente da lista do `rede.js`] → Um teste confere que toda RA da lista tem ordenação e que as duas telas usam a mesma lista.
- [A remoção do CEP quebra testes antigos de CEP na tela de rede] → Esses testes são trocados pelos da matriz de RAs. Os testes de CEP na conversa continuam.

## Ordem de corte

É o item 3 da ordem de corte da S6, no ROADMAP. Se a semana apertar, as tarefas 3.2 a 3.4 (as 4 perguntas no formulário) vão para a S7, e o cartão atual da tela de Benefícios fica como está. A tarefa 3.1 (textos) fica pronta para a S7. A bolinha e a parte de RAs e CEP (tarefas 1 e 2) não são cortadas. A remoção do CEP depende dos avisos da tarefa 2.3: sem o aviso do Ligue 180 para "Moro fora do DF", o CEP não sai.

## Migration Plan

A conversão do perfil antigo roda no navegador ao carregar o perfil, sem mudar a chave do `localStorage`. Rollback: republicar a imagem anterior. Um perfil já convertido continua válido na versão anterior, porque "sem RA" e "Moro fora do Distrito Federal" já existiam.
