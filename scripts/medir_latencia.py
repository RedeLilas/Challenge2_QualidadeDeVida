"""Tempo de resposta (p95 ≤ 10 s) contra a URL publicada (s6-producao, tarefa 2.1).

Envia as perguntas de avaliacao/conjuntos/latencia.yaml uma por uma para POST /orquestrar, com o
mesmo corpo que a PWA envia, e mede do envio até o fim da resposta. Antes, confere /saude e manda 3
perguntas de aquecimento, que são descartadas e declaradas no resultado. Grava em
avaliacao/rodadas/s6-latencia-<data>/resultado.json: data, URL, versão da imagem, modelo, número de
perguntas, aquecimentos descartados, mediana, p95, máximo e o tempo de cada pergunta (só o id; os
textos estão no conjunto).

O p95 é o do método do posto mais próximo: o valor na posição ⌈0,95 × n⌉ da lista ordenada (com 50
perguntas, a 48ª). Perguntas que falham (erro HTTP, rede, tempo esgotado ou resposta que não é JSON)
não entram nas estatísticas, são listadas à parte, e a meta só é dada como atingida sem nenhuma
falha. Se a rodada for interrompida (Ctrl+C ou erro inesperado), o que já foi medido é gravado como
resultado parcial. O ensaio (--limite) vai para s6-latencia-<data>-ensaio/, nunca para a pasta oficial.

O conjunto é fictício, e nenhum texto pode disparar a regra de risco imediato: com o alerta, a PWA
não envia o texto sem o toque em "Continuar", então essa pergunta não mediria o caminho normal.

    uv run python -m scripts.medir_latencia --url https://rede-lilas.azurewebsites.net \\
        --versao-imagem <tag ou commit da imagem> --modelo <LLM_MODEL do App Service>
    uv run python -m scripts.medir_latencia --limite 5 --saida <pasta> ...   # ensaio
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
import time
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import httpx
import yaml

from app import risco

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CONJUNTO = RAIZ / "avaliacao" / "conjuntos" / "latencia.yaml"
PASTA_RODADAS = RAIZ / "avaliacao" / "rodadas"
NUMERO_DE_PERGUNTAS = 50
NUMERO_DE_AQUECIMENTOS = 3
META_P95_S = 10.0
TEMPO_LIMITE_S = 60.0
LIMITE_DO_TEXTO = 2000  # o mesmo de PedidoOrquestrar.texto


class ErroMedicao(RuntimeError):
    """A medição não pode rodar (conjunto inválido, servidor fora do ar ou pasta já usada)."""


# --- Conjunto -----------------------------------------------------------------------------------


def validar_conjunto(dados: object) -> list[str]:
    """Erros do conjunto: contagens, ids únicos, textos válidos, repetidos ou com risco imediato."""
    if not isinstance(dados, dict):
        return ["o conjunto precisa ser um mapa com 'aquecimento' e 'perguntas'"]
    erros = []
    esperado = {"aquecimento": NUMERO_DE_AQUECIMENTOS, "perguntas": NUMERO_DE_PERGUNTAS}
    ids: set[str] = set()
    textos: set[str] = set()
    for lista, quantidade in esperado.items():
        itens = dados.get(lista)
        if not isinstance(itens, list):
            erros.append(f"'{lista}' precisa ser uma lista")
            continue
        if len(itens) != quantidade:
            erros.append(f"'{lista}' tem {len(itens)} itens; o esperado é {quantidade}")
        for posicao, item in enumerate(itens, 1):
            referencia = f"{lista}[{posicao}]"
            if not isinstance(item, dict):
                erros.append(f"{referencia}: precisa ter id, origem e texto")
                continue
            id_, origem, texto = item.get("id"), item.get("origem"), item.get("texto")
            if not isinstance(id_, str) or not id_.strip():
                erros.append(f"{referencia}: sem id")
            elif id_ in ids:
                erros.append(f"{referencia}: id repetido ({id_})")
            else:
                ids.add(id_)
                referencia = id_
            if not isinstance(origem, str) or not origem.strip():
                erros.append(f"{referencia}: sem origem")
            if not isinstance(texto, str) or not texto.strip():
                erros.append(f"{referencia}: sem texto")
                continue
            if len(texto) > LIMITE_DO_TEXTO:
                erros.append(f"{referencia}: texto acima de {LIMITE_DO_TEXTO} caracteres")
            chave = risco.normalizar(texto)
            if chave in textos:
                erros.append(f"{referencia}: texto repetido")
            textos.add(chave)
            alerta = risco.avaliar(texto)
            if alerta:
                erros.append(f"{referencia}: texto dispara alerta de risco ({alerta['id']})")
    return erros


def carregar_conjunto(caminho: Path = ARQUIVO_CONJUNTO) -> dict:
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    erros = validar_conjunto(dados)
    if erros:
        raise ErroMedicao("conjunto de latência inválido:\n" + "\n".join(erros))
    return dados


# --- Estatísticas -------------------------------------------------------------------------------


def percentil_95(tempos: list[float]) -> float:
    """Método do posto mais próximo: o valor na posição ⌈0,95 × n⌉ da lista ordenada."""
    if not tempos:
        raise ValueError("sem tempos para calcular o p95")
    ordenados = sorted(tempos)
    return ordenados[math.ceil(0.95 * len(ordenados)) - 1]


def resumir(tempos: list[float]) -> dict:
    if not tempos:
        return {"mediana_s": None, "p95_s": None, "maximo_s": None}
    return {
        "mediana_s": round(statistics.median(tempos), 3),
        "p95_s": round(percentil_95(tempos), 3),
        "maximo_s": round(max(tempos), 3),
    }


# --- Envio --------------------------------------------------------------------------------------


def enviar(cliente: httpx.Client, texto: str, relogio: Callable[[], float] = time.perf_counter) -> dict:
    """Uma pergunta com o corpo da PWA. O tempo vai do envio até a resposta lida por inteiro."""
    if risco.avaliar(texto):  # segunda barreira: a validação do conjunto já recusa
        raise ErroMedicao("texto com risco imediato não é enviado na medição")
    corpo = {"texto": texto, "alerta_visto": False, "ajudando": False}
    inicio = relogio()
    try:
        resposta = cliente.post("/orquestrar", json=corpo)
    except httpx.TimeoutException:
        return {"status": "tempo_esgotado", "segundos": round(relogio() - inicio, 3)}
    except httpx.HTTPError as erro:
        return {"status": f"erro_de_rede ({type(erro).__name__})", "segundos": round(relogio() - inicio, 3)}
    segundos = round(relogio() - inicio, 3)
    if resposta.status_code != 200:
        return {"status": resposta.status_code, "segundos": segundos}
    try:
        dados = resposta.json()
    except ValueError:  # ex.: página HTML do App Service com 200 durante a partida a frio
        return {"status": "resposta_invalida", "segundos": segundos}
    if not isinstance(dados, dict):
        return {"status": "resposta_invalida", "segundos": segundos}
    return {
        "status": 200,
        "segundos": segundos,
        "agente": dados.get("agente"),
        "decidido_por": dados.get("decidido_por"),
    }


def conferir_saude(cliente: httpx.Client) -> None:
    try:
        resposta = cliente.get("/saude")
    except httpx.HTTPError as erro:
        raise ErroMedicao(f"/saude não respondeu ({type(erro).__name__})") from None
    try:
        corpo = resposta.json()
    except ValueError:
        corpo = None
    if resposta.status_code != 200 or corpo != {"status": "ok"}:
        detalhe = "" if corpo is not None else ", sem JSON"
        raise ErroMedicao(f"/saude respondeu {resposta.status_code}{detalhe}")


def medir(
    cliente: httpx.Client,
    conjunto: dict,
    limite: int | None = None,
    relogio: Callable[[], float] = time.perf_counter,
    progresso: Callable[[str], None] = lambda _linha: None,
    medicoes: dict | None = None,
) -> dict:
    """Preenche `medicoes` a cada resposta: se a rodada for interrompida, o que já foi medido fica."""
    if medicoes is None:
        medicoes = {"aquecimentos": [], "perguntas": []}
    conferir_saude(cliente)
    for item in conjunto["aquecimento"]:
        medicoes["aquecimentos"].append({"id": item["id"], **enviar(cliente, item["texto"], relogio)})
        ultima = medicoes["aquecimentos"][-1]
        progresso(f"aquecimento {item['id']}: {ultima['segundos']} s ({ultima['status']})")
    for item in conjunto["perguntas"][:limite]:
        medicoes["perguntas"].append({"id": item["id"], **enviar(cliente, item["texto"], relogio)})
        ultima = medicoes["perguntas"][-1]
        progresso(f"{item['id']}: {ultima['segundos']} s ({ultima['status']})")
    return medicoes


# --- Resultado ----------------------------------------------------------------------------------


def montar_resultado(
    medicoes: dict,
    *,
    data: datetime,
    url: str,
    versao_imagem: str,
    modelo: str,
    conjunto_bytes: bytes,
    ensaio: bool,
    interrompida: str | None = None,
) -> dict:
    perguntas = medicoes["perguntas"]
    respondidas = [p for p in perguntas if p["status"] == 200]
    validas = [p["segundos"] for p in respondidas]
    falhas = [{"id": p["id"], "status": p["status"], "segundos": p["segundos"]} for p in perguntas if p["status"] != 200]
    estatisticas = resumir(validas)
    p95 = estatisticas["p95_s"]
    agentes = sorted({str(p.get("agente")) for p in respondidas})
    por_agente = {
        agente: {"quantidade": len(tempos), **resumir(tempos)}
        for agente in agentes
        for tempos in [[p["segundos"] for p in respondidas if str(p.get("agente")) == agente]]
    }
    return {
        "data": data.isoformat(timespec="seconds"),
        "url": url,
        "versao_imagem": versao_imagem,
        "modelo": modelo,
        "ensaio": ensaio,
        "interrompida": interrompida,
        "conjunto": {
            "arquivo": str(ARQUIVO_CONJUNTO.relative_to(RAIZ)),
            "sha256": hashlib.sha256(conjunto_bytes).hexdigest(),
        },
        "metodo": (
            "POST /orquestrar com o corpo da PWA, uma pergunta por vez, do envio até a resposta lida "
            "por inteiro (httpx, conexão reaproveitada); p95 pelo posto mais próximo, só com as "
            "respostas 200"
        ),
        "numero_perguntas": len(perguntas),
        "aquecimentos_descartados": {
            "quantidade": len(medicoes["aquecimentos"]),
            "medicoes": medicoes["aquecimentos"],
        },
        **estatisticas,
        "meta_p95_s": META_P95_S,
        "meta_atingida": bool(validas) and not falhas and not interrompida and p95 <= META_P95_S,
        "falhas": falhas,
        # Por agente: as de rede, triagem e "tenho direito?" só classificam no servidor e são mais
        # rápidas. "reserva" em decidido_por: a classificação pelo LLM falhou, e a resposta conta.
        "por_agente": por_agente,
        "por_decisao": dict(sorted(Counter(str(p.get("decidido_por")) for p in respondidas).items())),
        "perguntas": perguntas,
    }


def _limite(valor: str) -> int:
    numero = int(valor)
    if not 1 <= numero <= NUMERO_DE_PERGUNTAS:
        raise argparse.ArgumentTypeError(f"precisa estar entre 1 e {NUMERO_DE_PERGUNTAS}")
    return numero


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Endereço do servidor (padrão: local)")
    parser.add_argument("--versao-imagem", required=True, help="Tag ou commit da imagem publicada ('local' no ensaio)")
    parser.add_argument("--modelo", required=True, help="LLM_MODEL configurado no servidor")
    parser.add_argument("--limite", type=_limite, help="Mede só as N primeiras perguntas (ensaio, de 1 a 50)")
    parser.add_argument(
        "--saida", type=Path,
        help="Pasta do resultado (padrão: avaliacao/rodadas/s6-latencia-<data>/, ou s6-latencia-<data>-ensaio/ com --limite)",
    )
    parser.add_argument("--tempo-limite", type=float, default=TEMPO_LIMITE_S, help="Segundos por pergunta")
    args = parser.parse_args(argumentos)

    conjunto_bytes = ARQUIVO_CONJUNTO.read_bytes()
    ensaio = args.limite is not None
    data = datetime.now().astimezone()
    # O ensaio nunca ocupa a pasta da rodada oficial do dia.
    pasta = args.saida or PASTA_RODADAS / f"s6-latencia-{data:%Y-%m-%d}{'-ensaio' if ensaio else ''}"
    medicoes = {"aquecimentos": [], "perguntas": []}
    interrompida = None
    try:
        conjunto = carregar_conjunto()
        if (pasta / "resultado.json").exists():
            raise ErroMedicao(f"{pasta}/resultado.json já existe: uma rodada não sobrescreve outra")
        with httpx.Client(base_url=args.url.rstrip("/"), timeout=args.tempo_limite) as cliente:
            medir(cliente, conjunto, args.limite, progresso=print, medicoes=medicoes)
    except ErroMedicao as erro:
        print(f"Medição não feita: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        interrompida = "interrompida pelo teclado"
    except Exception as erro:  # o que já foi medido (e pago no LLM) não se perde
        interrompida = f"erro inesperado ({type(erro).__name__})"
    if interrompida and not medicoes["aquecimentos"]:
        print(f"Medição não feita: {interrompida}, antes de qualquer envio", file=sys.stderr)
        return 1
    resultado = montar_resultado(
        medicoes,
        data=data,
        url=args.url,
        versao_imagem=args.versao_imagem,
        modelo=args.modelo,
        conjunto_bytes=conjunto_bytes,
        ensaio=ensaio,
        interrompida=interrompida,
    )
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"\n{resultado['numero_perguntas']} perguntas, {len(resultado['falhas'])} falha(s): "
        f"mediana {resultado['mediana_s']} s, p95 {resultado['p95_s']} s, máximo {resultado['maximo_s']} s; "
        f"meta de {META_P95_S:g} s {'atingida' if resultado['meta_atingida'] else 'NÃO atingida'}"
    )
    if interrompida:
        print(f"Rodada {interrompida}: resultado parcial gravado, sem valor de rodada oficial", file=sys.stderr)
    print(f"Resultado: {pasta / 'resultado.json'}")
    return 1 if interrompida else 0


if __name__ == "__main__":
    raise SystemExit(main())
