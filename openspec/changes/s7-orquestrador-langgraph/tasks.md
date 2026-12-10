# Tasks

## 1. Dependência e linha de base (terça, 08/12)

- [x] 1.1 Rodar `uv run python -m scripts.medir_roteamento --sem-llm` na `develop` atual e guardar o resultado como linha de base em `avaliacao/rodadas/s7/`; medir o tamanho da imagem Docker atual; verificação: a rodada existe com data e hash dos arquivos, e o design registra o tamanho da imagem
- [x] 1.2 Adicionar o `langgraph` com `uv add langgraph` e registrar a versão no README; verificação: `uv sync --locked` passa, a suíte padrão passa sem nenhuma outra mudança, e `uv tree` mostra `langgraph`, `langchain-core` e `langsmith`

## 2. Grafo do orquestrador (terça e quinta)

- [x] 2.1 Criar o subgrafo de classificação (regra → LLM → travas, ou reserva) e fazer `classificar()` usá-lo, como no design (decisão 1); verificação: os testes atuais da classificação e do roteamento passam sem alteração, e um teste novo confere que a regra decide sem chamar o LLM falso (terça)
- [x] 2.2 Criar o grafo principal (risco → so_alerta ou classificação → agente → montar), com cliente e índice no contexto de execução (decisão 2), e fazer `orquestrar()` usá-lo; verificação: `tests/test_orquestrar_rota.py`, `tests/test_orquestrar_contrato.py` e `tests/test_modo_ajudando.py` passam sem alteração, incluindo o 503 com o LLM indisponível (quinta)
- [x] 2.3 Escrever `tests/test_orquestrador_grafo.py`: risco sem "Continuar" termina sem chamar o LLM falso nem o índice, o checkpointer é `None`, o rastreamento do LangSmith está desligado com as variáveis ausentes, e o log do roteamento não tem o texto; verificação: o teste passa, e a suíte de risco/190 passa (quinta)

## 3. Diagrama e documentação (quinta, 10/12)

- [x] 3.1 Criar `scripts/diagrama_orquestrador.py`, gravar `docs/orquestrador.mmd` e adicionar o teste que compara o gerado com o versionado; verificação: o teste passa, e falha se uma aresta do grafo for removida num ensaio local
- [x] 3.2 Documentar o grafo no README (nós, decisões, por que sem checkpointer e sem LangSmith, comando do diagrama), incluindo o aviso de não definir `LANGSMITH_TRACING`; verificação: o comando do README gera o mesmo arquivo versionado

## 4. Equivalência e publicação (quinta, 10/12)

- [x] 4.1 Rodar `scripts.medir_roteamento --sem-llm` no branch e comparar caso a caso com a linha de base da tarefa 1.1, depois rodar uma vez com o DeepSeek e registrar em `avaliacao/rodadas/s7/`; verificação: as decisões da regra são idênticas, e o design registra a taxa de acerto da rodada com o LLM ao lado da S4 (28/30 e 29/30)
- [x] 4.2 **(PR #239 aberto e mesclado em 08/12; a publicação passou para a #230, com a versão final de quinta)** Abrir o PR com a suíte inteira (`uv run pytest -m ""`) e `openspec validate s7-orquestrador-langgraph`, fazer o merge e publicar no Azure, uma mudança de configuração por vez; verificação: o smoke test na URL (uma pergunta jurídica, uma de rede e uma frase de risco com "Continuar") passa, e o design registra a versão da imagem, o tamanho da imagem e o tempo de partida a frio até o índice **(10/12: publicada com a versão final `45253bf`; tamanho +0,8%, índice em ~40 s na partida a frio, teste de fumaça do grafo na URL passou; design, "Publicação")**

## Workflow follow-up

- Corte: se a tarefa 4.2 não terminar até quinta (10/12) à tarde, a mudança fica sem publicar. As métricas finais da `s7-validacao-final` são medidas na versão atual, e o ROADMAP registra o corte.
- A rodada oficial do p95 da `s7-validacao-final` acontece depois desta publicação, para medir a versão com o grafo.
- Arquivar depois da publicação (spec `plataforma`, "Implantação contínua") e atualizar o status no ROADMAP.
