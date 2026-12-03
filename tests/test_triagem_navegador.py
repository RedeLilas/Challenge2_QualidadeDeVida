"""A triagem chega ao resultado, com o aviso de limite, só tocando nas respostas (#196).

Marca `navegador`: precisa do Chromium do Playwright (`uv run pytest -m navegador`).
As regras da triagem chegam por fetch: o teste espera a tela em vez de lê-la no instante do clique
(revisão do PR #212).
"""
import pytest

pytestmark = pytest.mark.navegador

# Muda a pergunta (o selo "Pergunta X") ou aparece o resultado com o aviso de limite.
AVANCOU = """
(anterior) => {
  const caixa = document.getElementById("fonar-result-box");
  if (caixa && caixa.innerText.includes("Aviso de limite")) return true;
  const selo = document.querySelector("#fonar-questions .badge");
  return Boolean(selo) && selo.innerText !== anterior;
}
"""


@pytest.mark.parametrize("resposta", ["Não sei", "Não"])
def test_triagem_chega_ao_resultado_com_aviso_de_limite(navegador, endereco, resposta):
    from playwright.sync_api import expect

    contexto = navegador.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    try:
        pagina = contexto.new_page()
        pagina.goto(endereco)
        pagina.evaluate("""document.querySelector('[data-nav="fonar"]').click()""")
        caixa = pagina.locator("#fonar-result-box")
        expect(caixa).to_contain_text("Toque em uma resposta")
        selo = pagina.locator("#fonar-questions .badge")
        for _ in range(20):
            expect(selo).to_contain_text("Pergunta ")
            anterior = selo.inner_text()
            opcoes = pagina.locator("#fonar-questions button.option")
            # A resposta pedida, ou "Não sei" quando a pergunta não tem um "Não" simples.
            pedida = opcoes.filter(has_text=resposta)
            (pedida.first if pedida.count() else opcoes.filter(has_text="Não sei").first).click()
            pagina.wait_for_function(AVANCOU, arg=anterior)
            if "Aviso de limite" in caixa.inner_text():
                break
        expect(caixa).to_contain_text("Aviso de limite")
        expect(pagina.locator("#fonar-result-box a[href='tel:190']")).to_be_visible()
    finally:
        contexto.close()
