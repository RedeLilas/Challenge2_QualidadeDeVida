"""Botões repetidos na interface, num navegador de verdade.

- Cada pergunta do perfil tinha dois "Prefiro não informar": a opção da lista e um botão no rodapé.
- Com o chat aberto, havia dois X: o do cabeçalho do chat e o do botão flutuante, que virava X.
  Sobrou só o X do cabeçalho, que tinha 18 x 24 px: pequeno demais para ser o único jeito de fechar.

Marca `navegador`: fica fora da suíte padrão. Uma vez por máquina: `uv run playwright install chromium`.
"""
import pytest

pytestmark = pytest.mark.navegador

TELAS = [(390, 844, True), (1440, 900, False)]
IDS = ["celular", "computador"]

VISIVEL = "(e) => !!e && e.checkVisibility() && e.getBoundingClientRect().width > 0"


def abrir(navegador, endereco, largura, altura, movel):
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura}, is_mobile=movel, has_touch=movel, service_workers="block"
    )
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    return contexto, pagina


@pytest.mark.parametrize("largura, altura, movel", TELAS, ids=IDS)
def test_cada_pergunta_do_perfil_tem_um_so_prefiro_nao_informar(navegador, endereco, largura, altura, movel):
    contexto, pagina = abrir(navegador, endereco, largura, altura, movel)
    try:
        contagens = pagina.evaluate(
            f"""() => DadosRedeLilas.ETAPAS_PERFIL.map((etapa) => {{
              abrirEtapaFormulario(etapa.campo);
              const visivel = {VISIVEL};
              const botoes = [...document.querySelectorAll("#sec-screening button")]
                .filter((b) => visivel(b) && /prefiro não informar/i.test(b.textContent));
              return [etapa.campo, botoes.length];
            }})"""
        )
    finally:
        contexto.close()
    assert len(contagens) == 13
    repetidas = {campo: n for campo, n in contagens if n != 1}
    assert not repetidas, f"perguntas sem exatamente um 'Prefiro não informar': {repetidas}"


@pytest.mark.parametrize("largura, altura, movel", TELAS, ids=IDS)
def test_chat_aberto_tem_um_so_botao_de_fechar_e_ele_devolve_o_foco(navegador, endereco, largura, altura, movel):
    contexto, pagina = abrir(navegador, endereco, largura, altura, movel)
    try:
        pagina.click("#chat-trigger")
        aberto = pagina.evaluate(
            f"""() => {{
              const visivel = {VISIVEL};
              return {{
                janela: visivel(document.getElementById("chat-window")),
                fechar: visivel(document.getElementById("chat-close")),
                gatilho: visivel(document.getElementById("chat-trigger")),
              }};
            }}"""
        )
        pagina.click("#chat-close")
        fechado = pagina.evaluate(
            f"""() => {{
              const visivel = {VISIVEL};
              return {{
                janela: visivel(document.getElementById("chat-window")),
                gatilho: visivel(document.getElementById("chat-trigger")),
                foco: document.activeElement && document.activeElement.id,
              }};
            }}"""
        )
    finally:
        contexto.close()
    assert aberto == {"janela": True, "fechar": True, "gatilho": False}, aberto
    # Fechado pelo X do cabeçalho, o foco volta ao botão que abre o chat (o X sumiu com a janela).
    assert fechado == {"janela": False, "gatilho": True, "foco": "chat-trigger"}, fechado


@pytest.mark.parametrize("largura, altura, movel", [(320, 568, True), *TELAS], ids=["celular-320", *IDS])
def test_x_do_chat_e_facil_de_tocar(navegador, endereco, largura, altura, movel):
    contexto, pagina = abrir(navegador, endereco, largura, altura, movel)
    try:
        pagina.click("#chat-trigger")
        x = pagina.evaluate(
            """() => {
              const b = document.getElementById("chat-close").getBoundingClientRect();
              return { largura: b.width, altura: b.height, direita: b.right, tela: document.documentElement.clientWidth };
            }"""
        )
    finally:
        contexto.close()
    # Alvo de toque de 32 px ou mais (o mínimo da WCAG 2.5.8 é 24 px), inteiro na tela.
    assert x["largura"] >= 32 and x["altura"] >= 32, x
    assert x["direita"] <= x["tela"], x
