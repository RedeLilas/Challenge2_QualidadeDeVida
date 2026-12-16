"""scripts/retreino.py: comparação com a linha de base e a marca "publicar" (tarefa 7.5; #248)."""
import ast
import json

import yaml

from scripts import retreino

BASE = {"acertos": 12, "total": 13, "recall": 0.9231,
        "por_categoria": {"crime": {"acertos": 11, "total": 12}, "guarda": {"acertos": 1, "total": 1}}}


def _atual(crime, guarda):
    return {"acertos": crime + guarda, "total": 13, "recall": round((crime + guarda) / 13, 4),
            "por_categoria": {"crime": {"acertos": crime, "total": 12}, "guarda": {"acertos": guarda, "total": 1}}}


def test_igual_a_linha_de_base_nao_publica():
    resultado = retreino.comparar_com_base(_atual(11, 1), BASE)
    assert resultado["publicar"] is False and resultado["motivo"] == "não melhorou"


def test_melhora_sem_piorar_publica():
    base = {**BASE, "acertos": 11, "por_categoria": {**BASE["por_categoria"], "crime": {"acertos": 10, "total": 12}}}
    resultado = retreino.comparar_com_base(_atual(11, 1), base)
    assert resultado["publicar"] is True and resultado["categorias_que_pioraram"] == []


def test_melhora_no_total_mas_piora_numa_categoria_nao_publica():
    base = {"acertos": 10, "total": 13, "recall": 0.7692,
            "por_categoria": {"crime": {"acertos": 9, "total": 12}, "guarda": {"acertos": 1, "total": 1}}}
    resultado = retreino.comparar_com_base(_atual(12, 0), base)
    assert resultado["publicar"] is False and resultado["categorias_que_pioraram"] == ["guarda"]


def test_comparar_grava_o_recall_ao_lado_da_linha_de_base(tmp_path):
    (tmp_path / "recall.json").write_text(json.dumps(_atual(11, 1)), encoding="utf-8")
    linha_de_base = tmp_path / "base.json"
    linha_de_base.write_text(json.dumps({"data": "2026-12-10", "buscas": {"B": {"top5": BASE}}}), encoding="utf-8")
    assert retreino.comparar(tmp_path, linha_de_base) == 0
    resultado = json.loads((tmp_path / "resultado.json").read_text(encoding="utf-8"))
    assert resultado["recall_atual"]["acertos"] == 12 and resultado["recall_linha_de_base"]["acertos"] == 12
    assert resultado["linha_de_base"]["versao"] == "B" and resultado["linha_de_base"]["k"] == 5


def test_a_linha_de_base_versionada_e_a_base_atual():
    rodada = json.loads(retreino.LINHA_DE_BASE.read_text(encoding="utf-8"))
    assert rodada["vencedora"] == retreino.VERSAO_DA_BASE


# --- DAG e docker compose (revisão do PR #264) ----------------------------------------------------
# O Airflow não está nas dependências do projeto: os testes leem os arquivos, sem importar o DAG.
PASTA_AIRFLOW = retreino.RAIZ / "monitoramento" / "airflow"


def test_dag_roda_as_mesmas_etapas_do_script_na_mesma_ordem():
    arvore = ast.parse((PASTA_AIRFLOW / "dags" / "retreino_rag.py").read_text(encoding="utf-8"))
    tuplas = [n for n in ast.walk(arvore) if isinstance(n, ast.Tuple)
              and n.elts and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts)]
    etapas = [tuple(e.value for e in t.elts) for t in tuplas]
    assert tuple(retreino.ETAPAS) in etapas


def test_compose_monta_o_projeto_so_para_leitura_e_guarda_o_historico():
    servico = yaml.safe_load((PASTA_AIRFLOW / "docker-compose.yml").read_text(encoding="utf-8"))["services"]["airflow"]
    volumes = servico["volumes"]
    assert "../..:/opt/projeto:ro" in volumes
    gravaveis = [v for v in volumes if v.startswith("../..") and not v.endswith(":ro")]
    assert gravaveis == ["../../avaliacao/rodadas/s7-retreino-airflow:/opt/projeto/avaliacao/rodadas/s7-retreino-airflow"]
    assert "airflow-dados:/opt/airflow-dados" in volumes
    ambiente = servico["environment"]
    assert ambiente["AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION"] == "False"
    assert ambiente["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"].startswith("sqlite:////opt/airflow-dados/")
    assert servico["ports"] == ["127.0.0.1:8080:8080"]
