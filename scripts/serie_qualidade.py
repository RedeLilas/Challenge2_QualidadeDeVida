"""Série da qualidade ao longo do tempo para o painel do Grafana (s7-validacao-final, decisão 8).

Lê os resultados das rodadas versionadas em avaliacao/rodadas/ e grava um único JSON com um ponto
por métrica e rodada, em avaliacao/rodadas/serie_qualidade.json. O painel "Qualidade ao longo do
tempo" lê esse arquivo do GitHub pelo plugin Infinity, que não lê YAML nem várias pastas.

Entram três formatos de rodada:
- comparação LLM x RAG (`scripts.rodada`, pastas <data>-oficial e <data>-desenvolvimento,
  com -2, -3 e assim por diante nas rodadas seguintes do mesmo dia):
  precisão com e sem RAG e afirmações sem suporte com RAG, em %;
- roteamento (`scripts/medir_roteamento.py`, conjunto s4/roteamento): acerto em %, separando as
  rodadas só com a regra;
- latência (`scripts/medir_latencia.py`): p95 em segundos, sem os ensaios. O valor é o mesmo do
  ROADMAP e do relatório: quando a medição na tela (`scripts/medir_exibicao.py`) mandou somar a
  diferença (`soma_ao_p95`), entra o `p95_com_exibicao_s`. Uma rodada sem a medição na tela entra
  como outra série, "Latência p95 (só o servidor)", para não ser comparada com a oficial.

As outras pastas (por exemplo, a medição da regra da #213) ficam de fora. O arquivo não tem texto
de pergunta nem de resposta: só data, métrica, unidade, valor e o nome da pasta da rodada.

    uv run python -m scripts.serie_qualidade          # grava o arquivo
    uv run python -m scripts.serie_qualidade --conferir  # falha se o arquivo estiver desatualizado

Rode de novo depois de versionar uma rodada nova.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
RODADAS = RAIZ / "avaliacao" / "rodadas"
ARQUIVO_SERIE = RODADAS / "serie_qualidade.json"
DATA_NA_PASTA = re.compile(r"(\d{4}-\d{2}-\d{2})")


def _ponto(data: str, metrica: str, unidade: str, valor: float, pasta: Path, rodadas: Path) -> dict:
    return {
        "data": data,
        "metrica": metrica,
        "unidade": unidade,
        "valor": round(float(valor), 2),
        "rodada": pasta.relative_to(rodadas).as_posix(),
    }


def _comparacao(pasta: Path, resultado: dict, rodadas: Path) -> list[dict]:
    achada = DATA_NA_PASTA.search(pasta.name)
    # scripts/rodada.py grava a segunda rodada do mesmo dia em <data>-<conjunto>-2, -3 e assim por diante.
    tipo = re.search(r"-(oficial|desenvolvimento)(?:-\d+)?$", pasta.name)
    if not achada or not tipo:
        return []
    conjunto = tipo.group(1)
    data = achada.group(1)
    versoes = resultado["versoes"]
    pontos = []
    for versao, nome in (("rag", "com RAG"), ("sem_rag", "sem RAG")):
        if versao in versoes:
            pontos.append(_ponto(data, f"Precisão {conjunto} ({nome})", "%",
                                 versoes[versao]["precisao"]["percentual"], pasta, rodadas))
    if "rag" in versoes:
        pontos.append(_ponto(data, f"Afirmações sem suporte {conjunto} (com RAG)", "%",
                             versoes["rag"]["fidelidade"]["percentual_sem_suporte"], pasta, rodadas))
    return pontos


def _roteamento(pasta: Path, resultado: dict, rodadas: Path) -> list[dict]:
    registro = yaml.safe_load((pasta / "registro.yaml").read_text(encoding="utf-8"))
    if registro.get("conjunto") != "s4/roteamento":
        return []
    metrica = "Roteamento: acerto (só regra)" if registro.get("so_regra") else "Roteamento: acerto"
    return [_ponto(str(registro["data"])[:10], metrica, "%", resultado["resumo"]["acerto"]["taxa"] * 100,
                   pasta, rodadas)]


def _latencia(pasta: Path, resultado: dict, rodadas: Path) -> list[dict]:
    if resultado.get("ensaio") or resultado.get("interrompida") or resultado.get("p95_s") is None:
        return []
    data = str(resultado["data"])[:10]
    exibicao = resultado.get("exibicao")
    if not isinstance(exibicao, dict):
        return [_ponto(data, "Latência p95 (só o servidor)", "s", resultado["p95_s"], pasta, rodadas)]
    p95 = exibicao["p95_com_exibicao_s"] if exibicao.get("soma_ao_p95") else resultado["p95_s"]
    return [_ponto(data, "Latência p95", "s", p95, pasta, rodadas)]


def coletar(rodadas: Path = RODADAS) -> list[dict]:
    pontos: list[dict] = []
    for arquivo in sorted(rodadas.rglob("resultado.*")):
        pasta = arquivo.parent
        if arquivo.suffix == ".yaml":
            resultado = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
            if not isinstance(resultado, dict):  # vazio (rodada interrompida) ou em outro formato
                continue
            if "versoes" in resultado:
                pontos += _comparacao(pasta, resultado, rodadas)
            elif "acerto" in resultado.get("resumo", {}) and (pasta / "registro.yaml").exists():
                pontos += _roteamento(pasta, resultado, rodadas)
        elif arquivo.suffix == ".json":
            resultado = json.loads(arquivo.read_text(encoding="utf-8"))
            if isinstance(resultado, dict) and "p95_s" in resultado:
                pontos += _latencia(pasta, resultado, rodadas)
    return sorted(pontos, key=lambda p: (p["data"], p["metrica"], p["rodada"]))


def serializar(pontos: list[dict]) -> str:
    conteudo = {"gerado_por": "scripts/serie_qualidade.py", "pontos": pontos}
    return json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conferir", action="store_true", help="só confere se o arquivo está atualizado")
    args = parser.parse_args(argv)

    novo = serializar(coletar())
    if args.conferir:
        atual = ARQUIVO_SERIE.read_text(encoding="utf-8") if ARQUIVO_SERIE.exists() else ""
        if atual != novo:
            print(f"{ARQUIVO_SERIE.relative_to(RAIZ)} está desatualizado: rode `uv run python -m scripts.serie_qualidade`.")
            return 1
        print("Série atualizada.")
        return 0
    ARQUIVO_SERIE.write_text(novo, encoding="utf-8")
    print(f"{len(json.loads(novo)['pontos'])} pontos em {ARQUIVO_SERIE.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
