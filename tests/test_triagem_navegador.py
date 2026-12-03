"""A triagem chega ao resultado, com o aviso de limite, só tocando nas respostas (#196).

Marca `navegador`: precisa do Chromium do Playwright (`uv run pytest -m navegador`).
"""
import pytest

pytestmark = pytest.mark.navegador


@pytest.mark.parametrize("resposta", ["Não sei", "Não"])
def test_triagem_chega_ao_resultado_com_aviso_de_limite(navegador, endereco, resposta):
    contexto = navegador.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    try:
        pagina = contexto.new_page()
        pagina.goto(endereco)
        pagina.evaluate("""document.querySelector('[data-nav="fonar"]').click()""")
        caixa = pagina.locator("#fonar-result-box")
        assert "Toque em uma resposta" in caixa.inner_text()
        for _ in range(20):
            if "Aviso de limite" in caixa.inner_text():
                break
            opcoes = pagina.locator("#fonar-questions button.option")
            assert pagina.locator("#fonar-questions .badge").inner_text().startswith("Pergunta ")
            # A resposta pedida, ou "Não sei" quando a pergunta não tem um "Não" simples.
            escolhida = opcoes.filter(has_text=resposta).first if opcoes.filter(has_text=resposta).count() else opcoes.filter(has_text="Não sei").first
            escolhida.click()
        texto = caixa.inner_text()
        assert "Aviso de limite" in texto
        assert pagina.locator("#fonar-result-box a[href='tel:190']").is_visible()
    finally:
        contexto.close()
