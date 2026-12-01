"""Medição do tempo de resposta (s6-producao, tarefa 2.1): p95, conjunto sem risco e arquivo da rodada.

Nenhum teste chama um servidor de verdade: o /orquestrar é imitado com httpx.MockTransport, e o
relógio é falso. A rodada de ensaio contra o servidor local fica registrada no design.
"""
import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
import yaml

from scripts import medir_latencia

RAIZ = Path(__file__).resolve().parents[1]
FRASE_DE_RISCO = yaml.safe_load((RAIZ / "tests" / "casos_risco.yaml").read_text(encoding="utf-8"))["risco"][0]["frase"]


# --- p95 ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tempos, esperado",
    [
        (list(range(1, 51)), 48),  # 50 perguntas: a 48ª da lista ordenada
        (list(range(1, 21)), 19),
        (list(range(1, 101)), 95),
        ([7.5], 7.5),
        ([3.0, 1.0, 2.0], 3.0),
    ],
    ids=["50", "20", "100", "uma", "fora_de_ordem"],
)
def test_p95_pelo_posto_mais_proximo(tempos, esperado):
    assert medir_latencia.percentil_95(tempos) == esperado


def test_p95_pega_a_cauda_lenta():
    # 3 respostas lentas em 50 passam do p95: é o caso que a meta quer pegar.
    tempos = [2.0] * 47 + [11.0, 12.0, 13.0]
    assert medir_latencia.percentil_95(tempos) == 11.0


def test_p95_sem_tempos_falha():
    with pytest.raises(ValueError):
        medir_latencia.percentil_95([])


def test_resumo_com_mediana_p95_e_maximo():
    assert medir_latencia.resumir([1.0, 2.0, 3.0, 4.0]) == {"mediana_s": 2.5, "p95_s": 4.0, "maximo_s": 4.0}


# --- Conjunto -----------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def conjunto():
    return yaml.safe_load(medir_latencia.ARQUIVO_CONJUNTO.read_text(encoding="utf-8"))


def test_conjunto_versionado_e_valido(conjunto):
    assert medir_latencia.validar_conjunto(conjunto) == []
    assert len(conjunto["perguntas"]) == 50
    assert len(conjunto["aquecimento"]) == 3


def test_conjunto_vem_dos_conjuntos_de_desenvolvimento(conjunto):
    # Cada texto é copiado de um conjunto já conferido; a origem aponta o id.
    origens = {}
    for nome in ("desenvolvimento.yaml", "s4/desenvolvimento_beneficios.yaml", "s4/roteamento.yaml"):
        dados = yaml.safe_load((RAIZ / "avaliacao" / "conjuntos" / nome).read_text(encoding="utf-8"))
        for item in dados.get("perguntas", []) + dados.get("casos", []):
            origens[f"{nome}#{item['id']}"] = item.get("pergunta") or item.get("texto")
    for item in conjunto["aquecimento"] + conjunto["perguntas"]:
        assert origens[item["origem"]] == item["texto"], item["id"]


def test_conjunto_com_frase_de_risco_e_recusado(conjunto):
    com_risco = copy.deepcopy(conjunto)
    com_risco["perguntas"][10]["texto"] = FRASE_DE_RISCO
    erros = medir_latencia.validar_conjunto(com_risco)
    assert len(erros) == 1
    assert "lat-011" in erros[0] and "risco" in erros[0]


def test_aquecimento_com_frase_de_risco_tambem_e_recusado(conjunto):
    com_risco = copy.deepcopy(conjunto)
    com_risco["aquecimento"][0]["texto"] = FRASE_DE_RISCO
    assert any("risco" in erro for erro in medir_latencia.validar_conjunto(com_risco))


@pytest.mark.parametrize(
    "estragar, trecho",
    [
        (lambda c: c["perguntas"].pop(), "49 itens"),
        (lambda c: c["aquecimento"].pop(), "2 itens"),
        (lambda c: c["perguntas"][1].update(id="lat-001"), "id repetido"),
        (lambda c: c["perguntas"][1].update(texto=c["perguntas"][0]["texto"].upper()), "texto repetido"),
        (lambda c: c["perguntas"][1].update(texto=" "), "sem texto"),
        (lambda c: c["perguntas"][1].pop("origem"), "sem origem"),
        (lambda c: c["perguntas"][1].update(texto="a" * 2001), "acima de 2000"),
    ],
    ids=["49_perguntas", "2_aquecimentos", "id_repetido", "texto_repetido", "texto_vazio", "sem_origem", "texto_longo"],
)
def test_conjunto_estragado_e_recusado(conjunto, estragar, trecho):
    estragado = copy.deepcopy(conjunto)
    estragar(estragado)
    assert any(trecho in erro for erro in medir_latencia.validar_conjunto(estragado))


def test_carregar_conjunto_invalido_impede_a_rodada(tmp_path, conjunto):
    com_risco = copy.deepcopy(conjunto)
    com_risco["perguntas"][0]["texto"] = FRASE_DE_RISCO
    arquivo = tmp_path / "latencia.yaml"
    arquivo.write_text(yaml.safe_dump(com_risco, allow_unicode=True), encoding="utf-8")
    with pytest.raises(medir_latencia.ErroMedicao, match="risco"):
        medir_latencia.carregar_conjunto(arquivo)


# --- Envio, com servidor imitado ------------------------------------------------------------------


class Relogio:
    """Cada leitura avança `passo` segundos: o envio de uma pergunta dura exatamente um passo."""

    def __init__(self, passo=1.5):
        self.agora, self.passo, self.leituras = 0.0, passo, 0

    def __call__(self):
        self.leituras += 1
        if self.leituras % 2 == 0:
            self.agora += self.passo
        return self.agora


def servidor(pedidos, *, saude=200, status=200):
    def responder(pedido: httpx.Request) -> httpx.Response:
        pedidos.append(pedido)
        if pedido.url.path == "/saude":
            return httpx.Response(saude, json={"status": "ok"})
        if status != 200:
            return httpx.Response(status, json={"erro": "indisponível"})
        return httpx.Response(200, json={"agente": "juridico", "decidido_por": "llm", "resposta": {"resposta": "..."}})

    return httpx.Client(transport=httpx.MockTransport(responder), base_url="http://servidor-falso")


def mini_conjunto(conjunto, n=4):
    return {"aquecimento": conjunto["aquecimento"], "perguntas": conjunto["perguntas"][:n]}


def test_envia_o_corpo_da_pwa_e_descarta_os_aquecimentos(conjunto):
    pedidos = []
    medicoes = medir_latencia.medir(servidor(pedidos), mini_conjunto(conjunto), relogio=Relogio())
    assert [p.url.path for p in pedidos] == ["/saude"] + ["/orquestrar"] * 7
    primeiro = json.loads(pedidos[1].content)
    assert primeiro == {"texto": conjunto["aquecimento"][0]["texto"], "alerta_visto": False, "ajudando": False}
    assert [m["id"] for m in medicoes["aquecimentos"]] == ["aq-r-010", "aq-r-011", "aq-r-012"]
    assert [m["id"] for m in medicoes["perguntas"]] == ["lat-001", "lat-002", "lat-003", "lat-004"]
    assert all(m["segundos"] == 1.5 and m["status"] == 200 for m in medicoes["perguntas"])
    assert medicoes["perguntas"][0]["agente"] == "juridico"


def test_limite_do_ensaio(conjunto):
    medicoes = medir_latencia.medir(servidor([]), conjunto, limite=5, relogio=Relogio())
    assert len(medicoes["perguntas"]) == 5


def test_servidor_fora_do_ar_impede_a_rodada(conjunto):
    pedidos = []
    with pytest.raises(medir_latencia.ErroMedicao, match="/saude"):
        medir_latencia.medir(servidor(pedidos, saude=503), mini_conjunto(conjunto))
    assert [p.url.path for p in pedidos] == ["/saude"]


def test_texto_com_risco_nunca_e_enviado():
    pedidos = []
    with pytest.raises(medir_latencia.ErroMedicao):
        medir_latencia.enviar(servidor(pedidos), FRASE_DE_RISCO)
    assert pedidos == []


def test_tempo_esgotado_vira_falha():
    def lento(_pedido):
        raise httpx.ReadTimeout("lento")

    cliente = httpx.Client(transport=httpx.MockTransport(lento), base_url="http://servidor-falso")
    assert medir_latencia.enviar(cliente, "o que é medida protetiva?", Relogio(passo=60))["status"] == "tempo_esgotado"


# --- Arquivo da rodada ----------------------------------------------------------------------------

CAMPOS_DA_SPEC = {
    "data", "url", "versao_imagem", "modelo", "numero_perguntas", "aquecimentos_descartados",
    "mediana_s", "p95_s", "maximo_s",
}


def resultado(medicoes, **extra):
    return medir_latencia.montar_resultado(
        medicoes,
        data=datetime(2026, 12, 3, 10, 0, tzinfo=timezone(timedelta(hours=-3))),
        url="https://exemplo.invalid",
        versao_imagem="abc1234",
        modelo="modelo-de-teste",
        conjunto_bytes=b"conjunto",
        ensaio=False,
        **extra,
    )


def test_arquivo_da_rodada_tem_os_campos_da_spec(conjunto):
    medicoes = medir_latencia.medir(servidor([]), conjunto, relogio=Relogio(passo=2.0))
    r = resultado(medicoes)
    assert CAMPOS_DA_SPEC <= set(r)
    assert r["data"] == "2026-12-03T10:00:00-03:00"
    assert r["numero_perguntas"] == 50
    assert r["aquecimentos_descartados"]["quantidade"] == 3
    assert (r["mediana_s"], r["p95_s"], r["maximo_s"]) == (2.0, 2.0, 2.0)
    assert r["meta_atingida"] is True and r["falhas"] == []
    assert len(r["conjunto"]["sha256"]) == 64
    # O arquivo guarda só ids e tempos, não os textos das perguntas.
    texto = json.dumps(r, ensure_ascii=False)
    assert conjunto["perguntas"][0]["texto"] not in texto
    json.loads(texto)


def test_meta_nao_atingida_com_p95_acima_de_10_s():
    tempos = [2.0] * 47 + [11.0, 12.0, 13.0]
    medicoes = {"aquecimentos": [], "perguntas": [{"id": f"lat-{i}", "status": 200, "segundos": t} for i, t in enumerate(tempos)]}
    r = resultado(medicoes)
    assert r["p95_s"] == 11.0 and r["meta_atingida"] is False


def test_falha_fica_fora_das_estatisticas_e_reprova_a_meta():
    medicoes = {
        "aquecimentos": [],
        "perguntas": [
            {"id": "lat-001", "status": 200, "segundos": 3.0},
            {"id": "lat-002", "status": 503, "segundos": 0.1},
            {"id": "lat-003", "status": "tempo_esgotado", "segundos": 60.0},
        ],
    }
    r = resultado(medicoes)
    assert r["maximo_s"] == 3.0
    assert [f["id"] for f in r["falhas"]] == ["lat-002", "lat-003"]
    assert r["meta_atingida"] is False


def test_rodada_nao_sobrescreve_outra(tmp_path, capsys):
    (tmp_path / "resultado.json").write_text("{}", encoding="utf-8")
    codigo = medir_latencia.main(["--versao-imagem", "x", "--modelo", "y", "--saida", str(tmp_path)])
    assert codigo == 1
    assert "já existe" in capsys.readouterr().err
    assert (tmp_path / "resultado.json").read_text(encoding="utf-8") == "{}"
