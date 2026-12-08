"""Grafo do orquestrador em LangGraph (s7-orquestrador-langgraph).

O LLM e o índice são simulados: nenhum teste chama um provedor nem carrega o modelo de embeddings.
Textos fictícios.
"""
import json
import logging
import socket

import langsmith.run_trees
import langsmith.utils
import pytest
from langchain_core.tracers.langchain import wait_for_all_tracers

from app import llm, orquestrador
from app.orquestrador import (
    GRAFO_CLASSIFICACAO,
    GRAFO_ORQUESTRAR,
    Contexto,
    PedidoOrquestrar,
    classificar,
    orquestrar,
)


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


# --- Grafo principal (tarefa 2.3) -----------------------------------------------------------------

COM_RISCO = "ele está aqui em casa com uma faca, como peço medida protetiva?"
SAIDA_JURIDICO = json.dumps({"perguntas": [{"agente": "juridico", "tipo": None, "pergunta": "Como peço medida protetiva?"}]})


def _trecho(artigo):
    return {
        "id": f"lei-11340-2006:art{artigo}", "norma_id": "lei-11340-2006", "eixo": "juridico",
        "lei": "Lei 11.340/2006", "artigo": artigo, "citacao": f"Lei 11.340/2006, art. {artigo}", "capitulo": "",
        "texto": "Texto fictício.", "url": f"https://www.planalto.gov.br/exemplo.htm#art{artigo}",
        "data_acesso": "2026-11-03",
    }  # fmt: skip


class IndiceFalso:
    def __init__(self):
        self.chamadas = 0

    def buscar(self, pergunta, k=5, eixos=None):
        self.chamadas += 1
        return [(_trecho(a), 0.9) for a in ("19", "22")]


class LLMDoGrafo:
    """Classifica como jurídico e responde citando um artigo recuperado."""

    def __init__(self):
        self.chamadas = 0

    def responder(self, mensagens, **_opcoes):
        self.chamadas += 1
        if "só classifique" in mensagens[0]["content"]:
            return SAIDA_JURIDICO
        return "A medida protetiva pode ser pedida na delegacia (Lei 11.340/2006, art. 19)."


def _indice_que_nao_pode_ser_usado():
    raise AssertionError("o índice não pode ser usado")


def _nos_do_pedido(pedido, cliente, indice):
    contexto = Contexto(cliente=cliente, indice=indice)
    passos = GRAFO_ORQUESTRAR.stream({"pedido": pedido}, context=contexto, stream_mode="updates")
    return [no for passo in passos for no in passo]


def test_risco_sem_continuar_termina_sem_llm_e_sem_indice():
    pedido = PedidoOrquestrar(texto=COM_RISCO)
    assert _nos_do_pedido(pedido, LLMQueNaoPodeSerChamado(), _indice_que_nao_pode_ser_usado) == ["risco", "so_alerta"]
    corpo = orquestrar(pedido, indice=_indice_que_nao_pode_ser_usado, cliente=LLMQueNaoPodeSerChamado())
    assert corpo["risco_imediato"] is True and corpo["agente"] is None and corpo["resposta"] is None


def test_risco_com_continuar_passa_pela_classificacao_e_pelo_juridico():
    indice, cliente = IndiceFalso(), LLMDoGrafo()
    pedido = PedidoOrquestrar(texto=COM_RISCO, alerta_visto=True)
    assert _nos_do_pedido(pedido, cliente, lambda: indice) == ["risco", "classificacao", "juridico", "montar"]
    corpo = orquestrar(pedido, indice=lambda: IndiceFalso(), cliente=LLMDoGrafo())
    assert corpo["risco_imediato"] is True and corpo["alerta"]
    assert corpo["agente"] == "juridico" and corpo["resposta"]["citacoes"]


def test_risco_e_o_primeiro_no_e_vem_antes_de_qualquer_llm():
    grafo = GRAFO_ORQUESTRAR.get_graph()
    saindo_do_inicio = [a.target for a in grafo.edges if a.source == "__start__"]
    assert saindo_do_inicio == ["risco"]
    assert {a.target for a in grafo.edges if a.source == "risco"} == {"so_alerta", "classificacao"}
    assert [a.target for a in grafo.edges if a.source == "so_alerta"] == ["__end__"]


def test_grafo_principal_sem_checkpointer_nem_store():
    assert GRAFO_ORQUESTRAR.checkpointer is None
    assert GRAFO_ORQUESTRAR.store is None
    # Sem checkpointer não há estado guardado para consultar depois do pedido.
    with pytest.raises(ValueError):
        GRAFO_ORQUESTRAR.get_state({"configurable": {"thread_id": "qualquer"}})


def test_dois_pedidos_seguidos_nao_compartilham_estado():
    primeiro = orquestrar(PedidoOrquestrar(texto=COM_RISCO), indice=_indice_que_nao_pode_ser_usado,
                          cliente=LLMQueNaoPodeSerChamado())  # fmt: skip
    segundo = orquestrar(PedidoOrquestrar(texto="onde fica a delegacia da mulher?"),
                         indice=_indice_que_nao_pode_ser_usado, cliente=LLMQueNaoPodeSerChamado())  # fmt: skip
    assert primeiro["risco_imediato"] is True
    assert segundo["risco_imediato"] is False and segundo["alerta"] is None
    assert segundo["agente"] == "rede" and segundo["decidido_por"] == "regra"


VARIAVEIS_DE_RASTREAMENTO = (
    "LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2",
)  # fmt: skip


@pytest.mark.parametrize("variavel_definida", [False, True], ids=["variavel_ausente", "variavel_definida"])
def test_langsmith_nao_recebe_nada_mesmo_com_a_variavel_definida(monkeypatch, variavel_definida):
    # Revisão do PR #239: o rastreamento precisa ficar desligado pelo código, e não só pelo aviso no README.
    for variavel in VARIAVEIS_DE_RASTREAMENTO:
        monkeypatch.delenv(variavel, raising=False)
    if variavel_definida:
        monkeypatch.setenv("LANGSMITH_TRACING", "true")
        monkeypatch.setenv("LANGSMITH_API_KEY", "chave-ficticia")
        monkeypatch.setenv("LANGSMITH_ENDPOINT", "http://127.0.0.1:9")
    langsmith.utils.get_env_var.cache_clear()
    # Desligado para o processo inteiro (langsmith.configure no carregamento do orquestrador).
    assert not langsmith.utils.tracing_is_enabled()
    conexoes = []

    def registrar(*args, **kwargs):
        # O envio ao LangSmith roda em outra thread: registrar em vez de lançar, e conferir no fim.
        conexoes.append(args)
        raise OSError("conexão bloqueada no teste")

    monkeypatch.setattr(socket.socket, "connect", registrar)
    monkeypatch.setattr(socket, "create_connection", registrar)
    try:
        orquestrar(PedidoOrquestrar(texto=COM_RISCO, alerta_visto=True), indice=lambda: IndiceFalso(),
                   cliente=LLMDoGrafo())  # fmt: skip
        classificar("onde fica a delegacia da mulher?", LLMQueNaoPodeSerChamado())
        wait_for_all_tracers()
    finally:
        langsmith.utils.get_env_var.cache_clear()
    assert conexoes == []


def test_pedido_roteado_nao_abre_conexao_de_rede(monkeypatch):
    # Com o LLM e o índice simulados, nada no grafo pode abrir conexão (rastreamento, telemetria etc.).
    def recusar(*args, **kwargs):
        raise AssertionError(f"conexão de rede aberta durante o pedido: {args}")

    monkeypatch.setattr(socket.socket, "connect", recusar)
    monkeypatch.setattr(socket, "create_connection", recusar)
    corpo = orquestrar(PedidoOrquestrar(texto=COM_RISCO, alerta_visto=True), indice=lambda: IndiceFalso(),
                       cliente=LLMDoGrafo())  # fmt: skip
    assert corpo["agente"] == "juridico"


def test_log_do_roteamento_sem_o_texto(caplog):
    texto = "estou com medo e não sei o que fazer, e também queria saber o que a lei diz sobre isso?"
    with caplog.at_level(logging.DEBUG):
        orquestrar(PedidoOrquestrar(texto=texto), indice=lambda: IndiceFalso(), cliente=LLMDoGrafo())
    registro = "\n".join(r.getMessage() for r in caplog.records)
    assert "roteamento decidido_por=llm agente=juridico" in registro
    for pedaco in ("medo", "lei diz", "medida protetiva", "Como peço"):
        assert pedaco not in registro


# --- Diagrama gerado do código (tarefa 3.1) -------------------------------------------------------


def test_diagrama_versionado_esta_atualizado():
    from scripts.diagrama_orquestrador import ARQUIVO, gerar

    assert ARQUIVO.read_text(encoding="utf-8") == gerar(), (
        "docs/orquestrador.mmd está desatualizado: rode `uv run python -m scripts.diagrama_orquestrador`"
    )


def test_diagrama_mostra_o_risco_antes_de_qualquer_llm():
    from scripts.diagrama_orquestrador import ARQUIVO

    linhas = [linha.strip() for linha in ARQUIVO.read_text(encoding="utf-8").splitlines()]
    assert "__start__ --> risco;" in linhas
    assert "so_alerta --> __end__;" in linhas
    assert not any(linha.startswith("__start__") and "llm" in linha for linha in linhas)
