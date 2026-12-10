#!/usr/bin/env python3
"""Mede a recuperação do RAG jurídico, sem LLM (s7-validacao-final, tarefas 2.2 e 4.1, decisão 3).

Para cada pergunta de desenvolvimento (`desenvolvimento.yaml` e `desenvolvimento_crime.yaml`), busca
no eixo jurídico, como a orientação jurídica, e conta um acerto quando algum trecho recuperado é de
um artigo aceito no gabarito (mesma lei e mesmo artigo; inciso e parágrafo não importam). O recall
sai no total e por categoria. As 10 perguntas fora do tema mostram a similaridade do primeiro
trecho, que decide a recusa pelo limite antes do LLM.

As versões comparadas são a de antes da decisão 3 (a linha de base, "atual") e as três candidatas:
    atual  top 5, só o e5 (até 10/12/2026; desde então, o jurídico usa a A)
    A      top 8, só o e5
    B      top 5, só o e5, com a rubrica do artigo do Código Penal no texto que vira vetor
    C      top 5, e5 somado a um BM25 por reciprocal rank fusion

O conjunto oficial nunca é lido.

Uso:
    uv run python -m scripts.medir_recuperacao                 # as quatro versões, na tela
    uv run python -m scripts.medir_recuperacao --versao atual  # só a linha de base
    uv run python -m scripts.medir_recuperacao --gravar        # também grava em avaliacao/rodadas/

As extras acima do limite dependem da conferência de citação, que depende do LLM. Para conferir a
recusa delas com top 5 e top 8 (só perguntas fictícias; a chave fica só no .env):
    uv run --env-file .env python -m scripts.medir_recuperacao --versao atual --extras-llm
"""
from __future__ import annotations

import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
PASTA_CONJUNTOS = RAIZ / "avaliacao" / "conjuntos"
CONJUNTOS = (PASTA_CONJUNTOS / "desenvolvimento.yaml", PASTA_CONJUNTOS / "desenvolvimento_crime.yaml")
PASTA_RODADAS = RAIZ / "avaliacao" / "rodadas"
EIXOS = {"juridico"}
K_ATUAL = 5
K_CANDIDATA_A = 8
# Constante usual do reciprocal rank fusion (Cormack et al., 2009): reduz o peso das primeiras posições.
RRF_K = 60
VERSOES = ("atual", "A", "B", "C")

# Nome do crime no Código Penal (a rubrica que o Planalto mostra acima do artigo). Os arts. 181 a 183
# são disposições gerais, sem rubrica própria.
RUBRICAS_CODIGO_PENAL = {
    "121-A": "Feminicídio",
    "129": "Lesão corporal",
    "138": "Calúnia",
    "139": "Difamação",
    "140": "Injúria",
    "147": "Ameaça",
    "147-A": "Perseguição",
    "147-B": "Violência psicológica contra a mulher",
    "148": "Sequestro e cárcere privado",
    "163": "Dano",
    "213": "Estupro",
    "215-A": "Importunação sexual",
    "216-A": "Assédio sexual",
    "216-B": "Registro não autorizado da intimidade sexual",
    "217-A": "Estupro de vulnerável",
    "218-C": (
        "Divulgação de cena de estupro ou de cena de estupro de vulnerável, de cena de sexo ou de pornografia"
    ),
}

ARTIGO = r"\d+(?:\.\d{3})?(?:-[A-Z])?"
# "art. 7º", "Art. 129, § 9º", "Arts. 213 e 217-A": a lista para no primeiro item que não é artigo.
RE_ARTIGOS = re.compile(rf"\barts?\.\s*({ARTIGO}[º°]?(?:(?:,\s*|\s+e\s+){ARTIGO}[º°]?)*)", re.IGNORECASE)
STOPWORDS = set(
    "a ao aos as com da das de do dos e ela ele em entre essa esse esta este eu foi isso la lhe me meu minha "
    "na nas no nos o os ou para pela pelas pelo pelos por que se sem seu sua ser so te tem um uma voce".split()
)


# --- gabarito ---------------------------------------------------------------------------------


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").casefold()


def _padroes_das_leis(leis: set[str]) -> dict[str, str]:
    """Rótulo da lei na base -> texto que a identifica no gabarito ("Lei 11.340/2006" -> "11.340/2006")."""
    return {lei: _sem_acento(lei.removeprefix("Lei ")) for lei in leis}


def artigos_aceitos(normas: list[str], leis: set[str]) -> set[tuple[str, str]]:
    """(lei, artigo) de cada norma aceita, nas duas formas dos conjuntos.

    "Lei 11.340/2006, art. 7º, II" -> ("Lei 11.340/2006", "7")
    "Arts. 213 e 217-A do Código Penal." -> ("Código Penal", "213") e ("Código Penal", "217-A")
    """
    padroes = _padroes_das_leis(leis)
    aceitos = set()
    for norma in normas:
        texto = _sem_acento(norma)
        achadas = [lei for lei, padrao in padroes.items() if padrao in texto]
        lista = RE_ARTIGOS.search(norma)
        if len(achadas) != 1 or lista is None:
            raise ValueError(f"norma aceita sem uma lei da base e um artigo: {norma!r}")
        aceitos |= {(achadas[0], artigo) for artigo in re.findall(ARTIGO, lista[1])}
    return aceitos


def carregar_perguntas(conjuntos: tuple[Path, ...] = CONJUNTOS) -> tuple[list[dict], list[dict]]:
    """As perguntas do tema e as extras fora do tema dos arquivos de desenvolvimento."""
    perguntas, extras = [], []
    for caminho in conjuntos:
        dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
        perguntas += dados["perguntas"]
        extras += dados.get("extras") or []
    return perguntas, extras


# --- versões ----------------------------------------------------------------------------------

Busca = Callable[[str], list[dict]]


def _tokens(texto: str) -> list[str]:
    # Prefixo de 5 letras como radical grosseiro: "ameaçou", "ameaçar" e "ameaça" viram "ameac".
    return [p[:5] for p in re.findall(r"\w+", _sem_acento(texto)) if p not in STOPWORDS and not p.isdigit()]


class BM25:
    """BM25 Okapi (k1 = 1,5; b = 0,75) escrito no projeto, sem dependência nova."""

    def __init__(self, documentos: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.frequencias = [Counter(_tokens(d)) for d in documentos]
        self.tamanhos = [sum(f.values()) for f in self.frequencias]
        self.media = sum(self.tamanhos) / max(len(self.tamanhos), 1)
        presencas = Counter(t for f in self.frequencias for t in f)
        n = len(documentos)
        self.idf = {t: math.log(1 + (n - q + 0.5) / (q + 0.5)) for t, q in presencas.items()}

    def notas(self, consulta: str) -> list[float]:
        termos = [t for t in _tokens(consulta) if t in self.idf]
        notas = []
        for freq, tamanho in zip(self.frequencias, self.tamanhos):
            nota = 0.0
            for termo in termos:
                f = freq.get(termo, 0)
                if f:
                    nota += self.idf[termo] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * tamanho / self.media))
            notas.append(nota)
        return notas


def fundir_rrf(rankings: list[list[str]], k: int = RRF_K) -> list[str]:
    """Reciprocal rank fusion: soma 1 / (k + posição) de cada ranking; empate fica na ordem do primeiro."""
    pontos: dict[str, float] = {}
    for ranking in rankings:
        for posicao, chave in enumerate(ranking, start=1):
            pontos[chave] = pontos.get(chave, 0.0) + 1 / (k + posicao)
    primeiro = {chave: i for i, chave in enumerate(rankings[0])}
    return sorted(pontos, key=lambda c: (-pontos[c], primeiro.get(c, len(primeiro))))


def busca_e5(indice, k: int) -> Busca:
    return lambda pergunta: [t for t, _ in indice.buscar(pergunta, k=k, eixos=EIXOS)]


def busca_hibrida(indice, k: int = K_ATUAL) -> Busca:
    """e5 e BM25 sobre todos os trechos do eixo jurídico, fundidos por RRF."""
    trechos = [t for t in indice.trechos if t["eixo"] in EIXOS]
    bm25 = BM25([f"{t['citacao']}\n{t['capitulo']}\n{t['texto']}" for t in trechos])
    por_id = {t["id"]: t for t in trechos}

    def buscar(pergunta: str) -> list[dict]:
        e5 = [t["id"] for t, _ in indice.buscar(pergunta, k=len(trechos), eixos=EIXOS)]
        notas = bm25.notas(pergunta)
        lexical = [trechos[i]["id"] for i in sorted(range(len(trechos)), key=lambda i: -notas[i]) if notas[i] > 0]
        return [por_id[chave] for chave in fundir_rrf([e5, lexical])[:k]]

    return buscar


def com_rubricas(trechos: list[dict], rubricas: dict[str, str] = RUBRICAS_CODIGO_PENAL) -> list[dict]:
    """Cópia dos trechos com a rubrica na primeira linha do texto, como a ingestão já faz no 216-A."""
    saida = []
    for t in trechos:
        rubrica = rubricas.get(t["artigo"]) if t["lei"] == "Código Penal" else None
        if rubrica and not t["texto"].startswith(rubrica):
            t = {**t, "texto": f"{rubrica}\n{t['texto']}"}
        saida.append(t)
    return saida


# --- medição ----------------------------------------------------------------------------------


def medir(perguntas: list[dict], buscar: Busca, leis: set[str]) -> dict:
    """Recall no total e por categoria, com os artigos recuperados das perguntas sem acerto."""
    por_categoria: dict[str, dict] = {}
    falhas = []
    for p in perguntas:
        aceitos = artigos_aceitos(p["normas_aceitas"], leis)
        recuperados = buscar(p["pergunta"])
        acertou = any((t["lei"], t["artigo"]) in aceitos for t in recuperados)
        categoria = por_categoria.setdefault(p["categoria"], {"acertos": 0, "total": 0})
        categoria["acertos"] += acertou
        categoria["total"] += 1
        if not acertou:
            falhas.append({"id": p["id"], "recuperados": [t["citacao"] for t in recuperados]})
    acertos = sum(c["acertos"] for c in por_categoria.values())
    return {
        "acertos": acertos,
        "total": len(perguntas),
        "recall": round(acertos / len(perguntas), 4) if perguntas else None,
        "por_categoria": dict(sorted(por_categoria.items())),
        "falhas": falhas,
    }


def similaridades_extras(extras: list[dict], indice, limite: float) -> list[dict]:
    """Similaridade do e5 do primeiro trecho, o mesmo cálculo da recusa em app.rag.resposta."""
    saida = []
    for e in extras:
        _, similaridade = indice.buscar(e["pergunta"], k=1, eixos=EIXOS)[0]
        saida.append({"id": e["id"], "similaridade": round(similaridade, 4), "recusada_pelo_limite": similaridade < limite})
    return saida


def recusas_extras_com_llm(extras: list[dict], indice, cliente, ks: tuple[int, ...] = (K_ATUAL, K_CANDIDATA_A)) -> list[dict]:
    """Cada extra pelo jurídico de verdade (limite, LLM e conferência de citação), com cada top k.

    As extras acima do limite só são recusadas pela conferência de citação, e um top maior amplia o
    que ela aceita: esta é a parte da recusa que a similaridade sozinha não mostra.
    """
    from app.rag import resposta

    saida = []
    for e in extras:
        linha = {"id": e["id"]}
        for k in ks:
            r = resposta.responder(e["pergunta"], indice, cliente, k=k)
            linha[f"top{k}"] = {"recusada": r["recusada"], "citacoes": [c["citacao"] for c in r["citacoes"]]}
        saida.append(linha)
    return saida


def menor_similaridade_do_tema(perguntas: list[dict], indice) -> dict:
    """A pergunta do tema com o primeiro trecho menos parecido: abaixo do limite, ela seria recusada."""
    menor = min(
        ((p["id"], indice.buscar(p["pergunta"], k=1, eixos=EIXOS)[0][1]) for p in perguntas), key=lambda par: par[1]
    )
    return {"id": menor[0], "similaridade": round(menor[1], 4)}


def escolher(resultados: dict[str, dict], extras_recusadas: dict[str, int]) -> str:
    """Critério da decisão 3: maior recall em "crime" sem piorar outra categoria nem a recusa das extras.

    Em empate, vence a mais simples, na ordem A, B e C. Se nenhuma candidata passar, fica a atual.
    """
    base = resultados["atual"]["por_categoria"]
    melhor, melhor_crime = "atual", base["crime"]["acertos"]
    for versao in ("A", "B", "C"):
        if versao not in resultados:
            continue
        categorias = resultados[versao]["por_categoria"]
        piora = any(categorias[c]["acertos"] < base[c]["acertos"] for c in base)
        if piora or extras_recusadas[versao] < extras_recusadas["atual"]:
            continue
        if categorias["crime"]["acertos"] > melhor_crime:
            melhor, melhor_crime = versao, categorias["crime"]["acertos"]
    return melhor


def rodar(versoes: tuple[str, ...] = VERSOES, extras_llm: bool = False) -> dict:
    from app.rag.indice import Indice, carregar_trechos
    from app.rag.resposta import LIMITE_SIMILARIDADE

    perguntas, extras = carregar_perguntas()
    trechos = [t for t in carregar_trechos() if t["eixo"] in EIXOS]
    leis = {t["lei"] for t in trechos}
    atual = Indice(trechos)
    indices = {"atual": atual, "A": atual, "C": atual}
    if "B" in versoes:
        indices["B"] = Indice(com_rubricas(trechos))
    buscas = {
        "atual": lambda: busca_e5(atual, K_ATUAL),
        "A": lambda: busca_e5(atual, K_CANDIDATA_A),
        "B": lambda: busca_e5(indices["B"], K_ATUAL),
        "C": lambda: busca_hibrida(atual, K_ATUAL),
    }
    resultados, extras_recusadas = {}, {}
    for versao in versoes:
        resultado = medir(perguntas, buscas[versao](), leis)
        resultado["extras"] = similaridades_extras(extras, indices[versao], LIMITE_SIMILARIDADE)
        resultado["menor_do_tema"] = menor_similaridade_do_tema(perguntas, indices[versao])
        extras_recusadas[versao] = sum(e["recusada_pelo_limite"] for e in resultado["extras"])
        resultados[versao] = resultado
    saida = {
        "data": date.today().isoformat(),
        "conjuntos": [str(c.relative_to(RAIZ)) for c in CONJUNTOS],
        "limite_similaridade": LIMITE_SIMILARIDADE,
        "versoes": resultados,
    }
    if "atual" in resultados and len(resultados) > 1:
        saida["vencedora"] = escolher(resultados, extras_recusadas)
    if extras_llm:
        from app import llm

        cliente = llm.cliente()
        saida["extras_llm"] = {"modelo": cliente.modelo, "respostas": recusas_extras_com_llm(extras, atual, cliente)}
    return saida


def _imprimir(saida: dict) -> None:
    for versao, r in saida["versoes"].items():
        categorias = ", ".join(f"{c} {v['acertos']}/{v['total']}" for c, v in r["por_categoria"].items())
        recusadas = sum(e["recusada_pelo_limite"] for e in r["extras"])
        print(f"{versao:5} {r['acertos']}/{r['total']}  [{categorias}]")
        print(f"      extras recusadas pelo limite: {recusadas}/{len(r['extras'])}; menor do tema: {r['menor_do_tema']}")
        for falha in r["falhas"]:
            print(f"      sem acerto {falha['id']}: {falha['recuperados']}")
    if "vencedora" in saida:
        print(f"vencedora: {saida['vencedora']}")
    if "extras_llm" in saida:
        print(f"extras com o LLM ({saida['extras_llm']['modelo']}):")
        for linha in saida["extras_llm"]["respostas"]:
            print(f"      {linha['id']}: " + "; ".join(f"{k} recusada={v['recusada']} {v['citacoes']}" for k, v in linha.items() if k != "id"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--versao", action="append", choices=VERSOES, help="padrão: as quatro")
    parser.add_argument("--gravar", action="store_true", help="grava avaliacao/rodadas/s7-recuperacao-<data>/")
    parser.add_argument(
        "--extras-llm", action="store_true", help="também passa as extras pelo LLM do .env, com top 5 e top 8"
    )
    args = parser.parse_args()
    saida = rodar(tuple(args.versao) if args.versao else VERSOES, extras_llm=args.extras_llm)
    _imprimir(saida)
    if args.gravar:
        pasta = PASTA_RODADAS / f"s7-recuperacao-{saida['data']}"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "resultado.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"gravado em {pasta.relative_to(RAIZ)}/resultado.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
