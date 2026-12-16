"""Rótulos do 190 e do 180 lado a lado (#225, teste de usabilidade, sessão S01).

Com "(gratuito, 24 horas)" só no botão do 180, a participante entendeu que o 190 não era gratuito
nem 24 horas. Onde os dois aparecem juntos (alerta de 190 e resultado da avaliação de risco), cada
botão diz para que serve, e uma frase diz que as duas ligações são gratuitas e funcionam 24 horas.
"""
import json
import re
from pathlib import Path

import pytest

from app import risco

RAIZ = Path(__file__).resolve().parents[1]
APP = (RAIZ / "web" / "app.js").read_text(encoding="utf-8")
AMBAS = "As duas ligações são gratuitas e funcionam 24 horas."


def _funcao(nome: str) -> str:
    inicio = APP.index(f"function {nome}(")
    return APP[inicio:APP.index("\nfunction ", inicio + 1)]


def test_alerta_do_servidor_diz_que_as_duas_ligacoes_sao_gratuitas_e_24_horas():
    assert AMBAS in risco.ALERTA
    assert "(gratuito, 24 horas)" not in risco.ALERTA


def test_alerta_sem_conexao_e_igual_ao_do_servidor():
    # web/app.js monta o alerta sem conexão com o mesmo texto de app/risco.py.
    local = re.search(r'simulada\.alerta =\s*"([^"]+)"', APP)[1]
    assert local == risco.ALERTA


def test_exemplos_do_contrato_usam_o_alerta_atual():
    exemplos = (RAIZ / "tests" / "orquestrar_exemplos.json").read_text(encoding="utf-8")
    alertas = re.findall(r'"alerta": "([^"]+)"', exemplos)
    assert alertas and all(a == risco.ALERTA for a in alertas)


@pytest.mark.parametrize("funcao", ["mostrarAlerta", "mostrarLinha190"])
def test_botao_do_180_no_alerta_nao_diz_gratuito_so_para_ele(funcao):
    corpo = _funcao(funcao)
    assert 'ligar180.textContent = "Ligar 180 para conversar com alguém";' in corpo
    assert "(gratuito, 24 horas)" not in corpo


def test_alerta_com_continuar_mostra_a_frase_das_duas_ligacoes():
    assert f'ambas.textContent = "{AMBAS}";' in _funcao("mostrarAlerta")


def test_resultado_da_avaliacao_de_risco():
    regras = json.loads((RAIZ / "regras" / "triagem_fonar.json").read_text(encoding="utf-8"))
    for resultado in regras["resultados"].values() if isinstance(regras["resultados"], dict) else regras["resultados"]:
        assert resultado["telefone_orientacao"] == "Ligar 180: orientação e denúncia"
    assert 'Ligar ${r.telefone_emergencia || "190"}: polícia, se houver perigo agora</a>' in APP
    assert '<p class="fonar-ambas"' in APP and AMBAS in APP
    assert "Emergência Policial" not in APP and "Ligue 180 (gratuito, 24 horas)" not in APP


# Revisão do PR #245 ---------------------------------------------------------------------------

CONVERSA = (RAIZ / "web" / "conversa.js").read_text(encoding="utf-8")


def test_frase_das_duas_ligacoes_fica_logo_abaixo_dos_botoes_de_ligar():
    corpo = _funcao("renderizarFonar")
    ligar, ambas, outros = corpo.index('href="tel:180"'), corpo.index('class="fonar-ambas"'), corpo.index('id="fonar-ir-locais"')
    assert ligar < ambas < outros


def test_linha_do_190_sem_o_texto_do_servidor_ainda_diz_que_as_ligacoes_sao_gratuitas():
    corpo = _funcao("mostrarLinha190")
    assert f'ambas.textContent = "{AMBAS}";' in corpo


def test_orientacao_do_resultado_nao_diz_gratuito_so_para_o_180():
    # O parágrafo fica logo acima dos botões e contradiria a frase das duas ligações.
    regras = json.loads((RAIZ / "regras" / "triagem_fonar.json").read_text(encoding="utf-8"))
    resultados = regras["resultados"].values() if isinstance(regras["resultados"], dict) else regras["resultados"]
    for resultado in resultados:
        assert "(gratuito, 24 horas)" not in resultado["orientacao"]


@pytest.mark.parametrize("chave", ["ofertaTriagem", "ofertaTriagemAjudando"])
def test_oferta_da_avaliacao_na_conversa_nao_diz_gratuito_so_para_o_180(chave):
    texto = re.search(chave + r':\s*"([^"]+)"', CONVERSA)[1]
    assert "190" in texto and "180" in texto
    assert "(gratuito, 24 horas)" not in texto and AMBAS in texto
