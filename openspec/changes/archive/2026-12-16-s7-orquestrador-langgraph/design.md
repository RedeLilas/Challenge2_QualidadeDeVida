# Design

## Context

Veja `proposal.md` (Why). Estado atual de `app/orquestrador.py`:

- `orquestrar(pedido, *, indice, cliente)` chama `risco.avaliar()`. Com sinal e sem `alerta_visto`, devolve só o alerta. Sem isso, chama `classificar()` e depois `_resposta_do_agente()`, registra no log quem decidiu e o agente, e monta a `RespostaOrquestrar`.
- `classificar(texto, cliente)` segue a ordem `por_regra` → `por_llm` → reserva no jurídico. Na saída do LLM, aplica a ordenação (triagem primeiro) e as travas `_ajustar_tipo` e `_nao_recusar_relato`.
- `scripts/medir_roteamento.py` e os testes importam `classificar`, `por_regra`, os modelos Pydantic e as instruções. `tests/test_orquestrar_rota.py` e `tests/test_modo_ajudando.py` trocam `orquestrador.explicar_beneficio` em tempo de execução, então os nós precisam ler esse atributo na hora da chamada.
- A rota `POST /orquestrar` é síncrona (`def`) e converte `llm.LLMIndisponivel` em 503.

A versão mais recente no PyPI em 08/12 é o `langgraph` 1.2.x, com Python ≥ 3.10. Ele depende de `langchain-core`, `langgraph-checkpoint`, `langgraph-prebuilt` e `langgraph-sdk`, e o `langchain-core` traz o `langsmith`.

## Goals / Non-Goals

**Goals:**
- Declarar o fluxo do orquestrador como `StateGraph`, com um nó por etapa e arestas condicionais que mostrem as decisões.
- Manter, sem mudança de teste, todo o comportamento atual: contrato, ordem, travas, reserva, log e 503.
- Gerar do código um diagrama que sirva para a documentação, o relatório e o site.

**Non-Goals:**
- Usar os modelos de chat do LangChain (`ChatOpenAI` etc.): o `app/llm.py` continua sendo o único cliente do LLM.
- Paralelizar agentes ou responder às "outras perguntas" no mesmo pedido.
- Reescrever o RAG (`app/rag/`) como grafo.

## Decisions

### 1. `StateGraph` com subgrafo de classificação

```
START → risco ─(sinal e sem "Continuar")→ so_alerta → END
           └─(sem sinal ou com "Continuar")→ classificacao ─(agente)→ fora_do_tema │ juridico │ explicacao_beneficios │ no_aparelho → montar → END

classificacao (subgrafo):
START → regra ─(decidiu)→ END
          └─(não decidiu)→ llm ─(saída válida)→ travas → END
                              └─(inválida/indisponível)→ reserva → END
```

- **Escolha do agente:** é uma aresta condicional que sai do nó `classificacao` (a mesma lógica do antigo `_resposta_do_agente`), sem um nó `responder` separado. Assim, o diagrama mostra os quatro caminhos saindo direto da classificação.
- **Estado:** um `TypedDict` com o pedido, o sinal de risco, a `Classificacao` e a resposta do agente. Os nós devolvem só as chaves que alteram.
- **Subgrafo:** `classificar(texto, cliente)` passa a invocar o subgrafo compilado e devolve a mesma `Classificacao` de hoje. Assim, os scripts de medição e o servidor usam o mesmo caminho, e a regra não fica duplicada.
- **Funções reaproveitadas:** os nós chamam `por_regra`, `por_llm`, `_ajustar_tipo`, `_nao_recusar_relato` e a lógica de `_resposta_do_agente`, sem copiar essas funções. O grafo só substitui a composição delas.

Alternativas consideradas:
- **Manter o código como está:** não cumpre o objetivo de aprender a ferramenta.
- **Agente ReAct ou agente com ferramentas (LLM escolhe o caminho):** o LLM passaria a decidir também o caminho do risco e a ordem regra → LLM, o que fere a spec `triagem-risco` (risco por regra, sem LLM) e a `conversa` (regra antes do LLM). Descartado.
- **API funcional (`@entrypoint`/`@task`):** é mais curta, mas não gera um diagrama com as arestas condicionais, que é o principal ganho para o aprendizado e para a apresentação.
- **Grafo paralelo atrás de flag:** descartado pela equipe em 08/12, porque dobraria a manutenção na última semana.

### 2. Cliente e índice passados como contexto de execução

O cliente do LLM (o `_ClienteSobDemanda` da rota ou um falso nos testes) e a função `indice` mudam a cada pedido. Eles vão pelo contexto de execução do LangGraph (`context_schema` com um `dataclass`, lido no nó pelo `Runtime`), não pelo estado. Assim, eles não entram no estado do grafo e nunca são serializados.

Alternativa: fechar o cliente e o índice num grafo compilado por pedido. Descartada porque recompilar o grafo a cada pedido custa tempo e esconde a estrutura. O grafo é compilado uma vez, no carregamento do módulo.

### 3. Sem checkpointer, sem rastreamento, sem nova tentativa

- `compile()` sem checkpointer e sem store. Um teste confere que `grafo.checkpointer` é `None` (spec `privacidade-seguranca`, "Sem estado da conversa no servidor").
- **LangSmith desligado pelo código:** o rastreamento liga com `LANGSMITH_TRACING` (ou o antigo `LANGCHAIN_TRACING_V2`) igual a `true`, e nenhuma das duas existe no `.env.example`, no Dockerfile ou no App Service. Só isso não bastava: na revisão do PR #239, com a variável definida, o grafo tentou enviar cerca de 28 KB de dados de execução, com o texto do pedido. Por isso, o orquestrador desliga o rastreamento de duas formas: `langsmith.configure(enabled=False)` no carregamento do módulo, que vale para o processo inteiro e tem precedência sobre a variável, e `langsmith.tracing_context(enabled=False)` em `classificar()` e `orquestrar()`. Passar `config={"callbacks": None}` no `invoke` não resolve (teste da revisão). O teste define `LANGSMITH_TRACING=true` com um endpoint local e confere que nenhuma conexão é aberta. Sem as duas barreiras, ele falha. Sem o `configure`, ele falha na conferência de `tracing_is_enabled()`. O README continua pedindo para não definir essas variáveis.
- **Sem `RetryPolicy`:** uma nova tentativa repetiria chamadas ao LLM e aumentaria a latência. O `LLMIndisponivel` sobe do nó até a rota, que continua devolvendo 503 (teste atual).

### 4. Log continua só com rótulos

O `logger.info("roteamento decidido_por=%s agente=%s", …)` sai de `orquestrar()` e vai para o nó `montar`, com o mesmo formato. O LangGraph não registra o estado nos logs por padrão, e o teste do log sem texto, que já existe, continua valendo.

### 5. Diagrama Mermaid versionado

Um comando (`uv run python -m scripts.diagrama_orquestrador`) grava `grafo.get_graph(xray=True).draw_mermaid()` em `docs/orquestrador.mmd`. Um teste gera o texto de novo e compara com o arquivo. O GitHub mostra Mermaid em Markdown, e o site da `s7-github-pages` mostra o diagrama como texto pré-renderizado ou SVG gerado no build, sem script de terceiros.

Alternativa: `draw_mermaid_png()`. Descartada porque chama um serviço externo (mermaid.ink) para desenhar.

### 6. Equivalência medida, não só testada

- Suíte padrão sem nenhum teste alterado, mais o teste novo do grafo.
- `scripts/medir_roteamento --sem-llm`: as decisões da regra são comparadas, caso a caso, com a rodada `avaliacao/rodadas/s4/2026-11-19-roteamento-2`.
- Uma rodada com o DeepSeek (`deepseek-flash`, temperatura 0) registrada em `avaliacao/rodadas/s7/`. Ela serve de evidência, sem meta: o LLM varia entre chamadas (achado da S6, #202), então só a parte da regra precisa ser idêntica.

## Risks / Trade-offs

- [Troca no orquestrador na última semana pode quebrar a conversa] → Ordem de corte: é a primeira mudança da S7 a cortar. O merge só acontece com a suíte inteira e a de risco/190 passando. Se não estiver publicada até quinta à tarde, a versão atual fica.
- [Imagem maior e partida a frio mais longa] → A imagem é medida antes e depois. A partida a frio (hoje cerca de 38 s até o índice) é medida de novo. O LangGraph é pequeno perto do torch e do Whisper.
- [Latência extra do grafo] → O grafo roda localmente, com custo de milissegundos. O p95 é medido de novo na rodada oficial da `s7-validacao-final`, que acontece depois desta publicação.
- [O LangSmith ligar por variável de ambiente definida por engano] → Teste e README. As variáveis do App Service são conferidas na publicação.
- [API do LangGraph muda entre versões (o `context_schema` é recente)] → A versão fica fixada no `uv.lock`, e o README registra a versão usada.
- [Exceção dentro do nó vir embrulhada pelo LangGraph] → O teste atual do 503 cobre isso. Se a exceção vier embrulhada, a rota desembrulha antes de responder.

## Migration Plan

1. Branch a partir da `develop`: dependência, grafo e testes (terça e quinta).
2. PR com a suíte padrão, a de risco/190 e a medição de roteamento só com a regra.
3. Publicação no Azure com uma mudança de configuração por vez (decisão de 25/11), smoke test na URL e medição da partida a frio.
4. **Reversão:** `git revert` do merge e nova publicação. O contrato não muda, então o navegador não precisa de alteração em nenhum dos dois sentidos.

## Open Questions

Nenhuma. O formato do diagrama no site (SVG exportado do `.mmd`) foi decidido no design da `s7-github-pages` (decisão 4).

## Linha de base (tarefa 1.1, 08/12)

Medida na `develop` em `f424eca`, antes de qualquer mudança no orquestrador.

- **Roteamento só com a regra:** `avaliacao/rodadas/s7/2026-12-08-roteamento-so-regra/`. Dos 30 casos de `avaliacao/conjuntos/s4/roteamento.yaml`, 20 foram decididos pela regra, com 20 acertos (5 de benefícios, 8 do jurídico, 5 de rede e 2 de triagem). Os outros 10 precisam do LLM e ficam como "não medido". A tarefa 4.1 compara essa rodada, caso a caso, com a do branch.
- **Imagem publicada:** `redelilas.azurecr.io/rede-lilas:ee92580` (amd64), com 15 camadas e 1.687.203.024 bytes comprimidos (1,57 GiB). As duas maiores camadas têm 1.067 MiB e 482 MiB. O tamanho foi lido no manifesto do Azure Container Registry (`az acr manifest show`), porque o Docker local estava desligado. A tarefa 4.2 compara pelo mesmo método.

## Publicação (tarefa 4.2, 10/12, com a versão final da #230)

- **Imagem:** `redelilas.azurecr.io/rede-lilas:45253bf` (amd64), no ar desde as 11:29:57 de 10/12. É a versão final da `s7-validacao-final`.
- **Tamanho** (soma das camadas comprimidas no manifesto do registro, o mesmo método da linha de base): 15 camadas e 1.700.867.327 bytes (1,584 GiB). A `ee92580` tinha 1.687.203.024 bytes, então a diferença é de **+13 MiB (+0,8%)**. A maior camada continua com 1.067 MiB, e a segunda passou de 482 para 495 MiB, com as dependências novas, entre elas o `langgraph`.
- **Partida a frio:** medida pelo método de 25/11 da `s5-deploy`. O site foi parado e ligado de novo, e um script consultou a URL a cada segundo. Os tempos da plataforma vêm do `..._docker.log`.
  - Do container iniciado até: `/saude` em 11,6 s (6,1 s em 25/11), Whisper em 16,0 s (~14 s) e **índice em ~40 s** (~38 s).
  - A primeira pergunta jurídica foi respondida aos 44,3 s, e a mesma pergunta com tudo carregado levou 5,3 s.
  - O LangGraph não pesou na partida de forma visível. A diferença do índice está dentro da variação entre partidas.
  - Detalhes em `avaliacao/rodadas/s7/2026-12-10-versao-final/publicacao.md`.
- **Teste de fumaça do grafo na URL (11:32):**
  - a pergunta jurídica foi respondida pelo agente jurídico, citando os arts. 7º e 147-B;
  - a pergunta de rede caiu no agente de rede, com a RA Ceilândia;
  - a frase de risco sem "Continuar" terminou só com o alerta, sem agente nem resposta;
  - com "Continuar", foi para o agente jurídico.
  - Benefícios também passou.
- **Reversão:** não foi preciso reverter o merge `d55bcda`.

## Ensaio do teste do diagrama (tarefa 3.1, 08/12)

- **Aresta `travas → END` trocada por `travas → reserva`:** o teste `test_diagrama_versionado_esta_atualizado` falhou, como esperado. Código restaurado em seguida.
- **Aresta `reserva → END` apagada:** o teste continuou passando. O LangGraph trata um nó sem saída como final e desenha a mesma aresta até o fim, então o diagrama e o fluxo não mudam. Fica como aprendizado: o diagrama mostra o fluxo efetivo, não a lista de `add_edge` do código.

## Equivalência medida (tarefa 4.1, 08/12)

- **Só com a regra, no branch:** `avaliacao/rodadas/s7/2026-12-08-roteamento-so-regra-2/`. Comparada caso a caso com a linha de base (`2026-12-08-roteamento-so-regra/`), nos campos situação, quem decidiu, agente e tipo obtidos, acerto e outras perguntas: **nenhuma diferença nos 30 casos**. Os hashes do conjunto e de `regras/roteamento.json` são os mesmos nas duas rodadas.
- **Com o LLM:** `avaliacao/rodadas/s7/2026-12-08-roteamento/`, com `deepseek-flash`, sem raciocínio, temperatura 0 e o changelog `DeepSeek-V4.1-Flash-1017 (2026-10-17)`. O changelog da API foi conferido em 08/12, e a última entrada (13/11) não troca o modelo. Resultado: **30/30**, sendo 20/20 pela regra e 10/10 pelo LLM. Na S4 foram 28/30 (17/11) e 29/30 e 28/30 (19/11). A melhora não pode ser atribuída ao LangGraph: as instruções de classificação mudaram na S6 (#202), e o LLM varia entre chamadas. É uma rodada só, sem meta, registrada como evidência de que o grafo não piorou o roteamento.

## Verificação local antes do PR (tarefa 4.2, 08/12)

- **Suíte inteira** (`uv run pytest -m ""`, com Whisper e navegador): 1704 testes passam. `openspec validate s7-orquestrador-langgraph --strict` passa.
- **Smoke test no servidor local**, com o índice real e o `deepseek-flash`, só com perguntas fictícias:

| Pedido | Resultado |
| :--- | :--- |
| "onde fica a delegacia da mulher em Ceilândia?" | rede, pela regra, 200 |
| Frase de risco sem "Continuar" | só o alerta (agente nulo), 200 |
| A mesma frase com "Continuar" | jurídico, pela regra, com citação do art. 22 da Lei 11.340/2006, 200 |
| "meu marido me xinga e me humilha, isso é violência?" | jurídico, pelo LLM, com citação do art. 7º, 200 |
| "o que é a lei maria da penha?" | jurídico, pela regra. No primeiro pedido, recusada (13,5 s, com a carga do índice); nos três seguintes, "não tenho nos trechos a definição geral", citando o art. 17 |

  O log do servidor tem só os rótulos do roteamento e as chamadas a `api.deepseek.com`, sem texto e sem outro destino.
- **Achado anterior ao grafo:** a mesma pergunta na `develop` (sem LangGraph) dá a mesma resposta. Entre os 5 trechos recuperados (Código Penal, art. 121-A; Lei 11.340/2006, art. 17; Lei 14.149/2021, art. 1º; Decreto Distrital 45.989/2024, art. 2º; LOAS, art. 31), nenhum é o art. 1º da Lei 11.340/2006. É um problema de recuperação, assunto da #227 (`s7-validacao-final`), e não desta mudança.
