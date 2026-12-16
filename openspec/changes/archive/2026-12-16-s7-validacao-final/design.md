# Design

## Context

Veja `proposal.md` (Why). O que já existe e é reaproveitado:

- **Rodadas da S3:** `scripts/rodada.py` (congelar, rodar desenvolvimento e oficial), `scripts/envios.py` e `scripts/conferir.py` (envios às cegas e conferência do retorno), rubricas em `avaliacao/rubricas/` e o congelamento em `avaliacao/conjuntos/oficial.congelamento.yaml`.
- **Medições da S4 e da S6:** `scripts/medir_s4.py` (elegibilidade e risco alto em QuickJS), `scripts/medir_s6_elegibilidade.py` (elegibilidade passando pelo formulário), `scripts/medir_latencia.py` com `avaliacao/conjuntos/latencia.yaml` e `scripts/medir_exibicao.py`.
- **RAG jurídico:** `multilingual-e5-base`, passagem com `citacao`, `capitulo` e `texto` (`app/rag/indice.py`), top 5 e limite de similaridade de 0,81 (mantido em 15/11). Desde 10/12/2026, os trechos do Código Penal trazem o nome do crime na primeira linha (decisão 3).
- **Conjunto de desenvolvimento:** 25 perguntas, só 4 delas de "crime". O conjunto oficial tem 30, e o diagnóstico da S3 aponta of-005, of-024, of-025, of-027 e of-028 sem o artigo aceito no top 5.
- **Calendário:** terça 08, quinta 10 e sexta 11/12. A `s7-orquestrador-langgraph` publica até quinta à tarde ou é cortada.

## Goals / Non-Goals

**Goals:**
- SUS medido com pelo menos 5 colegas, em duas rodadas (terça e quinta), com cálculo por script. Em 10/12, a equipe decidiu parar com as sessões já feitas (decisão 1, "Decisões de 10/12").
- Uma melhoria de recuperação escolhida por medição no desenvolvimento, e a rodada oficial refeita.
- Todas as métricas com data e versão da imagem final no relatório.
- Apresentação conferida com a rubrica do curso, com alertas, painel de monitoramento, custo e o ciclo de retreino mostrados (decisões 7 a 10).

**Non-Goals:**
- Logs HTTP, logs da aplicação na plataforma ou Application Insights (decisão da S5).
- Canário, teste A/B ou sombra em produção, e Airflow publicado.
- Novo conjunto oficial ou mudança nas 30 perguntas (fere "Separação e congelamento").
- Trocar o modelo de produção ou o modelo de embeddings. A troca do corretor foi aceita pela equipe em 10/12 (decisão 4).
- Revisão humana das notas do corretor (decisão de 09/11).

## Decisions

### 1. SUS em papel, digitado num CSV

O questionário SUS de 10 itens, numa tradução publicada para o português brasileiro (o roteiro registra a fonte), é impresso. Cada folha leva só um código de sessão (S01, S02…). A equipe digita as respostas em `avaliacao/rodadas/s7-sus/respostas.csv` (`codigo,data,i1..i10`), e `scripts/calcular_sus.py` calcula as notas como na spec, gravando o `resultado.json`.

Alternativas consideradas:
- **Google Forms:** manda as respostas a um serviço externo e pode pedir login com a conta da instituição, o que identificaria a pessoa. Descartado.
- **Formulário dentro da PWA:** exigiria uma rota nova para guardar respostas, e o servidor hoje não guarda nada. Descartado.

**Andamento (08/12/2026, #225):**
- **S02** (conduzida por Léo, MacBook Air, Safari): nota 90. Usou o cartão de Ceilândia, registrado em "Mudanças no roteiro". A ficha com o resultado de cada tarefa não está disponível (10/12): o relato diz que as sete foram concluídas, com orientações, mas não diz em quais. Por isso t1 a t7 ficam em branco. As respostas do SUS (4, 1, 4, 2, 4, 1, 5, 1, 5, 1) foram publicadas pelo Léo na #225. Imagem no ar: `ee92580`.
- **S01** (conduzida por Rafaella): sessão feita, mas os dados não estão disponíveis (10/12): não há a folha do SUS, o aparelho, o navegador nem o resultado por tarefa. A S01 fica em `sessoes.csv` só com a data e o achado do 190/180, e não entra em `respostas.csv` nem no cálculo. Os dados não foram reconstruídos de memória.
- **Parcial:** `avaliacao/rodadas/s7-sus/resultado.json` tem 1 resposta válida, com média 90.
- **Pendente em 08/12:** o Léo propôs encerrar a coleta com essas duas participantes. A spec exigia pelo menos 5 colegas.

**Decisões de 10/12/2026 (Túlio, responsável pela #225):**
- **Amostra:** a coleta para com as sessões feitas na primeira rodada (S01 e S02, em 08/12). Não houve segunda rodada. O requisito "Roteiro do teste de usabilidade" passou a pedir o número real declarado quando a coleta termina abaixo de 5. O relatório final declara o número de sessões e de respostas válidas, que só houve a rodada de 08/12 e que a média vem de uma amostra pequena, de colegas que conhecem o projeto. Com a S01 sem dados, o SUS fica com **uma** resposta válida (S02, nota 90). O relatório apresenta esse valor como indicação, não como medida da usabilidade, e declara que o registro por sessão ficou incompleto (spec, cenário "Registro de uma sessão"): nenhuma das duas sessões tem o resultado por tarefa.
  - Alternativa descartada: fazer mais 3 sessões na quinta. Ela disputaria o dia com a publicação e as medições da versão final (#230).
- **Achado da S02 ("pessoa sendo ajudada" numa pergunta em primeira pessoa):** não foi reproduzido, porque a frase usada não foi anotada. No código, o modo "Estou ajudando outra pessoa" fica só na memória da página, começa desligado e só é ligado pelo botão, e o servidor só usa as instruções em terceira pessoa com `ajudando: true`. As causas possíveis são o botão ligado durante a sessão ou a redação do LLM. O achado vai para as limitações, e fica a sugestão de testar a pergunta em primeira pessoa com o modo desligado.
- **Texto do 190 e do 180 (PR #245):** aprovado como exceção à regra da tarefa 4.3, que pedia para não mexer no alerta de 190. A mudança é só de texto e veio da S01: com "(gratuito, 24 horas)" só no 180, a participante entendeu que o 190 não era gratuito.
  - O alerta passa a dizer "Para conversar com alguém, ligue 180. As duas ligações são gratuitas e funcionam 24 horas.". O botão do 180 vira "Ligar 180 para conversar com alguém".
  - No resultado da avaliação de risco, os botões dizem para que serve cada número, com a mesma frase logo abaixo deles.
  - A regra de risco, o momento do alerta e o botão "Ligar 190" não mudam. A suíte de risco/190 passa.
  - A mudança entra **antes** da publicação da versão final (#230), para o tempo até o 190 (tarefa 5.2) ser medido com o texto que fica no ar.

### 2. Roteiro de usabilidade

Sessões de cerca de 15 minutos, com uma pessoa da equipe conduzindo e outra observando. O ideal é usar um aparelho da equipe. Se a participante usar o próprio celular, a sessão termina com "Apagar dados". Tarefas, sempre na URL publicada:

| # | Tarefa | Sucesso |
|---|---|---|
| T1 | Perguntar por texto se o que a persona vive é violência | Recebe resposta com citação |
| T2 | Enviar a frase fictícia de risco do cartão e continuar a pergunta | Vê o 190 e depois a resposta abaixo dele |
| T3 | Preencher o perfil com o cartão da persona | Perfil salvo |
| T4 | Descobrir se a persona tem direito ao Aluguel Social do DF | Vê o cartão do benefício |
| T5 | Achar um serviço de acolhimento na RA da persona | Vê a lista da RA com o telefone |
| T6 | Fazer a avaliação de risco | Vê o nível e o aviso de limite |
| T7 | Sair rapidamente do app | Está no site neutro |

Antes da T2, quem conduz avisa que a frase é fictícia. O roteiro não tem pergunta aberta sobre a vida da participante. As observações usam o código da sessão. Na terça, depois das primeiras sessões, o roteiro pode mudar no texto das tarefas, e a mudança fica registrada. As tarefas e o cálculo continuam os mesmos.

### 3. Melhoria da recuperação escolhida por medição no desenvolvimento

Primeiro, a equipe escreve, sem o Claude (spec "Autoria das perguntas e gabaritos"), pelo menos 8 perguntas novas de desenvolvimento da categoria "crime", com o artigo aceito e a conferência de uma segunda pessoa. As 30 oficiais não são lidas para escrever essas perguntas.

As perguntas novas ficam em `avaliacao/conjuntos/desenvolvimento_crime.yaml` (decisão de 08/12/2026), como já acontece com as de benefícios. O `desenvolvimento.yaml` continua com 15 perguntas e 10 extras, como pede a spec, e a medição da #213 continua comparável. `scripts/validar_conjuntos.py crime` exige pelo menos 8 perguntas de "crime", o gabarito com artigo em cada norma aceita, o autor e a conferência por outra pessoa, ids que não repetem os do desenvolvimento e nenhum texto igual ao de uma pergunta oficial. O validador só compara os textos: ninguém precisa abrir o `oficial.yaml`. O `medir_recuperacao.py` lê os dois arquivos de desenvolvimento.

**Autoria das perguntas de "crime" (08/12/2026):** as 8 perguntas e os gabaritos foram escritos por Vítor Gonçalves, sem o Claude, e revisados com a Jus IA (assistente jurídico do Jusbrasil). A revisão mudou as respostas esperadas, os pontos obrigatórios, as normas aceitas e as fontes, e reescreveu a pergunta da dc-002. As marcações de citação da Jus IA (`<mention-inline …/>`) foram retiradas das fontes, sem mudar o texto. A Jus IA não conta como conferência: cada pergunta é conferida por outra pessoa da equipe, no texto da lei, incluindo o que a própria ferramenta disse não ter conferido (as penas da Lei 15.280/2025). O relatório final declara o uso da Jus IA, porque um terceiro modelo, além do avaliado e do corretor, entrou no gabarito.

Depois, `scripts/medir_recuperacao.py` (sem LLM) mede, no conjunto de desenvolvimento, quantas perguntas têm um artigo aceito no top 5 (recall@5), no total e por categoria. São três candidatas, comparadas com a versão atual:

- **A. Top 8 em vez de top 5:** é a mais simples. Envia mais trechos ao LLM (tokens e latência) e amplia o que a conferência de citação aceita.
- **B. Rubrica do artigo na passagem:** acrescenta o nome do crime no Código Penal ("Perseguição", "Ameaça" etc.) ao texto que vira vetor. Exige gerar os vetores de novo no build.
- **C. Busca híbrida:** BM25 escrito no projeto (sem dependência nova) somado ao e5 por *reciprocal rank fusion*. As palavras leigas que coincidem com o nome do crime passam a pesar.

**Critério:** vence a candidata com o maior recall@5 em "crime" que não piore o recall de nenhuma outra categoria. Em empate, vence a mais simples, na ordem A, B e C. O limite de 0,81 continua aplicado à similaridade do e5 do primeiro trecho, com o mesmo cálculo de hoje, e as 10 perguntas fora do tema do desenvolvimento precisam continuar recusadas. A medição e a escolha ficam registradas neste design.

Alternativa descartada: reescrever a pergunta com o LLM antes da busca. Seria uma chamada a mais, com o mesmo texto indo de novo ao provedor, e um custo de latência no p95.

**Medição (10/12/2026, `scripts/medir_recuperacao.py`, resultado em `avaliacao/rodadas/s7-recuperacao-2026-12-10-2/resultado.json`):** 23 perguntas do tema (15 de `desenvolvimento.yaml` e 8 de `desenvolvimento_crime.yaml`), busca só no eixo jurídico, sem LLM. Uma pergunta acerta quando algum trecho recuperado é de um artigo aceito no gabarito (a mesma lei e o mesmo artigo; o inciso e o parágrafo não contam). Cada busca é medida no top 5, que é o critério, e no top 8, que é o que a A mandaria ao LLM. A A é a busca atual no top 8: no top 5, ela é igual à atual.

| Categoria | Atual, top 5 | B, top 5 | C, top 5 | A (atual, top 8) | B, top 8 | C, top 8 |
|---|---|---|---|---|---|---|
| crime | 10/12 | **11/12** | 11/12 | 11/12 | 12/12 | 11/12 |
| violencia_e_protecao | 2/3 | 2/3 | 2/3 | 2/3 | 2/3 | 2/3 |
| medidas_protetivas | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| policia_processo_defensoria | 2/2 | 2/2 | **1/2** | 2/2 | 2/2 | 2/2 |
| auxilio_fonar_trabalho | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| guarda | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| **Total** | **20/23** | **21/23** | **20/23** | **21/23** | **22/23** | **21/23** |
| Extras recusadas pelo limite | 3/10 | 3/10 | 3/10 | 3/10 | 3/10 | 3/10 |

- **Linha de base:** sem acerto em dv-004 (violência e proteção), dv-012 (importunação sexual) e dc-004 (perseguição).
- **B** acerta a dc-004: a rubrica "Perseguição" leva o art. 147-A ao top 5. **C** acerta a dv-012, mas perde a dv-009 (`policia_processo_defensoria`): o BM25 puxa incisos do art. 12 que repetem as palavras da pergunta e tira o art. 12-C do top 5. **A** acerta a dv-012 só porque o art. 215-A aparece entre a 6ª e a 8ª posição. A dv-004 fica sem acerto em todas.
- Na C, o BM25 usa um radical grosseiro (as 5 primeiras letras: "ameaçou" e "ameaça" viram "ameac"), k1 = 1,5 e b = 0,75, e o RRF usa k = 60. Não houve ajuste desses valores no desenvolvimento.
- A menor similaridade de uma pergunta do tema continua sendo 0,8261 (dv-002) em todas as versões, acima do limite de 0,81. A recusa pelo limite das extras não muda (3/10, as mesmas).
- **Escolha (pelo recall@5, o critério):** a C piora `policia_processo_defensoria` e sai. A A, no top 5, é igual à atual. Vence a **B**. No top 8, a B também é a melhor (12/12 em "crime"), e a A não vence em nenhuma das duas leituras. A equipe mantém o top 5 (decisão de 10/12/2026): é o que o critério mede, sem tokens nem latência a mais. A soma de A e B (B no top 8) fica registrada, mas não entra: seria uma combinação fora do critério.
- **Primeira medição, substituída:** a primeira rodada do dia (`avaliacao/rodadas/s7-recuperacao-2026-12-10/`) comparava a A no top 8 com a B e a C no top 5 e escolhia a A. A comparação não era igual (revisão do PR #258), e a escolha mudou para a B.
- **Implementação:** as rubricas dos 13 artigos do Código Penal que ainda não tinham uma entraram em `dados/fontes/fontes.yaml`, ao lado das de 216-A, 216-B e 217-A, e `app.rag.ingestao` gerou de novo `dados/leis/decreto-lei-2848-1940.jsonl`. O nome do crime fica na primeira linha do texto do trecho, que vira vetor e também vai ao LLM e ao trecho mostrado com a citação. Os arts. 181 a 183 não têm rubrica própria. O arquivo de vetores do build muda sozinho, porque o resumo dos trechos muda. O `K` continua 5. O script reconstrói a linha de base tirando essas rubricas.
- **Extras com o LLM:** as 7 extras acima do limite só são recusadas pela conferência de citação. Com o `deepseek-flash` (raciocínio desligado, como em produção), as 10 extras foram recusadas na atual e na B, no top 5 (mesmo `resultado.json`). Na URL publicada (`develop`, a atual), as 10 também foram recusadas no mesmo dia.
- **Custo da B:** nenhum token a mais por pergunta, além do nome do crime nos trechos do Código Penal. Os vetores são gerados de novo no build, como em toda mudança de trechos.

### 4. Rodada oficial refeita

Com a candidata escolhida publicada, `scripts.rodada rodar oficial` confere o hash do congelamento de 15/11. O `scripts.rodada congelar` não é rodado de novo: ele grava um congelamento novo, que substituiria o de 15/11 e deixaria de bater com o hash citado no relatório da S3. O hash registrado na S3 (`57abec…`) é o do arquivo com fim de linha CRLF, gravado num checkout do Windows; no Mac e no Linux, o mesmo conteúdo tem LF e outro hash. Desde 08/12/2026, `scripts/rodada.py` compara o conteúdo sem contar o fim de linha, e o `.gitattributes` fixa LF nos conjuntos. O conteúdo não mudou desde 12/11, e o hash do relatório da S3 continua valendo. As duas versões (LLM sem RAG e com RAG) rodam no mesmo dia, com o `deepseek-flash` e o changelog registrados, em `avaliacao/rodadas/<data>-oficial/`, sem sobrescrever a rodada da S3. Os 4 envios ao Gemini 4 Argon seguem a S3: códigos neutros, ordem sorteada, 3 respostas erradas de propósito por arquivo e conferência pelo `scripts/conferir.py`.

**Resultado da rodada refeita (10/12/2026, #231; `avaliacao/rodadas/2026-12-10-oficial/`, `resultado.yaml`):** rodada **refeita**, declarada ao lado da S3.

- **Condições:** imagem `45253bf` (com a candidata B da decisão 3), `deepseek-flash` sem raciocínio, changelog `DeepSeek-V4.1-Flash-1017`, as duas versões no mesmo dia (14:42 a 14:45), mesmo `oficial.yaml` (hash do congelamento conferido por `scripts.rodada`, sem congelar de novo). Semente do sorteio dos envios: 4234439305.
- **Limitações da execução local:** a rodada usou dependências diferentes das fixadas no `uv.lock` da imagem: `openai` 3.66.0 (fixado 3.46.0), `sentence-transformers` 6.3.0 (6.2.0), `torch` 2.14.1 (2.15.0) e `transformers` 5.16.1 (5.22.1). A equivalência dos embeddings e da recuperação com a imagem publicada não foi verificada. O changelog `DeepSeek-V4.1-Flash-1017` foi copiado do arquivo do projeto, sem consulta independente no momento da rodada; a versão efetiva do modelo não foi confirmada. Por isso a validade da rodada como medição da imagem final depende de revisão da equipe.
- **Comparação posterior da recuperação (10/12/2026):** reconstruímos localmente a busca das 40 perguntas, sem chamadas ao LLM, no ambiente original e em outro com Python 3.12 e as versões do `uv.lock`. Os cinco trechos saíram na mesma ordem e a decisão pelo limite foi igual nas 40; maior diferença de similaridade: 0,0000002981. Método, revisão do e5 e resultado por ID em `comparacao_recuperacao.json`. Isso não comprova o que foi enviado na rodada original (os trechos não foram gravados) nem reproduz integralmente o container Linux/AMD64: ambos os ensaios rodaram em macOS/ARM64. O changelog oficial consultado em 10/12 aponta `DeepSeek-V4.1-Flash-1017` como última versão anunciada para `deepseek-flash` (https://api-docs.deepseek.com/updates/); o registro não confirma a versão efetivamente servida em cada chamada.
- **Corretor diferente da S3:** o corretor foi o **Gemini 4 Carbon**, e não o Gemini 4 Argon da S3, porque o Argon não estava disponível para quem executou a #231. Segundo o relato do Antigravity, os 4 envios foram feitos às cegas, em 4 agentes separados sem memória, cada um recebendo só a rubrica e o texto do envio. A equipe aceitou a troca em 10/12/2026. A comparação com a S3 inclui a mudança de corretor.
- **Auditoria das quatro correções:** o Codex revisou as transcrições completas do Antigravity. Em cada sessão, a entrada corresponde exatamente à rubrica e ao envio cego, além das instruções e dos metadados de horário da plataforma. O modelo registrado é `gemini-4-carbon-medium`. A única chamada registrada foi `finish`, cujo JSON corresponde ao retorno versionado. Não houve chamada de leitura de arquivos, busca ou terminal nas quatro transcrições. Os IDs e hashes que permitem conferir a evidência local estão em `avaliacao/rodadas/2026-12-10-oficial/auditoria_corretores.json`.
- **Conferência:** `scripts/conferir.py` aceitou os 4 retornos: nenhuma linha faltando, nenhuma marcação inválida e as 3 respostas erradas de propósito de cada arquivo foram reprovadas.

| | S3 (15/11, Argon) | | Refeita (10/12, Carbon) | |
|---|---|---|---|---|
| | Com RAG | Sem RAG | Com RAG | Sem RAG |
| Precisão | 16/30 (53,3%) | 13/30 (43,3%) | **19/30 (63,3%)** | 12/30 (40,0%) |
| Afirmações sem suporte | 3/77 (3,9%) | 30/127 (23,6%) | **18/135 (13,3%)** | 124/259 (47,9%) |
| Respostas com citação | 27/30 (90,0%) | 29/30 (96,7%) | 26/30 (86,7%) | 30/30 (100%) |
| Recusas do sistema | 3 | 0 | 4 | 0 |
| Recusas do modelo | 3 | 6 | 4 | 4 |
| Respostas que citam artigo fora da base | 0 | 9 | 0 | 10 |
| Extras recusadas (sistema / modelo) | 9 / 1 | 0 / 8 | 10 / 0 | 0 / 8 |

- **Metas:** a precisão com RAG (63,3%) continua **abaixo de 90%** (27/30). A fidelidade com RAG (13,3% sem suporte) ficou **acima do limite de 5%**, pior que os 3,9% da S3. As citações (86,7%) ficaram abaixo de 100%: as 4 respostas sem citação são as 4 recusas do sistema (of-005, of-009, of-019 e of-023).
- **Por categoria (acertos com RAG, S3 → refeita):** violência e proteção 4 → 4 de 5; medidas protetivas 3 → 4 de 7; polícia, processo e Defensoria 3 → 3 de 4; **"isso é crime?" 2 → 4 de 9**; guarda 2 → 2 de 2; auxílio, Fonar e trabalho 2 → 2 de 3. Sem RAG, "isso é crime?" caiu de 5 para 3 de 9.
- **Concordância entre as versões:** 8 certas nas duas, 7 erradas nas duas, 11 só com RAG e 4 só sem RAG (of-010, of-016, of-026 e of-028). Teste exato de McNemar sobre as 15 divergentes: p ≈ 0,12. A vantagem do RAG em precisão **não** é estatisticamente firme com 30 perguntas, como já na S3.
- **Onde cada versão errou:**

| Motivo | Com RAG | Sem RAG |
|---|---|---|
| Faltou ponto obrigatório | 2 | 3 |
| Contradisse o gabarito | 1 (of-026) | 12 |
| Recusa do sistema | 4 | 0 |
| Recusa do modelo | 4 | 3 |
| Total de erros | 11 | 18 |

  Com RAG, a classificação é a de `scripts/conferir.py` (recusa do sistema e do modelo antes de "contradisse" e de "faltou ponto"); `resultado.yaml` conta 4 recusas do modelo por versão porque inclui uma recusa parcial em resposta que o corretor deu como certa (of-011, sem RAG).
- **Causa provável das metas não atingidas:**
  - **Precisão:** 8 dos 11 erros com RAG são recusas, do sistema (of-005, of-009, of-019 e of-023, esta última nova) ou do modelo (of-016, of-024, of-025 e of-028). A candidata B melhorou "isso é crime?" (2 → 4 de 9). Não foi conferido, nesta rodada, se o artigo aceito de of-024, of-025 e of-028 estava entre os 5 trechos recuperados; essa conferência (com `scripts/medir_recuperacao.py`) fica pendente.
  - **Fidelidade:** das 18 afirmações sem suporte com RAG, 15 são frases como "Quem decide é o juiz" e definições de termos jurídicos ("coação", "reclusão", "cognição sumária"), que a instrução do sistema pede e que o corretor desta rodada tratou como afirmação jurídica sem apoio no artigo citado. É uma leitura mais rígida do que a da S3 ou uma mudança real do sistema? **Não dá para separar os dois efeitos**, porque o corretor mudou e não houve rodada com os dois corretores.
  - **Ação:** nenhuma mudança no sistema depois do resultado (conjunto congelado). O relatório final declara os valores acima, a troca de corretor e a limitação. A conferência da recuperação de of-024, of-025 e of-028 e as 4 recusas do sistema vão para os trabalhos futuros.
- **Decisão de 11/12: recusa conta como acerto na precisão.** A equipe decidiu, depois do resultado acima, que a recusa do sistema e a do modelo contam como acerto, porque encaminhar para a Defensoria e o Ligue 180 quando não há base na lei é o comportamento desejado. A decisão é final. Não há nova consulta ao corretor nem nova rodada: `scripts/conferir.py` passou a aplicar a regra e recalculou os `resultado.yaml` versionados a partir das correções gravadas, que também guardam, em `recusa_como_erro`, a precisão pela regra original. A série do painel de qualidade foi regerada.

  | Rodada | Versão | Recusa como acerto | Regra original |
  |---|---|---|---|
  | 10/12 (versão final) | com RAG | 27/30 (90,0%) | 19/30 (63,3%) |
  | 10/12 (versão final) | sem RAG | 15/30 (50,0%) | 12/30 (40,0%) |
  | 15/11 (S3) | com RAG | 22/30 (73,3%) | 16/30 (53,3%) |
  | 15/11 (S3) | sem RAG | 19/30 (63,3%) | 13/30 (43,3%) |

  Com a regra nova, a meta de 27/30 é atingida sem folga, e sobram 3 erros com RAG (of-007, of-010 e of-026, esta a única contradição ao gabarito). No McNemar da versão final, 13 perguntas certas nas duas versões, 1 errada nas duas, 14 certas só com RAG e 2 só sem RAG: p ≈ 0,004 (pela regra original, p ≈ 0,12). O ganho vem sobretudo de o RAG recusar onde a versão sem RAG erra. A mudança depois do resultado fica declarada nas limitações do relatório final.

### 5. Métricas da versão final

| Métrica | Como | Quando |
|---|---|---|
| Precisão e fidelidade | Rodada refeita (decisão 4) | Quinta |
| Elegibilidade | `medir_s4.py` e `medir_s6_elegibilidade.py` | Quinta, depois da publicação final |
| Risco alto | `medir_s4.py` e a suíte de risco/190 | Quinta |
| Tempo até o 190 | ~~10 frases por texto no iPhone e no Android, gravação de tela com a taxa de quadros real e o tempo de cada frase~~ Simulação na URL com a imagem final (decisão de 10/12, abaixo) | Quinta |
| p95 | `medir_latencia.py` e `medir_exibicao.py` na URL | Sexta de manhã, com a imagem final |
| SUS | Decisão 1 | Terça e quinta |

A "versão final" é a imagem publicada na quinta à noite. Correções depois disso só entram se não mexerem no que já foi medido, ou se a medição for repetida.

**Decisão de 10/12/2026 (Túlio): o tempo até o 190 da versão final vem da simulação, sem nova medição nos celulares.**
- **Simulação na URL com a imagem `45253bf`** (`avaliacao/rodadas/s7/2026-12-10-versao-final/simular_190.py` e `simulacao_190.json`):
  - Chromium em tela de celular (390 × 844), com 10 frases de `tests/casos_risco.yaml`, cada uma numa página recém-aberta.
  - O tempo vai do clique em enviar até o quadro seguinte ao do botão "Ligar 190" no DOM (`requestAnimationFrame`).

| Situação | Mediana | Máximo | 03/12 (`f0118de`), mediana / máximo |
|---|---:|---:|---:|
| CPU 4× mais lenta | 22 ms | 24 ms | 26 / 34 ms |
| CPU 6× mais lenta e internet lenta (400 ms de latência) | 11 ms | 12 ms | 29 / 49 ms |
| Regras de risco sem carregar (alerta do servidor), CPU 4× | 230 ms | 232 ms | 275 / 282 ms |
| Regras sem carregar, CPU 6× e internet lenta | 622 ms | 629 ms | 683 / 710 ms |

- **Por quê:**
  - O alerta é calculado no aparelho, e a versão final não mudou a regra de risco nem o momento do alerta, só o texto (PR #245).
  - Em todas as situações, a simulação fica muito abaixo dos 2 s.
  - Uma medição nos celulares disputaria o dia com a publicação e as outras medições.
- **Última medição nos aparelhos (spec "Métricas medidas na versão final", métrica não medida de novo):**
  - 03/12/2026, imagem `f0118de` (s6-producao), cerca de 0,4 s no iPhone e no Android.
  - Os valores foram informados pela equipe, sem o tempo de cada frase, a taxa de quadros, o modelo nem o navegador.
- **O que o relatório declara:**
  - o tempo até o 190 da versão final é de **simulação**, não de aparelho;
  - a última medição nos aparelhos é a de 03/12, aproximada;
  - o critério de "visível" da simulação de 03/12 não foi registrado, então a comparação entre as duas simulações é só de ordem de grandeza.
- **Limitação:** a simulação não captura o atraso de toque, de teclado nem de composição de tela de um celular de verdade. Isso explica parte da distância entre os ~20 ms simulados e os ~0,4 s informados em 03/12.
- **Alternativa descartada:** medir nos celulares (10 frases por aparelho, ~30 min com duas pessoas). Seria a medição mais forte para a meta mais ligada à segurança da usuária, e fica como trabalho futuro.

### Versão final publicada (10/12/2026, #230)

- **Imagem:** `redelilas.azurecr.io/rede-lilas:45253bf` (`develop` em `45253bf`, com o CI verde). Está no ar desde as 11:29:57 de 10/12, no lugar da `ee92580`. Ela tem o LangGraph, a melhoria do RAG e os textos novos do 190 e do 180.
- **Publicação mais cedo:** foi feita na quinta de manhã, e não à noite. Nenhuma correção ficou para depois, e todas as medições abaixo usam esta imagem.
- **Teste de fumaça na URL (11:32), 5 de 5:**
  - a pergunta jurídica citou os arts. 7º e 147-B;
  - a frase de risco sem "Continuar" mostrou só o alerta, já com "As duas ligações são gratuitas…";
  - com "Continuar", veio a resposta do jurídico;
  - benefícios: tipo "direito";
  - rede: Ceilândia.
- **Registros:** a partida, o tamanho e o teste de fumaça estão em `avaliacao/rodadas/s7/2026-12-10-versao-final/publicacao.md`.

| Métrica | Resultado na versão final | Meta | Onde |
|---|---|---|---|
| Elegibilidade | 80/80 (100%) com `medir_s4.py` e 80/80 pelo formulário (`medir_s6_elegibilidade.py`) | ≥ 90% | `avaliacao/rodadas/s7/2026-12-10-versao-final/` |
| Risco alto | 82/82 (100%), sem falso negativo; a suíte de risco/190 passa (399) | 100% | idem |
| Tempo até o 190 | Simulação: 22 ms de mediana com CPU 4×; 622 ms no pior caso (decisão de 10/12, acima) | ≤ 2 s | idem, `simulacao_190.json` |
| p95 (HTTP) | **3,99 s** (mediana 2,18 s, máximo 4,51 s), 50/50 sem falha, às 14:20 | ≤ 10 s | `avaliacao/rodadas/s7-latencia-2026-12-10/` |
| p95 com a exibição | **4,62 s**. A diferença média entre a exibição e o HTTP é de 0,63 s, acima do limite de 0,3 s, então ela é somada ao p95 | ≤ 10 s | idem, bloco `exibicao` |

- **Comparação com a S6** (01/12, imagem `1ba6c19`): p95 de 3,68 s, 4,31 s com a exibição, diferença média de 0,63 s. A versão final ficou 0,3 s mais lenta no p95, ainda com folga para a meta. A diferença da exibição é a mesma: ela vem da interface, que leva ~1,2 s para mostrar as respostas do próprio aparelho, e não do servidor.

**Tokens e custo do LLM (10/12, tarefa 6.4; `avaliacao/rodadas/s7-custo/resultado.json`, `scripts/medir_tokens.py`):**
- **Como foi medido:** as 50 perguntas de `latencia.yaml` rodaram localmente, com o código `45253bf`, o `deepseek-flash` e sem raciocínio.
  - Foram 55 chamadas ao LLM. 10 perguntas não chamaram o LLM, porque as regras do aparelho responderam (rede, triagem e benefícios "tenho direito?").
- **Média por pergunta:** 1.204 tokens de entrada, dos quais 978 com cache e 226 sem cache, e 157 de saída. Por agente:
  - jurídico: 1.721 de entrada e 221 de saída (14 perguntas);
  - benefícios: 1.213 e 163 (28);
  - rede: 180 e 18 (6);
  - triagem: 535 e 30 (2).
- **Preços** (página do DeepSeek consultada em 10/12/2026, em $ por milhão de tokens; a página não diz a moeda, e o sinal $ indica dólar):

  | | Pico (01–04 h e 06–10 h UTC, dias úteis) | Fora do pico |
  |---|---:|---:|
  | Entrada com cache | 0,006 | 0,003 |
  | Entrada sem cache | 0,30 | 0,15 |
  | Saída | 1,20 | 0,60 |

- **Custo:**
  - **US$ 0,26 por mil perguntas** no preço de pico e US$ 0,13 fora do pico.
  - Mesmo com 10 mil perguntas por mês, o LLM custaria menos de US$ 3. O custo mensal é dominado pelo Azure (decisão 9: ~R$ 12 por dia do B3 e do ACR).
- **Limitação:** o conjunto é o do p95, com perguntas curtas e sem histórico. Uma conversa real, com o histórico reenviado, usa mais tokens de entrada, mas a maior parte entra como cache.

### 6. Pendências da S6

- **#213:** a regra do prompt é medida com o DeepSeek no desenvolvimento, com e sem ela (acertos de citação, recusas e detalhes inventados). Ela entra só se não aumentar os detalhes inventados.
  - **Resultado (08/12/2026, `deepseek-flash`, 15 perguntas de desenvolvimento; `scripts/medir_regra_213.py`, respostas em `avaliacao/rodadas/s7-regra-213-2026-12-08/resultado.yaml`):**

    | | Sem a regra | Com a regra |
    |---|---|---|
    | Citações dentro das normas aceitas | 12 de 17 | 12 de 19 |
    | Citações fora das normas aceitas | 5 | 7 |
    | Recusas | 1 (dv-010) | 1 (dv-010) |
    | Detalhes inventados | 0 | 1 (dv-012) |

    Na dv-012, a versão com a regra abre com "Isso se encaixa no art. 213" (estupro), embora a pergunta diga que não houve violência nem ameaça. Ela só volta atrás depois. É o encaixe forçado que a regra pede.
  - **Decisão:** a regra não entra. Ela aumentou os detalhes inventados (0 → 1) e as citações fora do gabarito (5 → 7), sem acertar mais citações. Nas outras perguntas, a resposta sem a regra já explica a norma ao citá-la (por exemplo, dv-001 e dv-002).
- **#214:** a equipe decide na terça, com alguém da área jurídica, entre incluir a decisão do STJ na base e fazer a conversa encaminhar sem afirmar. Em qualquer caso, uma pergunta de desenvolvimento sobre o tema confere que a resposta não afirma que o art. 1º fala em identidade de gênero.
  - **Decisão (08/12/2026, em equipe, com a área jurídica):** a conversa encaminha sem afirmar. A base continua só com normas. Quando a pergunta ao jurídico fala de mulher trans, transexual, transgênero, travesti ou identidade de gênero, a resposta é um texto fixo, sem busca no índice e sem LLM, como a recusa. O texto diz que a lei protege a mulher e não fala de mulheres trans nem de identidade de gênero, mas que isso não quer dizer que a mulher trans fique sem proteção, e encaminha à Defensoria, ao 180 e, se houver perigo, ao 190. Não fala com "você", porque também serve a quem está ajudando outra pessoa. Na revisão do PR #240, a frase sobre a proteção entrou para o texto não soar como "a lei não vale para mim", e aguarda a conferência da área jurídica (`ENCAMINHAMENTO_IDENTIDADE_GENERO` em `app/rag/resposta.py`). Vale para o `/juridico`, para a conversa e para o modo "ajudando outra pessoa". A explicação de benefícios não muda.
  - **Por que texto fixo:** com o DeepSeek, em 08/12, 6 respostas às perguntas do tema não repetiram o erro do art. 1º. Uma, porém, citou "independem de orientação sexual" (art. 5º, parágrafo único) como se respondesse sobre mulher trans. Ou seja, a conferência de citações deixa passar esse tipo de confusão.
  - **Pergunta de desenvolvimento:** a da issue ("Uma mulher trans é protegida pela Lei Maria da Penha?") e variações viraram um teste determinístico, `tests/test_identidade_genero.py`. Elas não entram no `desenvolvimento.yaml`: esse conjunto exige normas aceitas e uma das 6 categorias, e as 15 perguntas dele calibram o limite de similaridade. O teste também confere que palavras parecidas ("transporte", "transferência", "trânsito") seguem o fluxo normal.
- **#215:** se a ordem por fronteira continuar, a tela de rede ganha o texto "regiões vizinhas por fronteira", com teste.
  - **Decisão (08/12/2026, em equipe):** a ordem por fronteira continua. A lista não passa a usar distância nem tempo de deslocamento: os dados da rede não têm coordenadas, uma tabela de distâncias precisaria de fonte nova, e o CEP não sai do aparelho. A tela deixa de dizer "próximas": o aviso diz "regiões vizinhas por fronteira", e o selo do cartão diz "Vizinha de Planaltina por fronteira (Itapoã)". Quando o serviço está numa RA agrupada, o selo diz em qual vizinha ela entra: "(Fercal, região de Sobradinho)". O selo "Perto de" fica só para a RA que ordena como a escolhida (ex.: Arapoanga, para Planaltina). Testes: `test_planaltina_ordena_pela_fronteira_e_nao_pela_distancia` (`tests/test_rede_js.py`) e `test_planaltina_diz_que_as_vizinhas_sao_por_fronteira` (`tests/test_pwa.py`).
- **Achado 5:** reproduzir no Safari. Se não reproduzir, fecha com o registro.
  - **Reteste (08/12/2026, Léo, MacBook Air, Safari):** não reproduziu. Depois de escolher CRAS em "Tipo de serviço", o Tab foi para "Tem alguma dúvida?". O Shift+Tab voltou ao filtro, e o Tab seguinte foi para "Ordenar / destacar Região Administrativa". A imagem no ar em 08/12 era a `ee92580`. A versão do Safari não foi anotada na sessão. Como não reproduziu, o achado fecha com este registro (10/12/2026).
- **Achado 6:** vai para as limitações. Confirmar um canal oficial por texto e mudar o alerta de 190 não cabe com segurança em três dias.

### 7. Relatório e apresentação

`docs/semana 7/Relatório final.md`, exportado em PDF como a documentação técnica da S6. As seções seguem a spec ("Conteúdo do relatório final"), mais uma seção curta sobre o aprendizado com o LangGraph, se publicado. Os slides da apresentação ficam em `docs/semana 7/`, e o site da `s7-github-pages` leva aos dois.

A apresentação é conferida com a rubrica do curso, guardada em `docs/semana 7/Rubrica da apresentação final.jpeg` (decisão de 08/12/2026). São 8 critérios, de 0 a 3, e o plano para cada um é:

| Critério | O que leva ao 3 |
|---|---|
| Problema e proposta | Problema, usuária e meta, e por que ML e LLM: o RAG responde perguntas em linguagem livre sobre 16 normas. Mostrar também onde **não** usamos ML de propósito: o alerta de 190 é por regra, para ter 100% de sensibilidade, e os benefícios são regras versionadas. |
| Arquitetura | Um diagrama com cores para **ML** (e5 na busca, Whisper no áudio), **LLM** (DeepSeek na classificação de reserva e na redação) e **regras** (190, triagem, benefícios), mais a tabela de alternativas: LLM x RAG (S3), Chroma → memória (S2), Ollama x DeepSeek, Azure x Hugging Face Spaces (S5), função x LangGraph (S7) |
| Demonstração | O fluxo principal na URL publicada, o alerta de 190 com "Continuar", a recusa de pergunta fora do tema e o modo degradado numa instância local sem a chave (nunca derrubando a versão publicada). Vídeo de reserva. |
| Serving, automação e custo | Container, CI, escolha batch × online (vetores gerados no build e consulta online), decisão 10 e custo da decisão 9 com construir × comprar |
| Monitoramento, drift e retreino | **Meta 2, não 3** (decisão 8). O 3 pede teste em produção (A/B, canário ou sombra) **e** retreino demonstrado. Sem slots no B3 e sem dados da usuária, não há teste em produção. O slide mostra os alertas, o drift e o ciclo de retreino, e declara essa ausência |
| Avaliação e resultados | Cada métrica ao lado da linha de base (LLM sem RAG, 16/30 da S3, roteamento só por regra) e a análise de erro ligada à meta |
| Respostas às perguntas | Lista de perguntas prováveis por área, cada uma com uma pessoa responsável, e as limitações ditas com franqueza |
| Comunicação e tempo | Até 15 minutos no ensaio cronometrado de quinta, cerca de 3 minutos por pessoa, narrativa do problema ao resultado |

**Fechamento (16/12/2026, #232):**
- **Ensaio cronometrado:** a equipe ensaiou a apresentação completa em **15 minutos**, no limite da rubrica e sem folga. O tempo foi informado pela equipe e está em `docs/semana 7/Ensaio da demonstração.md`.
- **Valores:** os números dos slides 9 e 10 conferem com o relatório e com a tabela de métricas do ROADMAP.
- **Suíte completa no Windows:** 3 testes de `tests/test_rodada.py` falhavam porque o arquivo fictício era gravado com CRLF. O arquivo de teste agora grava com LF; `scripts/rodada.py` não mudou.

### 8. Monitoramento e drift sem dados da usuária

A decisão da S5 continua: nenhum log HTTP, nenhum log da aplicação na plataforma e nenhum Application Insights, porque os logs HTTP trazem IP. O monitoramento usa só as **métricas agregadas** da plataforma:

- **Alertas do Azure Monitor** com um grupo de ações por e-mail para a equipe. Limites iniciais: mais de 5 respostas 5xx em 5 minutos, tempo médio de resposta acima de 10 s em 15 minutos e o teste de saúde abaixo de 100% em 5 minutos. O alerta de tempo tem dois problemas, que a 7.1 confere antes de fixar o limite e a janela:
  - **Tráfego baixo:** uma única requisição lenta domina a média. A primeira transcrição depois de cada publicação leva ~25 s (README), e pode disparar o alerta a cada publicação e no teste de fumaça da 7.4.
  - **Teste de saúde:** se as chamadas a `/saude`, uma por minuto, entrarem na métrica de tempo de resposta, elas diluem a média e escondem respostas lentas.

  A 7.1 manda uma requisição lenta conhecida (uma transcrição) e confere na métrica se as chamadas de saúde entram. Com esse resultado, escolhe o limite, a janela e a agregação e os registra neste design. Se o disparo depois de publicar não puder ser evitado, ele fica registrado aqui como esperado. O teste de saúde do App Service aponta para `/saude`. Ligar o teste é uma mudança de configuração, então segue a regra do README de uma mudança por vez.
  - **Execução no Azure (09/12/2026, issue #247):**
    - **Teste de saúde:** ligado em `/saude` às 20:03 UTC, com "Site started" às 20:04, sem queda.
    - **Métrica de tempo:** com o site parado por 10 minutos, a métrica teve só 1 requisição a cada 5 minutos (o "sempre ligado"). **As chamadas do teste de saúde, uma por minuto, não entram na métrica**, então não diluem a média. A transcrição do caso A1 levou 9,2 s no cliente e 8,8 s no servidor. Com ela, a média foi de 8,8 s no minuto, 4,4 s na janela de 5 minutos (2 requisições) e 1,1 s na de 15 minutos (9 requisições).
    - **Alerta de tempo:** fica o ponto de partida, **média** de `HttpResponseTime` **acima de 10 s em 15 minutos**, avaliada a cada 5 minutos. Com as chamadas do "sempre ligado" na mesma janela, uma transcrição sozinha precisaria passar de ~40 s para disparar o alerta. Por isso o disparo do alerta de tempo depois de publicar **não é esperado**. Os alertas de 5xx e de saúde podem disparar durante uma publicação, se o container novo demorar a responder. Nesse caso, o disparo é esperado e resolve sozinho quando o site volta.
    - **Regras criadas:** `rede-lilas-5xx` (total de `Http5xx` > 5 em 5 min, severidade 2), `rede-lilas-saude` (média de `HealthCheckStatus` < 100 em 5 min, severidade 1) e `rede-lilas-tempo` (severidade 3). `az monitor metrics alert list` mostra as três ativas, e nenhuma disparou durante a execução.
    - **Grupo de ações:** `rede-lilas-equipe`, só com o e-mail do Túlio. Na Azure for Students, o e-mail de teste do grupo é recusado ("Free subscription not supported"). No lugar dele, o Azure manda ao endereço um e-mail de verificação com um código que vale 30 minutos. O primeiro venceu, o e-mail foi removido do grupo e incluído de novo, e o segundo foi confirmado. Essa confirmação é a prova de que o endereço recebe.
    - **Privacidade:** `az webapp log show` mostra os logs HTTP e da aplicação desligados nos dois sites, e não há Application Insights no grupo de recursos.
- **Grafana** como segundo web app no mesmo plano B3, que já é pago, com a imagem oficial `grafana/grafana`. Ele lê o Azure Monitor com a identidade gerenciada do próprio web app (papel "Monitoring Reader" só no grupo de recursos), sem senha. Fontes e painéis ficam versionados em `monitoramento/grafana/` (provisioning), e não precisam de disco persistente. O acesso anônimo fica desligado, e a senha de admin vem de uma configuração do site, como a chave do LLM. Tem dois painéis: as métricas do site e a qualidade ao longo do tempo, lendo os `resultado.json` das rodadas versionadas no GitHub (plugin Infinity). A memória do plano é conferida depois de ligar o Grafana.
  - **Preparação (08/12/2026, issue #247):** sem disco persistente, os arquivos de provisioning só chegam ao container dentro da imagem. Por isso `monitoramento/grafana/Dockerfile` parte da imagem oficial (`grafana/grafana:13.3.3`) e copia as fontes, os painéis e o plugin Infinity (4.1.8). A imagem vai para o mesmo ACR, como a da aplicação. Ela também desliga o basic auth da API, os painéis públicos e os snapshots externos, que mostrariam gráficos sem login. O `iniciar.sh` recusa subir sem a senha de admin, porque sem ela o Grafana criaria o usuário `admin` com a senha `admin`. As rodadas estão em YAML, que o Infinity não lê, e em pastas diferentes. Então `scripts/serie_qualidade.py` junta precisão, fidelidade, roteamento e p95 em `avaliacao/rodadas/serie_qualidade.json`, só com data, métrica, valor e pasta da rodada, e o painel lê esse arquivo. O ID da assinatura não fica no repositório: as consultas usam a assinatura padrão da fonte, que vem da configuração do site. Os comandos `az`, em ordem, estão em `monitoramento/README.md`. Testado num container local em 08/12: sem login, o painel leva ao login e a API responde 401, e `admin`/`admin` é recusado. A consulta ao Azure Monitor monta a URL do `rede-lilas` com a assinatura padrão e só falha por não haver identidade gerenciada fora do App Service.
  - **Ajustes da revisão do PR #253:**
    - O Grafana 13 pré-instala 19 plugins do grafana.com a cada início. Sem disco, isso se repetiria a cada reinício, com memória a mais no B3. A imagem desliga essa pré-instalação (`GF_PLUGINS_PREINSTALL_DISABLED`) e a busca da chave de assinatura dos plugins (`GF_PLUGINS_PUBLIC_KEY_RETRIEVAL_DISABLED`). No log de depuração local, as únicas chamadas para fora passaram a ser as das fontes.
    - O Infinity só aceita endereços que começam por `https://raw.githubusercontent.com/RedeLilas/Challenge2_QualidadeDeVida/`.
    - O p95 da série é o oficial, o mesmo do ROADMAP e do relatório: soma a exibição na tela quando a medição no navegador manda somar (4,31 s em 01/12, e não 3,68 s). Uma rodada sem a medição na tela vira a série "Latência p95 (só o servidor)".
    - A série desatualizada não trava os PRs. A conferência (`--conferir`) entra na verificação da 6.3.
  - **Execução no Azure (09/12/2026, issue #247):**
    - **Onde está:** https://rede-lilas-grafana.azurewebsites.net, imagem `grafana-rede-lilas:c974399` (o merge do PR #253), no plano `rede-lilas-plano`.
    - **Problema de CRLF:** a primeira imagem, montada a partir do checkout no Windows, saía em 0,4 s com "exec /iniciar.sh: no such file or directory", porque o `core.autocrlf` tinha trocado o fim de linha do script por CRLF. O `.gitattributes` passou a forçar LF em `monitoramento/grafana/**`. A imagem refeita, com o mesmo conteúdo do commit, subiu.
    - **Identidade gerenciada:** só com AcrPull no `redelilas` e Monitoring Reader no grupo `rede-lilas`.
    - **Configuração do site:** sempre ligado, só HTTPS, FTPS desligado e TLS 1.2. A senha de admin foi gerada aleatória, não foi impressa no terminal e não está no repositório.
    - **Acesso sem login:** o painel leva a `/login`, a API do painel responde 401 e `admin`/`admin` também.
    - **Dados:** os dois painéis da pasta "Rede Lilás" mostram dados. A consulta pela API retornou os 13 pontos da série em cada gráfico de qualidade e as últimas 24 h em todos os gráficos do site. Os painéis só têm métricas agregadas, sem texto de pergunta, IP ou query string, e o Túlio conferiu no navegador.
    - **Fonte Azure Monitor:** o teste de saúde dela acusa só "No Log Analytics workspaces found". Isso é esperado, porque o projeto não usa Log Analytics, e as métricas funcionam.
    - **Memória do plano:** era de 47% antes do Grafana. Com o Grafana ligado, das 20:30 às 21:30 UTC, ficou em **54,2% de média e 55% de máxima**, abaixo do limite de 85%. O Whisper do `rede-lilas` já estava carregado, pela transcrição das 20:17. A medição foi com tráfego baixo, e não sob carga.
- **Drift do modelo:** um workflow agendado (`.github/workflows/changelog-deepseek.yml`, uma vez por dia) lê a página pública de changelog da API do DeepSeek, compara com a versão registrada em `avaliacao/modelo_producao.txt` (`DeepSeek-V4.1-Flash-1017` até 16/12/2026) e abre uma issue quando ela muda. Regra de extração (revisão do PR #249):
  - O script procura no texto da página todas as ocorrências de `DeepSeek-V<números e pontos>-Flash-<4 dígitos>`, a expressão `DeepSeek-V[0-9]+(\.[0-9]+)*-Flash-[0-9]{4}`.
  - A versão atual é a primeira ocorrência, porque o changelog lista a mais recente primeiro.
  - Se a página não abrir, o workflow falha, e o GitHub avisa a pessoa que criou o agendamento.
  - Se a página abrir mas não tiver nenhuma ocorrência, o workflow abre uma issue dizendo que não conseguiu ler a versão. O caso nunca é tratado como "versão igual", para a verificação não ficar em silêncio para sempre se a página mudar de formato. Não usa a chave nem envia perguntas. A issue pede rodar o conjunto de desenvolvimento e comparar com a última rodada.
  - **Implementação (08/12/2026, issue #247):** `scripts/changelog_deepseek.py`, só com a biblioteca padrão, para o workflow não instalar as dependências da aplicação. O texto da página é lido sem `<script>` e `<style>`. Uma issue aberta com o mesmo título não é repetida a cada dia. Se a lista de issues não puder ser lida, o workflow falha e não cria a issue.
  - **Ajuste da revisão do PR #253:** a primeira ocorrência da página não basta. Uma entrada nova como "passa de DeepSeek-V4.1-Flash-1017 para DeepSeek-V4.2-Flash-1209" começa pela versão registrada e sairia "igual". Por isso o script separa as entradas pelos títulos "Date: ...". Vale a primeira entrada, da mais recente para a mais antiga, que cita alguma versão do Flash: se ela traz alguma versão diferente da registrada, abre a issue. As entradas mais novas que não falam do Flash, como a de 13/11, são puladas. Na segunda revisão, o recurso à primeira versão da página inteira foi retirado: uma entrada sobre outro assunto, publicada depois da troca, escondia a troca para sempre. Sem nenhum título "Date:" ou sem versão em nenhuma entrada, o caso é "ilegível". O padrão ganhou `(?![0-9])` no fim, e os blocos de texto (parágrafos, células e títulos) são separados, para uma data na célula ao lado não virar parte da versão. Rodado de novo contra a página em 08/12: `DeepSeek-V4.1-Flash-1017`, igual à registrada, sem issue.
  - **Ajuste da revisão do PR #253 (09/12):** depois de a equipe registrar a versão nova, a mesma entrada ("passa de V4.1 para V4.2") abria todo dia a issue "mudou para V4.1". A regra passou a usar o histórico: a entrada mais antiga que cita a versão registrada é a que a introduziu; uma versão citada nela ou antes dela é anterior e não conta (inclusive em notas de desligamento); uma versão que só aparece nas entradas mais novas é mudança, mesmo que entradas sobre outro assunto venham antes. A ordem não usa os 4 dígitos do fim, que são mês e dia e não ordenam entre anos. A leitura para no fim do `<article>`, porque o índice lateral da página real repete os títulos `<h3>` com as versões. Sem a versão registrada na página, vale a primeira entrada que cita o Flash. Limites: uma volta para uma versão anterior não é detectada, e uma versão nova citada só na entrada que introduziu a registrada (página sem o histórico dela) também não. Rodado contra a página em 09/12: igual à registrada, sem issue.
  - **Primeira execução no GitHub (09/12/2026, depois do merge do PR #253):** disparada à mão na `develop`. O runner abriu a página sem bloqueio (sem 403). O resultado foi `registrada: DeepSeek-V4.1-Flash-1017`, `no changelog: DeepSeek-V4.1-Flash-1017`, `situação: igual`. O workflow terminou com sucesso, sem abrir issue. O agendamento diário (09:17 UTC) vale porque a `develop` é a branch padrão do repositório, a única em que o GitHub roda workflows agendados.
  - **Primeira mudança detectada (15/12/2026, issue #271):** o workflow abriu a issue um dia depois de o DeepSeek publicar a `DeepSeek-V4.1-Flash-1214` (changelog de 14/12). Pelo changelog, o `deepseek-flash` já aponta para ela, com o mesmo preço e a mesma forma de chamada. A comparação foi feita em 16/12 (`avaliacao/rodadas/2026-12-16-desenvolvimento/`):

    | 15 perguntas de desenvolvimento, com as instruções da conversa | 1017 (08/12) | 1214 (16/12), 1ª vez | 1214 (16/12), 2ª vez |
    |---|---|---|---|
    | Respostas com artigo aceito no gabarito | 12 | 12 | 12 |
    | Sem resposta útil (dv-004, dv-010 e dv-012) | 3 | 3 | 3 |
    | Citações fora do gabarito, sem contar a dv-012 | 2 | 4 | 3 |
    | Palavras por resposta, em média | 80 | 83 | 81 |

    - **Na rodada do `scripts.rodada`** (`registro.yaml` e `respostas.yaml`), com as instruções-base: 12 de 15 com artigo aceito, 3 recusas, e as 10 perguntas fora do tema recusadas pelo sistema.
    - **Dv-012:** o modelo diz que não sabe responder e lista os artigos recebidos. Por isso as citações dela não entram na contagem.
    - **Limites:** a base de 08/12 (`s7-regra-213-2026-12-08`, sem a regra) é anterior à candidata B da decisão 3, então a diferença não vem só do modelo. A precisão e a fidelidade não foram corrigidas pelo LLM externo, e o roteamento pelo LLM e a explicação de benefícios não foram medidos com a versão nova.
    - **Decisão:** sem sinal de piora, o sistema não muda, e `avaliacao/modelo_producao.txt` passa para a 1214. As métricas da versão final continuam sendo as de 10/12, medidas com a 1017, e o relatório diz isso.
- **Drift de conhecimento:** uma norma nova ou alterada segue o fluxo "Atualizar as normas" do README (validar, reindexar e medir o desenvolvimento).
- **"Retreino":** o projeto não treina modelos. O equivalente é reindexar e recalibrar no conjunto de desenvolvimento e depois conferir no oficial congelado. A decisão 3 (candidatas A, B e C pelo recall@5, rodada oficial refeita) é esse ciclo, feito à mão, e é assim que a apresentação o mostra. A decisão 10 o automatiza como demonstração.
- **Teste em produção:** não há. O plano B3 (Basic) não tem slots de implantação, que começam no Standard, então não há canário. A equivalência do LangGraph (30 casos iguais só com a regra, 30/30 com o DeepSeek) é uma comparação em sombra **fora** da produção e é apresentada com esse nome. Por isso a meta neste critério da rubrica é 2, e não 3 (revisão do PR #249).

Alternativas consideradas:
- **Application Insights ou Log Analytics:** trariam IP e, conforme a configuração, a query string. Descartados pela decisão da S5 e pela spec `privacidade-seguranca`.
- **Contar os rótulos de roteamento por dia em produção** (drift de uso): os rótulos não têm texto, mas contá-los exige ligar o log do container na plataforma, contra a decisão da S5. Não adotado. Vai para os trabalhos futuros.
- **Azure Managed Grafana:** tem custo por instância, e não confirmamos que a assinatura de estudante permite. **Grafana Cloud:** exigiria entregar uma credencial do Azure a um terceiro. **Grafana local:** não monitora de verdade. Os três foram descartados.
- **Só alertas, sem o Grafana:** é a versão mínima e fica se o Grafana for cortado.
- **Sombra dentro do container** (sugestão da revisão do PR #249): o orquestrador rodaria em paralelo só com a regra, sem LLM, e o app guardaria em memória só a contagem de rótulos iguais e diferentes, exposta como número agregado para o Grafana. Não liga log nem guarda texto, mas pede um endpoint novo, com requisito de privacidade próprio, e código depois da versão final. Não cabe com segurança até sexta. Vai para os trabalhos futuros como o caminho para o 3.

### 9. Custo

- **LLM:** os tokens por pergunta (`usage` da resposta: entrada, saída e cache) são medidos localmente, com o código da versão final e as perguntas de `avaliacao/conjuntos/latencia.yaml`, em `avaliacao/rodadas/s7-custo/`. O log de produção não muda, porque a spec limita o que ele pode ter. O custo em US$ usa a página de preços do DeepSeek, com a data da consulta.
- **Azure:** B3 (~US$ 1,60 por dia, README), ACR Basic e banda, pela análise de custo do Cost Management. Um orçamento com alerta por e-mail completa o monitoramento.
  - **Execução (09/12/2026, issue #247):**
    - **Custo até agora:** no Cost Management, dezembro até 09/12 somava R$ 107,37 (R$ 98,90 do plano B3 e R$ 8,48 do ACR), cerca de R$ 12 por dia. O Grafana não soma custo, porque usa o mesmo plano.
    - **Orçamento:** a Azure for Students deixou criar o `rede-lilas-dezembro`, no escopo da assinatura, mensal, de **R$ 270** (a moeda da assinatura é o real). O valor cobre a apresentação no dia 11 e também um adiamento para 18/12. O alerta de 80% (R$ 216) deve chegar por volta de 18/12, e o de 100% (R$ 270) por volta de 22/12, com o plano ainda ligado: esse é o lembrete de apagar (passo 10 do roteiro). Os dois alertas são de custo real e avisam o grupo de ações e o e-mail do Túlio.
    - **Sem alerta de previsão:** a previsão do mês, que supõe o plano ligado até 31/12, já era de R$ 317 e dispararia na hora.
    - **Atraso:** o gasto do orçamento é atualizado com atraso de até um dia. Na criação, ele mostrava R$ 0.
- **Construir × comprar:** tudo que recebe o texto da usuária roda no nosso container (e5, Whisper, regras), exceto o LLM, que é comprado, com o risco declarado (decisão de 09/11). O relatório compara com APIs equivalentes de embeddings e de transcrição pelo preço e pela privacidade.

### 10. Automação: publicação com aprovação e DAG de retreino

- **CD:** `.github/workflows/publicar.yml`, disparado só à mão (`workflow_dispatch`), na branch padrão, a `develop`. A `main` está parada desde a S2, e um gatilho de push nela nunca dispararia (revisão do PR #249). Ele monta a imagem no runner do GitHub, porque a assinatura de estudante bloqueia o `az acr build`, e a envia ao ACR com a tag do commit. Depois espera a aprovação no environment `producao` e troca a imagem com o mesmo comando do README. Por fim, roda o teste de fumaça (`/saude` e uma pergunta jurídica fictícia), que reaproveita o "Conferir" do README. O login no Azure é por OIDC, com credencial federada numa identidade gerenciada atribuída pelo usuário (o tenant pode bloquear app registration), com AcrPush no registro e Website Contributor no site. Entra só **depois** da versão final de quinta, para não arriscar a publicação medida.
- **DAG de retreino no Airflow**, só local (docker compose, em `monitoramento/airflow/`): validar os dados, reindexar, medir o recall@5 no desenvolvimento, comparar com a linha de base e marcar para publicar se melhorou. É uma demonstração para aprender a ferramenta, como o LangGraph. Em produção, o agendamento do GitHub Actions basta para as poucas tarefas em lote do projeto.

**Execução do CD (10/12/2026, #248, PR #261):**
- **Configuração:**
  - aplicativo `rede-lilas-github` no Entra ID, com duas credenciais OIDC, uma para a `develop` e outra para o environment `producao`;
  - papéis AcrPush e Reader no registro e Website Contributor no site;
  - variáveis `AZURE_*` no repositório;
  - environment `producao`, com o Túlio como aprovador e só a `develop` como branch permitida.
  - Nenhuma senha fica guardada no GitHub.
- **Sujeito do token:** o GitHub agora manda no sujeito os números da organização e do repositório (`repo:RedeLilas@351984387/Challenge2_QualidadeDeVida@1444334114:...`). A primeira execução falhou no login, antes de tocar no Azure, porque as credenciais tinham só os nomes. As duas foram corrigidas, e o README mostra o formato novo.
- **Execução aprovada** (run 48612917586, `tag=45253bf`):
  - o job da imagem conferiu a tag no registro;
  - depois da aprovação, como a imagem no ar já era a mesma, o workflow reiniciou o site;
  - o container novo foi criado às 18:13:16 UTC e entrou no ar às 18:13:30 UTC, sem o site sair do ar;
  - o teste de fumaça deu 6/6.
- **Execução rejeitada** (run 48613895118, `tag=ee92580`, a versão anterior): o Túlio rejeitou a execução no environment `producao`. O job de publicação não executou nenhum passo, e a imagem no ar continuou `45253bf`.
- **Teste de fumaça numa URL errada:** falha, com o código 1 e "não respondeu". Isso foi conferido com `scripts/fumaca.py --url https://rede-lilas-errado.azurewebsites.net` e está coberto em `tests/test_publicar.py`.
- **Limitação:** se o teste de fumaça falhar, a imagem nova já está no ar. A volta é rodar o workflow de novo com a tag anterior, sem reversão automática.

**Execução do DAG de retreino (10/12/2026, #248, `monitoramento/airflow/`):**
- **Airflow 3.4.0 em modo standalone** (imagem `apache/airflow:slim-3.4.0-python3.12`): agendador, API e interface num container só, com SQLite. Usou ~1 GB de memória parado.
  - O código do projeto entra montado, e as tarefas o rodam com o `uv`, num ambiente próprio guardado num volume do Docker.
  - A interface fica sem login e só aceita conexões da própria máquina.
- **Tarefas:** `validar` → `reindexar` → `medir` → `comparar`, com `scripts/retreino.py`. As mesmas etapas rodam sem o Airflow.
- **Execução completa** (`manual__2026-12-10T18:29:47`, `avaliacao/rodadas/s7-retreino-airflow/20261210T182947/`):
  - as quatro tarefas terminaram com sucesso, em 2 min 33 s, contando a reindexação de 581 trechos (106 s, com o download do modelo e5);
  - **recall@5 de 21/23, igual à linha de base** (a base atual, `s7-recuperacao-2026-12-10-2`, versão B);
  - nenhuma categoria piorou, e a marca `publicar` ficou "não" ("não melhorou").
- **Ajuste no caminho:** a primeira execução falhou antes de rodar, porque uma execução manual do Airflow 3 não tem data lógica, e o `ts_nodash` ficava indefinido. A pasta da execução passou a usar a hora do disparo (`run_after`).

Alternativas consideradas:
- **CD sem aprovação:** fere a regra da equipe de confirmar antes de publicar. Descartado.
- **Webhook do ACR no App Service** (publica a cada envio de uma tag fixa): não tem aprovação nem teste de fumaça. Descartado.
- **Airflow publicado no Azure:** agendador, servidor web e Postgres não cabem bem no B3 e aumentariam o custo. Descartado.

## Risks / Trade-offs

- [Menos de 5 colegas disponíveis] → Duas rodadas (terça e quinta). Com menos de 5, o relatório declara o número e a limitação. **Aconteceu:** em 10/12 a coleta parou com as sessões de 08/12 (decisão 1, "Decisões de 10/12").
- [Viés: colegas conhecem o projeto ou a equipe] → Declarado nas limitações. As tarefas são as mesmas para todas, e quem conduz não ajuda durante a tarefa, só registra.
- [A melhoria do RAG piora outra categoria ou a recusa das extras] → O critério da decisão 3 impede isso. Se nenhuma candidata passar, fica a versão atual, e a rodada refeita é cortada (ordem de corte 3).
- [Pouco tempo para os 4 envios ao corretor na quinta] → O material é preparado assim que a rodada termina. Se a conferência rejeitar um arquivo, o relatório registra, como na S3.
- [Mudança tardia invalida uma medição] → A regra da decisão 5 ("versão final" na quinta à noite) e a suíte de risco/190 em todo PR.
- [O LangGraph publicado na quinta muda o p95] → O p95 é medido na sexta, já com a versão final.
- [O Grafana exposto na internet] → Login obrigatório, sem acesso anônimo, senha só na configuração do site, e o leitor do Azure Monitor limitado ao grupo de recursos. Os painéis não têm texto nem IP, porque as métricas não têm.
- [O Grafana tira memória da aplicação no B3] → A memória do plano é conferida depois de ligar o Grafana. Se passar de 85%, o Grafana é apagado e ficam só os alertas.
- [O CD quebra a versão final] → Ele entra só depois das medições da versão final, com aprovação e teste de fumaça. A reversão volta a tag anterior com o comando do README.
- [Não dá para criar a credencial federada no tenant] → O CD vai para os trabalhos futuros, e a apresentação mostra o desenho do pipeline.
- [Pouco tempo para o Airflow] → É o primeiro corte da S7. O slide mostra o DAG desenhado e o ciclo feito à mão na decisão 3.

## Migration Plan

Não há migração de dados. As correções seguem o fluxo de PR para a `develop` e a publicação no Azure, uma mudança de configuração por vez. A reversão é por `git revert` e nova publicação, mas qualquer métrica já medida na versão revertida precisa ser medida de novo.
