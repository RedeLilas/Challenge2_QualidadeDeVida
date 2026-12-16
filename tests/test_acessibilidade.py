"""Auditoria automatizada de acessibilidade (WCAG 2.1 A/AA) com axe-core (#182).

Marca `navegador`: fica fora da suíte padrão, porque precisa do Chromium do Playwright.
Uma vez por máquina: `uv run playwright install chromium`. Depois: `uv run pytest -m navegador`.
O app sobe num servidor local sem os modelos (sem lifespan): só a interface é auditada.
"""
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.navegador

AXE_JS = (Path(__file__).resolve().parent / "vendor" / "axe.min.js").read_text(encoding="utf-8")
TAGS_WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

CSS_SEM_ANIMACOES = """
*, *::before, *::after {
  animation-duration: 0s !important;
  animation-delay: 0s !important;
  transition-duration: 0s !important;
  transition-delay: 0s !important;
}
"""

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
    "deficiencia": "Não",
    "boletim_ocorrencia": "Sim",
    "acompanhamento_psicossocial": "Sim",
}

# Telas com o sufixo "_celular" são auditadas em 390 px, onde o botão do chat perde o texto visível.
FRASE_DE_RISCO = "ele está aqui com uma faca"

SELETOR_VISIVEL_POR_TELA = {
    "conversa": "#chat-window",
    "alerta_190": ".msg--alerta",
    "perfil": "#sec-screening",
    "perfil_etapa_opcoes": "#sec-screening",
    "triagem": "#sec-fonar",
    "beneficios": "#sec-benefits",
    "rede": "#sec-places",
}


def _abrir_tela(pagina, endereco, tela):
    from playwright.sync_api import expect

    tela = tela.removesuffix("_celular")
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    pagina.add_style_tag(content=CSS_SEM_ANIMACOES)

    if tela in ("beneficios", "rede", "perfil_etapa_opcoes"):
        pagina.evaluate(f"Perfil.salvar({json.dumps(PERFIL_FICTICIO)});")
        pagina.reload()
        pagina.wait_for_load_state("networkidle")
        pagina.add_style_tag(content=CSS_SEM_ANIMACOES)

    if tela == "conversa":
        pagina.click("#chat-trigger")
    elif tela == "alerta_190":
        # A regra de risco roda no navegador: a frase não chega ao servidor.
        pagina.click("#chat-trigger")
        pagina.fill("#texto", FRASE_DE_RISCO)
        pagina.press("#texto", "Enter")
    elif tela == "perfil":
        pagina.click('[data-nav="screening"]')
    elif tela == "perfil_etapa_opcoes":
        pagina.click('[data-nav="screening"]')
        # Avança duas etapas (ra -> moradia -> renda) pela interface para auditar os botões de opções
        pagina.click("#wizard-next-btn")
        pagina.click("#wizard-next-btn")
    elif tela == "triagem":
        pagina.click('[data-nav="fonar"]')
    elif tela == "beneficios":
        pagina.click('[data-nav="benefits"]')
    elif tela == "rede":
        pagina.click('[data-nav="places"]')
    else:
        raise ValueError(f"Tela desconhecida: {tela}")

    expect(pagina.locator(SELETOR_VISIVEL_POR_TELA[tela])).to_be_visible()
    pagina.evaluate("() => Promise.all(document.getAnimations().map((a) => a.finished))")


def _formatar_itens(titulo, tela, itens):
    linhas = [f"{titulo} na tela '{tela}' ({len(itens)}):"]
    for item in itens:
        alvos = ", ".join(
            n["target"][0] for n in item.get("nodes", [])[:3] if n.get("target")
        )
        linhas.append(
            f"- [{item.get('impact') or 'sem impacto'}] {item['id']}: {item['help']} "
            f"({len(item.get('nodes', []))} elemento(s): {alvos})"
        )
    return "\n".join(linhas)


@pytest.mark.parametrize(
    "tela",
    [
        "conversa", "alerta_190", "perfil", "perfil_etapa_opcoes", "triagem", "beneficios", "rede",
        "conversa_celular", "alerta_190_celular",
    ],
)
def test_auditoria_wcag_aa_por_tela(navegador, endereco, tela):
    janela = {"width": 390, "height": 844} if tela.endswith("_celular") else {"width": 1280, "height": 800}
    contexto = navegador.new_context(viewport=janela, service_workers="block")
    try:
        pagina = contexto.new_page()
        _abrir_tela(pagina, endereco, tela)
        pagina.evaluate(AXE_JS)
        resultado = pagina.evaluate(
            f"""async () => {{
              const r = await axe.run(document, {{
                runOnly: {{ type: "tag", values: {json.dumps(TAGS_WCAG)} }}
              }});
              const resumir = (lista) => lista.map((v) => ({{
                id: v.id,
                impact: v.impact,
                help: v.help,
                nodes: v.nodes.map((n) => ({{ target: n.target }}))
              }}));
              return {{
                violations: resumir(r.violations),
                incomplete: resumir(r.incomplete),
              }};
            }}"""
        )
    finally:
        contexto.close()

    incompletos = resultado.get("incomplete", [])
    if incompletos:
        print("\n" + _formatar_itens("Verificações incompletas (revisão manual)", tela, incompletos))

    violacoes = resultado.get("violations", [])
    if violacoes:
        relatorio = _formatar_itens("Violações WCAG 2.1 A/AA", tela, violacoes)
        print("\n" + relatorio)
        pytest.fail(relatorio)
