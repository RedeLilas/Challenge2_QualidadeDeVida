"""Medição do tempo de exibição (s6-producao, tarefa 2.2): a regra dos 0,3 s e o bloco no resultado.

A parte do navegador (Playwright contra a URL publicada) não roda aqui: só o cálculo e a gravação.
"""
from datetime import datetime, timedelta, timezone

import pytest

from scripts import medir_exibicao

DATA = datetime(2026, 12, 1, 15, 0, tzinfo=timezone(timedelta(hours=-3)))


def medida(exibicao, http, classe="assistente"):
    return {"id": "lat-x", "classe": classe, "exibicao_s": exibicao, "http_s": http}


def test_diferenca_media_e_regra_dos_300_ms():
    resumo = medir_exibicao.resumir([medida(5.4, 5.0), medida(3.5, 3.0), medida(2.0, 1.4)])
    assert resumo["diferenca_media_s"] == 0.5
    assert resumo["diferenca_maxima_s"] == 0.6
    assert resumo["soma_ao_p95"] is True


def test_diferenca_pequena_nao_soma():
    resumo = medir_exibicao.resumir([medida(5.1, 5.0), medida(3.2, 3.0)])
    assert resumo["diferenca_media_s"] == 0.15
    assert resumo["soma_ao_p95"] is False


def test_erro_e_resposta_sem_http_ficam_fora():
    resumo = medir_exibicao.resumir([medida(5.4, 5.0), medida(1.0, 0.2, "erro"), medida(2.0, None)])
    assert resumo["perguntas"] == 3 and resumo["validas"] == 1


def test_sem_resposta_valida_falha():
    with pytest.raises(ValueError):
        medir_exibicao.resumir([medida(1.0, 0.2, "erro")])


def resultado(p95, meta_atingida=True):
    return {"p95_s": p95, "meta_p95_s": 10.0, "meta_atingida": meta_atingida}


def test_soma_a_diferenca_ao_p95_e_reavalia_a_meta():
    resumo = medir_exibicao.resumir([medida(10.0, 9.5)])
    bloco = medir_exibicao.aplicar_ao_resultado(resultado(9.8), resumo, DATA)["exibicao"]
    assert bloco["p95_com_exibicao_s"] == 10.3
    assert bloco["meta_atingida_com_exibicao"] is False
    assert bloco["data"] == "2026-12-01T15:00:00-03:00"


def test_diferenca_pequena_nao_mexe_no_p95():
    resumo = medir_exibicao.resumir([medida(5.1, 5.0)])
    atualizado = medir_exibicao.aplicar_ao_resultado(resultado(8.0), resumo, DATA)
    assert atualizado["p95_s"] == 8.0
    assert "p95_com_exibicao_s" not in atualizado["exibicao"]


def test_resultado_que_ja_tem_exibicao_nao_e_medido_de_novo(tmp_path, capsys):
    (tmp_path / "resultado.json").write_text('{"exibicao": {}}', encoding="utf-8")
    assert medir_exibicao.main(["--rodada", str(tmp_path)]) == 1
    assert "já tem" in capsys.readouterr().err
