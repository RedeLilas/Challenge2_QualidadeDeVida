"""Aviso de mudança no modelo do provedor (s7-validacao-final, tarefa 7.3; spec `plataforma`).

Nenhum teste abre a página de verdade: `buscar_pagina` é trocada por uma função que devolve um HTML
de exemplo, no formato do changelog da API do DeepSeek (a entrada mais recente primeiro).
"""
import urllib.error
from datetime import date
from pathlib import Path

import pytest
import yaml

from scripts import changelog_deepseek as cl

RAIZ = Path(__file__).resolve().parents[1]
REGISTRADA = "DeepSeek-V4.1-Flash-1017"

PAGINA_IGUAL = """<html><head><title>Change Log</title>
<script>window.__dados = {"ultima": "DeepSeek-V9-Flash-0101"}</script></head><body>
<h2>Date: 2026-11-13</h2><p>Melhorias no JSON Output.</p>
<h2>Date: 2026-10-17</h2><p>O deepseek-flash passa a ser o <strong>DeepSeek-V4.1-Flash-1017</strong>.</p>
<h2>Date: 2026-07-31</h2><p>O deepseek-flash passa a ser o DeepSeek-V4-Flash-0731.</p>
</body></html>"""

PAGINA_NOVA = PAGINA_IGUAL.replace(
    "<h2>Date: 2026-11-13</h2>",
    "<h2>Date: 2026-12-09</h2><p>O deepseek-flash passa a ser o DeepSeek-V4.2-Flash-1209.</p><h2>Date: 2026-11-13</h2>",
)

PAGINA_SEM_VERSAO = """<html><body><h1>Change Log</h1>
<p>We have upgraded the models. See the news page for details.</p></body></html>"""


def _rodar(monkeypatch, tmp_path, pagina):
    """Roda o main() como o workflow, com a página trocada e o $GITHUB_OUTPUT num arquivo."""
    registrada = tmp_path / "modelo_producao.txt"
    registrada.write_text(f"# comentário\n\n{REGISTRADA}\n", encoding="utf-8")
    saidas = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saidas))
    monkeypatch.setattr(cl, "buscar_pagina", lambda url: pagina)
    codigo = cl.main(["--registrada", str(registrada), "--saida", str(tmp_path / "saida")])
    valores = dict(linha.split("=", 1) for linha in saidas.read_text(encoding="utf-8").splitlines())
    return codigo, valores, tmp_path / "saida" / "issue.md"


# --- os três casos da spec ----------------------------------------------------------------------


def test_versao_igual_nao_abre_issue(monkeypatch, tmp_path):
    codigo, saidas, issue = _rodar(monkeypatch, tmp_path, PAGINA_IGUAL)
    assert codigo == 0
    assert saidas == {"abrir_issue": "false", "situacao": "igual", "titulo": ""}
    assert not issue.exists()


def test_versao_diferente_abre_issue_com_as_duas_versoes(monkeypatch, tmp_path):
    codigo, saidas, issue = _rodar(monkeypatch, tmp_path, PAGINA_NOVA)
    assert codigo == 0
    assert saidas["abrir_issue"] == "true"
    assert saidas["situacao"] == "diferente"
    assert REGISTRADA in saidas["titulo"] and "DeepSeek-V4.2-Flash-1209" in saidas["titulo"]
    corpo = issue.read_text(encoding="utf-8")
    assert f"`{REGISTRADA}`" in corpo
    assert "`DeepSeek-V4.2-Flash-1209`" in corpo
    assert "scripts.rodada rodar desenvolvimento" in corpo  # a instrução de medir de novo


def test_pagina_sem_versao_abre_issue_dizendo_que_nao_leu(monkeypatch, tmp_path):
    codigo, saidas, issue = _rodar(monkeypatch, tmp_path, PAGINA_SEM_VERSAO)
    assert codigo == 0
    assert saidas["abrir_issue"] == "true"  # nunca tratado como "versão igual"
    assert saidas["situacao"] == "ilegivel"
    assert "Não foi possível ler" in saidas["titulo"]
    corpo = issue.read_text(encoding="utf-8")
    assert f"`{REGISTRADA}`" in corpo
    assert "PADRAO_VERSAO" in corpo


def test_pagina_que_nao_abre_falha_sem_decidir_nada(monkeypatch, tmp_path):
    def falha(url):
        raise urllib.error.URLError("sem rede")

    registrada = tmp_path / "modelo_producao.txt"
    registrada.write_text(REGISTRADA + "\n", encoding="utf-8")
    saidas = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saidas))
    monkeypatch.setattr(cl, "buscar_pagina", falha)
    assert cl.main(["--registrada", str(registrada), "--saida", str(tmp_path / "saida")]) == 1
    assert not saidas.exists()
    assert not (tmp_path / "saida").exists()


# --- regra de extração --------------------------------------------------------------------------


def test_a_primeira_ocorrencia_e_a_versao_atual():
    assert cl.extrair_versao(PAGINA_NOVA) == "DeepSeek-V4.2-Flash-1209"
    assert cl.extrair_versao(PAGINA_IGUAL) == REGISTRADA


def test_script_e_style_nao_contam():
    # O JSON do <script> traz outra versão antes do texto; ela não pode ser a escolhida.
    assert cl.extrair_versao(PAGINA_IGUAL) != "DeepSeek-V9-Flash-0101"
    assert cl.extrair_versao("<style>/* DeepSeek-V9-Flash-0101 */</style>") is None


def test_versao_partida_por_tag_inline_e_lida():
    assert cl.extrair_versao("<p>DeepSeek-V4.1-<code>Flash-1017</code></p>") == REGISTRADA


@pytest.mark.parametrize(
    "texto",
    ["DeepSeek-V4.1", "DeepSeek-V4.1-Terminus", "DeepSeek-V4.1-Flash", "DeepSeek-V4.1-Flash-10", "deepseek-flash"],
)
def test_nomes_sem_o_formato_completo_nao_sao_versao(texto):
    assert cl.extrair_versao(f"<p>{texto}</p>") is None


def test_entidades_html_sao_decodificadas():
    assert cl.extrair_versao("<p>O modelo&#x27;s DeepSeek&#45;V4.1-Flash-1017</p>") == REGISTRADA


# --- versão registrada --------------------------------------------------------------------------


def test_arquivo_registrado_tem_uma_versao_valida():
    assert cl.PADRAO_VERSAO.fullmatch(cl.ler_registrada())


def test_registrada_em_formato_errado_e_recusada(tmp_path):
    arquivo = tmp_path / "modelo_producao.txt"
    arquivo.write_text("deepseek-flash\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cl.ler_registrada(arquivo)
    arquivo.write_text("# só comentário\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cl.ler_registrada(arquivo)


def test_corpo_so_existe_quando_ha_issue():
    igual = cl.comparar(REGISTRADA, PAGINA_IGUAL)
    assert not igual.abrir_issue
    assert cl.titulo_da_issue(igual) is None
    assert cl.corpo_da_issue(igual, cl.URL_CHANGELOG, date(2026, 12, 10)) is None


# --- workflow -----------------------------------------------------------------------------------


def test_workflow_so_usa_o_github_token():
    caminho = RAIZ / ".github" / "workflows" / "changelog-deepseek.yml"
    texto = caminho.read_text(encoding="utf-8")
    assert "secrets." not in texto
    assert "LLM_API_KEY" not in texto
    workflow = yaml.safe_load(texto)
    gatilhos = workflow[True]  # o PyYAML lê a chave `on` como True
    assert "schedule" in gatilhos and "workflow_dispatch" in gatilhos
    assert workflow["permissions"] == {"contents": "read", "issues": "write"}
    passos = workflow["jobs"]["verificar"]["steps"]
    assert any("scripts.changelog_deepseek" in passo.get("run", "") for passo in passos)
    abrir = next(passo for passo in passos if passo.get("name") == "Abrir issue")
    assert abrir["env"]["GH_TOKEN"] == "${{ github.token }}"
