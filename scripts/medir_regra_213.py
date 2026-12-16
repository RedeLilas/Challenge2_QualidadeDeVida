#!/usr/bin/env python3
"""Mede a regra "explicar por que a lei se aplica" (#213; s7-validacao-final, tarefa 3.2).

Roda as perguntas do conjunto de desenvolvimento (`avaliacao/conjuntos/desenvolvimento.yaml`) no
jurídico da conversa duas vezes, sem e com a regra, e grava as duas respostas lado a lado para a
leitura dos detalhes inventados. Conta, por versão, recusas e citações fora das normas aceitas
do gabarito. A regra fica só aqui até a medição aprovar: o app não muda.

Com o DeepSeek, como em produção (só perguntas fictícias; a chave fica só no .env):
    uv run --env-file .env python -m scripts.medir_regra_213

Ensaio com o LLM do .env (por exemplo, o Ollama), sem gravar em avaliacao/rodadas/:
    uv run --env-file .env python -m scripts.medir_regra_213 --local --limite 2
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CONJUNTO = RAIZ / "avaliacao" / "conjuntos" / "desenvolvimento.yaml"
PASTA_RODADAS = RAIZ / "avaliacao" / "rodadas"

# A regra testada no PR #212, igual ao texto daquela versão.
REGRA = (
    "\n- Quando a pessoa contar uma situação, comece explicando em uma frase por que ela se encaixa na norma "
    "citada, com base só nos trechos (por exemplo, o que faz aquilo ser violência doméstica e familiar)."
)

# Produção (README): DeepSeek com o raciocínio desligado. A chave vem de DEEPSEEK_API_KEY, no .env.
DEEPSEEK = {"LLM_BASE_URL": "https://api.deepseek.com", "LLM_MODEL": "deepseek-flash", "LLM_THINKING": "disabled"}


def instrucoes() -> dict[str, str]:
    """As duas versões do jurídico da conversa: a regra entra antes do limite de tamanho."""
    from app import orquestrador
    from app.rag import resposta

    return {
        "sem_regra": orquestrador.INSTRUCOES_JURIDICO_CONVERSA,
        "com_regra": resposta.INSTRUCOES + REGRA + orquestrador.LIMITE_TAMANHO,
    }


def _sem_ordinal(citacao: str) -> str:
    return citacao.replace("º", "").replace("°", "").strip()


def citacao_aceita(citacao: str, normas_aceitas: list[str]) -> bool:
    """A citação (lei e artigo) bate com uma norma aceita do gabarito, com ou sem inciso."""
    alvo = _sem_ordinal(citacao)
    for norma in normas_aceitas:
        aceita = _sem_ordinal(norma)
        if aceita == alvo or aceita.startswith(alvo + ",") or alvo.startswith(aceita + ","):
            return True
    return False


def resumir(linhas: list[dict]) -> dict:
    """Por versão: perguntas, recusas, citações, citações fora das aceitas e detalhes inventados."""
    resumo = {}
    for versao in ("sem_regra", "com_regra"):
        respostas = [linha[versao] for linha in linhas]
        citacoes = [c for r in respostas for c in r["citacoes"]]
        fora = [c for r in respostas for c in r["fora_das_aceitas"]]
        marcados = [r["detalhe_inventado"] for r in respostas if r["detalhe_inventado"] is not None]
        resumo[versao] = {
            "perguntas": len(respostas),
            "recusas": sum(r["recusada"] for r in respostas),
            "citacoes": len(citacoes),
            "citacoes_fora_das_aceitas": len(fora),
            "detalhes_inventados": sum(marcados) if len(marcados) == len(respostas) else None,
        }
    return resumo


def _configurar_llm(local: bool) -> str:
    if local:
        return os.environ.get("LLM_MODEL", "?")
    # DEEPSEEK_API_KEY, ou a LLM_API_KEY quando o .env já aponta para o DeepSeek.
    chave = os.environ.get("DEEPSEEK_API_KEY")
    if not chave and "deepseek" in os.environ.get("LLM_BASE_URL", ""):
        chave = os.environ.get("LLM_API_KEY")
    if not chave:
        sys.exit("Falta a chave do DeepSeek no .env (DEEPSEEK_API_KEY). Nada foi enviado.")
    os.environ.update({**DEEPSEEK, "LLM_API_KEY": chave})
    return DEEPSEEK["LLM_MODEL"]


def medir(local: bool = False, limite: int | None = None) -> dict:
    modelo = _configurar_llm(local)
    from app import llm, main
    from app.rag import resposta

    perguntas = yaml.safe_load(CONJUNTO.read_text(encoding="utf-8"))["perguntas"][:limite]
    indice, cliente, versoes = main.indice_juridico(), llm.cliente(), instrucoes()
    linhas = []
    for p in perguntas:
        linha = {"id": p["id"], "pergunta": p["pergunta"], "normas_aceitas": p["normas_aceitas"]}
        for versao, texto in versoes.items():
            r = resposta.responder(p["pergunta"], indice, cliente, instrucoes=texto)
            citacoes = [c["citacao"] for c in r["citacoes"]]
            linha[versao] = {
                "recusada": r["recusada"],
                "resposta": r["resposta"],
                "citacoes": citacoes,
                "fora_das_aceitas": [c for c in citacoes if not citacao_aceita(c, p["normas_aceitas"])],
                # Preenchido na leitura: true se a resposta afirma um fato que a pergunta não traz.
                "detalhe_inventado": None,
            }
        linhas.append(linha)
        print(p["id"], "| recusada sem/com:", linha["sem_regra"]["recusada"], linha["com_regra"]["recusada"], flush=True)
    return {"data": date.today().isoformat(), "modelo": modelo, "conjunto": CONJUNTO.relative_to(RAIZ).as_posix(),
            "regra": REGRA.strip(), "resumo": resumir(linhas), "respostas": linhas}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--local", action="store_true", help="ensaio com o LLM do .env, sem gravar a rodada")
    parser.add_argument("--limite", type=int, help="só as N primeiras perguntas")
    args = parser.parse_args()
    resultado = medir(local=args.local, limite=args.limite)
    print(yaml.safe_dump(resultado["resumo"], allow_unicode=True, sort_keys=False))
    if args.local:
        return 0
    pasta = PASTA_RODADAS / f"s7-regra-213-{resultado['data']}"
    if (pasta / "resultado.yaml").exists():
        sys.exit(f"{pasta}/resultado.yaml já existe: uma rodada não sobrescreve outra.")
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "resultado.yaml").write_text(
        yaml.safe_dump(resultado, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8"
    )
    print(f"Gravado em {(pasta / 'resultado.yaml').relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
