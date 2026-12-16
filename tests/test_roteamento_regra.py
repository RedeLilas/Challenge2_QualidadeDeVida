"""Etapa de regra do orquestrador e campos do texto (s4-orquestrador-agentes, tarefas 2.1 e 2.2)."""
import json
import typing
from pathlib import Path

import pytest
import quickjs

from app.orquestrador import (
    ARQUIVO_ROTEAMENTO,
    RAS_DO_SITE,
    Agente,
    Beneficio,
    campos_do_texto,
    por_regra,
    varias_perguntas,
)

RAIZ = Path(__file__).resolve().parents[1]
ROTEAMENTO = json.loads(ARQUIVO_ROTEAMENTO.read_text(encoding="utf-8"))
EXEMPLOS = json.loads((Path(__file__).parent / "orquestrar_exemplos.json").read_text(encoding="utf-8"))["exemplos"]


# --- 2.1: regra de roteamento -------------------------------------------------------------------


def test_arquivo_de_regras_cobre_os_agentes_e_os_campos():
    # fora_do_tema não tem palavras: só o LLM escolhe esse agente.
    assert set(ROTEAMENTO["agentes"]) == set(typing.get_args(Agente)) - {"fora_do_tema"}
    assert set(ROTEAMENTO["beneficios"]) == set(typing.get_args(Beneficio))
    assert tuple(ROTEAMENTO["ras"]) == RAS_DO_SITE


@pytest.mark.parametrize(
    "texto, agente, tipo",
    [
        ("onde fica a delegacia da mulher?", "rede", None),
        ("como peço medida protetiva?", "juridico", None),
        ("isso que ele faz é crime?", "juridico", None),
        ("será que eu corro perigo?", "triagem", None),
        ("Tenho direito ao Bolsa Família?", "beneficios", "direito"),
        ("como funciona o cartão gás?", "beneficios", "explicacao"),
        ("como peço medida protetiva??", "juridico", None),
    ],
)
def test_regra_decide_com_um_agente(texto, agente, tipo):
    decisao = por_regra(texto)
    assert decisao is not None
    assert (decisao.agente, decisao.tipo) == (agente, tipo)


@pytest.mark.parametrize(
    "texto",
    [
        "onde fica a delegacia pra pedir medida protetiva?",
        "tenho direito ao bolsa família se eu pedir o divórcio?",
    ],
)
def test_regra_nao_decide_com_dois_agentes(texto):
    assert por_regra(texto) is None


@pytest.mark.parametrize(
    "texto",
    [
        "o que é medida protetiva? quanto tempo ela dura?",
        "como peço medida protetiva, e também quanto tempo ela dura",
        "como peço medida protetiva. outra coisa: ela vale em outro estado",
        "como peço medida protetiva, além disso ela vale em outro estado",
        "o que é medida protetiva e onde eu peço ela?",
    ],
)
def test_regra_nao_decide_com_varias_perguntas(texto):
    # Todos casam só o jurídico: quem impede a regra é a marca de várias perguntas.
    assert varias_perguntas(texto)
    assert por_regra(texto) is None


@pytest.mark.parametrize(
    "texto, agente, tipo",
    [
        ("como funciona o aluguel da maria da penha?", "juridico", None),
        ("o que é o auxílio-aluguel?", "juridico", None),
        ("o juiz pode me dar o aluguel do juiz?", "juridico", None),
        ("tenho direito ao auxílio-aluguel?", "beneficios", "direito"),
        ("posso receber o aluguel da lei maria da penha?", "beneficios", "direito"),
    ],
)
def test_par_do_auxilio_aluguel(texto, agente, tipo):
    decisao = por_regra(texto)
    assert (decisao.agente, decisao.tipo) == (agente, tipo)
    assert decisao.campos.beneficio == "auxilio_aluguel"


@pytest.mark.parametrize(
    "texto, tipo",
    [
        ("como funciona o aluguel social do DF?", "explicacao"),
        ("tenho direito ao auxílio aluguel social?", "direito"),
    ],
)
def test_aluguel_social_vai_para_beneficios(texto, tipo):
    decisao = por_regra(texto)
    assert (decisao.agente, decisao.tipo) == ("beneficios", tipo)
    assert decisao.campos.beneficio == "aluguel_social_df"


def test_sem_palavra_de_agente_o_llm_escolhe():
    assert por_regra("qual a previsão do tempo amanhã?") is None


@pytest.mark.parametrize(
    "exemplo",
    [e for e in EXEMPLOS if e["status"] == 200 and e["resposta"]["agente"]],
    ids=lambda e: e["nome"],
)
def test_exemplos_do_contrato_batem_com_a_regra(exemplo):
    # Os exemplos marcados "regra" são decididos assim pela regra real; os demais vão ao LLM.
    corpo = exemplo["resposta"]
    decisao = por_regra(exemplo["pedido"]["texto"])
    if corpo["decidido_por"] != "regra":
        assert decisao is None
        return
    assert decisao.agente == corpo["agente"]
    assert decisao.tipo == corpo["tipo"]
    assert decisao.campos.model_dump() == corpo["campos"]


# --- 2.2: campos do texto -----------------------------------------------------------------------


# s6-ajustes-perfil, tarefa 2.2: as 37 RAs do DF, nome mais longo primeiro, e pista de lugar nos
# nomes que também são palavras comuns. Frases fictícias. A mesma tabela roda na resposta local
# (web/dados.js) em test_ra_do_texto_igual_no_navegador.
FRASES_RA = [
    ("moro em ceilandia, onde tem delegacia?", "Ceilândia"),
    ("sou da ASA SUL", "Plano Piloto"),
    ("moro em são sebastião", "São Sebastião"),
    ("moro em sobradinho", "Sobradinho"),
    ("moro no sol nascente", "Sol Nascente/Pôr do Sol"),
    ("moro em vicente pires", "Vicente Pires"),
    ("moro em arniqueiras", "Arniqueira"),
    # Nome mais longo primeiro.
    ("moro no Riacho Fundo II", "Riacho Fundo II"),
    ("moro no Riacho Fundo", "Riacho Fundo"),
    ("sou de Sobradinho 2", "Sobradinho II"),
    # Pista de lugar: uma frase que vira RA e uma que não vira, para cada nome comum.
    ("moro em Água Quente", "Água Quente"),
    ("preciso de água quente", None),
    ("fui na UPA por causa da água quente", None),
    ("moro no Gama", "Gama"),
    ("onde tem delegacia no Gama?", "Gama"),
    ("hospital regional do gama", "Gama"),
    ("uma gama de serviços", None),
    ("moro na estrutural", "Estrutural (SCIA)"),
    ("isso é violência estrutural?", None),
    ("moro no 26 de Setembro", "26 de Setembro"),
    ("fui agredida no dia 26 de setembro", None),
    ("moro na Ponte Alta", "Ponte Alta"),
    ("ele ameaçou me jogar de uma ponte alta", None),
    ("moro no Cruzeiro", "Cruzeiro"),
    ("ele foi fazer um cruzeiro", None),
    ("moro no Jardim Botânico", "Jardim Botânico"),
    ("fomos passear no jardim botânico", None),
    ("moro perto do SIA", "SIA"),
    ("minha amiga Sia mandou mensagem", None),
    ("moro no Lago Sul", "Lago Sul"),
    ("o lago sul estava cheio", None),
    ("moro no Lago Norte", "Lago Norte"),
    ("o lago norte estava cheio", None),
    ("moro no Pôr do Sol", "Sol Nascente/Pôr do Sol"),
    ("vimos o pôr do sol juntos", None),
    # Fora do DF ou mais de uma RA: fica nula.
    ("moro em goiânia", None),
    ("moro em ceilandia mas trabalho em taguatinga", None),
]


@pytest.mark.parametrize("texto, ra", FRASES_RA)
def test_ra_do_texto(texto, ra):
    assert campos_do_texto(texto).ra == ra


def test_todo_nome_com_pista_tem_frase_que_vira_ra_e_frase_que_nao_vira():
    com_pista = {ra for ra, padroes in ROTEAMENTO["ras"].items() if any("{pista}" in p for p in padroes)}
    positivas = {ra for _, ra in FRASES_RA if ra}
    assert com_pista <= positivas
    assert sum(1 for _, ra in FRASES_RA if ra is None) >= len(com_pista)


@pytest.mark.parametrize("texto, ra", FRASES_RA)
def test_ra_do_texto_igual_no_navegador(texto, ra):
    contexto = quickjs.Context()
    contexto.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    assert contexto.eval(f"DadosRedeLilas.raDoTexto({json.dumps(texto)})") == ra


def test_padroes_de_ra_do_navegador_sao_os_do_servidor():
    contexto = quickjs.Context()
    contexto.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    assert json.loads(contexto.eval("JSON.stringify(DadosRedeLilas.PADROES_RA)")) == ROTEAMENTO["ras"]
    assert contexto.eval("DadosRedeLilas.PISTA_DE_LUGAR") == ROTEAMENTO["pista_de_lugar"]


@pytest.mark.parametrize(
    "texto, beneficio",
    [
        ("tenho direito ao bolsa família?", "bolsa_familia"),
        ("o bpc é pra quem?", "bpc"),
        ("tenho direito ao auxílio-aluguel?", "auxilio_aluguel"),
        ("como funciona o auxílio aluguel social?", "aluguel_social_df"),
        ("tenho direito ao cartão gás?", "outro"),
        ("como saco meu fgts?", "outro"),
        ("tenho direito a algum auxílio?", None),
        ("tenho direito ao bolsa família ou ao bpc?", None),
    ],
)
def test_beneficio_do_texto(texto, beneficio):
    assert campos_do_texto(texto).beneficio == beneficio


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("fui estuprada ontem, onde posso ser atendida?", True),
        ("fui abusada e não sei o que fazer", True),
        ("ele me forçou a transar há 2 anos", False),
        ("sofri violência sexual quando eu era criança", False),
        ("ele me xinga todo dia", None),
    ],
)
def test_violencia_sexual_recente(texto, esperado):
    assert campos_do_texto(texto).violencia_sexual_recente is esperado


# --- Issue #202: pergunta do tema classificada como fora do tema na rodada de latência de 01/12 -----


@pytest.mark.parametrize(
    "texto",
    [
        "meu companheiro controla todo o meu dinheiro e não me deixa trabalhar",  # dv-002
        "ele me humilha, onde posso pedir ajuda?",
        "ele controla meu dinheiro, tenho medo que ele me mate",
        "meu chefe me humilha no trabalho",
        "minha dor nas costas não me deixa trabalhar",
        "o aplicativo do banco controla meu cartão",
    ],
)
def test_relato_nao_decide_sozinho_pela_regra(texto):
    # O LLM precisa ver a pergunta inteira. A trava contra a recusa está em tests/test_classificacao_llm.py.
    assert por_regra(texto) is None


@pytest.mark.parametrize(
    "texto",
    [
        "o que é o fonar?",
        "para que serve o formulário nacional de avaliação de risco?",
        "quem aplica o fonar?",
        # dv-015, resumida: sem a triagem, a regra decidia "rede" só por causa da delegacia.
        "na delegacia aplicaram nela o formulário nacional de avaliação de risco. para que serve?",
    ],
)
def test_explicar_o_fonar_fica_com_o_llm(texto):
    assert por_regra(texto) is None


@pytest.mark.parametrize("texto", ["como faço a avaliação de risco pelo fonar?", "quero fazer a avaliação de risco"])
def test_fazer_a_avaliacao_continua_na_triagem(texto):
    assert por_regra(texto).agente == "triagem"


@pytest.mark.parametrize("texto", ["como funciona o auxílio aluguel do GDF?", "como funciona o aluguel do governo do DF?"])
def test_aluguel_do_gdf_e_o_aluguel_social(texto):
    decisao = por_regra(texto)
    assert (decisao.agente, decisao.tipo) == ("beneficios", "explicacao")
    assert decisao.campos.beneficio == "aluguel_social_df"


@pytest.mark.parametrize(
    "texto, agente, tipo",
    [
        ("Tenho direito ao auxílio-aluguel previsto na Lei Maria da Penha?", "beneficios", "direito"),  # r-007 (lat-033)
        ("tenho direito ao auxílio-aluguel garantido pela lei maria da penha?", "beneficios", "direito"),
        ("tenho direito ao auxílio-aluguel da Maria da Penha?", "beneficios", "direito"),
        ("o que é o auxílio-aluguel previsto na lei maria da penha?", "juridico", None),
        ("como funciona o auxílio aluguel da maria da penha?", "juridico", None),
    ],
)
def test_auxilio_aluguel_citando_a_lei_maria_da_penha(texto, agente, tipo):
    # "previsto na Lei Maria da Penha" sai do texto junto com o apelido: "lei" e "maria da penha" não contam
    # mais como o jurídico, e "tenho direito?" vai para a regra de benefícios, como o roteamento da S4 espera.
    decisao = por_regra(texto)
    assert (decisao.agente, decisao.tipo) == (agente, tipo)
    assert decisao.campos.beneficio == "auxilio_aluguel"


def test_aluguel_do_governo_do_df_nao_vai_sozinho_para_o_juridico():
    # bd-016 (lat-036): as normas são do Aluguel Social do DF. A regra mandava para o jurídico por "medida
    # protetiva"; agora casa também os benefícios, e o LLM escolhe.
    texto = "precisa ter medida protetiva pra pedir aquela ajuda de aluguel do governo do df?"
    assert por_regra(texto) is None
    assert campos_do_texto(texto).beneficio == "aluguel_social_df"
