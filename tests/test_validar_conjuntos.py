"""Contrato dos conjuntos de avaliação da S3 e da S4."""

from copy import deepcopy
from pathlib import Path

import yaml

from conjuntos_ficticios import dados_ficticios as _dados
from scripts.validar_conjuntos import (
    validar_conjunto,
    validar_desenvolvimento_crime,
    validar_elegibilidade_s4,
    validar_roteamento_s4,
    validar_triagem_s4,
)


def _validar(tmp_path: Path, dados: dict, tipo: str) -> list[str]:
    arquivo = tmp_path / f"{tipo}.yaml"
    arquivo.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    return validar_conjunto(arquivo, tipo)


def test_conjuntos_ficticios_validos(tmp_path: Path):
    assert _validar(tmp_path, _dados("desenvolvimento"), "desenvolvimento") == []
    assert _validar(tmp_path, _dados("oficial"), "oficial") == []


def test_campo_obrigatorio_ausente_falha(tmp_path: Path):
    dados = _dados("oficial")
    del dados["perguntas"][0]["pontos_obrigatorios"]
    erros = _validar(tmp_path, dados, "oficial")
    assert any("perguntas[1]" in erro and "pontos_obrigatorios" in erro for erro in erros)


def test_distribuicao_oficial_errada_falha(tmp_path: Path):
    dados = _dados("oficial")
    dados["perguntas"][0]["categoria"] = "crime"
    erros = _validar(tmp_path, dados, "oficial")
    assert any("violencia_e_protecao" in erro and "exige 5" in erro for erro in erros)
    assert any("crime" in erro and "exige 9" in erro for erro in erros)


def test_falta_de_segunda_pessoa_falha(tmp_path: Path):
    dados = _dados("oficial")
    del dados["perguntas"][0]["conferencia"]
    erros = _validar(tmp_path, dados, "oficial")
    assert any("perguntas[1]" in erro and "conferencia" in erro for erro in erros)

    outro = deepcopy(_dados("oficial"))
    outro["perguntas"][0]["conferencia"]["revisor"] = "pessoa a"
    erros = _validar(tmp_path, outro, "oficial")
    assert any("revisor deve ser diferente do autor" in erro for erro in erros)


def test_pergunta_que_dispara_alerta_falha(tmp_path: Path):
    dados = _dados("oficial")
    dados["perguntas"][0]["pergunta"] = "Ele está aqui em casa com uma faca"
    erros = _validar(tmp_path, dados, "oficial")
    assert any("perguntas[1]" in erro and "dispara alerta de risco" in erro for erro in erros)


def test_desenvolvimento_exige_totais_mas_nao_distribuicao(tmp_path: Path):
    dados = _dados("desenvolvimento")
    for item in dados["perguntas"]:
        item["categoria"] = "crime"
    assert _validar(tmp_path, dados, "desenvolvimento") == []
    dados["extras"].pop()
    assert any("esperadas 10 perguntas fora do tema" in erro for erro in _validar(tmp_path, dados, "desenvolvimento"))


def _s4(tmp_path: Path, nome: str, dados: dict) -> Path:
    arquivo = tmp_path / f"{nome}.yaml"
    arquivo.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    return arquivo


def _carregar_s4(nome: str) -> dict:
    raiz = Path(__file__).resolve().parents[1] / "avaliacao" / "conjuntos" / "s4"
    return yaml.safe_load((raiz / f"{nome}.yaml").read_text(encoding="utf-8"))


def _conferir_todos(dados: dict) -> dict:
    for caso in dados["casos"]:
        caso["conferencia"]["status"] = "conferido"
    return dados


def test_conjuntos_s4_conferidos_sao_validos_e_pendencia_e_recusada(tmp_path: Path):
    # Os três conjuntos reais foram conferidos (#69): o validador passa nos três.
    assert validar_elegibilidade_s4() == []
    assert validar_triagem_s4() == []
    assert validar_roteamento_s4() == []
    # Uma conferência pendente continua sendo recusada.
    for nome, validar in (("elegibilidade", validar_elegibilidade_s4), ("triagem", validar_triagem_s4)):
        dados = _carregar_s4(nome)
        dados["casos"][0]["conferencia"]["status"] = "pendente"
        erros = validar(_s4(tmp_path, nome, dados))
        assert len(erros) == 1 and "conferencia.status" in erros[0]


def test_fonte_e_revisor_s4_obrigatorios(tmp_path: Path):
    triagem = _conferir_todos(_carregar_s4("triagem"))
    triagem["casos"][0]["fonte"] = ""
    erros = validar_triagem_s4(_s4(tmp_path, "triagem", triagem))
    assert any("t-001" in erro and "fonte" in erro for erro in erros)

    elegibilidade = _conferir_todos(_carregar_s4("elegibilidade"))
    elegibilidade["casos"][0]["conferencia"]["revisor"] = elegibilidade["casos"][0]["autor"]
    erros = validar_elegibilidade_s4(_s4(tmp_path, "elegibilidade", elegibilidade))
    assert any("e-001" in erro and "revisor deve ser diferente" in erro for erro in erros)


def test_s4_rejeita_fonte_sem_norma_e_dispositivo(tmp_path: Path):
    dados = _conferir_todos(_carregar_s4("elegibilidade"))
    dados["casos"][0]["fontes_por_beneficio"]["bpc"] = "a lei"
    erros = validar_elegibilidade_s4(_s4(tmp_path, "elegibilidade", dados))
    assert any("e-001" in erro and "fonte de 'bpc'" in erro for erro in erros)

    dados = _conferir_todos(_carregar_s4("triagem"))
    dados["casos"][0]["fonte"] = "a lei"
    erros = validar_triagem_s4(_s4(tmp_path, "triagem", dados))
    assert any("t-001" in erro and "fonte" in erro for erro in erros)


def test_s4_rejeita_beneficio_ou_situacao_desconhecidos(tmp_path: Path):
    dados = _conferir_todos(_carregar_s4("elegibilidade"))
    dados["beneficios"].remove("bpc")
    for caso in dados["casos"]:
        caso["esperado"].pop("bpc")
        caso["fontes_por_beneficio"].pop("bpc")
    erros = validar_elegibilidade_s4(_s4(tmp_path, "elegibilidade", dados))
    assert any("ids de regras/beneficios.json" in erro for erro in erros)

    dados = _conferir_todos(_carregar_s4("elegibilidade"))
    dados["casos"][0]["esperado"]["bpc"] = "sim"
    erros = validar_elegibilidade_s4(_s4(tmp_path, "elegibilidade", dados))
    assert any("e-001" in erro and "situação inválida" in erro for erro in erros)


def test_s4_rejeita_nivel_e_roteamento_desconhecidos(tmp_path: Path):
    dados = _conferir_todos(_carregar_s4("triagem"))
    dados["casos"][1]["nivel_esperado"] = "medio"
    erros = validar_triagem_s4(_s4(tmp_path, "triagem", dados))
    assert any("t-002" in erro and "nivel_esperado inválido" in erro for erro in erros)

    dados = _carregar_s4("roteamento")
    dados["casos"][0]["agente_esperado"] = "beneficio"
    dados["casos"][1]["tipo_esperado"] = "talvez"
    erros = validar_roteamento_s4(_s4(tmp_path, "roteamento", dados))
    assert any("r-001" in erro and "agente_esperado inválido" in erro for erro in erros)
    assert any("r-002" in erro and "tipo_esperado" in erro for erro in erros)


def test_s4_exige_cobertura_dos_quatro_niveis_de_triagem(tmp_path: Path):
    dados = _conferir_todos(_carregar_s4("triagem"))
    dados["casos"] = [caso for caso in dados["casos"] if caso["nivel_esperado"] != "sem_sinais_graves"]
    erros = validar_triagem_s4(_s4(tmp_path, "triagem", dados))
    assert any("falta caso" in erro and "sem_sinais_graves" in erro for erro in erros)


def test_elegibilidade_detecta_cada_limite_ausente(tmp_path: Path):
    dados = _carregar_s4("elegibilidade")
    # Deixa perfis e demais campos intactos, mas retira os valores que cobrem os cortes.
    for caso in dados["casos"]:
        perfil = caso["perfil"]
        if isinstance(perfil.get("renda_total"), (int, float)):
            perfil["renda_total"] += 0.37
        perfil["numero_pessoas"] = 1
    erros = validar_elegibilidade_s4(_s4(tmp_path, "sem-cortes", dados))
    assert any("exatamente no limite" in erro for erro in erros)
    assert any("um real acima" in erro for erro in erros)

    dados = _carregar_s4("elegibilidade")
    for caso in dados["casos"]:
        perfil = caso["perfil"]
        if isinstance(perfil.get("renda_total"), str) and "prefiro" in perfil["renda_total"].casefold():
            perfil["renda_total"] = 500
        for campo in ("renda_total", "numero_pessoas"):
            if perfil.get(campo) is None:
                perfil[campo] = 1
    erros = validar_elegibilidade_s4(_s4(tmp_path, "sem-incompletos", dados))
    assert any("prefiro não informar" in erro for erro in erros)
    assert any("perfil incompleto" in erro for erro in erros)

    dados = _conferir_todos(_carregar_s4("elegibilidade"))
    for caso in dados["casos"]:
        if caso["perfil"].get("renda_total") == "prefiro_nao_informar":
            caso["perfil"]["renda_total"] = "prefiro_informar"
    erros = validar_elegibilidade_s4(_s4(tmp_path, "valor-oposto", dados))
    assert any("prefiro não informar" in erro for erro in erros)


# --- s7-validacao-final, decisão 3: perguntas novas de "crime" em arquivo próprio ---
# Tudo fictício: as perguntas de verdade são escritas pela equipe, sem o Claude.


def _crime(total: int = 8) -> dict:
    perguntas = []
    for numero in range(1, total + 1):
        item = deepcopy(_dados("desenvolvimento")["perguntas"][0])
        item.update(
            id=f"dc-{numero:03d}",
            categoria="crime",
            pergunta=f"Pergunta fictícia de crime número {numero}, sobre um caso hipotético?",
            conferencia={"revisor": "Pessoa B", "fonte_conferida": "Referência fictícia conferida"},
            normas_aceitas=["Art. 1º da Lei fictícia 1/2000", "Arts. 2º e 3º da Lei fictícia 1/2000"],
        )
        perguntas.append(item)
    return {"versao": 1, "perguntas": perguntas}


def _validar_crime(tmp_path: Path, dados: dict) -> list[str]:
    for tipo in ("desenvolvimento", "oficial"):
        (tmp_path / f"{tipo}.yaml").write_text(yaml.safe_dump(_dados(tipo), allow_unicode=True), encoding="utf-8")
    arquivo = tmp_path / "desenvolvimento_crime.yaml"
    arquivo.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    return validar_desenvolvimento_crime(arquivo, tmp_path / "desenvolvimento.yaml", tmp_path / "oficial.yaml")


def test_crime_com_8_perguntas_conferidas_e_valido_e_nao_muda_o_desenvolvimento(tmp_path: Path):
    assert _validar_crime(tmp_path, _crime()) == []
    # O desenvolvimento.yaml continua com 15 perguntas e 10 extras.
    assert validar_conjunto(tmp_path / "desenvolvimento.yaml", "desenvolvimento") == []


def test_crime_com_menos_de_8_falha(tmp_path: Path):
    erros = _validar_crime(tmp_path, _crime(7))
    assert any("pelo menos 8 perguntas; encontradas 7" in erro for erro in erros)


def test_crime_exige_conferencia_por_outra_pessoa(tmp_path: Path):
    dados = _crime()
    del dados["perguntas"][0]["conferencia"]
    dados["perguntas"][1]["conferencia"]["revisor"] = dados["perguntas"][1]["autor"]
    erros = _validar_crime(tmp_path, dados)
    assert any("perguntas[1]: campo 'conferencia' obrigatório" in erro for erro in erros)
    assert any("perguntas[2]: revisor deve ser diferente do autor" in erro for erro in erros)


def test_crime_exige_categoria_crime_e_gabarito(tmp_path: Path):
    dados = _crime()
    dados["perguntas"][0]["categoria"] = "guarda"
    dados["perguntas"][1]["normas_aceitas"] = []
    erros = _validar_crime(tmp_path, dados)
    assert any("perguntas[1]: categoria deve ser 'crime'" in erro for erro in erros)
    assert any("perguntas[2]: campo 'normas_aceitas'" in erro for erro in erros)


def test_crime_exige_artigo_em_cada_norma_aceita(tmp_path: Path):
    # Lei ou código sem o artigo aceitaria qualquer trecho no top 5 e inflaria o recall@5.
    dados = _crime()
    dados["perguntas"][0]["normas_aceitas"] = ["Art. 1º da Lei fictícia 1/2000", "Lei fictícia 1/2000"]
    erros = _validar_crime(tmp_path, dados)
    assert any("perguntas[1]: normas_aceitas[2] sem artigo" in erro for erro in erros)
    assert not any("normas_aceitas[1]" in erro for erro in erros)


def test_crime_nao_repete_id_do_desenvolvimento(tmp_path: Path):
    dados = _crime()
    dados["perguntas"][0]["id"] = _dados("desenvolvimento")["perguntas"][0]["id"]
    erros = _validar_crime(tmp_path, dados)
    assert any("já existe em desenvolvimento.yaml" in erro for erro in erros)


def test_crime_igual_a_oficial_falha_sem_mostrar_a_oficial(tmp_path: Path):
    oficial = _dados("oficial")["perguntas"][4]["pergunta"]
    dados = _crime()
    dados["perguntas"][2]["pergunta"] = "  " + oficial.upper() + " "
    erros = _validar_crime(tmp_path, dados)
    assert any("perguntas[3]: pergunta igual a uma do conjunto oficial" in erro for erro in erros)
    assert not any(oficial in erro or oficial.upper() in erro for erro in erros)


def test_crime_pela_linha_de_comando(tmp_path: Path):
    import subprocess
    import sys

    _validar_crime(tmp_path, _crime())
    raiz = Path(__file__).resolve().parents[1]
    comando = [sys.executable, "-m", "scripts.validar_conjuntos", "crime", "--diretorio", str(tmp_path)]
    resultado = subprocess.run(comando, cwd=raiz, capture_output=True, text=True)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "Conjunto válido: perguntas de desenvolvimento de crime" in resultado.stdout


def test_arquivo_de_crime_do_repositorio_e_valido_quando_existe():
    import pytest

    from scripts.validar_conjuntos import ARQUIVO_DESENVOLVIMENTO_CRIME

    if not ARQUIVO_DESENVOLVIMENTO_CRIME.is_file():
        pytest.skip("avaliacao/conjuntos/desenvolvimento_crime.yaml ainda não foi escrito pela equipe (#226)")
    assert validar_desenvolvimento_crime() == []
