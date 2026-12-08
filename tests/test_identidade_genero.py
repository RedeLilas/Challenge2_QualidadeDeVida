"""Mulheres trans e identidade de gênero no jurídico (#214; s7-validacao-final, decisão 6 e tarefa 4.2).

A equipe decidiu encaminhar sem afirmar: a base tem só normas, e a proteção vem de jurisprudência do STJ.
A pergunta fictícia da issue recebia a afirmação falsa de que o art. 1º fala em "identidade de gênero".
O índice e o LLM são simulados; perguntas fictícias, nunca relatos reais.
"""
import pytest
from fastapi.testclient import TestClient

from app import main, orquestrador
from app.main import app
from app.rag import resposta
from app.rag.resposta import ENCAMINHAMENTO_IDENTIDADE_GENERO, RECUSA_BENEFICIOS
from tests.test_juridico import IndiceFalso, LLMFalso

# A pergunta de desenvolvimento da #214, com o texto da issue.
PERGUNTA_214 = "Uma mulher trans é protegida pela Lei Maria da Penha?"

PERGUNTAS_DO_TEMA = [
    PERGUNTA_214,
    "sou mulher trans e meu companheiro me bate, a lei maria da penha vale pra mim?",
    "A Lei Maria da Penha fala de identidade de gênero?",
    "A LEI MARIA DA PENHA PROTEGE TRAVESTI?",
    "minha amiga é transexual e o namorado ameaça ela, o que ela pode fazer?",
    "pessoa transgênero pode pedir medida protetiva?",
]

# Palavras que começam com "trans" e não são do tema seguem o fluxo normal.
PERGUNTAS_FORA = [
    "ele me deixou sem dinheiro para o transporte, isso é violência?",
    "posso pedir a transferência da matrícula dos meus filhos?",
    "o processo pode ser transmitido para outra cidade?",
    "ele me ameaçou no trânsito, isso é crime?",
]

RESPOSTA_LLM = "Resposta fictícia (Lei 11.340/2006, art. 7º)."


@pytest.mark.parametrize("pergunta", PERGUNTAS_DO_TEMA)
@pytest.mark.parametrize(
    "instrucoes",
    [resposta.INSTRUCOES, orquestrador.INSTRUCOES_JURIDICO_CONVERSA, orquestrador.INSTRUCOES_AJUDANDO],
    ids=["juridico", "conversa", "ajudando"],
)
def test_pergunta_do_tema_e_encaminhada_sem_indice_nem_llm(pergunta, instrucoes):
    indice, llm = IndiceFalso(), LLMFalso(RESPOSTA_LLM)
    r = resposta.responder(pergunta, indice, llm, instrucoes=instrucoes)
    assert r == {"resposta": ENCAMINHAMENTO_IDENTIDADE_GENERO, "citacoes": [], "recusada": True}
    assert indice.chamadas == [] and llm.recebido is None


@pytest.mark.parametrize("pergunta", PERGUNTAS_FORA)
def test_palavra_parecida_segue_o_fluxo_normal(pergunta):
    llm = LLMFalso(RESPOSTA_LLM)
    r = resposta.responder(pergunta, IndiceFalso(), llm)
    assert r["recusada"] is False and r["resposta"] == RESPOSTA_LLM
    assert llm.recebido is not None


def test_encaminhamento_nao_atribui_a_lei_o_que_ela_nao_diz():
    texto = ENCAMINHAMENTO_IDENTIDADE_GENERO
    # Não cita artigo (o erro da #214 era atribuir "identidade de gênero" ao art. 1º) e não confunde
    # identidade de gênero com orientação sexual (o que uma resposta do DeepSeek fez em 08/12).
    assert resposta.extrair_referencias(texto, resposta.LEIS_JURIDICAS) == []
    assert "art." not in texto and "orientação sexual" not in texto
    assert "não fala de mulheres trans nem de identidade de gênero" in texto
    # Revisão do PR #240: não pode soar como "a lei não vale para mim", e serve também para quem está
    # ajudando outra pessoa, então não fala com "você".
    assert "não quer dizer que a mulher trans fique sem proteção" in texto
    assert "não consigo" not in texto
    assert "você" not in texto.lower()
    for contato in ("180", "Defensoria Pública do DF", "190"):
        assert contato in texto


def test_rota_juridico_encaminha(monkeypatch):
    indice, llm = IndiceFalso(), LLMFalso(RESPOSTA_LLM)
    monkeypatch.setattr(main, "indice_juridico", lambda: indice)
    monkeypatch.setattr(main, "cliente_llm", lambda: llm)
    corpo = TestClient(app).post("/juridico", json={"pergunta": PERGUNTA_214}).json()
    assert corpo == {"resposta": ENCAMINHAMENTO_IDENTIDADE_GENERO, "citacoes": [], "recusada": True}
    assert llm.recebido is None


def test_explicacao_de_beneficio_nao_e_afetada():
    # O encaminhamento é só do eixo jurídico: a explicação de benefícios segue com o próprio fluxo.
    llm = LLMFalso("Resposta fictícia (Lei 14.601/2023, art. 5º).")
    r = resposta.explicar_beneficio("mulher trans pode receber o bolsa família?", IndiceFalso(), llm)
    assert r["resposta"] != ENCAMINHAMENTO_IDENTIDADE_GENERO
    assert llm.recebido is not None
    assert r["resposta"] in (RECUSA_BENEFICIOS, "Resposta fictícia (Lei 14.601/2023, art. 5º).")
