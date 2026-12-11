"""Grafana do monitoramento e série da qualidade (s7-validacao-final, decisão 8; issue #247).

Confere os arquivos versionados sem subir o Grafana: login obrigatório na imagem, painéis só com as
fontes provisionadas, nenhum ID de assinatura no repositório e a série gerada a partir das rodadas.
O teste com o container de verdade está registrado no design.
"""
import json
import re
from pathlib import Path

import yaml

from scripts import serie_qualidade

RAIZ = Path(__file__).resolve().parents[1]
GRAFANA = RAIZ / "monitoramento" / "grafana"
GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE)


def _paineis():
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((GRAFANA / "paineis").glob("*.json"))}


def _fontes():
    return yaml.safe_load((GRAFANA / "provisioning" / "datasources" / "fontes.yaml").read_text(encoding="utf-8"))


def test_imagem_exige_login():
    dockerfile = (GRAFANA / "Dockerfile").read_text(encoding="utf-8")
    for variavel in (
        "GF_AUTH_ANONYMOUS_ENABLED=false",
        "GF_USERS_ALLOW_SIGN_UP=false",
        "GF_PUBLIC_DASHBOARDS_ENABLED=false",
        "GF_SNAPSHOTS_EXTERNAL_ENABLED=false",
        "GF_SERVER_ROUTER_LOGGING=false",
        "GF_PLUGINS_PREINSTALL_DISABLED=true",
        "GF_PLUGINS_PUBLIC_KEY_RETRIEVAL_DISABLED=true",
    ):
        assert variavel in dockerfile
    assert "GF_SECURITY_ADMIN_PASSWORD" not in dockerfile  # vem só da configuração do site
    assert 'ENTRYPOINT ["/iniciar.sh"]' in dockerfile


def test_inicio_recusa_sem_senha_ou_com_a_senha_padrao():
    iniciar = (GRAFANA / "iniciar.sh").read_text(encoding="utf-8")
    assert '-z "${GF_SECURITY_ADMIN_PASSWORD:-}"' in iniciar
    assert '= "admin"' in iniciar
    assert '-z "${AZURE_SUBSCRIPTION_ID:-}"' in iniciar
    assert "exec /run.sh" in iniciar


def test_fontes_sem_segredo_e_com_identidade_gerenciada():
    fontes = {f["uid"]: f for f in _fontes()["datasources"]}
    azure = fontes["azure-monitor"]
    assert azure["jsonData"]["azureAuthType"] == "msi"
    assert azure["jsonData"]["subscriptionId"] == "$AZURE_SUBSCRIPTION_ID"
    assert "secureJsonData" not in azure
    assert fontes["rodadas-github"]["jsonData"]["allowedHosts"] == [
        "https://raw.githubusercontent.com/RedeLilas/Challenge2_QualidadeDeVida/"
    ]


def test_paineis_usam_so_as_fontes_provisionadas_e_nao_tem_id_de_assinatura():
    uids = {f["uid"] for f in _fontes()["datasources"]}
    paineis = _paineis()
    assert set(paineis) == {"site.json", "qualidade.json"}
    for nome, painel in paineis.items():
        texto = json.dumps(painel)
        assert not GUID.search(texto), nome
        for p in painel["panels"]:
            for alvo in p["targets"]:
                assert alvo["datasource"]["uid"] in uids, (nome, p["title"])
                # A assinatura vem da fonte (padrão), nunca do painel.
                assert "subscription" not in alvo, (nome, p["title"])


def test_painel_do_site_le_so_metricas_agregadas_do_site_e_do_plano():
    painel = _paineis()["site.json"]
    metricas = {
        (a["azureMonitor"]["metricNamespace"], a["azureMonitor"]["metricName"])
        for p in painel["panels"]
        for a in p["targets"]
    }
    assert metricas == {
        ("microsoft.web/sites", "Requests"),
        ("microsoft.web/sites", "Http5xx"),
        ("microsoft.web/sites", "HttpResponseTime"),
        ("microsoft.web/sites", "HealthCheckStatus"),
        ("microsoft.web/serverfarms", "CpuPercentage"),
        ("microsoft.web/serverfarms", "MemoryPercentage"),
    }


def test_painel_de_qualidade_le_a_serie_da_develop():
    for p in _paineis()["qualidade.json"]["panels"]:
        for alvo in p["targets"]:
            assert alvo["url"].startswith("https://raw.githubusercontent.com/RedeLilas/Challenge2_QualidadeDeVida/")
            assert alvo["url"].endswith("/develop/avaliacao/rodadas/serie_qualidade.json")


# --- série da qualidade -------------------------------------------------------------------------


def test_serie_tem_as_rodadas_versionadas():
    pontos = serie_qualidade.coletar()
    por_chave = {(p["rodada"], p["metrica"]): p["valor"] for p in pontos}
    # Valores dos relatórios da S3, S4 e S6. A precisão usa a regra de 11/12 (recusa como acerto); pela
    # regra original, a do relatório da S3, seriam 53,3% e 43,3%.
    assert por_chave[("2026-11-15-oficial", "Precisão oficial (com RAG)")] == 73.3
    assert por_chave[("2026-11-15-oficial", "Precisão oficial (sem RAG)")] == 63.3
    assert por_chave[("2026-12-10-oficial", "Precisão oficial (com RAG)")] == 90.0
    assert por_chave[("2026-12-10-oficial", "Precisão oficial (sem RAG)")] == 50.0
    assert por_chave[("2026-11-15-oficial", "Afirmações sem suporte oficial (com RAG)")] == 3.9
    assert por_chave[("s4/2026-11-19-roteamento", "Roteamento: acerto")] == 96.67
    # O p95 oficial da S6 soma a exibição na tela: 3,681 + 0,631 = 4,31 s (ROADMAP e relatório).
    assert por_chave[("s6-latencia-2026-12-01", "Latência p95")] == 4.31
    # A medição da regra da #213 não é uma série de qualidade.
    assert not any(p["rodada"].startswith("s7-regra-213") for p in pontos)


def test_serie_nao_tem_texto_de_pergunta_nem_de_resposta():
    for ponto in serie_qualidade.coletar():
        assert set(ponto) == {"data", "metrica", "unidade", "valor", "rodada"}
        assert ponto["unidade"] in {"%", "s"}
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", ponto["data"])


def test_serie_ignora_ensaio_e_rodada_interrompida(tmp_path):
    for nome, extra in (("s6-latencia-2026-12-02-ensaio", {"ensaio": True}), ("s6-latencia-2026-12-03", {"interrompida": "Ctrl+C"})):
        pasta = tmp_path / nome
        pasta.mkdir()
        (pasta / "resultado.json").write_text(
            json.dumps({"data": "2026-12-02T10:00:00-03:00", "p95_s": 9.9, "ensaio": False, "interrompida": None, **extra}),
            encoding="utf-8",
        )
    assert serie_qualidade.coletar(tmp_path) == []


def test_segunda_comparacao_do_mesmo_dia_entra_na_serie(tmp_path):
    # scripts/rodada.py grava a segunda rodada do dia em <data>-desenvolvimento-2.
    resultado = {"versoes": {"rag": {"precisao": {"percentual": 60.0},
                                     "fidelidade": {"percentual_sem_suporte": 2.0}}}}
    for nome in ("2026-12-10-desenvolvimento", "2026-12-10-desenvolvimento-2", "2026-12-10-oficial-2"):
        (tmp_path / nome).mkdir()
        (tmp_path / nome / "resultado.yaml").write_text(yaml.safe_dump(resultado), encoding="utf-8")
    obtidos = {(p["rodada"], p["metrica"]) for p in serie_qualidade.coletar(tmp_path)}
    assert ("2026-12-10-desenvolvimento-2", "Precisão desenvolvimento (com RAG)") in obtidos
    assert ("2026-12-10-oficial-2", "Precisão oficial (com RAG)") in obtidos
    assert len(obtidos) == 6


def test_resultado_vazio_nao_derruba_a_serie(tmp_path):
    (tmp_path / "2026-12-10-desenvolvimento").mkdir()
    (tmp_path / "2026-12-10-desenvolvimento" / "resultado.yaml").write_text("", encoding="utf-8")
    assert serie_qualidade.coletar(tmp_path) == []


def test_latencia_sem_medicao_na_tela_e_outra_serie(tmp_path):
    base = {"data": "2026-12-11T10:00:00-03:00", "p95_s": 3.0, "ensaio": False, "interrompida": None}
    casos = {
        "s7-latencia-a": ({}, "Latência p95 (só o servidor)", 3.0),
        "s7-latencia-b": ({"exibicao": {"soma_ao_p95": False, "diferenca_media_s": 0.1}}, "Latência p95", 3.0),
        "s7-latencia-c": ({"exibicao": {"soma_ao_p95": True, "p95_com_exibicao_s": 3.5}}, "Latência p95", 3.5),
    }
    for nome, (extra, _, _) in casos.items():
        (tmp_path / nome).mkdir()
        (tmp_path / nome / "resultado.json").write_text(json.dumps({**base, **extra}), encoding="utf-8")
    obtidos = {p["rodada"]: (p["metrica"], p["valor"]) for p in serie_qualidade.coletar(tmp_path)}
    assert obtidos == {nome: (metrica, valor) for nome, (_, metrica, valor) in casos.items()}


def test_arquivo_versionado_e_json_valido():
    conteudo = json.loads(serie_qualidade.ARQUIVO_SERIE.read_text(encoding="utf-8"))
    assert conteudo["gerado_por"] == "scripts/serie_qualidade.py"
    assert conteudo["pontos"]
