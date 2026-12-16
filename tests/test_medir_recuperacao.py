"""scripts/medir_recuperacao.py com um índice pequeno de exemplo, sem o modelo (s7-validacao-final, tarefa 2.2)."""
import pytest

from scripts import medir_recuperacao as m

LEIS = {"Lei 11.340/2006", "Código Penal", "Código Civil", "Código de Processo Civil", "Lei 14.149/2021"}


def _trecho(lei: str, artigo: str, texto: str, eixo: str = "juridico") -> dict:
    return {
        "id": f"{lei}:{artigo}",
        "lei": lei,
        "artigo": artigo,
        "citacao": f"{lei}, art. {artigo}",
        "capitulo": "",
        "texto": texto,
        "eixo": eixo,
    }


TRECHOS = [
    _trecho("Código Penal", "147", "Art. 147 - Ameaçar alguém, por palavra, escrito ou gesto"),
    _trecho("Código Penal", "147-A", "Art. 147-A. Perseguir alguém, reiteradamente"),
    _trecho("Código Penal", "163", "Art. 163 - Destruir, inutilizar ou deteriorar coisa alheia"),
    _trecho("Lei 11.340/2006", "7", "Art. 7º São formas de violência doméstica a violência patrimonial"),
    _trecho("Lei 11.340/2006", "22", "Art. 22. Medidas protetivas de urgência que obrigam o agressor"),
    _trecho("Lei 14.601/2023", "1", "Art. 1º Bolsa Família", eixo="beneficios"),
]


class IndiceDeExemplo:
    """Ordena pelas palavras em comum com a pergunta; a similaridade é a fração das palavras da pergunta."""

    def __init__(self, trechos=TRECHOS):
        self.trechos = trechos

    def buscar(self, pergunta, k=5, eixos=None):
        palavras = set(m._tokens(pergunta))
        candidatos = [t for t in self.trechos if eixos is None or t["eixo"] in eixos]
        notas = [(t, len(palavras & set(m._tokens(t["texto"]))) / max(len(palavras), 1)) for t in candidatos]
        notas.sort(key=lambda par: -par[1])
        return notas[:k]


PERGUNTAS = [
    {"id": "p1", "categoria": "crime", "pergunta": "ele quis ameaçar", "normas_aceitas": ["Código Penal, art. 147"]},
    {
        "id": "p2",
        "categoria": "crime",
        "pergunta": "ele vive me perseguir",
        "normas_aceitas": ["Art. 147-A, caput e § 1º, II, do Código Penal."],
    },
    {
        "id": "p3",
        "categoria": "medidas_protetivas",
        "pergunta": "quais medidas protetivas existem",
        "normas_aceitas": ["Lei 11.340/2006, art. 22, III"],
    },
    {
        "id": "p4",
        "categoria": "violencia_e_protecao",
        "pergunta": "isso é guarda compartilhada",
        "normas_aceitas": ["Código Civil, art. 1.584"],
    },
]


def test_artigos_aceitos_nas_duas_formas_dos_conjuntos():
    assert m.artigos_aceitos(["Lei 11.340/2006, art. 7º, II", "Código Penal, art. 163, parágrafo único"], LEIS) == {
        ("Lei 11.340/2006", "7"),
        ("Código Penal", "163"),
    }
    assert m.artigos_aceitos(["Arts. 213 e 217-A do Código Penal."], LEIS) == {
        ("Código Penal", "213"),
        ("Código Penal", "217-A"),
    }
    assert m.artigos_aceitos(["Art. 147, caput, §§ 1º e 2º, do Código Penal."], LEIS) == {("Código Penal", "147")}
    assert m.artigos_aceitos(["Art. 5º da Lei nº 11.340/2006."], LEIS) == {("Lei 11.340/2006", "5")}
    assert m.artigos_aceitos(["Código Civil, art. 1.584, § 5º"], LEIS) == {("Código Civil", "1.584")}
    assert m.artigos_aceitos(["Lei 14.149/2021, art. 2º, § 1º"], LEIS) == {("Lei 14.149/2021", "2")}


@pytest.mark.parametrize("norma", ["Código Penal", "Lei 9.999/2099, art. 1º"])
def test_norma_sem_artigo_ou_fora_da_base_e_rejeitada(norma):
    with pytest.raises(ValueError, match="norma aceita"):
        m.artigos_aceitos([norma], LEIS)


def test_gabarito_dos_conjuntos_de_desenvolvimento_e_lido():
    # Toda norma aceita das 23 perguntas vira (lei, artigo): nenhuma fica fora da medição.
    perguntas, extras = m.carregar_perguntas()
    assert len(perguntas) == 23 and len(extras) == 10
    assert sum(p["categoria"] == "crime" for p in perguntas) == 12
    for p in perguntas:
        assert m.artigos_aceitos(p["normas_aceitas"], LEIS)


def test_recall_por_categoria_com_o_indice_de_exemplo():
    resultado = m.medir(PERGUNTAS, m.busca_e5(IndiceDeExemplo(), k=1), LEIS)
    assert resultado["acertos"] == 3 and resultado["total"] == 4 and resultado["recall"] == 0.75
    assert resultado["por_categoria"] == {
        "crime": {"acertos": 2, "total": 2},
        "medidas_protetivas": {"acertos": 1, "total": 1},
        "violencia_e_protecao": {"acertos": 0, "total": 1},
    }
    assert [f["id"] for f in resultado["falhas"]] == ["p4"]


def test_busca_fica_no_eixo_juridico():
    recuperados = m.busca_e5(IndiceDeExemplo(), k=10)("bolsa família")
    assert all(t["eixo"] == "juridico" for t in recuperados)


def test_extras_mostram_a_recusa_pelo_limite():
    extras = [{"id": "x1", "pergunta": "receita de bolo"}, {"id": "x2", "pergunta": "ameaçar alguém"}]
    saida = m.similaridades_extras(extras, IndiceDeExemplo(), limite=0.5)
    assert [(e["id"], e["recusada_pelo_limite"]) for e in saida] == [("x1", True), ("x2", False)]


def test_rrf_soma_as_posicoes_dos_rankings():
    assert m.fundir_rrf([["a", "b", "c"], ["b"]]) == ["b", "a", "c"]
    # Empate entre os rankings fica na ordem do primeiro (o e5).
    assert m.fundir_rrf([["a", "b"], ["b", "a"]]) == ["a", "b"]


def test_bm25_casa_a_palavra_leiga_com_o_texto_da_lei():
    bm25 = m.BM25([t["texto"] for t in TRECHOS])
    notas = bm25.notas("ele me ameaçou")
    assert max(range(len(notas)), key=notas.__getitem__) == 0


def test_busca_hibrida_devolve_k_trechos_do_eixo():
    recuperados = m.busca_hibrida(IndiceDeExemplo(), k=3)("ele vive me perseguir")
    assert len(recuperados) == 3 and recuperados[0]["artigo"] == "147-A"
    assert all(t["eixo"] == "juridico" for t in recuperados)


RUBRICAS = {"147": "Ameaça", "216-A": "Assédio sexual"}


def test_rubrica_entra_uma_vez_e_so_no_codigo_penal():
    trechos = TRECHOS + [_trecho("Código Penal", "216-A", "Assédio sexual\nArt. 216-A. Constranger alguém")]
    saida = m.com_rubricas(trechos, RUBRICAS)
    assert saida[0]["texto"].startswith("Ameaça\nArt. 147")
    assert saida[-1]["texto"].count("Assédio sexual") == 1
    assert saida[3]["texto"] == TRECHOS[3]["texto"]
    assert TRECHOS[0]["texto"].startswith("Art. 147")  # a entrada não muda


def test_sem_rubricas_desfaz_com_rubricas():
    # A linha de base é reconstruída da base com rubricas: tirar e pôr de novo devolve o mesmo texto.
    com = m.com_rubricas(TRECHOS, RUBRICAS)
    assert [t["texto"] for t in m.sem_rubricas(com, RUBRICAS)] == [t["texto"] for t in TRECHOS]
    assert m.sem_rubricas(com, {"216-A": "Assédio sexual"})[0]["texto"].startswith("Ameaça\n")


def test_rubricas_do_codigo_penal_vem_de_fontes_yaml():
    rubricas = m.rubricas_codigo_penal()
    assert rubricas["147-A"] == "Perseguição" and rubricas["215-A"] == "Importunação sexual"
    assert m.RUBRICAS_ANTERIORES <= set(rubricas)


def _resultado(crime: int, outra: int = 1) -> dict:
    return {"por_categoria": {"crime": {"acertos": crime, "total": 2}, "guarda": {"acertos": outra, "total": 1}}}


def test_criterio_empate_fica_com_a_mais_simples():
    resultados = {"atual": _resultado(0), "A": _resultado(1), "B": _resultado(1), "C": _resultado(1)}
    assert m.escolher(resultados, {"atual": 3, "A": 3, "B": 3, "C": 3}) == "A"


def test_criterio_descarta_quem_piora_outra_categoria_ou_a_recusa():
    resultados = {"atual": _resultado(0), "A": _resultado(2, outra=0), "B": _resultado(2), "C": _resultado(1)}
    assert m.escolher(resultados, {"atual": 3, "A": 3, "B": 2, "C": 3}) == "C"


def test_criterio_sem_melhora_fica_a_atual():
    resultados = {"atual": _resultado(1), "A": _resultado(1), "B": _resultado(0), "C": _resultado(1, outra=0)}
    assert m.escolher(resultados, {"atual": 3, "A": 3, "B": 3, "C": 3}) == "atual"


def test_extras_com_llm_mostram_a_recusa_em_cada_indice():
    # O LLM falso cita o art. 15: no índice que não o recupera, a citação não confere e a resposta é recusada.
    from tests.test_juridico import IndiceFalso, LLMFalso, trecho

    sem = IndiceFalso([trecho("Lei 11.340/2006", str(artigo)) for artigo in (10, 11, 12, 13, 14)])
    com = IndiceFalso([trecho("Lei 11.340/2006", str(artigo)) for artigo in (15, 11, 12, 13, 14)])
    llm = LLMFalso("Resposta fictícia (Lei 11.340/2006, art. 15).")
    saida = m.recusas_extras_com_llm([{"id": "x1", "pergunta": "Pergunta fictícia fora do tema?"}], llm, {"atual": sem, "B": com})
    assert saida == [
        {
            "id": "x1",
            "atual": {"recusada": True, "citacoes": []},
            "B": {"recusada": False, "citacoes": ["Lei 11.340/2006, art. 15"]},
        }
    ]
    assert sem.chamadas[0]["k"] == 5  # o top k do jurídico de produção
