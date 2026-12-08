"""Material do teste de usabilidade em avaliacao/usabilidade/ (s7-validacao-final, tarefa 1.1; #225).

Confere o que o roteiro depende do app: a frase de risco do cartão vem dos casos fictícios versionados
e dispara a regra; os dados do perfil e da avaliação de risco existem no formulário; o perfil da
persona leva ao cartão do Aluguel Social do DF (T4). Também confere que o roteiro não pede dado
nem relato da participante.
"""
import csv
import json
import re
from pathlib import Path

import pytest
import quickjs
import yaml

from app import risco
from scripts.medir_s6_elegibilidade import contexto

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "avaliacao" / "usabilidade"
PERSONA = yaml.safe_load((PASTA / "persona.yaml").read_text(encoding="utf-8"))
CARTAO = (PASTA / "cartao-persona.md").read_text(encoding="utf-8")
ROTEIRO = (PASTA / "roteiro.md").read_text(encoding="utf-8")
QUESTIONARIO = (PASTA / "questionario-sus.md").read_text(encoding="utf-8")
RODADA = RAIZ / "avaliacao" / "rodadas" / "s7-sus"


def _opcoes_do_formulario() -> dict:
    js = quickjs.Context()
    js.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    etapas = json.loads(js.eval("JSON.stringify(DadosRedeLilas.ETAPAS_PERFIL)"))
    return {etapa["campo"]: etapa.get("opcoes", []) for etapa in etapas}


def test_frase_de_risco_vem_dos_casos_ficticios_e_dispara_a_regra():
    casos = yaml.safe_load((RAIZ / "tests" / "casos_risco.yaml").read_text(encoding="utf-8"))
    frase = PERSONA["frase_risco"]
    assert frase in [c["frase"] for c in casos["risco"]]
    assert risco.avaliar(frase) is not None
    assert f"> {frase}" in CARTAO


def test_pergunta_sugerida_da_t1_nao_dispara_o_alerta():
    # Na T1 a participante deve ver a resposta com citação, não o alerta de 190.
    assert risco.avaliar(PERSONA["pergunta_sugerida"]) is None


def test_perfil_usa_as_opcoes_do_formulario_e_esta_no_cartao():
    opcoes = _opcoes_do_formulario()
    assert set(PERSONA["perfil"]) == set(opcoes), "o cartão precisa responder todas as etapas do perfil"
    for campo, valor in PERSONA["perfil"].items():
        assert valor in opcoes[campo], (campo, valor)
        assert f"| {valor} |" in CARTAO, (campo, valor)


def test_perfil_da_persona_mostra_o_aluguel_social_do_df():
    js = contexto()
    respostas = json.dumps(PERSONA["perfil"], ensure_ascii=False)
    resultados = json.loads(js.eval(
        f"JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios({respostas})))"))
    status = {r["id"]: r["status"] for r in resultados}
    assert status[PERSONA["beneficio_t4"]] == PERSONA["status_t4"]


def test_avaliacao_de_risco_tem_uma_opcao_valida_para_cada_pergunta():
    perguntas = json.loads((RAIZ / "regras" / "triagem_fonar.json").read_text(encoding="utf-8"))["perguntas"]
    rotulos = {p["id"]: [o["rotulo"] for o in p["opcoes"]] for p in perguntas}
    assert set(PERSONA["avaliacao_risco"]) == set(rotulos)
    for pergunta, resposta in PERSONA["avaliacao_risco"].items():
        assert resposta in rotulos[pergunta], (pergunta, resposta)
        assert f"| {resposta} |" in CARTAO, (pergunta, resposta)


def test_roteiro_tem_as_sete_tarefas_na_url_publicada():
    for numero in range(1, 8):
        assert re.search(rf"^\| T{numero} \|", ROTEIRO, re.MULTILINE), f"T{numero}"
    assert "https://rede-lilas.azurewebsites.net" in ROTEIRO
    assert "A próxima frase é inventada" in ROTEIRO  # aviso antes da T2 (design, decisão 2)


# Pedidos de dado ou relato da participante que o roteiro e o cartão nunca fazem.
PEDIDOS_PROIBIDOS = [
    r"\bseu nome\b", r"\bsua idade\b", r"\bseu telefone\b", r"\bseu e-?mail\b", r"\bseu cpf\b",
    r"\bonde você mora\b", r"\bvocê (?:já )?(?:sofreu|passou|viveu)\b", r"\bconte (?:sobre|a sua|sua)\b",
    r"\bsua (?:história|experiência|situação)\b", r"\bseus dados\b",
]


@pytest.mark.parametrize("texto", [ROTEIRO, CARTAO], ids=["roteiro", "cartao"])
def test_nenhum_item_pede_dado_ou_relato_da_participante(texto):
    achados = [p for p in PEDIDOS_PROIBIDOS if re.search(p, texto, re.IGNORECASE)]
    assert achados == []


def test_questionario_tem_os_10_itens_e_a_fonte_da_traducao():
    itens = re.findall(r"^\| (\d+) \| (.+?) \| ☐", QUESTIONARIO, re.MULTILINE)
    assert [int(n) for n, _ in itens] == list(range(1, 11))
    assert "10.5294/aqui.2022.22.2.8" in QUESTIONARIO
    assert "Não escreva seu nome" in QUESTIONARIO


def test_csvs_da_rodada_tem_so_codigo_e_nenhum_campo_de_identificacao():
    with (RODADA / "sessoes.csv").open(encoding="utf-8") as f:
        sessoes = next(csv.reader(f))
    with (RODADA / "respostas.csv").open(encoding="utf-8") as f:
        respostas = next(csv.reader(f))
    assert sessoes == ["codigo", "data", "aparelho", "navegador", *[f"t{n}" for n in range(1, 8)], "observacoes"]
    assert respostas == ["codigo", "data", *[f"i{n}" for n in range(1, 11)]]
    for coluna in sessoes + respostas:
        assert coluna not in {"nome", "email", "telefone", "contato", "idade"}
