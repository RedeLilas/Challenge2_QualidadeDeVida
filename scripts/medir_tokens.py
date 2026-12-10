#!/usr/bin/env python3
"""Tokens do LLM por pergunta e custo estimado (s7-validacao-final, decisão 9, tarefa 6.4; #230).

Roda localmente o mesmo orquestrador do POST /orquestrar, com o código da versão final, sobre as 50
perguntas fictícias de `avaliacao/conjuntos/latencia.yaml` (o conjunto do p95), e soma o `usage` de cada
chamada ao LLM: entrada (com e sem cache) e saída. O log de produção não muda: a medição não passa pelo
servidor publicado. Os aquecimentos do conjunto não entram.

O custo usa os preços por milhão de tokens passados na linha de comando, com a data em que a página de
preços foi consultada. O resultado vai para `avaliacao/rodadas/s7-custo/resultado.json`, só com o id de
cada pergunta (os textos estão no conjunto).

    uv run --env-file .env python -m scripts.medir_tokens --versao-imagem 45253bf \\
        --precos-data 2026-12-10 --preco-cache 0.006 --preco-entrada 0.3 --preco-saida 1.2
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "avaliacao" / "rodadas" / "s7-custo"
CAMPOS = ("entrada", "entrada_cache", "entrada_sem_cache", "saida")


class GravadorDeUso:
    """Imita `openai.OpenAI` no ponto que o `ClienteLLM` usa e guarda o `usage` de cada chamada."""

    def __init__(self, cliente_real):
        self.chamadas: list[dict] = []
        self.chat = self
        self.completions = self
        self._real = cliente_real

    def create(self, **argumentos):
        resposta = self._real.chat.completions.create(**argumentos)
        self.chamadas.append(uso(resposta.usage))
        return resposta


def uso(usage) -> dict:
    """Entrada, cache e saída de um `usage`. O DeepSeek informa o cache em `prompt_cache_hit_tokens`;
    a API da OpenAI, em `prompt_tokens_details.cached_tokens`."""
    entrada = int(getattr(usage, "prompt_tokens", 0) or 0)
    cache = getattr(usage, "prompt_cache_hit_tokens", None)
    if cache is None:
        detalhes = getattr(usage, "prompt_tokens_details", None)
        cache = getattr(detalhes, "cached_tokens", 0) if detalhes else 0
    cache = int(cache or 0)
    return {"entrada": entrada, "entrada_cache": cache, "entrada_sem_cache": entrada - cache,
            "saida": int(getattr(usage, "completion_tokens", 0) or 0)}


def somar(chamadas: list[dict]) -> dict:
    return {campo: sum(c[campo] for c in chamadas) for campo in CAMPOS}


def custo_usd(tokens: dict, precos: dict) -> float:
    """Custo pelos preços em US$ por milhão de tokens: cache, entrada sem cache e saída."""
    return (tokens["entrada_cache"] * precos["cache"] + tokens["entrada_sem_cache"] * precos["entrada"]
            + tokens["saida"] * precos["saida"]) / 1_000_000


def resumir(por_pergunta: list[dict], precos: dict) -> dict:
    total = somar([p["tokens"] for p in por_pergunta])
    n = len(por_pergunta)
    custos = [custo_usd(p["tokens"], precos) for p in por_pergunta]
    return {
        "perguntas": n,
        "chamadas_llm": sum(p["chamadas_llm"] for p in por_pergunta),
        "perguntas_sem_llm": sum(1 for p in por_pergunta if p["chamadas_llm"] == 0),
        "total": total,
        "media_por_pergunta": {campo: round(total[campo] / n, 1) for campo in CAMPOS} if n else None,
        "mediana_entrada": statistics.median(p["tokens"]["entrada"] for p in por_pergunta) if n else None,
        "custo_total_usd": round(sum(custos), 6),
        "custo_medio_por_pergunta_usd": round(sum(custos) / n, 8) if n else None,
        "custo_por_mil_perguntas_usd": round(1000 * sum(custos) / n, 4) if n else None,
    }


def medir(perguntas: list[dict], cliente, indice) -> list[dict]:
    from app import orquestrador

    gravador = cliente._cliente
    resultado = []
    for item in perguntas:
        antes = len(gravador.chamadas)
        pedido = orquestrador.PedidoOrquestrar(texto=item["texto"], alerta_visto=False, ajudando=False)
        corpo = orquestrador.orquestrar(pedido, indice=indice, cliente=cliente)
        chamadas = gravador.chamadas[antes:]
        resultado.append({"id": item["id"], "agente": corpo.get("agente"), "decidido_por": corpo.get("decidido_por"),
                          "chamadas_llm": len(chamadas), "tokens": somar(chamadas)})
        print(f"{item['id']}: {corpo.get('agente')} | {len(chamadas)} chamada(s) | "
              f"{resultado[-1]['tokens']['entrada']} de entrada, {resultado[-1]['tokens']['saida']} de saída", flush=True)
    return resultado


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--versao-imagem", required=True, help="Tag ou commit da versão final")
    parser.add_argument("--precos-data", required=True, help="Data da consulta da página de preços (AAAA-MM-DD)")
    parser.add_argument("--preco-cache", type=float, required=True, help="US$ por milhão de tokens de entrada com cache")
    parser.add_argument("--preco-entrada", type=float, required=True, help="US$ por milhão de tokens de entrada sem cache")
    parser.add_argument("--preco-saida", type=float, required=True, help="US$ por milhão de tokens de saída")
    parser.add_argument("--saida", type=Path, default=SAIDA, help="Pasta do resultado")
    args = parser.parse_args(argv)

    import openai

    from app import config, llm
    from app.main import indice_juridico
    from scripts.medir_latencia import carregar_conjunto

    cfg = config.carregar()
    gravador = GravadorDeUso(openai.OpenAI(base_url=cfg.base_url, api_key=cfg.api_key, timeout=cfg.timeout, max_retries=0))
    cliente = llm.ClienteLLM(cfg, cliente=gravador)
    precos = {"cache": args.preco_cache, "entrada": args.preco_entrada, "saida": args.preco_saida}
    inicio = datetime.now().astimezone()
    por_pergunta = medir(carregar_conjunto()["perguntas"], cliente, indice_juridico)
    resultado = {
        "data": inicio.date().isoformat(),
        "inicio": inicio.isoformat(timespec="seconds"),
        "fim": datetime.now().astimezone().isoformat(timespec="seconds"),
        "versao_imagem": args.versao_imagem,
        "modelo": cfg.model,
        "raciocinio": cfg.thinking,
        "conjunto": "avaliacao/conjuntos/latencia.yaml",
        "precos_usd_por_milhao": {**precos, "data_consulta": args.precos_data},
        **resumir(por_pergunta, precos),
        "por_pergunta": por_pergunta,
    }
    args.saida.mkdir(parents=True, exist_ok=True)
    destino = args.saida / "resultado.json"
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    media = resultado["media_por_pergunta"]
    print(f"Média por pergunta: {media['entrada']} de entrada ({media['entrada_cache']} com cache), {media['saida']} de saída; "
          f"US$ {resultado['custo_por_mil_perguntas_usd']} por mil perguntas")
    print(f"Gravado em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
