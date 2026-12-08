# Design

## Context

Veja `proposal.md` (Why). O que já existe e é reaproveitado:

- **Rodadas da S3:** `scripts/rodada.py` (congelar, rodar desenvolvimento e oficial), `scripts/envios.py` e `scripts/conferir.py` (envios às cegas e conferência do retorno), rubricas em `avaliacao/rubricas/` e o congelamento em `avaliacao/conjuntos/oficial.congelamento.yaml`.
- **Medições da S4 e da S6:** `scripts/medir_s4.py` (elegibilidade e risco alto em QuickJS), `scripts/medir_s6_elegibilidade.py` (elegibilidade passando pelo formulário), `scripts/medir_latencia.py` com `avaliacao/conjuntos/latencia.yaml` e `scripts/medir_exibicao.py`.
- **RAG jurídico:** `multilingual-e5-base`, passagem com `citacao`, `capitulo` e `texto` (`app/rag/indice.py`), top 5 e limite de similaridade de 0,81 (mantido em 15/11).
- **Conjunto de desenvolvimento:** 25 perguntas, só 4 delas de "crime". O conjunto oficial tem 30, e o diagnóstico da S3 aponta of-005, of-024, of-025, of-027 e of-028 sem o artigo aceito no top 5.
- **Calendário:** terça 08, quinta 10 e sexta 11/12. A `s7-orquestrador-langgraph` publica até quinta à tarde ou é cortada.

## Goals / Non-Goals

**Goals:**
- SUS medido com pelo menos 5 colegas, em duas rodadas (terça e quinta), com cálculo por script.
- Uma melhoria de recuperação escolhida por medição no desenvolvimento, e a rodada oficial refeita.
- Todas as métricas com data e versão da imagem final no relatório.

**Non-Goals:**
- Novo conjunto oficial ou mudança nas 30 perguntas (fere "Separação e congelamento").
- Trocar o modelo de produção, o modelo de embeddings ou o corretor.
- Revisão humana das notas do corretor (decisão de 09/11).

## Decisions

### 1. SUS em papel, digitado num CSV

O questionário SUS de 10 itens, numa tradução publicada para o português brasileiro (o roteiro registra a fonte), é impresso. Cada folha leva só um código de sessão (S01, S02…). A equipe digita as respostas em `avaliacao/rodadas/s7-sus/respostas.csv` (`codigo,data,i1..i10`), e `scripts/calcular_sus.py` calcula as notas como na spec, gravando o `resultado.json`.

Alternativas consideradas:
- **Google Forms:** manda as respostas a um serviço externo e pode pedir login com a conta da instituição, o que identificaria a pessoa. Descartado.
- **Formulário dentro da PWA:** exigiria uma rota nova para guardar respostas, e o servidor hoje não guarda nada. Descartado.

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

### 4. Rodada oficial refeita

Com a candidata escolhida publicada, `scripts.rodada congelar` confere que o hash de `oficial.yaml` é o mesmo da S3, sem novo congelamento do conteúdo. As duas versões (LLM sem RAG e com RAG) rodam no mesmo dia, com o `deepseek-flash` e o changelog registrados, em `avaliacao/rodadas/<data>-oficial/`, sem sobrescrever a rodada da S3. Os 4 envios ao Gemini 4 Argon seguem a S3: códigos neutros, ordem sorteada, 3 respostas erradas de propósito por arquivo e conferência pelo `scripts/conferir.py`.

### 5. Métricas da versão final

| Métrica | Como | Quando |
|---|---|---|
| Precisão e fidelidade | Rodada refeita (decisão 4) | Quinta |
| Elegibilidade | `medir_s4.py` e `medir_s6_elegibilidade.py` | Quinta, depois da publicação final |
| Risco alto | `medir_s4.py` e a suíte de risco/190 | Quinta |
| Tempo até o 190 | 10 frases por texto no iPhone e no Android, gravação de tela com a taxa de quadros real e o tempo de cada frase | Quinta |
| p95 | `medir_latencia.py` e `medir_exibicao.py` na URL | Sexta de manhã, com a imagem final |
| SUS | Decisão 1 | Terça e quinta |

A "versão final" é a imagem publicada na quinta à noite. Correções depois disso só entram se não mexerem no que já foi medido, ou se a medição for repetida.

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
- **Achado 6:** vai para as limitações. Confirmar um canal oficial por texto e mudar o alerta de 190 não cabe com segurança em três dias.

### 7. Relatório e apresentação

`docs/semana 7/Relatório final.md`, exportado em PDF como a documentação técnica da S6. As seções seguem a spec ("Conteúdo do relatório final"), mais uma seção curta sobre o aprendizado com o LangGraph, se publicado. Os slides da apresentação ficam em `docs/semana 7/`, e o site da `s7-github-pages` leva aos dois.

## Risks / Trade-offs

- [Menos de 5 colegas disponíveis] → Duas rodadas (terça e quinta). Com menos de 5, o relatório declara o número e a limitação.
- [Viés: colegas conhecem o projeto ou a equipe] → Declarado nas limitações. As tarefas são as mesmas para todas, e quem conduz não ajuda durante a tarefa, só registra.
- [A melhoria do RAG piora outra categoria ou a recusa das extras] → O critério da decisão 3 impede isso. Se nenhuma candidata passar, fica a versão atual, e a rodada refeita é cortada (ordem de corte 3).
- [Pouco tempo para os 4 envios ao corretor na quinta] → O material é preparado assim que a rodada termina. Se a conferência rejeitar um arquivo, o relatório registra, como na S3.
- [Mudança tardia invalida uma medição] → A regra da decisão 5 ("versão final" na quinta à noite) e a suíte de risco/190 em todo PR.
- [O LangGraph publicado na quinta muda o p95] → O p95 é medido na sexta, já com a versão final.

## Migration Plan

Não há migração de dados. As correções seguem o fluxo de PR para a `develop` e a publicação no Azure, uma mudança de configuração por vez. A reversão é por `git revert` e nova publicação, mas qualquer métrica já medida na versão revertida precisa ser medida de novo.
