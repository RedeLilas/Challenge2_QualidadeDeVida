"""Aviso de perfil sem armazenamento no navegador (#195).

Marca `navegador`: precisa do Chromium do Playwright (`uv run pytest -m navegador`).
"""
import pytest

pytestmark = pytest.mark.navegador

BLOQUEAR_ARMAZENAMENTO = """
Storage.prototype.setItem = function () { throw new DOMException("bloqueado", "SecurityError"); };
"""


def _abrir_perfil(navegador, endereco, bloquear):
    contexto = navegador.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    pagina = contexto.new_page()
    if bloquear:
        pagina.add_init_script(BLOQUEAR_ARMAZENAMENTO)
    pagina.goto(endereco)
    # Em 390 px o menu lateral fica fechado: abre a seção pelo mesmo botão, via script.
    pagina.evaluate("""document.querySelector('[data-nav="screening"]').click()""")
    pagina.locator("#sec-screening").wait_for(state="visible")
    return contexto, pagina


def test_aviso_aparece_quando_o_navegador_nao_deixa_guardar(navegador, endereco):
    contexto, pagina = _abrir_perfil(navegador, endereco, bloquear=True)
    try:
        aviso = pagina.locator("#aviso-sem-salvar")
        assert aviso.is_visible()
        assert "Bloquear Todos os Cookies" in aviso.inner_text()
    finally:
        contexto.close()


def test_aviso_fica_escondido_com_armazenamento_normal(navegador, endereco):
    contexto, pagina = _abrir_perfil(navegador, endereco, bloquear=False)
    try:
        assert pagina.locator("#sec-screening").is_visible()
        assert not pagina.locator("#aviso-sem-salvar").is_visible()
    finally:
        contexto.close()
