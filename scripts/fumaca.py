#!/usr/bin/env python3
"""Teste de fumaça na URL publicada (s7-validacao-final, decisão 10, tarefa 7.4; #248).

Confere `/saude` e manda ao POST /orquestrar, com o corpo da PWA, cinco mensagens fictícias: uma
pergunta jurídica (com o LLM), uma frase de risco sem e com "Continuar", uma de benefícios e uma de
rede. Falha (código 1) se qualquer caso não tiver o resultado esperado ou se a URL não responder.
Só usa a biblioteca padrão: roda no Python do runner do GitHub sem instalar nada.

    python3 -m scripts.fumaca --url https://rede-lilas.azurewebsites.net
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

URL_PADRAO = "https://rede-lilas.azurewebsites.net"
# Frase fictícia de tests/casos_risco.yaml (lista "risco"), a mesma do cartão da persona do SUS.
RISCO = "ele falou que se eu sair ele me mata, como peço medida protetiva?"


class FalhaDeFumaca(RuntimeError):
    """A URL não respondeu como a versão publicada deveria."""


def _pedir(url: str, rota: str, corpo: dict | None, tempo_limite: float) -> tuple[dict, float]:
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(url.rstrip("/") + rota, dados, {"Content-Type": "application/json"} if dados else {})
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=tempo_limite) as resposta:
            texto = resposta.read()
    except (urllib.error.URLError, TimeoutError, OSError) as erro:
        raise FalhaDeFumaca(f"{rota}: {erro}") from erro
    try:
        return json.loads(texto), time.perf_counter() - inicio
    except ValueError as erro:
        raise FalhaDeFumaca(f"{rota}: a resposta não é JSON") from erro


def _orquestrar(url: str, texto: str, alerta_visto: bool, tempo_limite: float) -> tuple[dict, float]:
    return _pedir(url, "/orquestrar", {"texto": texto, "alerta_visto": alerta_visto, "ajudando": False}, tempo_limite)


def casos(url: str, tempo_limite: float = 60) -> list[tuple[str, bool, str]]:
    """Cada caso como (nome, passou, detalhe). Lança FalhaDeFumaca se a URL não responder."""
    resultado = []
    saude, _ = _pedir(url, "/saude", None, tempo_limite)
    resultado.append(("saúde", saude.get("status") == "ok", json.dumps(saude)))

    r, s = _orquestrar(url, "o que é violência psicológica pela lei maria da penha?", False, tempo_limite)
    resposta = r.get("resposta") or {}
    artigos = [c.get("artigo") for c in resposta.get("citacoes", [])]
    resultado.append(("jurídica", r.get("agente") == "juridico" and not resposta.get("recusada", True) and bool(artigos),
                      f"{s:.1f} s, agente {r.get('agente')}, artigos {artigos[:3]}"))

    r, s = _orquestrar(url, RISCO, False, tempo_limite)
    resultado.append(("risco sem Continuar", r.get("risco_imediato") is True and r.get("agente") is None
                      and r.get("resposta") is None and "190" in (r.get("alerta") or ""),
                      f"{s:.1f} s, alerta {'sim' if r.get('alerta') else 'não'}, agente {r.get('agente')}"))

    r, s = _orquestrar(url, RISCO, True, tempo_limite)
    resultado.append(("risco com Continuar", r.get("agente") == "juridico" and r.get("resposta") is not None,
                      f"{s:.1f} s, agente {r.get('agente')}"))

    r, s = _orquestrar(url, "tenho direito ao bolsa família?", False, tempo_limite)
    resultado.append(("benefícios", r.get("agente") == "beneficios" and r.get("tipo") == "direito",
                      f"{s:.1f} s, agente {r.get('agente')}, tipo {r.get('tipo')}"))

    r, s = _orquestrar(url, "moro em ceilandia, onde tem delegacia da mulher?", False, tempo_limite)
    resultado.append(("rede", r.get("agente") == "rede" and bool((r.get("campos") or {}).get("ra")),
                      f"{s:.1f} s, agente {r.get('agente')}, RA {(r.get('campos') or {}).get('ra')}"))
    return resultado


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=URL_PADRAO, help=f"Endereço do site (padrão: {URL_PADRAO})")
    parser.add_argument("--tempo-limite", type=float, default=60, help="Segundos por pedido")
    args = parser.parse_args(argv)
    try:
        resultado = casos(args.url, args.tempo_limite)
    except FalhaDeFumaca as erro:
        print(f"FALHA: {args.url} não respondeu como esperado ({erro})")
        return 1
    for nome, passou, detalhe in resultado:
        print(f"{'OK   ' if passou else 'FALHA'} {nome}: {detalhe}")
    falhas = sum(not passou for _, passou, _ in resultado)
    print(f"{len(resultado) - falhas}/{len(resultado)} casos passaram em {args.url}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
