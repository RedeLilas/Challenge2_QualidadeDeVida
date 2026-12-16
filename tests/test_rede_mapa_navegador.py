"""s7-rede-mapa, tarefa 2.1: "Ver no mapa" e "Copiar endereço" num Chromium de verdade, em 375 px.

Marca `navegador`: fica fora da suíte padrão, porque precisa do Chromium do Playwright.
Uma vez por máquina: `uv run playwright install chromium`. Depois: `uv run pytest -m navegador -k mapa`.
O perfil é fictício, e nenhum link é aberto: o Google não recebe nada durante o teste.
"""
import json
from urllib.parse import urlparse

import pytest

pytestmark = pytest.mark.navegador

LARGURA, ALTURA = 375, 667
# Fictício, como o de tests/test_acessibilidade.py: a tela da rede só abre com o perfil rápido respondido.
PERFIL_FICTICIO = {
    "ra": "Paranoá",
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
COPIADO = "Endereço copiado"
FALHOU = "Não foi possível copiar. Selecione o endereço acima."
SEM_AREA_DE_TRANSFERENCIA = 'Object.defineProperty(Navigator.prototype, "clipboard", { get: () => undefined });'


def _abrir_rede(navegador, endereco, permissoes=(), init_script=None):
    contexto = navegador.new_context(
        viewport={"width": LARGURA, "height": ALTURA}, is_mobile=True, has_touch=True, service_workers="block"
    )
    if permissoes:
        contexto.grant_permissions(list(permissoes), origin=endereco.rstrip("/"))
    if init_script:
        contexto.add_init_script(init_script)
    pagina = contexto.new_page()
    pedidos = []
    pagina.on("request", lambda pedido: pedidos.append(pedido.url))
    pagina.goto(endereco)
    pagina.wait_for_load_state("networkidle")
    pagina.evaluate(f"Perfil.salvar({json.dumps(PERFIL_FICTICIO)});")
    pagina.reload()
    pagina.wait_for_load_state("networkidle")
    # Clique pelo DOM: em 375 px, o clique do Playwright no item do menu não chega a ele.
    pagina.evaluate('document.querySelector(\'[data-nav="places"]\').click()')
    pagina.wait_for_selector("#places-list .place-card")
    pagina.wait_for_load_state("networkidle")
    return contexto, pagina, pedidos


def test_tela_da_rede_nao_pede_nada_a_terceiros(navegador, endereco):
    contexto, pagina, pedidos = _abrir_rede(navegador, endereco)
    links = pagina.eval_on_selector_all("#places-list a.place-action", "els => els.map((a) => a.href)")
    contexto.close()
    origem = urlparse(endereco).netloc
    assert links and all(urlparse(link).netloc == "www.google.com" for link in links)
    externos = [url for url in pedidos if urlparse(url).scheme in ("http", "https") and urlparse(url).netloc != origem]
    assert externos == [], f"pedidos a terceiros antes do toque: {externos}"


def test_copiar_endereco_no_chromium(navegador, endereco):
    contexto, pagina, _ = _abrir_rede(navegador, endereco, permissoes=("clipboard-read", "clipboard-write"))
    cartao = pagina.locator(".place-card", has=pagina.locator("h2", has_text="CRAS Paranoá"))
    cartao.get_by_role("button", name="Copiar endereço").click()
    status = cartao.locator(".place-copy-status")
    status.filter(has_text=COPIADO).wait_for()
    copiado = pagina.evaluate("navigator.clipboard.readText()")
    contexto.close()
    assert copiado == "Quadra 03, Área Especial 07, S/N Paranoá, DF"
    assert "CRAS" not in copiado


def test_copiar_endereco_sem_api_diz_que_falhou(navegador, endereco):
    contexto, pagina, _ = _abrir_rede(navegador, endereco, init_script=SEM_AREA_DE_TRANSFERENCIA)
    cartao = pagina.locator(".place-card").first
    cartao.get_by_role("button", name="Copiar endereço").click()
    status = cartao.locator(".place-copy-status")
    status.filter(has_text=FALHOU).wait_for()
    texto = status.inner_text()
    contexto.close()
    assert texto == FALHOU and COPIADO not in texto


def test_cartoes_e_botoes_cabem_na_tela(navegador, endereco):
    contexto, pagina, _ = _abrir_rede(navegador, endereco)
    medidas = pagina.evaluate(
        """() => ({
          largura: document.documentElement.clientWidth,
          rolagem: document.documentElement.scrollWidth,
          cartoes: [...document.querySelectorAll("#places-list .place-card")].map((c) => c.getBoundingClientRect().right),
          botoes: [...document.querySelectorAll("#places-list .place-action")].map((b) => {
            const r = b.getBoundingClientRect();
            return { altura: r.height, direita: r.right };
          }),
        })"""
    )
    contexto.close()
    largura = medidas["largura"]
    assert medidas["rolagem"] <= largura, "a tela da rede rola para o lado"
    assert all(direita <= largura for direita in medidas["cartoes"])
    assert medidas["botoes"] and all(b["altura"] >= 44 and b["direita"] <= largura for b in medidas["botoes"])
