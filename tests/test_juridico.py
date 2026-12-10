"""Rota de pergunta jurídica e verificação de citação (s2-rag-juridico, tarefas 2.1 e 2.2).

O índice e o LLM são simulados: os testes não carregam o modelo de embeddings nem chamam o Ollama.
"""
import logging

import pytest
from fastapi.testclient import TestClient

from app import llm, main
from app.main import app
from app.rag.resposta import LIMITE_SIMILARIDADE, RECUSA, em_portugues, extrair_referencias

# Pergunta fictícia: nunca usar relatos reais em testes.
PERGUNTA = "Pergunta fictícia: ele quebrou meu celular, isso é violência?"


def trecho(lei, artigo, texto="Texto fictício do dispositivo.", norma_id="lei-11340-2006"):
    sufixo = "º" if artigo.isdigit() and int(artigo) < 10 else ""
    return {
        "id": f"{norma_id}:art{artigo}",
        "norma_id": norma_id,
        "eixo": "juridico",
        "lei": lei,
        "artigo": artigo,
        "citacao": f"{lei}, art. {artigo}{sufixo}",
        "capitulo": "",
        "texto": texto,
        "url": f"https://www.planalto.gov.br/exemplo.htm#art{artigo}",
        "data_acesso": "2026-11-03",
    }


RECUPERADOS = [
    trecho("Lei 11.340/2006", "7", "Art. 7º São formas de violência ... IV - a violência patrimonial ..."),
    trecho("Lei 11.340/2006", "5"),
    trecho("Lei 11.340/2006", "22"),
    trecho("Código Penal", "147", norma_id="decreto-lei-2848-1940"),
    trecho("Lei 11.340/2006", "24-A"),
]


class IndiceFalso:
    def __init__(self, trechos=RECUPERADOS):
        self.trechos, self.chamadas = trechos, []

    def buscar(self, pergunta, k=5, eixos=None):
        self.chamadas.append({"pergunta": pergunta, "k": k, "eixos": eixos})
        return [(t, 0.9 - i * 0.01) for i, t in enumerate(self.trechos[:k])]


class LLMFalso:
    def __init__(self, resposta="", erro=None):
        self.resposta, self.erro, self.recebido = resposta, erro, None

    def responder(self, mensagens):
        self.recebido = mensagens
        if self.erro:
            raise self.erro
        return self.resposta


@pytest.fixture
def cliente():
    originais = main.cliente_llm, main.indice_juridico
    yield TestClient(app)
    main.cliente_llm, main.indice_juridico = originais


def usar(resposta_llm="", erro=None, indice=None):
    falso_llm, falso_indice = LLMFalso(resposta_llm, erro), indice or IndiceFalso()
    main.cliente_llm = lambda: falso_llm
    main.indice_juridico = lambda: falso_indice
    return falso_llm, falso_indice


# --- 2.1: rota de pergunta jurídica -------------------------------------------------------


def test_responde_com_resposta_e_citacoes(cliente):
    usar("Quebrar suas coisas pode ser violência patrimonial (Lei 11.340/2006, art. 7º, IV).")
    resposta = cliente.post("/juridico", json={"pergunta": PERGUNTA})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["recusada"] is False
    assert "violência patrimonial" in corpo["resposta"]
    assert corpo["citacoes"] == [
        {
            "lei": "Lei 11.340/2006",
            "artigo": "7",
            "citacao": "Lei 11.340/2006, art. 7º",
            "url": "https://www.planalto.gov.br/exemplo.htm#art7",
            "data_acesso": "2026-11-03",
            "trecho": "Art. 7º São formas de violência ... IV - a violência patrimonial ...",  # começo do artigo (#197)
        }
    ]
    assert resposta.headers["cache-control"] == "no-store"


def test_busca_8_trechos_so_no_eixo_juridico(cliente):
    _, indice = usar("Resposta (Lei 11.340/2006, art. 7º).")
    cliente.post("/juridico", json={"pergunta": PERGUNTA})
    assert indice.chamadas == [{"pergunta": PERGUNTA, "k": 8, "eixos": {"juridico"}}]


def test_prompt_leva_os_trechos_recuperados_e_a_pergunta(cliente):
    falso, _ = usar("Resposta (Lei 11.340/2006, art. 7º).")
    cliente.post("/juridico", json={"pergunta": PERGUNTA})

    sistema, usuaria = falso.recebido
    assert sistema["role"] == "system" and usuaria["role"] == "user"
    assert "(Lei 11.340/2006, art. 7º)" in sistema["content"]  # formato de citação pedido
    assert PERGUNTA in usuaria["content"]
    for t in RECUPERADOS:
        assert t["texto"] in usuaria["content"]
    assert "[Código Penal, art. 147]" in usuaria["content"]


def test_varias_citacoes_validas_sem_repetir(cliente):
    usar(
        "Pode ser violência (Lei 11.340/2006, art. 7º). O juiz pode afastá-lo (Lei 11.340/2006, art. 22, III). "
        "Ameaça é crime (Código Penal, art. 147). De novo: art. 7º da Lei Maria da Penha."
    )
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo["recusada"] is False
    assert [(c["lei"], c["artigo"]) for c in corpo["citacoes"]] == [
        ("Lei 11.340/2006", "7"),
        ("Lei 11.340/2006", "22"),
        ("Código Penal", "147"),
    ]


def test_llm_indisponivel_indica_o_180(cliente):
    usar(erro=llm.LLMIndisponivel("APITimeoutError"))
    resposta = cliente.post("/juridico", json={"pergunta": PERGUNTA})
    assert resposta.status_code == 503
    assert "180" in resposta.json()["erro"]


@pytest.mark.parametrize("corpo", [{"pergunta": ""}, {"pergunta": "x" * 2001}, {}])
def test_pergunta_invalida(cliente, corpo):
    usar("Resposta (Lei 11.340/2006, art. 7º).")
    assert cliente.post("/juridico", json=corpo).status_code == 422


def test_pergunta_nao_vai_para_o_log(cliente, caplog):
    usar("Resposta (Lei 11.340/2006, art. 7º).")
    with caplog.at_level(logging.DEBUG):
        cliente.post("/juridico", json={"pergunta": PERGUNTA})
    log = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "httpcore")))
    assert "POST /juridico 200" in log
    assert "celular" not in log


# --- 2.2: verificação de citação ----------------------------------------------------------


@pytest.mark.parametrize(
    "resposta_llm",
    [
        # Artigo que não está entre os recuperados (o 7º, o 5º, o 22, o 24-A e o 147 do CP estão).
        "Ele pode ser preso na hora (Lei 11.340/2006, art. 20).",
        # Artigo recuperado, mas atribuído à lei errada.
        "Isso é crime (Código Penal, art. 7º).",
        # Lei fora da base.
        "A Constituição garante isso (Constituição Federal, art. 226).",
        # Uma citação certa e outra inventada: descarta a resposta inteira.
        "É violência (Lei 11.340/2006, art. 7º) e cabe prisão (Lei 11.340/2006, art. 20).",
        # Lista de artigos com um que não foi recuperado.
        "Veja os arts. 22 e 23 da Lei Maria da Penha.",
        # Sem nenhuma citação: a spec exige citação em toda resposta jurídica.
        "Sim, isso é violência e você pode pedir ajuda.",
    ],
    ids=["artigo-nao-recuperado", "lei-errada", "lei-fora-da-base", "uma-inventada", "lista", "sem-citacao"],
)
def test_resposta_com_citacao_nao_sustentada_e_descartada(cliente, resposta_llm):
    usar(resposta_llm)
    resposta = cliente.post("/juridico", json={"pergunta": PERGUNTA})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo == {"resposta": RECUSA, "citacoes": [], "recusada": True}
    # Nada do texto descartado chega à usuária.
    assert resposta_llm not in resposta.text
    assert "180" in RECUSA and "Defensoria Pública do DF" in RECUSA


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("(Lei 11.340/2006, art. 7º, IV)", [("Lei 11.340/2006", "7")]),
        ("segundo o artigo 5 da Lei Maria da Penha", [("Lei 11.340/2006", "5")]),
        ("o Art. 24-a da Lei nº 11.340", [("Lei 11.340/2006", "24-A")]),
        ("art. 129, § 9º, do Código Penal", [("Código Penal", "129")]),
        ("(Lei 14.149/2021, art. 2°)", [("Lei 14.149/2021", "2")]),
        ("arts. 18, 19 e 22 da Lei 11.340/2006", [("Lei 11.340/2006", "18"), ("Lei 11.340/2006", "19"), ("Lei 11.340/2006", "22")]),
        ("como diz o art. 7º", [(None, "7")]),
        ("sem nenhuma referência", []),
    ],
)
def test_extrai_referencias(texto, esperado):
    assert extrair_referencias(texto, ["Lei 11.340/2006", "Lei 14.149/2021", "Código Penal"]) == esperado


# --- Artigos com separador de milhar ("art. 1.584") ---------------------------------------


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("(Código Civil, art. 1.584, § 2º)", [("Código Civil", "1.584")]),
        ("o art. 1584 do Código Civil", [("Código Civil", "1584")]),
        ("arts. 1.583 e 1.584 do Código Civil", [("Código Civil", "1.583"), ("Código Civil", "1.584")]),
        ("(Lei 11.340/2006, art. 7º.)", [("Lei 11.340/2006", "7")]),
    ],
)
def test_extrai_artigo_com_separador_de_milhar(texto, esperado):
    assert extrair_referencias(texto, ["Lei 11.340/2006", "Código Civil"]) == esperado


GUARDA = [
    trecho("Código Civil", "1.584", norma_id="lei-10406-2002"),
    trecho("Código Civil", "1.583", norma_id="lei-10406-2002"),
    trecho("Lei 11.340/2006", "7"),
]


@pytest.mark.parametrize(
    "resposta_llm",
    [
        "O juiz decide a guarda considerando a violência (Código Civil, art. 1.584, § 2º).",
        "O juiz decide a guarda considerando a violência (Código Civil, art. 1584).",
    ],
    ids=["com-ponto", "sem-ponto"],
)
def test_citacao_com_separador_de_milhar_e_aceita(cliente, resposta_llm):
    usar(resposta_llm, indice=IndiceFalso(GUARDA))
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo["recusada"] is False
    assert [(c["lei"], c["artigo"], c["citacao"]) for c in corpo["citacoes"]] == [
        ("Código Civil", "1.584", "Código Civil, art. 1.584")
    ]


def test_lista_de_artigos_com_separador_de_milhar_e_aceita(cliente):
    usar("A guarda segue os arts. 1.583 e 1.584 do Código Civil.", indice=IndiceFalso(GUARDA))
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert [c["artigo"] for c in corpo["citacoes"]] == ["1.583", "1.584"]


CPC_699A = trecho("Código de Processo Civil", "699-A", norma_id="lei-13105-2015")


@pytest.mark.parametrize(
    "resposta_llm",
    [
        "O juiz deve perguntar sobre violência antes de decidir a guarda (CPC, art. 699-A, "
        "incluído pela Lei 14.713/2023).",
        # A Lei 14.713/2023 alterou o CC e o CPC: sozinha, a menção vale para os dois.
        "O art. 699-A, incluído pela Lei 14.713/2023, manda o juiz perguntar sobre violência.",
    ],
    ids=["cpc-e-lei-14713", "so-lei-14713"],
)
def test_mencao_a_lei_14713_nao_recusa_resposta_correta(cliente, resposta_llm):
    usar(resposta_llm, indice=IndiceFalso([CPC_699A, *GUARDA]))
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo["recusada"] is False
    assert [(c["lei"], c["artigo"]) for c in corpo["citacoes"]] == [("Código de Processo Civil", "699-A")]


@pytest.mark.parametrize(
    "resposta_llm",
    ["Isso é violência (Código Civil, art. 7º).", "Isso é violência (CPC, art. 7º)."],
    ids=["codigo-civil", "cpc"],
)
def test_artigo_atribuido_a_codigo_nao_recuperado_e_recusado(cliente, resposta_llm):
    # O art. 7º recuperado é da Lei Maria da Penha, não do Código Civil nem do CPC.
    usar(resposta_llm)
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo == {"resposta": RECUSA, "citacoes": [], "recusada": True}


def test_artigo_com_separador_nao_e_confundido_com_o_art_1(cliente):
    # Só o art. 1 de outra norma foi recuperado: a citação do art. 1.584 não está sustentada.
    usar(
        "O juiz decide a guarda considerando a violência (Código Civil, art. 1.584).",
        indice=IndiceFalso([trecho("Lei 11.340/2006", "1"), trecho("Lei 11.340/2006", "7")]),
    )
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo == {"resposta": RECUSA, "citacoes": [], "recusada": True}


# --- Idioma: só respostas em português são exibidas --------------------------------------

PORTUGUES = (
    "Sim, o juiz pode proibir que ele se aproxime de você (Lei 11.340/2006, art. 22, III, a). "
    "Essa medida protetiva serve para a sua segurança e é decidida pelo juiz."
)


@pytest.mark.parametrize(
    "texto",
    [
        # Caso real do qwen2.5:7b-instruct em 05/11 (art. 12-C), com a citação correta.
        "Sim,可以根据第12-C条，警察可以立即将施暴者从家中带走。(Lei 11.340/2006, art. 7º)",
        "Yes, the judge can order him to stay away from you and the police can remove him from the home "
        "right away if you are in danger (Lei 11.340/2006, art. 7º).",
        "Sí, el juez puede prohibir que el agresor se acerque a usted y la policía puede sacarlo de la casa "
        "si usted está en peligro (Lei 11.340/2006, art. 7º).",
        "Да, судья может запретить ему приближаться (Lei 11.340/2006, art. 7º).",
    ],
    ids=["chines", "ingles", "espanhol", "cirilico"],
)
def test_resposta_fora_do_portugues_e_recusada(cliente, texto):
    usar(texto)
    corpo = cliente.post("/juridico", json={"pergunta": PERGUNTA}).json()
    assert corpo == {"resposta": RECUSA, "citacoes": [], "recusada": True}


@pytest.mark.parametrize(
    "texto",
    [
        PORTUGUES,
        "Pode ser violência patrimonial (Lei 11.340/2006, art. 7º, IV).",  # curta
        "Ameaçar é crime (Código Penal, art. 147). Procure ajuda: ligue 180.",
        "A Lei 11.340/2006, no § 9º do art. 129 do Código Penal, prevê pena maior — veja o 1º e o 2º passo.",
    ],
)
def test_portugues_e_aceito(texto):
    assert em_portugues(texto)


# --- 2.3: limite de recusa (com índice simulado; a calibração real está em test_indice.py) ---


def test_similaridade_baixa_recusa_sem_chamar_o_llm(cliente):
    class IndiceDistante(IndiceFalso):
        def buscar(self, pergunta, k=5, eixos=None):
            return [(t, LIMITE_SIMILARIDADE - 0.01) for t in self.trechos[:k]]

    falso_llm, _ = usar("Resposta (Lei 11.340/2006, art. 7º).", indice=IndiceDistante())
    corpo = cliente.post("/juridico", json={"pergunta": "Pergunta fictícia fora do tema"}).json()
    assert corpo == {"resposta": RECUSA, "citacoes": [], "recusada": True}
    assert falso_llm.recebido is None


def test_trecho_da_citacao_e_curto_e_nao_corta_palavra():
    from app.rag.resposta import TAMANHO_TRECHO, trecho_curto

    longo = "palavra " * 200
    curto = trecho_curto(longo)
    assert len(curto) <= TAMANHO_TRECHO + 1 and curto.endswith("…")
    assert curto[:-1].split()[-1] == "palavra"
    assert trecho_curto("Art. 7º  São formas\nde violência.") == "Art. 7º São formas de violência."


def _trecho_do(artigo, inciso=None, paragrafo=None, texto=""):
    t = trecho("Lei 11.340/2006", artigo, texto=texto)
    t.update({"inciso": inciso, "paragrafo": paragrafo})
    return t


@pytest.mark.parametrize(
    "resposta, esperado",
    [
        # Caso da revisão do PR #212: os incisos II e IV recuperados, nessa ordem.
        ("A violência patrimonial está no art. 7º, IV, da Lei 11.340/2006.", "IV - a violência patrimonial"),
        ("Isso é violência patrimonial (Lei 11.340/2006, art. 7º, inciso IV).", "IV - a violência patrimonial"),
        ("Humilhar é violência psicológica (Lei 11.340/2006, art. 7º, II).", "II - a violência psicológica"),
        # Sem inciso citado, fica o primeiro trecho recuperado do artigo.
        ("Isso é violência (Lei 11.340/2006, art. 7º).", "II - a violência psicológica"),
    ],
)
def test_trecho_mostrado_e_o_do_inciso_citado(resposta, esperado):
    from app.rag.resposta import verificar_citacoes

    recuperados = [
        _trecho_do("7", inciso="II", texto="Art. 7º São formas: II - a violência psicológica"),
        _trecho_do("7", inciso="IV", texto="Art. 7º São formas: IV - a violência patrimonial"),
    ]
    citacoes = verificar_citacoes(resposta, recuperados)
    assert len(citacoes) == 1 and esperado in citacoes[0]["trecho"]


def test_trecho_mostrado_e_o_do_paragrafo_citado():
    from app.rag.resposta import verificar_citacoes

    recuperados = [
        _trecho_do("22", paragrafo="§ 1º", texto="Art. 22. § 1º As medidas não impedem outras"),
        _trecho_do("22", paragrafo="§ 3º", texto="Art. 22. § 3º O juiz pode requisitar a força policial"),
    ]
    citacoes = verificar_citacoes("O juiz pode pedir ajuda da polícia (Lei 11.340/2006, art. 22, § 3º).", recuperados)
    assert "§ 3º O juiz" in citacoes[0]["trecho"]
