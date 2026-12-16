# DAG de retreino do RAG no Airflow (só local)

Mudança: `openspec/changes/archive/2026-12-16-s7-validacao-final/` (decisão 10, tarefa 7.5; issue #248).

**Isto não é publicado.** É uma demonstração local, para aprender o Airflow, como foi o LangGraph. Em produção, as poucas tarefas em lote do projeto ficam no GitHub Actions. O Airflow no Azure precisaria de agendador, servidor web e banco, o que não cabe bem no plano B3 e aumentaria o custo (decisão 10).

## O que o DAG faz

O "retreino" do projeto é **reindexar a base de leis e medir a recuperação de novo**. O modelo de embeddings (e5) não é treinado. O DAG `retreino_rag` roda quatro etapas de `scripts/retreino.py`, uma por tarefa:

| Tarefa | O que faz | Grava |
|---|---|---|
| `validar` | Confere os dados (`scripts/validar_dados.py`), as perguntas de desenvolvimento de "crime" e se a base de leis tem trechos do eixo jurídico | `validacao.json` |
| `reindexar` | Monta os vetores de todos os trechos de `dados/leis/`. O índice do servidor (`dados/indice/`) não muda | `vetores.npz`, fora do Git |
| `medir` | Mede o recall@5 no eixo jurídico com esses vetores e as perguntas de desenvolvimento, sem LLM e sem o conjunto oficial | `recall.json` |
| `comparar` | Põe o recall@5 ao lado da linha de base (a base atual, medida em 10/12, `avaliacao/rodadas/s7-recuperacao-2026-12-10-2/`) e marca `publicar` só se melhorou sem piorar nenhuma categoria | `resultado.json` |

Cada execução grava em `avaliacao/rodadas/s7-retreino-airflow/<data e hora>/`. **A marca `publicar` não publica nada.** Ela só avisa a equipe, que decide como na decisão 3 e publica pelo workflow com aprovação (`.github/workflows/publicar.yml`).

As mesmas etapas rodam sem o Airflow:

```bash
for etapa in validar reindexar medir comparar; do uv run python -m scripts.retreino $etapa --saida /tmp/retreino || break; done
```

## Como subir

Precisa do Docker. O Airflow roda em **modo standalone**: agendador, API e interface num container só, com SQLite. Ele usa cerca de 1 GB de memória, mais 1 a 2 GB durante a reindexação.

```bash
cd monitoramento/airflow
docker compose up -d --build
```

- **Interface:** http://localhost:8080. Fica sem login e só aceita conexões desta máquina. Nunca publique assim.
- **Para rodar:** ative o DAG `retreino_rag` e clique em "Trigger". Pelo terminal:

  ```bash
  docker compose exec airflow airflow dags unpause retreino_rag
  docker compose exec airflow airflow dags trigger retreino_rag
  ```
- **Primeira execução:** a tarefa `validar` instala as dependências do projeto num volume do Docker com o `uv`, e a `reindexar` baixa o modelo e5. Isso leva alguns minutos. As execuções seguintes levam cerca de 1 minuto, quase todo na reindexação.
- **Para parar:** `docker compose down`. O histórico das execuções, o ambiente do projeto e o modelo ficam em volumes do Docker e voltam na próxima subida. O DAG já começa ativo. Para apagar tudo isso, use `docker compose down -v`.

O código do projeto entra no container montado em `/opt/projeto`, sem cópia e **só para leitura**, e o DAG sempre roda a versão que está na sua pasta. A única pasta em que o container escreve é `avaliacao/rodadas/s7-retreino-airflow/`. O `.env` também fica visível dentro do container, só para leitura, mas o DAG não usa a chave do LLM.
