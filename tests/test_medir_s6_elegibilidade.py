"""Medição da elegibilidade pela conversão do formulário (s6-ajustes-perfil, tarefa 3.4)."""
import json
from pathlib import Path

import pytest
import quickjs
import yaml

from scripts import medir_s6_elegibilidade as medicao

RAIZ = Path(__file__).resolve().parents[1]
CONJUNTO = yaml.safe_load(medicao.CONJUNTO.read_text(encoding="utf-8"))


def _opcoes_do_formulario() -> dict:
    js = quickjs.Context()
    js.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    etapas = json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL)"))
    return {etapa["campo"]: etapa.get("opcoes", []) for etapa in etapas}


def test_acuracia_pelo_formulario_atinge_a_meta():
    resultado = medicao.medir(CONJUNTO)
    assert resultado["perfis"] == 20 and resultado["pares"] == 80
    assert resultado["acuracia"] >= medicao.META, resultado["divergencias"]


def test_rotulos_usados_existem_no_formulario():
    # Se um rótulo mudar em web/dados.js, a medição precisa mudar junto.
    opcoes = _opcoes_do_formulario()
    for caso in CONJUNTO["casos"]:
        respostas = medicao.respostas_do_formulario(caso["perfil"])
        for campo in ("ra", "moradia", "deficiencia", "boletim_ocorrencia",
                      "acompanhamento_psicossocial", "medida_protetiva"):
            assert respostas[campo] in opcoes[campo], (caso["id"], campo, respostas[campo])


def test_renda_idade_e_pessoas_ficam_numericas():
    perfil = {"renda_total": 405.25, "idade": 65, "numero_pessoas": 2, "cadunico": True}
    respostas = medicao.respostas_do_formulario(perfil)
    assert respostas["renda"] == 405.25 and respostas["idade"] == 65 and respostas["pessoas_casa"] == 2
    assert medicao.respostas_do_formulario({})["renda"] == medicao.NAO_INFORMADO


@pytest.mark.parametrize("quebra", [
    # A conversão ignora o boletim de ocorrência.
    "var _orig = Perfil.paraAvaliacaoBeneficios;"
    "Perfil.paraAvaliacaoBeneficios = function (d) { var r = _orig(d); r.boletim_ocorrencia = 'prefiro_nao_informar'; return r; };",
    # A conversão perde a necessidade de moradia.
    "var _orig = Perfil.paraAvaliacaoBeneficios;"
    "Perfil.paraAvaliacaoBeneficios = function (d) { var r = _orig(d); r.necessidade_moradia = 'prefiro_nao_informar'; return r; };",
], ids=["sem_boletim", "sem_moradia"])
def test_conversao_quebrada_derruba_a_medicao(quebra):
    normal = medicao.medir(CONJUNTO)["acertos"]
    quebrada = medicao.medir(CONJUNTO, quebrar=quebra)
    assert quebrada["acertos"] < normal and quebrada["divergencias"]


def test_rotulo_que_a_conversao_nao_conhece_derruba_a_medicao(monkeypatch):
    # Como se o texto da opção mudasse no formulário sem mudar em web/perfil.js.
    monkeypatch.setitem(medicao.MORADIA, True, "Tenho que sair de casa com urgência")
    assert medicao.medir(CONJUNTO)["acertos"] < 80
