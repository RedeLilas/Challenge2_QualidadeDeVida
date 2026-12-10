#!/usr/bin/env python3
"""Etapas do retreino do RAG jurídico (s7-validacao-final, decisão 10, tarefa 7.5; #248).

O "retreino" do projeto é reindexar a base e medir a recuperação de novo no desenvolvimento: o modelo
de embeddings não é treinado. As etapas rodam separadas, como tarefas do DAG local do Airflow
(`monitoramento/airflow/`), e também à mão. Cada uma lê e grava na pasta `--saida`:

    validar    confere os dados (`scripts.validar_dados`), os conjuntos de desenvolvimento e a base de leis
    reindexar  monta os vetores de todos os trechos em <saida>/vetores.npz (o índice do servidor não muda)
    medir      recall@5 no eixo jurídico com esses vetores e as perguntas de desenvolvimento
    comparar   põe o recall@5 ao lado da linha de base e marca "publicar" só se melhorou sem piorar
               nenhuma categoria; grava <saida>/resultado.json

    uv run python -m scripts.retreino validar --saida /tmp/retreino   (e depois reindexar, medir, comparar)

Nada é publicado: "publicar" é só a marca para a equipe decidir, como na decisão 3.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# A linha de base é a medição da base atual (a candidata B, que venceu em 10/12/2026), no top 5.
LINHA_DE_BASE = RAIZ / "avaliacao" / "rodadas" / "s7-recuperacao-2026-12-10-2" / "resultado.json"
VERSAO_DA_BASE = "B"
K = 5


def _gravar(pasta: Path, nome: str, dados: dict) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / nome
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino


def validar(saida: Path) -> int:
    from app.rag.indice import carregar_trechos
    from scripts import validar_conjuntos, validar_dados
    from scripts.medir_recuperacao import CONJUNTOS, EIXOS

    erros = validar_dados.validar_tudo() + validar_conjuntos.validar_desenvolvimento_crime()
    trechos = carregar_trechos()
    if not any(t["eixo"] in EIXOS for t in trechos):
        erros.append("a base de leis não tem trechos do eixo jurídico")
    for conjunto in CONJUNTOS:
        if not conjunto.exists():
            erros.append(f"conjunto ausente: {conjunto.relative_to(RAIZ)}")
    _gravar(saida, "validacao.json", {"trechos": len(trechos), "erros": erros})
    for erro in erros:
        print(f"erro: {erro}")
    print(f"Validação: {len(trechos)} trechos, {len(erros)} erro(s)")
    return 1 if erros else 0


def reindexar(saida: Path) -> int:
    from app.rag.indice import Indice, carregar_trechos, salvar_vetores

    inicio = datetime.now()
    indice = Indice(carregar_trechos())
    salvar_vetores(indice, saida / "vetores.npz")
    segundos = (datetime.now() - inicio).total_seconds()
    _gravar(saida, "reindexacao.json", {"trechos": len(indice.trechos), "segundos": round(segundos, 1)})
    print(f"Reindexação: {len(indice.trechos)} trechos em {segundos:.1f} s")
    return 0


def medir_recall(saida: Path) -> int:
    from app.rag.indice import Indice, carregar_trechos
    from scripts.medir_recuperacao import busca_e5, carregar_perguntas, medir

    indice = Indice(carregar_trechos(), vetores=saida / "vetores.npz")
    if indice.origem != "arquivo":
        print("Os vetores da reindexação não batem com a base: rode a etapa reindexar de novo.")
        return 1
    perguntas, _ = carregar_perguntas()
    leis = {t["lei"] for t in indice.trechos}
    resultado = medir(perguntas, busca_e5(indice, K), leis)
    _gravar(saida, "recall.json", resultado)
    print(f"recall@{K}: {resultado['acertos']}/{resultado['total']} ({resultado['recall']:.1%})")
    return 0


def comparar_com_base(atual: dict, base: dict) -> dict:
    """Diferença por categoria e a marca "publicar": melhorou no total e nenhuma categoria piorou."""
    categorias = sorted(set(atual["por_categoria"]) | set(base["por_categoria"]))
    zero = {"acertos": 0, "total": 0}
    por_categoria = {
        c: {"atual": atual["por_categoria"].get(c, zero), "linha_de_base": base["por_categoria"].get(c, zero)}
        for c in categorias
    }
    piorou = [c for c, v in por_categoria.items() if v["atual"]["acertos"] < v["linha_de_base"]["acertos"]]
    melhorou = atual["acertos"] > base["acertos"]
    return {
        "recall_atual": {"acertos": atual["acertos"], "total": atual["total"], "recall": atual["recall"]},
        "recall_linha_de_base": {"acertos": base["acertos"], "total": base["total"], "recall": base["recall"]},
        "por_categoria": por_categoria,
        "categorias_que_pioraram": piorou,
        "publicar": melhorou and not piorou,
        "motivo": ("melhorou sem piorar nenhuma categoria" if melhorou and not piorou
                   else f"piorou em {', '.join(piorou)}" if piorou else "não melhorou"),
    }


def comparar(saida: Path, linha_de_base: Path = LINHA_DE_BASE) -> int:
    atual = json.loads((saida / "recall.json").read_text(encoding="utf-8"))
    rodada = json.loads(linha_de_base.read_text(encoding="utf-8"))
    base = rodada["buscas"][VERSAO_DA_BASE][f"top{K}"]
    resultado = {
        "data": datetime.now().astimezone().isoformat(timespec="seconds"),
        "linha_de_base": {"arquivo": str(linha_de_base.relative_to(RAIZ)) if linha_de_base.is_relative_to(RAIZ) else str(linha_de_base),
                          "data": rodada.get("data"), "versao": VERSAO_DA_BASE, "k": K},
        **comparar_com_base(atual, base),
    }
    _gravar(saida, "resultado.json", resultado)
    print(f"recall@{K}: {atual['acertos']}/{atual['total']} agora, {base['acertos']}/{base['total']} na linha de base; "
          f"publicar: {'sim' if resultado['publicar'] else 'não'} ({resultado['motivo']})")
    return 0


ETAPAS = {"validar": validar, "reindexar": reindexar, "medir": medir_recall, "comparar": comparar}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("etapa", choices=ETAPAS)
    parser.add_argument("--saida", type=Path, required=True, help="Pasta da execução")
    args = parser.parse_args(argv)
    return ETAPAS[args.etapa](args.saida)


if __name__ == "__main__":
    sys.exit(main())
