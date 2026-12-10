"""Testes da montagem e das checagens do site estático em GitHub Pages (s7-github-pages).

Os testes unitários rodam na suíte padrão (`uv run pytest`).
Os testes com navegador (axe-core, requisições só locais, sem cookies e saída rápida fora do histórico)
usam a marca `navegador` (`uv run pytest -m navegador tests/test_site.py`).
"""
from __future__ import annotations

import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading

import pytest

from scripts.montar_site import (
    ARQUIVOS_DOCS,
    ROADMAP_PADRAO,
    checar_links_relativos,
    checar_metricas_roadmap,
    checar_sem_coleta,
    checar_sem_terceiros,
    extrair_metricas_roadmap,
    montar_site,
    verificar_site,
)

RAIZ = Path(__file__).resolve().parents[1]
AXE_JS = (Path(__file__).resolve().parent / "vendor" / "axe.min.js").read_text(encoding="utf-8")
TAGS_WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]


def _html_minimo_valido() -> str:
    metricas = "\n".join(f"<tr><td>{m}</td><td>meta</td><td>não medido</td></tr>" for m in extrair_metricas_roadmap())
    return f"""<!doctype html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Rede Lilás</title></head>
<body>
  <main>
    <table><tbody>{metricas}</tbody></table>
    <a href="https://rede-lilas.azurewebsites.net">App</a>
  </main>
</body>
</html>
"""


def test_montagem_e_checagens_do_site_real(tmp_path):
    saida = montar_site(destino=tmp_path / "_site")
    assert (saida / "index.html").is_file()
    assert (saida / "arquitetura" / "mapa.html").is_file()
    assert (saida / "arquitetura" / "arquitetura.svg").is_file()
    assert (saida / "documentos" / "documentacao-tecnica.pdf").is_file()
    assert (saida / "demonstracao" / "demonstracao.mp4").is_file()
    assert verificar_site(saida) == []


def test_falha_com_link_relativo_quebrado(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    html = _html_minimo_valido().replace("</main>", '<a href="nao-existe.pdf">Quebrado</a></main>')
    (origem / "index.html").write_text(html, encoding="utf-8")

    erros = checar_links_relativos(origem)
    assert any("nao-existe.pdf" in e for e in erros)


def test_falha_com_script_de_terceiro_mas_permite_link_externo(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    (origem / "index.html").write_text(_html_minimo_valido(), encoding="utf-8")
    assert checar_sem_terceiros(origem) == []

    html_terceiro = _html_minimo_valido().replace(
        "</head>", '<script src="https://cdn.exemplo.com/lib.js"></script></head>'
    )
    (origem / "index.html").write_text(html_terceiro, encoding="utf-8")
    erros = checar_sem_terceiros(origem)
    assert any("cdn.exemplo.com/lib.js" in e for e in erros)


def test_falha_com_arquivo_inexistente_na_lista_de_docs(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    (origem / "index.html").write_text(_html_minimo_valido(), encoding="utf-8")

    with pytest.raises(FileNotFoundError, match="arquivo-que-nao-existe.pdf"):
        montar_site(
            origem_site=origem,
            destino=tmp_path / "_site",
            arquivos_docs=[("docs/arquivo-que-nao-existe.pdf", "documentos/inexistente.pdf")],
        )


def test_falha_com_metrica_do_roadmap_ausente(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    metricas = extrair_metricas_roadmap(ROADMAP_PADRAO)
    assert len(metricas) >= 5
    html_sem_ultima = _html_minimo_valido().replace(metricas[-1], "Outra coisa")
    (origem / "index.html").write_text(html_sem_ultima, encoding="utf-8")

    erros = checar_metricas_roadmap(origem, ROADMAP_PADRAO)
    assert any(metricas[-1] in e for e in erros)


def test_falha_com_coleta(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    html_com_form = _html_minimo_valido().replace("</main>", "<form><input></form></main>")
    (origem / "index.html").write_text(html_com_form, encoding="utf-8")
    assert any("<form>" in e for e in checar_sem_coleta(origem))

    (origem / "app.js").write_text("localStorage.setItem('x', '1');", encoding="utf-8")
    assert any("localStorage" in e for e in checar_sem_coleta(origem))


def test_passa_com_ou_sem_diagrama_orquestrador(tmp_path):
    saida_sem = montar_site(
        destino=tmp_path / "_site_sem",
        arquivos_docs=ARQUIVOS_DOCS,
        arquivos_opcionais=[("docs/nao-existe-orquestrador.svg", "arquitetura/orquestrador.svg")],
    )
    assert not (saida_sem / "arquitetura" / "orquestrador.svg").exists()
    assert verificar_site(saida_sem) == []

    # Com arquivo opcional presente, ele é copiado normalmente
    saida_com = montar_site(
        destino=tmp_path / "_site_com",
        arquivos_docs=ARQUIVOS_DOCS,
        arquivos_opcionais=[("docs/semana 6/arquitetura.svg", "arquitetura/orquestrador.svg")],
    )
    assert (saida_com / "arquitetura" / "orquestrador.svg").is_file()
    assert verificar_site(saida_com) == []


# --- Checagens no navegador (marca `navegador`, tarefa 2.3) -------------------------------------


class _HandlerSilencioso(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="module")
def servidor_site(tmp_path_factory):
    pasta_site = montar_site(destino=tmp_path_factory.mktemp("site_pages") / "_site")
    handler = functools.partial(_HandlerSilencioso, directory=str(pasta_site))
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    porta = servidor.server_address[1]
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{porta}"
    servidor.shutdown()
    servidor.server_close()
    thread.join(5)


@pytest.mark.navegador
@pytest.mark.parametrize("pagina_rel", ["index.html", "arquitetura/mapa.html"])
@pytest.mark.parametrize("largura, altura", [(390, 844), (1280, 800)], ids=["390px", "1280px"])
def test_site_acessibilidade_sem_terceiros_e_sem_cookies(navegador, servidor_site, pagina_rel, largura, altura):
    requisicoes_externas: list[str] = []
    contexto = navegador.new_context(viewport={"width": largura, "height": altura}, service_workers="block")
    try:
        pagina = contexto.new_page()
        pagina.on(
            "request",
            lambda req: requisicoes_externas.append(req.url)
            if not req.url.startswith(servidor_site) and not req.url.startswith("data:")
            else None,
        )
        pagina.goto(f"{servidor_site}/{pagina_rel}")
        pagina.wait_for_load_state("networkidle")

        assert requisicoes_externas == [], f"Requisições externas encontradas: {requisicoes_externas}"
        assert contexto.cookies() == [], f"Cookies criados indevidamente: {contexto.cookies()}"

        pagina.evaluate(AXE_JS)
        violacoes = pagina.evaluate(
            f"""async () => {{
              const r = await axe.run(document, {{
                runOnly: {{ type: "tag", values: {json.dumps(TAGS_WCAG)} }}
              }});
              return r.violations.map((v) => ({{
                id: v.id,
                impact: v.impact,
                help: v.help,
                nodes: v.nodes.map((n) => ({{ target: n.target }}))
              }}));
            }}"""
        )
    finally:
        contexto.close()

    if violacoes:
        linhas = [f"Violações WCAG 2.1 A/AA em {pagina_rel} ({largura}px):"]
        for v in violacoes:
            alvos = ", ".join(n["target"][0] for n in v["nodes"][:3] if n["target"])
            linhas.append(f"- [{v['impact']}] {v['id']}: {v['help']} ({alvos})")
        pytest.fail("\n".join(linhas))
