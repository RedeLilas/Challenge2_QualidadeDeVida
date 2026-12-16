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

PAGINA_SEM_VERSAO = """<html><body><h1>Change Log</h1><h2>Date: 2026-12-09</h2>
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
    # A instrução de medir de novo, com a chave do .env (sem ela, o comando copiado da issue falha)
    assert "uv run --env-file .env python -m scripts.rodada rodar desenvolvimento" in corpo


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


def test_entrada_nova_que_cita_a_registrada_antes_da_nova_abre_issue(monkeypatch, tmp_path):
    # Revisão do PR #253: a primeira ocorrência da página é a registrada, mas a entrada mais recente
    # troca o modelo. Não pode sair "igual".
    pagina = PAGINA_IGUAL.replace(
        "<h2>Date: 2026-11-13</h2>",
        "<h2>Date: 2026-12-09</h2><p>O deepseek-flash passa de DeepSeek-V4.1-Flash-1017 para "
        "DeepSeek-V4.2-Flash-1209.</p><h2>Date: 2026-11-13</h2>",
    )
    codigo, saidas, issue = _rodar(monkeypatch, tmp_path, pagina)
    assert codigo == 0
    assert saidas["situacao"] == "diferente"
    assert "DeepSeek-V4.2-Flash-1209" in saidas["titulo"]
    assert issue.exists()


TROCA_DE_41_PARA_42 = (
    "<h2>Date: 2026-12-09</h2><p>O deepseek-flash passa de DeepSeek-V4.1-Flash-1017 para "
    "DeepSeek-V4.2-Flash-1209.</p><h2>Date: 2026-10-17</h2><p>Lançado DeepSeek-V4.1-Flash-1017.</p>"
)
TROCA_COM_A_NOVA_ANTES = (
    "<h2>Date: 2026-12-09</h2><p>O DeepSeek-V4.2-Flash-1209 substitui o DeepSeek-V4.1-Flash-1017.</p>"
    "<h2>Date: 2026-10-17</h2><p>Lançado DeepSeek-V4.1-Flash-1017.</p>"
)


@pytest.mark.parametrize("html", [TROCA_DE_41_PARA_42, TROCA_COM_A_NOVA_ANTES])
def test_depois_de_registrar_a_versao_nova_a_mesma_entrada_nao_abre_issue(html):
    # Revisão do PR #253: a equipe troca modelo_producao.txt para a versão nova, como a issue pede.
    # A entrada que anunciou a troca também cita a versão antiga, e ela não pode virar "mudou de
    # V4.2 para V4.1" todo dia.
    resultado = cl.comparar("DeepSeek-V4.2-Flash-1209", html)
    assert (resultado.situacao, resultado.na_pagina) == ("igual", "DeepSeek-V4.2-Flash-1209")


def test_troca_com_a_versao_nova_citada_antes_da_antiga_abre_issue_com_a_nova():
    resultado = cl.comparar(REGISTRADA, TROCA_COM_A_NOVA_ANTES)
    assert (resultado.situacao, resultado.na_pagina) == ("diferente", "DeepSeek-V4.2-Flash-1209")


def test_troca_na_virada_do_ano_abre_issue():
    # Segunda revisão do PR #253: os 4 dígitos do fim são mês e dia, não ordenam entre anos.
    html = ("<h2>Date: 2027-01-15</h2><p>deepseek-flash passa de DeepSeek-V4.1-Flash-1017 para "
            "DeepSeek-V4.1-Flash-0115.</p><h2>Date: 2026-10-17</h2><p>Lançado DeepSeek-V4.1-Flash-1017.</p>")
    resultado = cl.comparar(REGISTRADA, html)
    assert (resultado.situacao, resultado.na_pagina) == ("diferente", "DeepSeek-V4.1-Flash-0115")


def test_aviso_sobre_versao_anterior_nao_abre_issue():
    # Segunda revisão do PR #253: uma nota sobre o desligamento de uma versão antiga não é troca.
    html = PAGINA_IGUAL.replace(
        "<h2>Date: 2026-11-13</h2>",
        "<h2>Date: 2026-12-09</h2><p>DeepSeek-V4-Flash-0731 será desligado em 2027-01-31.</p>"
        "<h2>Date: 2026-11-13</h2>",
    )
    assert cl.comparar(REGISTRADA, html).situacao == "igual"


def test_entrada_mais_recente_sem_o_flash_e_pulada():
    # Como na página real em 08/12: a entrada de 13/11 não fala do Flash.
    assert cl.comparar(REGISTRADA, PAGINA_IGUAL).situacao == "igual"
    antiga = PAGINA_IGUAL.replace("DeepSeek-V4.1-Flash-1017", "DeepSeek-V4.0-Flash-0901")
    resultado = cl.comparar(REGISTRADA, antiga)
    assert (resultado.situacao, resultado.na_pagina) == ("diferente", "DeepSeek-V4.0-Flash-0901")


def test_troca_escondida_por_uma_entrada_mais_nova_sobre_outro_assunto_abre_issue():
    # Segunda revisão do PR #253: duas entradas entre duas verificações (ou o workflow falhou no dia
    # da troca). A mais nova não fala do Flash, e a de baixo troca o modelo.
    html = """<h2>Date: 2026-12-10</h2><p>Correção na API de embeddings.</p>
<h2>Date: 2026-12-09</h2><p>deepseek-flash passa de DeepSeek-V4.1-Flash-1017 para DeepSeek-V4.2-Flash-1209.</p>
<h2>Date: 2026-10-17</h2><p>Lançado DeepSeek-V4.1-Flash-1017.</p>"""
    resultado = cl.comparar(REGISTRADA, html)
    assert (resultado.situacao, resultado.na_pagina) == ("diferente", "DeepSeek-V4.2-Flash-1209")


def test_indice_lateral_depois_do_artigo_nao_conta():
    # Como na página real em 09/12 (Docusaurus): o índice lateral vem depois do </article> e repete
    # os títulos <h3>, inclusive o da versão registrada. Ele não pode ser lido como parte da entrada
    # mais antiga, senão a registrada parece introduzida ali e uma versão anterior vira "mudança".
    artigo = """<main><article><h1>Change Log</h1>
<h2>Date: 2026-11-13</h2><p>Melhorias no JSON Output.</p>
<h2>Date: 2026-10-17</h2><h3>DeepSeek-V4.1-Flash-1017</h3><p>O deepseek-flash passa a ser o DeepSeek-V4.1-Flash-1017.</p>
<h2>Date: 2026-07-31</h2><p>Lançado o DeepSeek-V4-Flash-0731.</p>
<h2>Date: 2024-05-17</h2><p>deepseek-chat</p></article>"""
    indice = "<div class='table-of-contents'><ul><li>Date: 2026-10-17<ul><li>{}</li></ul></li></ul></div></main>"
    assert cl.comparar(REGISTRADA, artigo + indice.format(REGISTRADA)).situacao == "igual"
    # Uma versão nova que só aparece no índice também não conta.
    assert cl.comparar(REGISTRADA, artigo + indice.format("DeepSeek-V4.2-Flash-1209")).situacao == "igual"


def test_versao_anterior_citada_so_na_entrada_que_introduziu_a_registrada_nao_abre_issue():
    # Terceira revisão do PR #253: a V4-Flash-0731 não tem entrada própria na página. Sem esta regra,
    # a issue "mudou para V4-Flash-0731" voltaria todo dia, sem nada que a equipe pudesse corrigir.
    html = ("<h2>Date: 2026-11-13</h2><p>Melhorias no JSON Output.</p>"
            "<h2>Date: 2026-10-17</h2><p>deepseek-flash passa de DeepSeek-V4-Flash-0731 para "
            "DeepSeek-V4.1-Flash-1017.</p>")
    assert cl.comparar(REGISTRADA, html).situacao == "igual"


def test_versao_fora_das_entradas_nao_decide():
    # Uma versão no texto antes do primeiro "Date:" (por exemplo, um aviso no topo) não conta.
    html = "<p>Veja o DeepSeek-V9-Flash-0101.</p><h2>Date: 2026-10-17</h2><p>DeepSeek-V4.1-Flash-1017</p>"
    assert cl.comparar(REGISTRADA, html).situacao == "igual"


def test_pagina_com_entradas_sem_nenhuma_versao_e_ilegivel():
    pagina = "<h1>Change Log</h1><h2>Date: 2026-12-09</h2><p>Novidades.</p><h2>Date: 2026-11-13</h2><p>Outras.</p>"
    assert cl.comparar(REGISTRADA, pagina).situacao == "ilegivel"


def test_pagina_com_versao_mas_sem_entradas_date_e_ilegivel():
    # Sem os títulos "Date:", não dá para saber qual é a entrada mais recente.
    assert cl.comparar(REGISTRADA, f"<h1>Change Log</h1><p>{REGISTRADA}</p>").situacao == "ilegivel"


def test_versao_seguida_de_numero_em_outra_celula_nao_cresce():
    html = "<table><tr><td>DeepSeek-V4.2-Flash-1209</td><td>2026</td></tr></table>"
    assert cl.extrair_versao(html) == "DeepSeek-V4.2-Flash-1209"


def test_sufixo_com_mais_de_quatro_digitos_nao_e_versao():
    assert cl.extrair_versao("<p>DeepSeek-V4.1-Flash-10172026</p>") is None


def test_extrair_versao_devolve_a_primeira_versao_do_texto():
    # Só a extração: quem decide se o modelo mudou é comparar(), pelo histórico das entradas.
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
    # Revisão do PR #253: se o `gh issue list` falhar, o passo para, em vez de criar a issue.
    assert "if ! abertas=$(gh issue list" in abrir["run"]
    assert abrir["run"].index("exit 1") < abrir["run"].index("gh issue create")
