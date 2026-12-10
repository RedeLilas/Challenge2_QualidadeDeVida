#!/usr/bin/env python3
"""Calcula o SUS do teste de usabilidade (s7-validacao-final, decisão 1, tarefa 1.2; #225).

Lê `avaliacao/rodadas/s7-sus/respostas.csv` (`codigo,data,i1..i10`, de 1 a 5) e grava o
`resultado.json` na mesma pasta. A nota de cada resposta é a soma de (item ímpar − 1) e
(5 − item par), vezes 2,5 (spec avaliacao, "Cálculo do SUS"). Uma resposta com item em branco ou
fora de 1 a 5 ou sem código é separada como inválida e não entra na média. Um código repetido torna
inválidas todas as linhas dele, até a equipe corrigir o CSV.

    uv run python -m scripts.calcular_sus
    uv run python -m scripts.calcular_sus caminho/respostas.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RESPOSTAS = RAIZ / "avaliacao" / "rodadas" / "s7-sus" / "respostas.csv"
ITENS = [f"i{n}" for n in range(1, 11)]
ESCALA = {"1", "2", "3", "4", "5"}  # só os algarismos: isdigit() aceitaria "²" e "٣"
META = 70.0


def nota(itens: list[int]) -> float:
    """Nota SUS de 0 a 100 a partir dos 10 itens, na ordem do questionário."""
    if len(itens) != 10:
        raise ValueError("O SUS tem 10 itens")
    soma = sum((valor - 1) if numero % 2 else (5 - valor) for numero, valor in enumerate(itens, start=1))
    return soma * 2.5


def _itens(linha: dict) -> tuple[list[int] | None, str | None]:
    """Os 10 itens como inteiros, ou None e o motivo da recusa."""
    valores = []
    for item in ITENS:
        bruto = (linha.get(item) or "").strip()
        if not bruto:
            return None, f"{item} em branco"
        if bruto not in ESCALA:
            return None, f"{item} fora de 1 a 5 ({bruto})"
        valores.append(int(bruto))
    return valores, None


def calcular(linhas: list[dict]) -> dict:
    notas: dict[str, float] = {}
    invalidas = []
    # Linhas de cada código, contando também as inválidas. Com o código repetido, nenhuma das linhas
    # entra: o script não escolhe qual delas vale, e a equipe corrige o CSV (revisão do PR #245).
    linhas_do_codigo: dict[str, list[int]] = {}
    for numero, linha in enumerate(linhas, start=2):  # linha 1 do CSV é o cabeçalho
        codigo = (linha.get("codigo") or "").strip()
        if codigo:
            linhas_do_codigo.setdefault(codigo, []).append(numero)
    for numero, linha in enumerate(linhas, start=2):
        codigo = (linha.get("codigo") or "").strip()
        itens, motivo = _itens(linha)
        if not codigo:
            motivo = "sem código"
        elif len(linhas_do_codigo[codigo]) > 1:
            numeros = linhas_do_codigo[codigo]
            repetido = f"código repetido (linhas {', '.join(map(str, numeros[:-1]))} e {numeros[-1]})"
            motivo = f"{repetido}; {motivo}" if motivo else repetido
        if motivo:
            invalidas.append({"codigo": codigo or f"(linha {numero})", "motivo": motivo})
            continue
        notas[codigo] = nota(itens)

    valores = list(notas.values())
    media = round(statistics.mean(valores), 2) if valores else None
    return {
        "validas": len(valores),
        "invalidas": len(invalidas),
        "codigos_invalidos": invalidas,
        "media": media,
        "mediana": statistics.median(valores) if valores else None,
        "minimo": min(valores) if valores else None,
        "maximo": max(valores) if valores else None,
        "meta": META,
        "atingiu_meta": None if media is None else media >= META,
        "notas": notas,
    }


def ler(caminho: Path) -> list[dict]:
    # utf-8-sig: o "CSV UTF-8" do Excel e do Numbers começa com o BOM (revisão do PR #245).
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        faltando = [c for c in ["codigo", *ITENS] if c not in (leitor.fieldnames or [])]
        if faltando:
            raise SystemExit(f"{caminho}: faltam as colunas {faltando}")
        return list(leitor)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("respostas", nargs="?", type=Path, default=RESPOSTAS, help="CSV com codigo,data,i1..i10")
    args = parser.parse_args(argv)
    resultado = {"data_calculo": date.today().isoformat(), "arquivo": args.respostas.name, **calcular(ler(args.respostas))}
    destino = args.respostas.parent / "resultado.json"
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Válidas: {resultado['validas']} | inválidas: {resultado['invalidas']} | média: {resultado['media']} "
          f"| meta {META:g}: {resultado['atingiu_meta']}")
    for invalida in resultado["codigos_invalidos"]:
        print(f"  inválida: {invalida['codigo']} ({invalida['motivo']})")
    print(f"Gravado em {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
