#!/usr/bin/env python3
"""Diagrama Mermaid do grafo do orquestrador (s7-orquestrador-langgraph, tarefa 3.1).

Gera o diagrama a partir do próprio grafo compilado (app.orquestrador.GRAFO_ORQUESTRAR), com o
subgrafo de classificação aberto, e grava em docs/orquestrador.mmd. O desenho é feito localmente:
draw_mermaid_png() não é usado, porque envia o diagrama a um serviço externo (mermaid.ink).

    uv run python -m scripts.diagrama_orquestrador             # grava docs/orquestrador.mmd
    uv run python -m scripts.diagrama_orquestrador --conferir  # falha se o arquivo estiver desatualizado
"""
from __future__ import annotations

import argparse
from pathlib import Path

from app.orquestrador import GRAFO_ORQUESTRAR

ARQUIVO = Path(__file__).resolve().parents[1] / "docs" / "orquestrador.mmd"


def gerar() -> str:
    return GRAFO_ORQUESTRAR.get_graph(xray=True).draw_mermaid()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--conferir", action="store_true", help="só confere se o arquivo versionado está atualizado")
    args = parser.parse_args()
    diagrama = gerar()
    if args.conferir:
        if not ARQUIVO.exists() or ARQUIVO.read_text(encoding="utf-8") != diagrama:
            print(f"{ARQUIVO.name} está desatualizado: rode `uv run python -m scripts.diagrama_orquestrador`.")
            return 1
        print(f"{ARQUIVO.name} está atualizado.")
        return 0
    ARQUIVO.write_text(diagrama, encoding="utf-8")
    print(f"Diagrama gravado em {ARQUIVO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
