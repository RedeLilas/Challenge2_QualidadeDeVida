"""Testes do perfil local da usuária e integração com benefícios em QuickJS (s3-frontend-e-perfil, tarefa 2.1)."""

import json
import re
from pathlib import Path

import pytest
import quickjs

RAIZ = Path(__file__).resolve().parents[1]
CAMPOS_OBRIGATORIOS_SPEC = {
    "ra",
    "renda",
    "pessoas_casa",
    "cadunico",
    "inss",
    "filhos",
    "medida_protetiva",
    "idade",
    "estado_civil",
}


@pytest.fixture
def js():
    contexto = quickjs.Context()
    # Mock simples de localStorage em memória para testar leitura, escrita e remoção
    contexto.eval(
        """
        var _banco = {};
        var localStorage = {
          getItem: function (k) { return Object.prototype.hasOwnProperty.call(_banco, k) ? _banco[k] : null; },
          setItem: function (k, v) { _banco[k] = String(v); },
          removeItem: function (k) { delete _banco[k]; },
          _chaves: function () { return Object.keys(_banco); }
        };
        """
    )
    contexto.eval((RAIZ / "web" / "perfil.js").read_text(encoding="utf-8"))
    contexto.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    contexto.eval((RAIZ / "web" / "beneficios.js").read_text(encoding="utf-8"))
    regras_json = (RAIZ / "regras" / "beneficios.json").read_text(encoding="utf-8")
    contexto.eval(f"var REGRAS = {regras_json};")
    return contexto


def test_chave_de_armazenamento_eh_unica_e_neutra(js):
    chave = js.eval("Perfil.CHAVE")
    assert isinstance(chave, str) and chave.strip()
    for termo_sensivel in ("violencia", "violência", "mulher", "denuncia", "denúncia", "lilas", "lilás", "rede", "agressor"):
        assert termo_sensivel not in chave.lower()


def test_formulario_cobre_todos_os_campos_da_spec_com_prefiro_nao_informar_e_sem_documentos(js):
    campos_perfil = set(json.loads(js.eval("JSON.stringify(Perfil.CAMPOS)")))
    assert CAMPOS_OBRIGATORIOS_SPEC <= campos_perfil

    etapas = json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL)"))
    campos_etapas = {etapa["campo"] for etapa in etapas}
    assert CAMPOS_OBRIGATORIOS_SPEC <= campos_etapas

    for etapa in etapas:
        opcoes_lower = [op.lower() for op in etapa["opcoes"]]
        assert "prefiro não informar" in opcoes_lower, f"Campo {etapa['campo']} sem opção 'Prefiro não informar'"
        pergunta_lower = etapa["pergunta"].lower()
        assert "cpf" not in pergunta_lower
        assert "seu nome" not in pergunta_lower
        # Palavra inteira: "urgência" contém "rg" e não pede documento.
        assert not re.search(r"\brg\b", pergunta_lower)


def test_salvar_ler_e_apagar_usa_uma_unica_chave(js):
    perfil_exemplo = {
        "ra": "Ceilândia",
        "moradia": "Preciso sair de casa com urgência para me proteger",
        "renda": "Até R$ 600 por mês",
        "pessoas_casa": "3 pessoas",
        "filhos": "Sim, crianças de 0 a 6 anos",
        "idade": "30 a 59 anos",
        "estado_civil": "Casada ou em união estável",
        "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
        "inss": "Trabalho com carteira assinada (CLT)",
        "medida_protetiva": "Sim, já tenho medida protetiva concedida pelo juiz",
    }
    js.eval(f"Perfil.salvar({json.dumps(perfil_exemplo)});")

    chaves = json.loads(js.eval("JSON.stringify(localStorage._chaves())"))
    assert chaves == [js.eval("Perfil.CHAVE")]

    lido = json.loads(js.eval("JSON.stringify(Perfil.ler())"))
    for campo, valor in perfil_exemplo.items():
        assert lido[campo] == valor
    assert js.eval("Perfil.completo(Perfil.ler())") is True

    # Apagar remove apenas a chave do perfil
    js.eval("localStorage.setItem('outra_chave_qualquer', '1');")
    vazio = json.loads(js.eval("JSON.stringify(Perfil.apagar())"))
    assert all(v == "" for v in vazio.values())
    assert js.eval("Perfil.completo(Perfil.ler())") is False
    assert json.loads(js.eval("JSON.stringify(localStorage._chaves())")) == ["outra_chave_qualquer"]


def test_prefiro_nao_informar_conta_como_preenchido_sem_inventar_valor(js):
    respostas = {campo: "Prefiro não informar" for campo in CAMPOS_OBRIGATORIOS_SPEC}
    js.eval(f"var salvo = Perfil.salvar({json.dumps(respostas)});")

    assert js.eval("Perfil.completo(salvo)") is True
    for campo in CAMPOS_OBRIGATORIOS_SPEC:
        assert js.eval(f"Perfil.valorUtil(salvo, {json.dumps(campo)})") is None

    # Na conversão para Beneficios.avaliar, nenhum valor numérico ou booleano é inventado
    entrada = json.loads(js.eval("JSON.stringify(Perfil.paraAvaliacaoBeneficios(salvo))"))
    for chave, valor in entrada.items():
        assert valor == "prefiro_nao_informar", f"Valor inventado em {chave}: {valor!r}"

    avaliacao = json.loads(
        js.eval("JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios(salvo)))")
    )
    por_id = {b["id"]: b for b in avaliacao}
    assert por_id["bolsa_familia"]["status"] == "faltam_informacoes"
    assert por_id["bpc"]["status"] == "faltam_informacoes"
    assert por_id["aluguel_social_df"]["status"] == "faltam_informacoes"
    assert por_id["auxilio_aluguel"]["status"] == "depende_decisao_judicial"


def test_acima_de_dois_salarios_minimos_nunca_aprova_por_engano(js):
    respostas = {
        "ra": "Ceilândia",
        "moradia": "Preciso sair de casa com urgência para me proteger",
        "renda": "Acima de 2 salários mínimos",
        "pessoas_casa": "4 pessoas",
        "filhos": "Não tenho filhos ou dependentes",
        "idade": "30 a 59 anos",
        "estado_civil": "Casada ou em união estável",
        "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
        "inss": "Trabalho com carteira assinada (CLT)",
        "medida_protetiva": "Sim, já tenho medida protetiva concedida pelo juiz",
    }
    js.eval(f"var salvoRendaAlta = Perfil.salvar({json.dumps(respostas)});")
    avaliacao = json.loads(
        js.eval("JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios(salvoRendaAlta)))")
    )
    por_id = {b["id"]: b for b in avaliacao}
    assert por_id["bolsa_familia"]["status"] == "nao_aplicavel"
    assert por_id["bpc"]["status"] == "nao_aplicavel"
    assert por_id["aluguel_social_df"]["status"] == "nao_aplicavel"

    # Com 5 ou mais pessoas, não aprova nem nega: R$ 3.500 para 5 pessoas dá R$ 700 por pessoa, dentro do
    # limite de R$ 810,50 do Aluguel Social (#217).
    respostas["pessoas_casa"] = "5 ou mais pessoas"
    avaliacao = json.loads(
        js.eval(f"JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios({json.dumps(respostas)})))")
    )
    assert {b["id"]: b["status"] for b in avaliacao}["aluguel_social_df"] == "faltam_informacoes"
    assert "provavel" not in {b["status"] for b in avaliacao}


# --- Renda por faixa (#217) -----------------------------------------------------------------------

PERFIL_DA_FAIXA = {
    "ra": "Ceilândia",
    "moradia": "Preciso sair de casa com urgência para me proteger",
    "filhos": "Não tenho filhos ou dependentes",
    "idade": "65 anos ou mais",
    "estado_civil": "Solteira (namoro ou ex-namorado)",
    "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
    "inss": "Desempregada / sem renda própria",
    "medida_protetiva": "Sim, já tenho medida protetiva concedida pelo juiz",
    "deficiencia": "Não",
    "boletim_ocorrencia": "Sim",
    "acompanhamento_psicossocial": "Sim",
}
ATE_600 = "Até R$ 600 por mês"
ATE_1_SM = "De R$ 601 a R$ 1.621 (até 1 salário mínimo)"
ATE_2_SM = "De R$ 1.622 a R$ 3.242 (até 2 salários mínimos)"


def _avaliar_formulario(js, renda, pessoas):
    perfil = json.dumps({**PERFIL_DA_FAIXA, "renda": renda, "pessoas_casa": pessoas})
    avaliacao = json.loads(
        js.eval(f"JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios(Perfil.salvar({perfil}))))")
    )
    return {b["id"]: b for b in avaliacao}


@pytest.mark.parametrize(
    "beneficio, pessoas, faixa, renda_exata",
    [
        ("bpc", "Moro sozinha (1 pessoa)", ATE_600, "300"),
        ("bpc", "2 pessoas", ATE_1_SM, "700"),
        ("bolsa_familia", "3 pessoas", ATE_1_SM, "650"),
    ],
)
def test_faixa_que_cruza_o_limite_pede_a_renda_em_vez_de_negar(js, beneficio, pessoas, faixa, renda_exata):
    pela_faixa = _avaliar_formulario(js, faixa, pessoas)[beneficio]
    assert pela_faixa["status"] == "faltam_informacoes"
    assert any("renda total aproximada" in f for f in pela_faixa["falta"])
    assert not any("número de pessoas" in f for f in pela_faixa["falta"])
    assert any("opções marcadas" in m for m in pela_faixa["motivos"])
    assert _avaliar_formulario(js, renda_exata, pessoas)[beneficio]["status"] == "provavel"


@pytest.mark.parametrize(
    "beneficio, pessoas, faixa, esperado",
    [
        # A faixa inteira acima do limite continua negando; a faixa inteira abaixo continua aprovando.
        ("bolsa_familia", "2 pessoas", ATE_1_SM, "nao_aplicavel"),
        ("bpc", "Moro sozinha (1 pessoa)", ATE_1_SM, "nao_aplicavel"),
        ("bpc", "4 pessoas", ATE_1_SM, "provavel"),
        ("bolsa_familia", "3 pessoas", ATE_600, "provavel"),
        ("aluguel_social_df", "Moro sozinha (1 pessoa)", ATE_2_SM, "provavel"),
        ("aluguel_social_df", "4 pessoas", "Acima de 2 salários mínimos", "nao_aplicavel"),
    ],
)
def test_faixa_que_nao_cruza_o_limite_decide_sozinha(js, beneficio, pessoas, faixa, esperado):
    assert _avaliar_formulario(js, faixa, pessoas)[beneficio]["status"] == esperado


def test_cinco_ou_mais_pessoas_pede_o_numero_em_vez_de_negar(js):
    # R$ 1.500 dá R$ 300 por pessoa com 5 (acima de R$ 218) e R$ 214 com 7.
    sem_numero = _avaliar_formulario(js, "1500", "5 ou mais pessoas")["bolsa_familia"]
    assert sem_numero["status"] == "faltam_informacoes"
    assert any("número de pessoas" in f for f in sem_numero["falta"])
    assert not any("renda total" in f for f in sem_numero["falta"])
    assert _avaliar_formulario(js, "1500", "7")["bolsa_familia"]["status"] == "provavel"
    assert _avaliar_formulario(js, "1500", "5")["bolsa_familia"]["status"] == "nao_aplicavel"


def test_nenhuma_faixa_do_formulario_nega_o_que_algum_valor_dela_aprova(js):
    """Cada faixa × número de pessoas contra valores exatos dentro da faixa (o rótulo diz os limites)."""
    amostras = {
        "Sem renda no momento": [0],
        "Até R$ 218 por mês": [1, 100, 218],
        ATE_600: [1, 219, 300, 405, 600],
        ATE_1_SM: [601, 650, 810, 1000, 1300, 1621],
        ATE_2_SM: [1622, 2000, 2500, 3242],
        "Acima de 2 salários mínimos": [3243, 4000, 4052, 4100, 20000],
    }
    etapas = {e["campo"]: e for e in json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL)"))}
    assert set(amostras) == set(etapas["renda"]["opcoes"]) - {"Prefiro não informar"}
    numeros = {
        "Moro sozinha (1 pessoa)": [1], "2 pessoas": [2], "3 pessoas": [3], "4 pessoas": [4],
        "5 ou mais pessoas": [5, 6, 7, 10, 15, 20],
    }
    assert set(numeros) == set(etapas["pessoas_casa"]["opcoes"]) - {"Prefiro não informar"}
    for pessoas, quantas in numeros.items():
        for faixa, valores in amostras.items():
            pela_faixa = _avaliar_formulario(js, faixa, pessoas)
            avaliados = [_avaliar_formulario(js, str(v), str(n)) for v in valores for n in quantas]
            for beneficio, item in pela_faixa.items():
                exatos = {a[beneficio]["status"] for a in avaliados}
                if item["status"] != "faltam_informacoes":
                    assert exatos == {item["status"]}, (beneficio, pessoas, faixa)
                else:
                    assert len(exatos) > 1, (beneficio, pessoas, faixa)


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("650", 650), (" 1500 ", 1500), ("1.500", 1500), ("R$ 1.500,90", 1500), ("405,25", 405), ("0", 0),
        # "1.5" pode ser R$ 1.500 digitado pela metade: não vira R$ 1,50.
        ("1.5", None), ("", None), ("abc", None), ("-300", None), ("600 a 700", None),
    ],
)
def test_valor_de_renda_digitado(js, texto, esperado):
    assert js.eval(f'Perfil.valorDigitado("renda", {json.dumps(texto)})') == esperado


@pytest.mark.parametrize("texto, esperado", [("7", 7), (" 12 ", 12), ("0", None), ("", None), ("1.500", None), ("sete", None)])
def test_numero_de_pessoas_digitado(js, texto, esperado):
    assert js.eval(f'Perfil.valorDigitado("pessoas_casa", {json.dumps(texto)})') == esperado


@pytest.mark.parametrize("renda, esperado", [("1500", "cerca de R$ 1.500"), ("0", "cerca de R$ 0"), (ATE_600, ATE_600), ("", "")])
def test_texto_da_renda_para_a_tela(js, renda, esperado):
    assert js.eval(f"Perfil.textoDaRenda({json.dumps(renda)})") == esperado


def test_mapeamento_explicito_de_cadunico_e_medida_protetiva(js):
    desatualizado = json.loads(
        js.eval(
            'JSON.stringify(Perfil.paraAvaliacaoBeneficios({ cadunico: "Sim, mas está desatualizado ou inclui o agressor", medida_protetiva: "Já pedi medida protetiva ou fiz Boletim de Ocorrência" }))'
        )
    )
    assert desatualizado["cadunico"] is False
    assert desatualizado["medida_protetiva"] is False

    nao_sei = json.loads(
        js.eval('JSON.stringify(Perfil.paraAvaliacaoBeneficios({ cadunico: "Não sei se tenho" }))')
    )
    assert nao_sei["cadunico"] == "prefiro_nao_informar"


def test_novas_etapas_de_beneficios_no_formulario_e_opcoes_atualizadas(js):
    etapas = json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL)"))
    campos = [e["campo"] for e in etapas]
    assert len(etapas) == 13
    assert campos[-4:] == [
        "medida_protetiva",
        "deficiencia",
        "boletim_ocorrencia",
        "acompanhamento_psicossocial",
    ]

    por_campo = {e["campo"]: e for e in etapas}
    assert "Sim, filho(a) ou dependente com deficiência" not in por_campo["filhos"]["opcoes"]
    assert por_campo["medida_protetiva"]["opcoes"] == [
        "Sim, já tenho medida protetiva concedida pelo juiz",
        "Já pedi medida protetiva e aguardo decisão",
        "Não pedi medida protetiva",
        "Prefiro não informar",
    ]
    assert por_campo["deficiencia"]["opcoes"] == [
        "Sim, eu tenho deficiência",
        "Sim, um(a) dependente tem deficiência",
        "Não",
        "Prefiro não informar",
    ]


def test_conversao_de_perfil_antigo_e_derivacao_de_moradia(js):
    # Perfil antigo com 10 etapas: filho com deficiência + opção ambígua de medida/BO
    perfil_antigo = {
        "ra": "Ceilândia",
        "moradia": "Preciso sair de casa com urgência para me proteger",
        "renda": "Até R$ 600 por mês",
        "pessoas_casa": "3 pessoas",
        "filhos": "Sim, filho(a) ou dependente com deficiência",
        "idade": "30 a 59 anos",
        "estado_civil": "Casada ou em união estável",
        "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
        "inss": "Trabalho com carteira assinada (CLT)",
        "medida_protetiva": "Já pedi medida protetiva ou fiz Boletim de Ocorrência",
    }
    js.eval(f"localStorage.setItem(Perfil.CHAVE, {json.dumps(json.dumps(perfil_antigo))});")

    lido = json.loads(js.eval("JSON.stringify(Perfil.ler())"))
    assert js.eval("Perfil.completo(Perfil.ler())") is True
    assert lido["filhos"] == "Prefiro não informar"
    assert lido["deficiencia"] == "Sim, um(a) dependente tem deficiência"
    assert lido["medida_protetiva"] == "Já pedi medida protetiva e aguardo decisão"
    assert lido["boletim_ocorrencia"] == ""

    aval = json.loads(js.eval("JSON.stringify(Perfil.paraAvaliacaoBeneficios(Perfil.ler()))"))
    assert aval["deficiencia"] is True
    assert aval["medida_protetiva"] is False
    assert aval["boletim_ocorrencia"] == "prefiro_nao_informar"
    assert aval["acompanhamento_psicossocial"] == "prefiro_nao_informar"
    assert aval["necessidade_moradia"] is True

    # Perfil antigo com "Ainda não fiz BO nem pedi medida protetiva"
    perfil_sem_bo = {
        **perfil_antigo,
        "filhos": "Não tenho filhos ou dependentes",
        "medida_protetiva": "Ainda não fiz BO nem pedi medida protetiva",
        "moradia": "Moro em imóvel próprio em segurança",
    }
    js.eval(f"localStorage.setItem(Perfil.CHAVE, {json.dumps(json.dumps(perfil_sem_bo))});")
    lido_sem_bo = json.loads(js.eval("JSON.stringify(Perfil.ler())"))
    assert lido_sem_bo["medida_protetiva"] == "Não pedi medida protetiva"
    assert lido_sem_bo["boletim_ocorrencia"] == "Não"

    aval_sem_bo = json.loads(js.eval("JSON.stringify(Perfil.paraAvaliacaoBeneficios(Perfil.ler()))"))
    assert aval_sem_bo["medida_protetiva"] is False
    assert aval_sem_bo["boletim_ocorrencia"] is False
    assert aval_sem_bo["necessidade_moradia"] is False

    # Demais derivações de moradia
    alugado = json.loads(
        js.eval('JSON.stringify(Perfil.paraAvaliacaoBeneficios({ moradia: "Moro em imóvel alugado ou cedido sem o agressor" }))')
    )
    assert alugado["necessidade_moradia"] is True
    nao_inf = json.loads(
        js.eval('JSON.stringify(Perfil.paraAvaliacaoBeneficios({ moradia: "Prefiro não informar" }))')
    )
    assert nao_inf["necessidade_moradia"] == "prefiro_nao_informar"




# --- s6-ajustes-perfil, tarefa 2.2: Localização só por RA, sem CEP ---


def _perfil_antigo(js, ra):
    js.eval(f"localStorage.setItem(Perfil.CHAVE, JSON.stringify({{ ra: {json.dumps(ra)}, renda: 'Sem renda no momento' }}));")
    lido = json.loads(js.eval("JSON.stringify(Perfil.ler())"))
    guardado = js.eval("localStorage.getItem(Perfil.CHAVE)")
    return lido, guardado


@pytest.mark.parametrize("cep", ["72215-110", "70000-000", "73699-999", "72215110", "72.215-110"])
def test_perfil_antigo_com_cep_do_df_fica_sem_ra_e_sem_cep(js, cep):
    lido, guardado = _perfil_antigo(js, cep)
    assert lido["ra"] == ""
    assert lido["renda"] == "Sem renda no momento"
    digitos = re.sub(r"\D", "", cep)
    assert digitos not in re.sub(r"\D", "", guardado) and cep not in guardado


@pytest.mark.parametrize("cep", ["74000-000", "72800-000", "01310-100"])
def test_perfil_antigo_com_cep_de_fora_vira_fora_do_df(js, cep):
    lido, guardado = _perfil_antigo(js, cep)
    assert lido["ra"] == "Moro fora do Distrito Federal"
    assert cep not in guardado


@pytest.mark.parametrize("ra", ["Ceilândia", "Outra RA do DF", "Prefiro não informar", "Moro fora do Distrito Federal"])
def test_perfil_sem_cep_nao_muda(js, ra):
    lido, _ = _perfil_antigo(js, ra)
    assert lido["ra"] == ra


def test_faixas_de_cep_do_perfil_sao_as_da_tabela_do_df(js):
    import csv

    with (RAIZ / "dados" / "cep_ra_df.csv").open(encoding="utf-8") as arquivo:
        faixas = [[int(re.sub(r"\D", "", l["cep_inicio"])), int(re.sub(r"\D", "", l["cep_fim"]))] for l in csv.DictReader(arquivo)]
    codigo = (RAIZ / "web" / "perfil.js").read_text(encoding="utf-8")
    bloco = re.search(r"var FAIXAS_CEP_DF = \[(.*?)\];", codigo, re.S).group(1)
    no_perfil = [[int(a), int(b)] for a, b in re.findall(r"\[(\d+), (\d+)\]", bloco)]
    assert no_perfil == faixas


def test_etapa_localizacao_tem_as_37_ras_e_nao_pede_cep(js):
    etapa = json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL[0])"))
    ras = json.loads(js.eval("JSON.stringify(DadosRedeLilas.RAS_DF)"))
    assert etapa["campo"] == "ra" and etapa["tipo"] == "select_E_opcoes"
    assert len(ras) == 37
    assert etapa["opcoes"] == ras + ["Moro fora do Distrito Federal", "Prefiro não informar"]
    assert "Outra RA do DF" not in etapa["opcoes"]
    for texto in (etapa["pergunta"], etapa["ajuda"], etapa["motivo"]):
        assert "CEP" not in texto or "Não pedimos" in texto


# #195: o navegador pode recusar o armazenamento (ex.: "Bloquear Todos os Cookies" no Safari).
def test_pode_salvar_com_armazenamento_normal_e_nao_deixa_rastro(js):
    assert js.eval("Perfil.podeSalvar()") is True
    assert json.loads(js.eval("JSON.stringify(localStorage._chaves())")) == []


def test_nao_pode_salvar_quando_o_navegador_recusa(js):
    js.eval(
        """
        var bloqueado = {
          getItem: function () { return null; },
          setItem: function () { throw new Error("SecurityError"); },
          removeItem: function () {}
        };
        """
    )
    assert js.eval("Perfil.podeSalvar(bloqueado)") is False
