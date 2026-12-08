"""Grafo do orquestrador em LangGraph (s7-orquestrador-langgraph).

O LLM e o índice são simulados: nenhum teste chama um provedor nem carrega o modelo de embeddings.
Textos fictícios.
"""
import json

import pytest

from app import llm, orquestrador
from app.orquestrador import GRAFO_CLASSIFICACAO, Contexto, classificar


class LLMQueNaoPodeSerChamado:
    def responder(self, mensagens, **_opcoes):
        raise AssertionError("o LLM não pode ser chamado")


class LLMFalso:
    def __init__(self, saida):
        self.saida, self.chamadas = saida, 0

    def responder(self, mensagens, **_opcoes):
        self.chamadas += 1
        return self.saida


class LLMIndisponivelFalso:
    def responder(self, mensagens, **_opcoes):
        raise llm.LLMIndisponivel("fora do ar")


def _nos_percorridos(texto, cliente):
    """Nomes dos nós executados, na ordem, numa execução do subgrafo de classificação."""
    passos = GRAFO_CLASSIFICACAO.stream({"texto": texto}, context=Contexto(cliente=cliente), stream_mode="updates")
    return [no for passo in passos for no in passo]


# --- Subgrafo da classificação (tarefa 2.1) -------------------------------------------------------


def test_regra_decide_sem_chamar_o_llm():
    resultado = classificar("onde fica a delegacia da mulher?", LLMQueNaoPodeSerChamado())
    assert resultado.decidido_por == "regra"
    assert resultado.decisao.agente == "rede"


def test_regra_decide_e_o_grafo_termina_na_regra():
    assert _nos_percorridos("onde fica a delegacia da mulher?", LLMQueNaoPodeSerChamado()) == ["regra"]


def test_sem_regra_o_llm_decide_e_passa_pelas_travas():
    saida = json.dumps({"perguntas": [{"agente": "triagem", "tipo": None, "pergunta": "Eu corro perigo?"}]})
    cliente = LLMFalso(saida)
    texto = "estou com medo e não sei o que fazer, e também queria saber se corro perigo?"
    assert _nos_percorridos(texto, cliente) == ["regra", "llm", "travas"]
    resultado = classificar(texto, LLMFalso(saida))
    assert resultado.decidido_por == "llm"
    assert resultado.decisao.agente == "triagem"
    assert cliente.chamadas == 1


@pytest.mark.parametrize("cliente", [LLMFalso("isto não é JSON"), LLMIndisponivelFalso()], ids=["invalida", "fora_do_ar"])
def test_saida_invalida_ou_llm_fora_do_ar_vai_para_a_reserva(cliente):
    texto = "estou com medo e não sei o que fazer, e também queria saber o que a lei diz?"
    assert _nos_percorridos(texto, cliente) == ["regra", "llm", "reserva"]
    resultado = classificar(texto, cliente)
    assert resultado.decidido_por == "reserva"
    assert resultado.decisao.agente == "juridico"


def test_subgrafo_sem_checkpointer():
    assert GRAFO_CLASSIFICACAO.checkpointer is None
    assert GRAFO_CLASSIFICACAO.store is None


def test_nos_do_subgrafo():
    assert set(GRAFO_CLASSIFICACAO.get_graph().nodes) == {"__start__", "regra", "llm", "reserva", "travas", "__end__"}


def test_classificar_usa_o_subgrafo(monkeypatch):
    chamadas = []
    original = orquestrador.GRAFO_CLASSIFICACAO.invoke

    def espiao(*args, **kwargs):
        chamadas.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(orquestrador.GRAFO_CLASSIFICACAO, "invoke", espiao)
    classificar("onde fica a delegacia da mulher?", LLMQueNaoPodeSerChamado())
    assert len(chamadas) == 1
