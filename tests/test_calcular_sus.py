"""scripts/calcular_sus.py (s7-validacao-final, tarefa 1.2; spec avaliacao, "Cálculo do SUS")."""
import json

import pytest

from scripts import calcular_sus
from scripts.calcular_sus import calcular, nota

CABECALHO = "codigo,data,i1,i2,i3,i4,i5,i6,i7,i8,i9,i10\n"


def linha(codigo, *itens, data="2026-12-08"):
    return {"codigo": codigo, "data": data, **{f"i{n}": str(v) for n, v in enumerate(itens, start=1)}}


def test_nota_100_do_cenario_da_spec():
    assert nota([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100


@pytest.mark.parametrize(
    ("itens", "esperado"),
    [([1, 5, 1, 5, 1, 5, 1, 5, 1, 5], 0), ([3] * 10, 50), ([4, 2, 4, 2, 4, 2, 4, 2, 4, 2], 75)],
)
def test_nota_nos_outros_extremos(itens, esperado):
    assert nota(itens) == esperado


@pytest.mark.parametrize(
    ("valor", "motivo"),
    [("", "i4 em branco"), ("0", "i4 fora de 1 a 5 (0)"), ("6", "i4 fora de 1 a 5 (6)"), ("x", "i4 fora de 1 a 5 (x)"),
     # isdigit() aceita "²" e "٣", e int("²") derrubaria o cálculo inteiro (revisão do PR #245).
     ("²", "i4 fora de 1 a 5 (²)"), ("٣", "i4 fora de 1 a 5 (٣)"), ("4.0", "i4 fora de 1 a 5 (4.0)")],
)
def test_item_em_branco_ou_fora_da_escala_e_separado(valor, motivo):
    invalida = linha("S02", 5, 1, 5, 1, 5, 1, 5, 1, 5, 1)
    invalida["i4"] = valor
    r = calcular([linha("S01", 5, 1, 5, 1, 5, 1, 5, 1, 5, 1), invalida])
    assert r["validas"] == 1 and r["invalidas"] == 1
    assert r["codigos_invalidos"] == [{"codigo": "S02", "motivo": motivo}]
    assert r["media"] == 100 and "S02" not in r["notas"]


def test_sem_codigo_e_codigo_repetido_sao_invalidos():
    # Com o código repetido, nenhuma das linhas entra: o script não escolhe qual delas vale
    # (revisão do PR #245). A equipe corrige o CSV e roda de novo.
    r = calcular([linha("S01", *[3] * 10), linha("S01", *[5] * 10), linha("", *[3] * 10), linha("S02", *[3] * 10)])
    assert r["validas"] == 1 and list(r["notas"]) == ["S02"]
    assert r["codigos_invalidos"] == [{"codigo": "S01", "motivo": "código repetido (linhas 2 e 3)"},
                                      {"codigo": "S01", "motivo": "código repetido (linhas 2 e 3)"},
                                      {"codigo": "(linha 4)", "motivo": "sem código"}]


def test_codigo_repetido_mantem_o_erro_do_item():
    errada = linha("S01", *[3] * 10)
    errada["i4"] = ""
    r = calcular([errada, linha("S01", *[3] * 10)])
    assert r["validas"] == 0
    assert r["codigos_invalidos"][0] == {"codigo": "S01", "motivo": "código repetido (linhas 2 e 3); i4 em branco"}


def test_csv_salvo_pelo_excel_com_bom_e_lido(tmp_path):
    # "CSV UTF-8" do Excel e do Numbers começa com o BOM, que ficaria colado em "codigo".
    csv = tmp_path / "respostas.csv"
    csv.write_text(CABECALHO + "S01,2026-12-08,5,1,5,1,5,1,5,1,5,1\n", encoding="utf-8-sig")
    assert calcular_sus.main([str(csv)]) == 0
    assert json.loads((tmp_path / "resultado.json").read_text(encoding="utf-8"))["validas"] == 1


def test_campos_do_resultado_e_meta():
    r = calcular([linha("S01", *[3] * 10), linha("S02", 5, 1, 5, 1, 5, 1, 5, 1, 5, 1),
                  linha("S03", 4, 2, 4, 2, 4, 2, 4, 2, 4, 2)])
    assert {k: r[k] for k in ("validas", "invalidas", "media", "mediana", "minimo", "maximo", "meta", "atingiu_meta")} == {
        "validas": 3, "invalidas": 0, "media": 75.0, "mediana": 75.0, "minimo": 50.0, "maximo": 100.0,
        "meta": 70.0, "atingiu_meta": True,
    }


def test_media_abaixo_da_meta():
    assert calcular([linha("S01", *[3] * 10)])["atingiu_meta"] is False


def test_csv_vazio_roda_sem_media():
    r = calcular([])
    assert r["validas"] == 0 and r["media"] is None and r["atingiu_meta"] is None


def test_main_grava_resultado_json_ao_lado_do_csv(tmp_path):
    csv = tmp_path / "respostas.csv"
    csv.write_text(CABECALHO + "S01,2026-12-08,5,1,5,1,5,1,5,1,5,1\nS02,2026-12-08,3,3,3,3,,3,3,3,3,3\n",
                   encoding="utf-8")
    assert calcular_sus.main([str(csv)]) == 0
    resultado = json.loads((tmp_path / "resultado.json").read_text(encoding="utf-8"))
    for campo in ("validas", "invalidas", "media", "mediana", "minimo", "maximo", "meta", "atingiu_meta"):
        assert campo in resultado
    assert resultado["validas"] == 1 and resultado["codigos_invalidos"][0]["codigo"] == "S02"


def test_csv_sem_coluna_de_item_e_recusado(tmp_path):
    csv = tmp_path / "respostas.csv"
    csv.write_text("codigo,data,i1\nS01,2026-12-08,5\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        calcular_sus.main([str(csv)])


def test_csv_da_rodada_roda():
    # O CSV da rodada existe e o script roda sobre ele, mesmo parcial (tarefa 1.3).
    linhas = calcular_sus.ler(calcular_sus.RESPOSTAS)
    assert calcular(linhas)["meta"] == 70.0
