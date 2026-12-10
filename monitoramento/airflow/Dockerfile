# Airflow local para o DAG de retreino (s7-validacao-final, decisão 10, tarefa 7.5; #248). Só local:
# não é publicado. O modo standalone roda o agendador, a API e a interface num container só, com SQLite.
FROM apache/airflow:slim-3.4.0-python3.12

# As tarefas rodam o código do projeto com o uv, num ambiente próprio (volume), sem instalar as
# dependências do projeto no Python do Airflow.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/
USER root
RUN mkdir -p /opt/venv-projeto /opt/cache && chown -R airflow:0 /opt/venv-projeto /opt/cache
USER airflow
