"""web/rede.js no QuickJS (s4-rede-atendimento, tarefas 2.1 e 2.2).

Faixas, CEPs e serviços são fictícios ou públicos (faixas dos Correios); nenhum dado de usuária.
"""
import csv
import io
import json
import re
import unicodedata
from pathlib import Path

import pytest
import quickjs

from scripts.validar_dados import RAS_OFICIAIS_DF

RAIZ = Path(__file__).resolve().parents[1]
FAIXAS = [
    {"cep_inicio": "70000-000", "cep_fim": "72799-999"},
    {"cep_inicio": "73000-000", "cep_fim": "73699-999"},
]
# As 37 RAs da lista do site (web/dados.js), na ordem em que aparecem.
RAS_DF = re.findall(
    r'"([^"]+)"', re.search(r"var RAS_DF = \[(.*?)\];", (RAIZ / "web" / "dados.js").read_text(encoding="utf-8"), re.S).group(1)
)
# As 17 RAs com serviços e vizinhas conferidas no mapa do IPEDF (17/11); as outras 20 ordenam como uma delas.
RAS_COM_VIZINHAS = [
    "Plano Piloto", "Ceilândia", "Taguatinga", "Samambaia", "Gama", "Planaltina", "Sobradinho", "Brazlândia",
    "Paranoá", "Núcleo Bandeirante", "Santa Maria", "Recanto das Emas", "Águas Claras", "Guará",
    "São Sebastião", "Itapoã", "Estrutural (SCIA)",
]


@pytest.fixture(scope="module")
def js():
    contexto = quickjs.Context()
    contexto.eval((RAIZ / "web" / "rede.js").read_text(encoding="utf-8"))
    contexto.eval(f"var FAIXAS = {json.dumps(FAIXAS)};")
    return contexto


def chamar(js, expressao):
    return json.loads(js.eval(f"JSON.stringify({expressao})"))


# --- cepParaRa: o CEP só diz se é do DF ---


@pytest.mark.parametrize(
    "cep, esperado",
    [
        ("70000-000", True),  # início da primeira faixa
        ("72215-110", True),  # meio da primeira faixa
        ("72799-999", True),  # fim da primeira faixa
        ("73000-000", True),  # início da segunda faixa
        ("73699-999", True),  # fim da segunda faixa
        ("72800-000", False),  # entre as duas faixas: não é do DF
        ("72999-999", False),
        ("73700-000", False),
        ("74000-000", False),  # Goiânia
        ("01310-100", False),  # São Paulo
    ],
)
def test_cep_dentro_ou_fora_do_df(js, cep, esperado):
    assert chamar(js, f"Rede.cepParaRa({json.dumps(cep)}, FAIXAS)") == {"dentroDF": esperado}


@pytest.mark.parametrize("cep", ["72215-110", "72.215-110", "72215110", " 72215-110 "])
def test_formatos_de_cep(js, cep):
    assert chamar(js, f"Rede.cepParaRa({json.dumps(cep)}, FAIXAS)") == {"dentroDF": True}


@pytest.mark.parametrize("valor", ["", "abc", "7221511", "722151100", None])
def test_texto_que_nao_e_cep_nao_diz_fora_do_df(js, valor):
    assert chamar(js, f"Rede.cepParaRa({json.dumps(valor)}, FAIXAS)") == {"dentroDF": None}


def test_sem_tabela_nao_decide(js):
    assert chamar(js, 'Rede.cepParaRa("72215-110", [])') == {"dentroDF": None}
    assert chamar(js, 'Rede.cepParaRa("72215-110")') == {"dentroDF": None}


# --- tirarCep: nenhum CEP sai do aparelho ---


@pytest.mark.parametrize(
    "texto, limpo",
    [
        ("meu cep é 72215-110, onde tem delegacia?", "meu cep é [CEP], onde tem delegacia?"),
        ("cep 72.215-110", "cep [CEP]"),
        ("cep 72215110.", "cep [CEP]."),
    ],
)
def test_tira_o_cep_do_texto(js, texto, limpo):
    assert chamar(js, f"Rede.tirarCep({json.dumps(texto)}, FAIXAS)") == {"texto": limpo, "dentroDF": True}


def test_cep_de_goiania_no_texto(js):
    resultado = chamar(js, 'Rede.tirarCep("moro no 74000-000", FAIXAS)')
    assert resultado == {"texto": "moro no [CEP]", "dentroDF": False}


def test_varios_ceps_saem_e_vale_o_primeiro(js):
    resultado = chamar(js, 'Rede.tirarCep("74000-000 ou 72215-110", FAIXAS)')
    assert resultado == {"texto": "[CEP] ou [CEP]", "dentroDF": False}


def test_texto_sem_cep(js):
    texto = "ligue (61) 3181-1474 ou 99117-3406; nasci em 12.05.1990"
    assert chamar(js, f"Rede.tirarCep({json.dumps(texto)}, FAIXAS)") == {"texto": texto, "dentroDF": None}


def test_numero_maior_que_cep_fica(js):
    texto = "protocolo 1234567890"
    assert chamar(js, f"Rede.tirarCep({json.dumps(texto)}, FAIXAS)")["texto"] == texto


# --- ordenar ---

SERVICOS = [
    {"nome": "CEAM Plano", "tipo": "CEAM", "ra": "Plano Piloto", "horario": "Segunda a sexta"},
    {"nome": "DEAM Plano", "tipo": "DEAM", "ra": "Plano Piloto", "horario": "24 horas, todos os dias"},
    {"nome": "CRAS Sol Nascente", "tipo": "CRAS", "ra": "Sol Nascente/Pôr do Sol", "horario": "Segunda a sexta"},
    {"nome": "CEAM Ceilândia", "tipo": "CEAM", "ra": "Ceilândia", "horario": "Segunda a sexta"},
    {"nome": "CEPAV Gama", "tipo": "Saúde", "ra": "Gama", "horario": "Segunda a sexta"},
    {"nome": "Juizado Samambaia", "tipo": "Juizado", "ra": "Samambaia", "horario": "Segunda a sexta"},
    {"nome": "CRAS Estrutural", "tipo": "CRAS", "ra": "SCIA/Estrutural", "horario": "Segunda a sexta"},
    {"nome": "DEAM Ceilândia", "tipo": "DEAM", "ra": "Ceilândia", "horario": "24 horas, todos os dias"},
]


def nomes(js, opcoes):
    return [s["nome"] for s in chamar(js, f"Rede.ordenar({json.dumps(SERVICOS)}, {json.dumps(opcoes)})")]


def test_mesma_ra_depois_ra_que_ordena_igual_depois_vizinhas(js):
    assert nomes(js, {"ra": "Ceilândia"}) == [
        "DEAM Ceilândia",  # mesma RA, plantão 24 horas primeiro
        "CEAM Ceilândia",
        "CRAS Sol Nascente",  # Sol Nascente ordena como Ceilândia
        "Juizado Samambaia",  # vizinha de maior fronteira
        "DEAM Plano",  # o resto: plantão 24 horas primeiro
        "CEAM Plano",
        "CEPAV Gama",
        "CRAS Estrutural",
    ]


def test_planaltina_ordena_pela_fronteira_e_nao_pela_distancia(js):
    # Issue #215 (decisão de 08/12/2026): Sobradinho, Paranoá e Itapoã são vizinhas de Planaltina por fronteira,
    # da maior para a menor. Fercal e Sobradinho II entram com Sobradinho; Arapoanga ordena como Planaltina.
    servicos = [
        {"nome": "CRAS Itapoã", "tipo": "CRAS", "ra": "Itapoã", "horario": "Segunda a sexta"},
        {"nome": "CRAS Paranoá", "tipo": "CRAS", "ra": "Paranoá", "horario": "Segunda a sexta"},
        {"nome": "CRAS Fercal", "tipo": "CRAS", "ra": "Fercal", "horario": "Segunda a sexta"},
        {"nome": "CRAS Ceilândia", "tipo": "CRAS", "ra": "Ceilândia", "horario": "Segunda a sexta"},
        {"nome": "CRAS Arapoanga", "tipo": "CRAS", "ra": "Arapoanga", "horario": "Segunda a sexta"},
        {"nome": "CRAS Sobradinho II", "tipo": "CRAS", "ra": "Sobradinho II", "horario": "Segunda a sexta"},
        {"nome": "CRAS Planaltina", "tipo": "CRAS", "ra": "Planaltina", "horario": "Segunda a sexta"},
    ]
    assert chamar(js, 'Rede.VIZINHAS["Planaltina"]') == ["Sobradinho", "Paranoá", "Itapoã"]
    ordem = chamar(js, f"Rede.ordenar({json.dumps(servicos, ensure_ascii=False)}, {{ ra: 'Planaltina' }})")
    assert [s["nome"] for s in ordem] == [
        "CRAS Planaltina",
        "CRAS Arapoanga",
        "CRAS Fercal",  # Sobradinho, a maior fronteira (ordem original dentro do grupo)
        "CRAS Sobradinho II",
        "CRAS Paranoá",
        "CRAS Itapoã",
        "CRAS Ceilândia",  # não é vizinha
    ]


def test_sem_violencia_sexual_saude_nao_sobe(js):
    assert nomes(js, {"ra": "Ceilândia", "violencia_sexual_recente": False})[0] == "DEAM Ceilândia"


@pytest.mark.parametrize("chave", ["violencia_sexual_recente", "violenciaSexualRecente"])
def test_violencia_sexual_recente_poe_a_saude_primeiro(js, chave):
    assert nomes(js, {"ra": "Ceilândia", chave: True})[:2] == ["CEPAV Gama", "DEAM Ceilândia"]


def test_sem_ra_plantoes_24_horas_primeiro(js):
    for ra in (None, "", "Outra RA do DF", "Prefiro não informar"):
        assert nomes(js, {"ra": ra})[:2] == ["DEAM Plano", "DEAM Ceilândia"]


def test_estrutural_com_os_dois_nomes(js):
    assert nomes(js, {"ra": "Estrutural (SCIA)"})[0] == "CRAS Estrutural"


def test_filtro_por_tipo(js):
    assert nomes(js, {"ra": "Plano Piloto", "tipo": "DEAM"}) == ["DEAM Plano", "DEAM Ceilândia"]


def test_ordenar_nao_muda_a_lista_recebida(js):
    js.eval(f"var LISTA = {json.dumps(SERVICOS)}; Rede.ordenar(LISTA, {{ ra: 'Ceilândia' }});")
    assert [s["nome"] for s in chamar(js, "LISTA")] == [s["nome"] for s in SERVICOS]


def test_entrada_vazia(js):
    assert chamar(js, "Rede.ordenar([], {})") == []
    assert chamar(js, "Rede.ordenar(null)") == []


# --- tabelas conferidas no mapa ---


def test_vizinhas_cobrem_as_17_ras_com_servicos_e_sao_simetricas(js):
    vizinhas = chamar(js, "Rede.VIZINHAS")
    assert sorted(vizinhas) == sorted(RAS_COM_VIZINHAS)
    for ra, lista in vizinhas.items():
        assert lista and len(lista) == len(set(lista)) and ra not in lista
        for outra in lista:
            assert outra in RAS_COM_VIZINHAS
            assert ra in vizinhas[outra], f"{ra} -> {outra} sem volta"


def test_toda_ra_oficial_tem_lugar_na_ordenacao(js):
    ordenacao = chamar(js, "Rede.RA_ORDENACAO")
    assert all(destino in RAS_COM_VIZINHAS for destino in ordenacao.values())
    nomes_do_site = {"Estrutural (SCIA)": "SCIA/Estrutural"}
    cobertas = {nomes_do_site.get(ra, ra) for ra in RAS_COM_VIZINHAS} | set(ordenacao)
    assert cobertas == RAS_OFICIAIS_DF


# --- lista de RAs do site (s6-ajustes-perfil, tarefa 2.2) ---


def test_lista_do_site_tem_as_37_ras_oficiais(js):
    assert len(RAS_DF) == len(set(RAS_DF)) == 37
    nomes_do_site = {"Estrutural (SCIA)": "SCIA/Estrutural"}
    assert {nomes_do_site.get(ra, ra) for ra in RAS_DF} == RAS_OFICIAIS_DF
    assert "Outra RA do DF" not in RAS_DF and "Prefiro não informar" not in RAS_DF


def test_toda_ra_da_lista_ordena_como_uma_ra_com_servicos(js):
    for ra in RAS_DF:
        assert chamar(js, f"Rede.raDoSite({json.dumps(ra)})") in RAS_COM_VIZINHAS, ra


def test_lista_em_ordem_pelo_nome_por_extenso_com_26_de_setembro_no_fim():
    def chave(nome):
        nome = "Vinte e Seis de Setembro" if nome == "26 de Setembro" else nome
        return unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode().lower()

    assert RAS_DF == sorted(RAS_DF, key=chave)
    assert RAS_DF[-1] == "26 de Setembro" and RAS_DF[0] == "Água Quente"


@pytest.mark.parametrize("ra, ordena", [("Ponte Alta", "Gama"), ("26 de Setembro", "Taguatinga"), ("Água Quente", "Recanto das Emas")])
def test_ras_novas_ordenam_como_a_ra_do_acervo(js, ra, ordena):
    assert chamar(js, f"Rede.raDoSite({json.dumps(ra)})") == ordena


# --- texto de saúde (tarefa 2.2) ---


@pytest.mark.parametrize("chamada", ["Rede.textoSaude(false)", "Rede.textoSaude({ ajudando: false })", "Rede.textoSaude()"])
def test_texto_saude_para_ela(js, chamada):
    texto = js.eval(chamada)
    assert "você tem direito" in texto and "pessoa que você está ajudando" not in texto


@pytest.mark.parametrize("chamada", ["Rede.textoSaude(true)", "Rede.textoSaude({ ajudando: true })"])
def test_texto_saude_ajudando(js, chamada):
    texto = js.eval(chamada)
    assert "a pessoa que você está ajudando tem direito" in texto and "se ela quiser" in texto


@pytest.mark.parametrize("ajudando", ["false", "true"])
def test_texto_saude_cita_a_lei_e_e_condicional(js, ajudando):
    texto = js.eval(f"Rede.textoSaude({ajudando})")
    assert "Lei 12.845/2013, arts. 1º e 3º" in texto
    assert "art. 3º, IV e V" in texto
    assert "Se foi nas últimas 72 horas" in texto
    assert "pronto-socorro de um hospital público" in texto
    # A Lei 12.845/2013 não fala em boletim de ocorrência: o texto não promete isso.
    assert "boletim" not in texto.lower()


def test_sem_lookbehind_para_safari_antigo():
    # O Safari antes do iOS 16.4 não lê (?<! ou (?<=: o arquivo inteiro falharia e o CEP iria para o servidor.
    codigo = (RAIZ / "web" / "rede.js").read_text(encoding="utf-8")
    assert "(?<!" not in codigo and "(?<=" not in codigo


@pytest.mark.parametrize(
    "texto, limpo",
    [
        ("72215-110", "[CEP]"),  # no início do texto
        ("(72215-110)", "([CEP])"),
        ("cep:72215110", "cep:[CEP]"),
        ("a 72215-110 e b 73000-000", "a [CEP] e b [CEP]"),
    ],
)
def test_caractere_antes_do_cep_fica(js, texto, limpo):
    assert chamar(js, f"Rede.tirarCep({json.dumps(texto)}, FAIXAS)")["texto"] == limpo


# --- Matriz das opções de RA na tela de serviços (s6-ajustes-perfil, tarefa 2.3) ---------------------
# As 37 RAs, "Moro fora do Distrito Federal", "Prefiro não informar" e o valor antigo "Outra RA do DF",
# com os serviços reais de dados/rede_protecao_df.csv. Para cada uma: o caso da tela, a RA de ordenação
# e o primeiro serviço da lista. O aviso e os benefícios ficam em tests/test_pwa.py.


SERVICOS_REAIS = list(csv.DictReader(io.StringIO((RAIZ / "dados" / "rede_protecao_df.csv").read_text(encoding="utf-8"))))
FORA_DO_DF = "Moro fora do Distrito Federal"
OPCOES_DE_RA = RAS_DF + [FORA_DO_DF, "Prefiro não informar", "Outra RA do DF"]


def nome_no_site(ra):
    return "Estrutural (SCIA)" if ra == "SCIA/Estrutural" else ra


RAS_COM_SERVICO_PROPRIO = {nome_no_site(s["ra"]) for s in SERVICOS_REAIS}


def test_matriz_tem_as_40_opcoes():
    assert len(RAS_DF) == 37 and len(OPCOES_DE_RA) == 40 and len(set(OPCOES_DE_RA)) == 40


@pytest.mark.parametrize("opcao", OPCOES_DE_RA)
def test_matriz_caso_ordenacao_e_primeiro_servico(js, opcao):
    situacao = chamar(js, f"Rede.situacao({json.dumps(opcao)}, {json.dumps(SERVICOS_REAIS)})")
    # A tela de serviços pede a própria RA primeiro (propriaRaPrimeiro); a conversa, não (teste abaixo).
    lista = chamar(js, f"Rede.ordenar({json.dumps(SERVICOS_REAIS)}, {{ra: {json.dumps(situacao['ra'])}, propriaRaPrimeiro: true}})")
    primeiro = lista[0]
    assert len(lista) == len(SERVICOS_REAIS)
    if opcao == FORA_DO_DF:
        assert situacao["caso"] == "fora_do_df" and situacao["ra"] is None
    elif opcao not in RAS_DF:  # "Prefiro não informar" e o valor antigo "Outra RA do DF"
        assert situacao["caso"] == "sem_ra" and situacao["ra"] is None
    if situacao["ra"] is None:
        # Sem RA: os plantões 24 horas primeiro.
        assert "24 horas" in primeiro["horario"], primeiro["nome"]
        return
    assert situacao["raOrdenacao"] == chamar(js, f"Rede.raDoSite({json.dumps(opcao)})") in RAS_COM_VIZINHAS
    if opcao in RAS_COM_SERVICO_PROPRIO:
        # Com serviço na própria RA: ele vem primeiro, mesmo quando a RA ordena como outra (ex.: Varjão).
        assert situacao["caso"] == "ra_com_servico"
        assert nome_no_site(primeiro["ra"]) == opcao, primeiro["nome"]
    else:
        # Sem serviço próprio (ex.: Água Quente): começa pela RA de ordenação ou, se ela não tiver, pelas vizinhas.
        assert situacao["caso"] == "ra_sem_servico"
        doSite = chamar(js, f"Rede.raDoSite({json.dumps(primeiro['ra'])})")
        assert doSite == situacao["raOrdenacao"] or doSite in situacao["vizinhas"], primeiro["nome"]


@pytest.mark.parametrize(
    "opcao, caso, ordenacao",
    [
        ("Ceilândia", "ra_com_servico", "Ceilândia"),
        ("Varjão", "ra_com_servico", "Plano Piloto"),
        ("Estrutural (SCIA)", "ra_com_servico", "Estrutural (SCIA)"),
        ("Água Quente", "ra_sem_servico", "Recanto das Emas"),
        ("Águas Claras", "ra_sem_servico", "Águas Claras"),
        ("26 de Setembro", "ra_sem_servico", "Taguatinga"),
    ],
)
def test_casos_conhecidos(js, opcao, caso, ordenacao):
    situacao = chamar(js, f"Rede.situacao({json.dumps(opcao)}, {json.dumps(SERVICOS_REAIS)})")
    assert (situacao["caso"], situacao["raOrdenacao"]) == (caso, ordenacao)


def test_varjao_ve_o_proprio_cras_antes_do_plano_piloto(js):
    # Antes da 2.3, o CRAS do Varjão vinha depois das 12 unidades do Plano Piloto, a RA de ordenação.
    lista = chamar(js, f"Rede.ordenar({json.dumps(SERVICOS_REAIS)}, {{ra: 'Varjão', propriaRaPrimeiro: true}})")
    assert lista[0]["ra"] == "Varjão" and lista[1]["ra"] == "Plano Piloto"


RAS_QUE_ORDENAM_COMO_OUTRA_E_TEM_SERVICO = sorted(
    r for r in RAS_COM_SERVICO_PROPRIO if r in RAS_DF and r not in RAS_COM_VIZINHAS
)


def test_as_8_ras_que_ordenam_como_outra_e_tem_servico():
    assert RAS_QUE_ORDENAM_COMO_OUTRA_E_TEM_SERVICO == [
        "Arapoanga", "Arniqueira", "Candangolândia", "Fercal", "Riacho Fundo", "Riacho Fundo II", "Sobradinho II", "Varjão",
    ]


@pytest.mark.parametrize("ra", RAS_QUE_ORDENAM_COMO_OUTRA_E_TEM_SERVICO)
def test_sem_a_opcao_a_ordem_continua_a_de_antes(js, ra):
    # A conversa mostra só 3 serviços e não usa propriaRaPrimeiro: a lista começa pela RA de ordenação,
    # com os plantões 24 horas dela na frente, como antes da 2.3 (revisão do PR #204).
    ordenacao = chamar(js, f"Rede.raDoSite({json.dumps(ra)})")
    lista = chamar(js, f"Rede.ordenar({json.dumps(SERVICOS_REAIS)}, {{ra: {json.dumps(ra)}}})")
    # O topo é da RA de ordenação ou de uma RA que ordena como ela (Águas Claras não tem serviço; Arniqueira tem).
    assert chamar(js, f"Rede.raDoSite({json.dumps(lista[0]['ra'])})") == ordenacao
    no_topo = [s["ra"] for s in SERVICOS_REAIS if s["ra"] == ordenacao] or [ra]
    assert lista[0]["ra"] in no_topo
    do_grupo = [s for s in SERVICOS_REAIS if s["ra"] == ordenacao]
    if any("24 horas" in s["horario"] for s in do_grupo):
        assert "24 horas" in lista[0]["horario"]


def test_situacao_depende_do_tipo_filtrado(js):
    # Com o filtro de tipo, "com serviço" vale para o que a tela mostra.
    so_deam = [s for s in SERVICOS_REAIS if s["tipo"] == "DEAM"]
    sem_deam_no_varjao = chamar(js, f"Rede.situacao('Varjão', {json.dumps(so_deam)})")
    assert sem_deam_no_varjao["caso"] == "ra_sem_servico"


@pytest.mark.parametrize("valor", ["", None, "  ", "Prefiro não informar", "Outra RA do DF", "Bairro Inventado", "SCIA/Estrutural"])
def test_valores_sem_ra(js, valor):
    assert chamar(js, f"Rede.situacao({json.dumps(valor)}, [])")["caso"] == "sem_ra"
