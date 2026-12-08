"""Medição da regra "explicar por que a lei se aplica" (#213). Sem LLM e sem rede."""
import pytest

from app import orquestrador
from app.rag import resposta
from scripts import medir_regra_213 as medicao


def test_as_duas_versoes_so_diferem_pela_regra():
    versoes = medicao.instrucoes()
    assert versoes["sem_regra"] == orquestrador.INSTRUCOES_JURIDICO_CONVERSA
    assert versoes["com_regra"] == resposta.INSTRUCOES + medicao.REGRA + orquestrador.LIMITE_TAMANHO
    assert versoes["com_regra"].replace(medicao.REGRA, "") == versoes["sem_regra"]


@pytest.mark.parametrize(
    "citacao, aceitas, esperado",
    [
        ("Lei 11.340/2006, art. 7º", ["Lei 11.340/2006, art. 7º, II"], True),
        ("Lei 11.340/2006, art. 7º, IV", ["Lei 11.340/2006, art. 7º"], True),
        ("Código Penal, art. 163", ["Código Penal, art. 163"], True),
        ("Lei 11.340/2006, art. 5º", ["Lei 11.340/2006, art. 7º"], False),
        # "art. 1" não pode casar com "art. 12".
        ("Lei 11.340/2006, art. 1º", ["Lei 11.340/2006, art. 12"], False),
    ],
)
def test_citacao_aceita(citacao, aceitas, esperado):
    assert medicao.citacao_aceita(citacao, aceitas) is esperado


def _resposta(recusada=False, citacoes=(), fora=(), inventado=None):
    return {"recusada": recusada, "resposta": "", "citacoes": list(citacoes), "fora_das_aceitas": list(fora),
            "detalhe_inventado": inventado}


def test_resumo_conta_recusas_citacoes_e_detalhes():
    linhas = [
        {"sem_regra": _resposta(recusada=True, inventado=False),
         "com_regra": _resposta(citacoes=["a", "b"], fora=["b"], inventado=True)},
        {"sem_regra": _resposta(citacoes=["a"], inventado=False),
         "com_regra": _resposta(citacoes=["a"], inventado=False)},
    ]
    resumo = medicao.resumir(linhas)
    assert resumo["sem_regra"] == {"perguntas": 2, "recusas": 1, "citacoes": 1, "citacoes_fora_das_aceitas": 0,
                                   "detalhes_inventados": 0}
    assert resumo["com_regra"] == {"perguntas": 2, "recusas": 0, "citacoes": 3, "citacoes_fora_das_aceitas": 1,
                                   "detalhes_inventados": 1}


def test_detalhes_inventados_ficam_em_aberto_ate_a_leitura():
    linhas = [{"sem_regra": _resposta(), "com_regra": _resposta(inventado=True)}]
    assert medicao.resumir(linhas)["sem_regra"]["detalhes_inventados"] is None


def test_sem_a_chave_do_deepseek_nada_e_enviado(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")  # a chave do Ollama não serve
    with pytest.raises(SystemExit, match="DEEPSEEK_API_KEY"):
        medicao.medir()
