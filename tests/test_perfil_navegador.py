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


# Revisão do PR #212: com os cookies bloqueados, até ler `localStorage` lança SecurityError.
ACESSO_BLOQUEADO = """
Object.defineProperty(window, "localStorage", {
  configurable: true,
  get: function () { throw new DOMException("bloqueado", "SecurityError"); },
});
"""


def test_sem_acesso_ao_armazenamento_o_alerta_de_190_e_o_aviso_aparecem(navegador, endereco):
    contexto = navegador.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    try:
        pagina = contexto.new_page()
        pagina.add_init_script(ACESSO_BLOQUEADO)
        erros = []
        pagina.on("pageerror", lambda erro: erros.append(str(erro)))
        pagina.goto(endereco)
        pagina.click("#chat-trigger")
        pagina.fill("#texto", "ele vai me matar")
        pagina.press("#texto", "Enter")
        assert pagina.locator(".msg--alerta a[href='tel:190']").is_visible()
        pagina.evaluate("""document.querySelector('[data-nav="screening"]').click()""")
        assert pagina.locator("#aviso-sem-salvar").is_visible()
        assert not erros, erros
    finally:
        contexto.close()


# --- Valor aproximado da renda (#217) -------------------------------------------------------------


def _renda_salva(pagina):
    return pagina.evaluate("Perfil.ler().renda")


def test_valor_digitado_substitui_a_faixa_e_continua_depois_de_recarregar(navegador, endereco):
    contexto, pagina = _abrir_perfil(navegador, endereco, bloquear=False)
    try:
        pagina.evaluate('abrirEtapaFormulario("renda")')
        faixa = pagina.locator("#wizard-question-panel button.option", has_text="Até R$ 600 por mês")
        faixa.click()
        assert _renda_salva(pagina) == "Até R$ 600 por mês"

        campo = pagina.get_by_label("valor aproximado")
        campo.fill("1.5")  # ainda digitando: a faixa continua valendo
        assert _renda_salva(pagina) == "Até R$ 600 por mês"
        campo.fill("1.500")
        assert _renda_salva(pagina) == "1500"
        assert faixa.get_attribute("aria-pressed") == "false"
        campo.fill("")  # apagou o valor: volta a faixa que estava marcada
        assert _renda_salva(pagina) == "Até R$ 600 por mês"
        assert faixa.get_attribute("aria-pressed") == "true"

        campo.fill("300")
        pagina.click("#wizard-next-btn")
        assert _renda_salva(pagina) == "300"
        pagina.reload()
        pagina.evaluate('abrirEtapaFormulario("renda")')
        assert pagina.get_by_label("valor aproximado").input_value() == "300"

        faixa.click()  # marcar uma faixa apaga o valor digitado
        assert _renda_salva(pagina) == "Até R$ 600 por mês"
        assert pagina.get_by_label("valor aproximado").input_value() == ""
    finally:
        contexto.close()


def test_numero_de_pessoas_digitado_no_formulario(navegador, endereco):
    contexto, pagina = _abrir_perfil(navegador, endereco, bloquear=False)
    try:
        pagina.evaluate('abrirEtapaFormulario("pessoas_casa")')
        pagina.locator("#wizard-question-panel button.option", has_text="5 ou mais pessoas").click()
        campo = pagina.get_by_label("digite quantas")
        campo.fill("0")
        assert pagina.evaluate("Perfil.ler().pessoas_casa") == "5 ou mais pessoas"
        campo.fill("7")
        assert pagina.evaluate("Perfil.ler().pessoas_casa") == "7"
    finally:
        contexto.close()
