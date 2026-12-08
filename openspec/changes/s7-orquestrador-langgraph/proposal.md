# Proposal

## Why

O orquestrador da conversa (`app/orquestrador.py`, desde a `s4-orquestrador-agentes`) já funciona como um grafo: primeiro o risco por regra, depois a classificação (regra, LLM e reserva no jurídico) e, por fim, o agente. Hoje esse fluxo está escrito como chamadas de funções encadeadas. A equipe decidiu reescrevê-lo com o LangGraph **para aprender a ferramenta**, sabendo que o projeto não precisa dela. O comportamento observado pela usuária não deve mudar, e o fluxo passa a ser declarado como um grafo de estados, com diagrama gerado do próprio código.

Métricas do ROADMAP afetadas: **tempo de resposta (p95 ≤ 10 s)**, que é medido de novo depois da troca, e **sensibilidade para risco alto (100%)**, que não pode mudar. O roteamento da S4 (evidência sem meta) é refeito para mostrar que a troca não mudou as decisões. Entregável do curso da S7: relatório final e apresentação, onde o grafo entra como aprendizado.

## What Changes

- **Orquestrador em LangGraph:** o fluxo do `POST /orquestrar` passa a ser um grafo de estados, com nós para o risco, a classificação (regra, LLM, reserva e travas) e os agentes. A classificação é um subgrafo, e o `classificar()` usado pelos scripts de medição continua existindo, agora apoiado nesse subgrafo.
- **Contrato sem mudança:** o corpo do pedido e da resposta do `POST /orquestrar`, os exemplos em `tests/orquestrar_exemplos.json` e os testes atuais continuam valendo sem alteração.
- **Risco primeiro e sem LLM:** o nó de risco é o primeiro do grafo, é determinístico e, quando há sinal de risco sem o toque em "Continuar", o grafo termina sem passar por nenhum nó que chame o LLM.
- **Sem estado e sem rastreamento:** o grafo roda sem checkpointer (nenhum estado guardado entre pedidos) e com o rastreamento externo (LangSmith) desligado.
- **Diagrama do fluxo gerado do código:** um diagrama Mermaid do grafo é gerado a partir do código e versionado. Um teste falha se o diagrama versionado estiver desatualizado. O diagrama entra na documentação e no site da `s7-github-pages`.
- **Nova dependência:** `langgraph`, que traz `langchain-core` e `langsmith`, fixada no `uv.lock`.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities

- `conversa`: novo requisito para o diagrama do fluxo do orquestrador, gerado do código e conferido por teste. As regras de encaminhamento não mudam.
- `privacidade-seguranca`: dois requisitos novos. O servidor não guarda estado da conversa entre pedidos, e nenhum dado da conversa vai para serviço de rastreamento ou observabilidade externo.

## Impact

- **Arquivos alterados:** `app/orquestrador.py`, com o grafo e os nós, que reaproveitam `por_regra`, `por_llm`, as travas e `_resposta_do_agente`; `pyproject.toml` e `uv.lock`; `README.md`, com uma seção sobre o grafo.
- **Arquivos novos:** um teste do grafo (ordem dos nós, risco sem LLM, ausência de checkpointer e de rastreamento, diagrama atualizado) e o diagrama em `docs/`.
- **API:** nenhuma mudança no `POST /orquestrar`, no `/juridico` nem no `/transcrever`.
- **Publicação:** a imagem Docker cresce com o LangGraph. A partida a frio e o p95 são medidos de novo na URL publicada.
- **Privacidade (LGPD):** nada novo vai para fora. O `langsmith` vem como dependência, mas fica desligado: nenhuma variável de rastreamento é definida, e um teste confere isso. O grafo não usa checkpointer, então o texto não fica guardado no servidor. O LLM continua recebendo só o que recebe hoje (decisão de 09/11).
- **Segurança da usuária:** o alerta de 190 continua no navegador, antes do envio. No servidor, o nó de risco é o primeiro e não chama o LLM. A suíte de risco/190 roda antes do merge.
- **Fora desta mudança:** RAG em grafo (o `app/rag/` não muda); trocar o cliente do LLM pelos modelos do LangChain; memória entre perguntas; agentes com ferramentas escolhidas pelo LLM; orquestrador paralelo atrás de flag. **Ordem de corte:** é a primeira mudança da S7 a cortar. Se não estiver publicada até quinta (10/12) à tarde, a versão atual fica, e as métricas finais são medidas nela.
