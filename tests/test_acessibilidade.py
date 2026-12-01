"""Auditoria automatizada de acessibilidade (WCAG 2.1 A/AA) com axe-core (#182).

Marca `navegador`: fica fora da suíte padrão, porque precisa do Chromium do Playwright.
Uma vez por máquina: `uv run playwright install chromium`. Depois: `uv run pytest -m navegador`.
O app sobe num servidor local sem os modelos (sem lifespan): só a interface é auditada.
"""
import json
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from app.main import app

pytestmark = pytest.mark.navegador

AXE_JS = (Path(__file__).resolve().parent / "vendor" / "axe.min.js").read_text(encoding="utf-8")
TAGS_WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

PERFIL_FICTICIO = {
    "ra": "Ceilândia",
    "moradia": "Preciso sair de casa com urgência para me proteger",
    "renda": "Até R$ 600 por mês",
    "pessoas_casa": "3 pessoas",
    "filhos": "Sim, crianças de 0 a 6 anos",
    "idade": "30 a 59 anos",
    "estado_civil": "Casada ou em união estável",
    "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
    "inss": "Trabalho com carteira assinada (CLT)",
    "medida_protetiva": "Sim, já tenho medida protetiva concedida pelo juiz",
}


@pytest.fixture(scope="module")
def endereco():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, lifespan="off", log_level="warning"))
    thread = threading.Thread(target=servidor.run, daemon=True)
    thread.start()
    for _ in range(100):
        if servidor.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{porta}/"
    servidor.should_exit = True
    thread.join(5)


@pytest.fixture(scope="module")
def navegador():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except Exception as erro:
            pytest.skip(f"Chromium do Playwright indisponível ({type(erro).__name__}): rode `uv run playwright install chromium`")
        yield chromium
        chromium.close()


def _abrir_tela(navegador, endereco, tela):
    contexto = navegador.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")

    if tela in ("beneficios", "rede"):
        pagina.evaluate(f"Perfil.salvar({json.dumps(PERFIL_FICTICIO)});")
        pagina.reload()
        pagina.wait_for_load_state("networkidle")

    if tela == "conversa":
        pagina.click("#chat-trigger")
        pagina.wait_for_timeout(300)
    elif tela == "perfil":
        pagina.click('[data-nav="screening"]')
        pagina.wait_for_timeout(200)
    elif tela == "triagem":
        pagina.click('[data-nav="fonar"]')
        pagina.wait_for_timeout(200)
    elif tela == "beneficios":
        pagina.click('[data-nav="benefits"]')
        pagina.wait_for_timeout(200)
    elif tela == "rede":
        pagina.click('[data-nav="places"]')
        pagina.wait_for_timeout(300)
    else:
        raise ValueError(f"Tela desconhecida: {tela}")

    return contexto, pagina


def _formatar_violacoes(tela, violacoes):
    linhas = [f"Violações WCAG 2.1 A/AA na tela '{tela}' ({len(violacoes)}):"]
    for v in violacoes:
        alvos = ", ".join(
            n["target"][0] for n in v.get("nodes", [])[:3] if n.get("target")
        )
        linhas.append(
            f"- [{v.get('impact') or 'sem impacto'}] {v['id']}: {v['help']} "
            f"({len(v.get('nodes', []))} elemento(s): {alvos})"
        )
    return "\n".join(linhas)


@pytest.mark.parametrize("tela", ["conversa", "perfil", "triagem", "beneficios", "rede"])
def test_auditoria_wcag_aa_por_tela(navegador, endereco, tela):
    contexto, pagina = _abrir_tela(navegador, endereco, tela)
    try:
        pagina.evaluate(AXE_JS)
        resultado = pagina.evaluate(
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

    if resultado:
        relatorio = _formatar_violacoes(tela, resultado)
        print("\n" + relatorio)
        pytest.fail(relatorio)
