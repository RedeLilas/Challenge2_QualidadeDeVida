"""Layout no celular num navegador de verdade (#152): saída rápida sempre inteira e chat dentro da tela.

Marca `navegador`: fica fora da suíte padrão, porque precisa do Chromium do Playwright.
Uma vez por máquina: `uv run playwright install chromium`. Depois: `uv run pytest -m navegador`.
O app sobe num servidor local sem os modelos (sem lifespan): só a interface é medida.
"""
import pytest

pytestmark = pytest.mark.navegador

# Larguras de celular: iPhone SE 1ª geração, Android de entrada, iPhone SE/8, iPhone 13 a 15, iPhone Pro Max.
TELAS = [(320, 568), (360, 740), (375, 667), (390, 844), (430, 932)]
ALTURA_DO_CABECALHO = 66

MEDIR = """() => {
  const caixa = (seletor) => {
    const b = document.querySelector(seletor).getBoundingClientRect();
    return { esquerda: b.left, direita: b.right, topo: b.top, base: b.bottom, altura: b.height };
  };
  const aberta = !document.getElementById("chat-window").hidden;
  return {
    largura: innerWidth,
    sair: caixa("#sair"), apagar: caixa("#apagar-dados"), t180: caixa('a[href="tel:180"]'), t190: caixa('a[href="tel:190"]'),
    menu: caixa("#abrir-menu"), gatilho: caixa("#chat-trigger"),
    janela: aberta ? caixa("#chat-window") : null, titulo: aberta ? caixa(".chat-head-info strong") : null,
    digitar: aberta ? caixa("#envio") : null, microfone: aberta ? caixa("#microfone") : null,
    nomeApagar: document.getElementById("apagar-dados").innerText.trim() || document.getElementById("apagar-dados").textContent.trim(),
  };
}"""


def abrir(navegador, endereco, largura, altura):
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura}, is_mobile=True, has_touch=True, service_workers="block"
    )
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    return contexto, pagina


def dentro_da_tela(caixa, largura):
    return caixa["esquerda"] >= 0 and caixa["direita"] <= largura


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_saida_rapida_e_telefones_inteiros_no_cabecalho(navegador, endereco, largura, altura):
    contexto, pagina = abrir(navegador, endereco, largura, altura)
    m = pagina.evaluate(MEDIR)
    contexto.close()
    for nome in ("sair", "apagar", "t180", "t190", "menu"):
        assert dentro_da_tela(m[nome], largura), f"{nome} passa da borda em {largura}px: {m[nome]}"
        assert m[nome]["base"] <= ALTURA_DO_CABECALHO, f"{nome} sai do cabeçalho em {largura}px"
    # Um botão grande o bastante para tocar (WCAG 2.5.8: alvo de pelo menos 24 px).
    assert m["sair"]["altura"] >= 24 and m["sair"]["direita"] - m["sair"]["esquerda"] >= 44
    # "Apagar meus dados" pode virar só ícone, mas o nome acessível continua.
    assert "Apagar meus dados" in m["nomeApagar"]


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_chat_aberto_dentro_da_tela_sem_o_botao_por_cima(navegador, endereco, largura, altura):
    contexto, pagina = abrir(navegador, endereco, largura, altura)
    pagina.click("#chat-trigger")
    pagina.wait_for_timeout(400)
    m = pagina.evaluate(MEDIR)
    contexto.close()
    janela = m["janela"]
    assert janela is not None
    assert dentro_da_tela(janela, largura), janela
    assert janela["topo"] >= ALTURA_DO_CABECALHO, "a janela do chat cobre o cabeçalho (e a saída rápida)"
    # Com o chat aberto, o botão flutuante some (o X do cabeçalho fecha o chat), então não fica por cima.
    assert m["gatilho"]["altura"] == 0, "o botão flutuante continua na tela com o chat aberto"
    assert m["titulo"]["altura"] <= 24, "o título do chat quebra em várias linhas"
    assert janela["topo"] <= m["digitar"]["topo"] and m["digitar"]["base"] <= janela["base"]
    assert dentro_da_tela(m["digitar"], largura)


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_campos_com_16px_para_o_iphone_nao_dar_zoom(navegador, endereco, largura, altura):
    # Abaixo de 16 px, o Safari do iPhone dá zoom ao tocar no campo e o chat fica cortado (#160).
    contexto, pagina = abrir(navegador, endereco, largura, altura)
    pagina.click("#chat-trigger")
    tamanhos = pagina.evaluate(
        """() => ["#texto", "#filtro-ra", "#filtro-tipo"].map((seletor) => [
          seletor, parseFloat(getComputedStyle(document.querySelector(seletor)).fontSize),
        ])"""
    )
    viewport = pagina.get_attribute('meta[name="viewport"]', "content")
    contexto.close()
    for seletor, tamanho in tamanhos:
        assert tamanho >= 16, f"{seletor} com {tamanho}px em {largura}px"
    # Zoom continua livre para quem precisa ampliar (WCAG 1.4.4).
    assert "maximum-scale" not in viewport and "user-scalable" not in viewport


# O Chromium não abre teclado: um visualViewport falso faz o papel do Safari do iPhone, que
# deixa a tela do mesmo tamanho e só encolhe e desloca a parte visível (#160).
TECLADO_FALSO = """(() => {
  const ouvintes = [];
  const vv = { height: innerHeight, offsetTop: 0, scale: 1, width: innerWidth, offsetLeft: 0,
    addEventListener: (_tipo, f) => ouvintes.push(f), removeEventListener: () => {} };
  Object.defineProperty(window, "visualViewport", { get: () => vv });
  window.__abrirTeclado = (altura, topo) => {
    vv.height = innerHeight - altura;
    vv.offsetTop = topo;
    ouvintes.forEach((f) => f());
  };
})()"""


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_chat_e_saida_rapida_visiveis_com_o_teclado_do_iphone(navegador, endereco, largura, altura):
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura}, is_mobile=True, has_touch=True, service_workers="block"
    )
    contexto.add_init_script(TECLADO_FALSO)
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    pagina.click("#chat-trigger")
    pagina.wait_for_timeout(400)
    # Teclado de ~45% da tela, e o Safari desloca a parte visível 200 px para baixo.
    teclado, topo = int(altura * 0.45), 200
    pagina.evaluate(f"window.__abrirTeclado({teclado}, {topo})")
    pagina.wait_for_timeout(100)
    m = pagina.evaluate(MEDIR)
    contexto.close()
    base_visivel = topo + altura - teclado
    assert topo <= m["sair"]["topo"] and m["sair"]["base"] <= topo + ALTURA_DO_CABECALHO, "a saída rápida sai da parte visível"
    janela, digitar = m["janela"], m["digitar"]
    assert janela["topo"] >= topo + ALTURA_DO_CABECALHO, "o chat cobre o cabeçalho"
    assert janela["base"] <= base_visivel, "o chat fica atrás do teclado"
    assert m["titulo"]["topo"] >= janela["topo"], "o topo do chat sai da tela"
    assert janela["topo"] <= digitar["topo"] and digitar["base"] <= janela["base"], "a caixa de texto fica cortada"
    assert janela["altura"] >= 150, "o chat fica pequeno demais para ler"


# Computador (#160): em tela larga, a coluna de conteúdo (até 1220 px) fica centralizada no espaço
# à direita do menu, em vez de presa ao menu com um vazio enorme à direita.
@pytest.mark.parametrize("largura", [1440, 1920, 2400], ids=lambda l: f"{l}px")
def test_conteudo_centralizado_ao_lado_do_menu_no_computador(navegador, endereco, largura):
    contexto = navegador.new_context(viewport={"width": largura, "height": 900}, service_workers="block")
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    m = pagina.evaluate(
        """() => {
          const b = document.querySelector(".main-content").getBoundingClientRect();
          return { esquerda: b.left, direita: b.right, largura: document.documentElement.clientWidth };
        }"""
    )
    contexto.close()
    sobra_esquerda = m["esquerda"] - 268
    sobra_direita = m["largura"] - m["direita"]
    assert sobra_esquerda >= 0, f"o conteúdo entra embaixo do menu em {largura}px: {m}"
    if largura <= 268 + 1220:
        assert sobra_esquerda == 0, f"o conteúdo saiu do lugar em {largura}px: {m}"
    else:
        assert abs(sobra_esquerda - sobra_direita) <= 12, f"sobra só de um lado em {largura}px: {m}"


# Bolinha de "online" no cabeçalho do chat (#170). Até 720 px, o texto ao lado vira bloco e a
# bolinha (um <i> vazio) ficava inline, com largura 0. Acima disso, o texto quebra em várias linhas
# e o flex espremia a bolinha, que ficava oval (3,5 x 7 px).
BOLINHA = TELAS + [(768, 1024), (1024, 768), (1440, 900)]


@pytest.mark.parametrize("largura, altura", BOLINHA, ids=[f"{l}px" for l, _ in BOLINHA])
def test_bolinha_do_cabecalho_do_chat_redonda(navegador, endereco, largura, altura):
    movel = largura < 1024
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura}, is_mobile=movel, has_touch=movel, service_workers="block"
    )
    pagina = contexto.new_page()
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    pagina.click("#chat-trigger")
    pagina.wait_for_timeout(400)
    bolinha = pagina.evaluate(
        """() => {
          const b = document.querySelector(".chat-head-info i").getBoundingClientRect();
          const t = document.querySelector(".chat-head-info strong").getBoundingClientRect();
          return { largura: b.width, altura: b.height, titulo: t.height };
        }"""
    )
    contexto.close()
    # O título numa linha só: quando ele quebrava, o flex espremia a bolinha.
    assert bolinha["titulo"] <= 24, f"o título do chat quebra em {largura}px: {bolinha}"
    assert bolinha["largura"] >= 6, f"a bolinha some em {largura}px: {bolinha}"
    assert abs(bolinha["largura"] - bolinha["altura"]) < 0.5, f"a bolinha fica oval em {largura}px: {bolinha}"


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_formulario_de_perfil_inteiro_na_tela(navegador, endereco, largura, altura):
    """O rodapé do formulário alargava o cartão para 485 px, e "Próxima pergunta" saía da tela (#217)."""
    contexto, pagina = abrir(navegador, endereco, largura, altura)
    try:
        for campo in ("ra", "renda", "acompanhamento_psicossocial"):
            pagina.evaluate("(campo) => abrirEtapaFormulario(campo)", campo)
            medidas = pagina.evaluate("""() => Object.fromEntries(
              [".wizard-card", "#wizard-question-panel", "#wizard-prev-btn", "#wizard-next-btn"].map((s) => {
                const b = document.querySelector(s).getBoundingClientRect();
                return [s, { esquerda: b.left, direita: b.right }];
              }))""")
            for nome, caixa in medidas.items():
                assert dentro_da_tela(caixa, largura), f"{nome} passa da borda em {largura}px ({campo}): {caixa}"
    finally:
        contexto.close()


# Tela tremendo com o chat aberto no celular: a página por trás continuava rolando, o Safari do
# iPhone deslocava a parte visível e o acompanharTeclado reposicionava o chat um quadro depois,
# num vai e volta a cada quadro. Com o chat aberto no celular, a página fica parada: só as
# mensagens, a fileira de sugestões e a caixa de texto rolam.
TOQUE = """(seletor) => {
  const alvo = document.querySelector(seletor);
  const b = alvo.getBoundingClientRect();
  const toque = new Touch({ identifier: 1, target: alvo, clientX: b.left + 5, clientY: b.top + 5 });
  const evento = new TouchEvent("touchmove", { bubbles: true, cancelable: true, touches: [toque] });
  alvo.dispatchEvent(evento);
  return evento.defaultPrevented;
}"""


@pytest.mark.parametrize("largura, altura", [(320, 568), (390, 844)], ids=["320px", "390px"])
def test_pagina_parada_com_o_chat_aberto_no_celular(navegador, endereco, largura, altura):
    contexto, pagina = abrir(navegador, endereco, largura, altura)
    try:
        assert pagina.evaluate("document.scrollingElement.scrollHeight > innerHeight + 300"), "página curta demais"
        pagina.click("#chat-trigger")
        pagina.wait_for_timeout(400)
        # Rolagem com o chat aberto: no cabeçalho, nas mensagens e na faixa abaixo da janela.
        for y in (30, altura // 2, altura - 30):
            pagina.mouse.move(largura // 2, y)
            pagina.mouse.wheel(0, 600)
            pagina.wait_for_timeout(150)
        assert pagina.evaluate("scrollY") == 0, "a página por trás do chat rolou"
        # Toque arrastando: só as partes que rolam dentro do chat aceitam o gesto.
        assert pagina.evaluate(TOQUE, ".chat-head"), "arrastar no cabeçalho do chat rola a página"
        assert pagina.evaluate(TOQUE, "main"), "arrastar fora do chat rola a página"
        for seletor in ("#mensagens .msg", ".quick-replies button", "#texto"):
            assert not pagina.evaluate(TOQUE, seletor), f"{seletor} não rola mais"
        # Chat fechado: a página volta a rolar.
        pagina.click("#chat-close")
        pagina.wait_for_timeout(200)
        assert not pagina.evaluate(TOQUE, "main"), "a página continua travada depois de fechar o chat"
        pagina.mouse.move(largura // 2, altura // 2)
        pagina.mouse.wheel(0, 600)
        pagina.wait_for_timeout(300)
        assert pagina.evaluate("scrollY") > 0, "a página continua travada depois de fechar o chat"
    finally:
        contexto.close()


@pytest.mark.parametrize("largura, altura", TELAS, ids=[f"{l}px" for l, _ in TELAS])
def test_sugestoes_numa_linha_com_o_teclado_do_iphone(navegador, endereco, largura, altura):
    """Com o teclado aberto, as sugestões ficavam escondidas; agora viram uma fileira que rola para o lado."""
    contexto = navegador.new_context(
        viewport={"width": largura, "height": altura}, is_mobile=True, has_touch=True, service_workers="block"
    )
    contexto.add_init_script(TECLADO_FALSO)
    pagina = contexto.new_page()
    try:
        pagina.goto(endereco)
        pagina.wait_for_load_state("networkidle")
        pagina.click("#chat-trigger")
        pagina.wait_for_timeout(400)
        pagina.evaluate(f"window.__abrirTeclado({int(altura * 0.45)}, 200)")
        pagina.wait_for_timeout(100)
        m = pagina.evaluate(
            """() => {
              const caixa = (e) => { const b = e.getBoundingClientRect();
                return { esquerda: b.left, direita: b.right, topo: b.top, base: b.bottom, altura: b.height }; };
              const fileira = document.querySelector(".quick-replies");
              return {
                janela: caixa(document.getElementById("chat-window")),
                fileira: caixa(fileira),
                botoes: [...fileira.querySelectorAll("button")].map(caixa),
                mensagens: caixa(document.getElementById("mensagens")),
                digitar: caixa(document.getElementById("envio")),
              };
            }"""
        )
    finally:
        contexto.close()
    janela, fileira, botoes = m["janela"], m["fileira"], m["botoes"]
    assert m["mensagens"]["altura"] >= 60, f"sobra pouco espaço para as mensagens: {m['mensagens']}"
    if altura < 667:
        # Só no iPhone SE de 1ª geração a janela fica baixa demais: as sugestões esperam o teclado fechar.
        assert janela["altura"] <= 260 and all(b["altura"] == 0 for b in botoes), m
        return
    assert len(botoes) == 3 and all(b["altura"] >= 24 for b in botoes), f"sugestões escondidas: {botoes}"
    assert len({round(b["topo"]) for b in botoes}) == 1, f"as sugestões quebram em várias linhas: {botoes}"
    assert janela["esquerda"] <= fileira["esquerda"] and fileira["direita"] <= janela["direita"]
    assert m["mensagens"]["base"] <= fileira["topo"] and fileira["base"] <= m["digitar"]["topo"]
