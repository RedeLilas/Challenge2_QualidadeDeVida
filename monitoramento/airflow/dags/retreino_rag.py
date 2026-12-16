"""DAG de retreino do RAG jurídico, só local (s7-validacao-final, decisão 10, tarefa 7.5; #248).

validar → reindexar → medir → comparar, cada etapa com `scripts/retreino.py` no código do projeto
montado em /opt/projeto. O resultado de cada execução fica em
avaliacao/rodadas/s7-retreino-airflow/<data e hora>/resultado.json: o recall@5 ao lado da linha de base
e a marca "publicar". Nada é publicado: a marca é só para a equipe decidir.
"""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import chain, dag

# No Airflow 3, uma execução manual não tem data lógica (`ts_nodash` fica indefinido): a pasta usa a hora
# em que a execução foi disparada.
SAIDA = "/opt/projeto/avaliacao/rodadas/s7-retreino-airflow/{{ dag_run.run_after.strftime('%Y%m%dT%H%M%S') }}"
# A primeira execução instala as dependências do projeto no volume (alguns minutos); as seguintes não.
COMANDO = 'cd /opt/projeto && uv run --frozen --no-dev python -m scripts.retreino {etapa} --saida "$SAIDA"'


@dag(
    dag_id="retreino_rag",
    schedule=None,  # só à mão: é uma demonstração, e a base de leis muda raramente
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["rede-lilas", "rag"],
    doc_md=__doc__,
    default_args={"retries": 0, "execution_timeout": timedelta(minutes=30)},
)
def retreino_rag():
    chain(*[
        BashOperator(task_id=etapa, bash_command=COMANDO.format(etapa=etapa), env={"SAIDA": SAIDA}, append_env=True)
        for etapa in ("validar", "reindexar", "medir", "comparar")
    ])


retreino_rag()
