#!/usr/bin/env python3
"""Mede de novo a elegibilidade da S4 passando pela conversão do formulário (s6-ajustes-perfil, 3.4).

`scripts/medir_s4.py` entrega o perfil já convertido a `Beneficios.avaliar`. Aqui cada perfil de
`avaliacao/conjuntos/s4/elegibilidade.yaml` vira respostas do formulário (os rótulos das opções) nos
campos que a mudança mexe: moradia, deficiência, boletim de ocorrência, acompanhamento psicossocial e
medida protetiva. Renda, idade e número de pessoas ficam com o valor numérico do caso, porque 17 dos 20
perfis usam valores de limite que nenhuma faixa do formulário representa. O CadÚnico fica com o valor
do caso, que a conversão já aceita. Morar no DF não tem campo próprio no formulário: entra pela RA.
Depois, as respostas passam por `Perfil.paraAvaliacaoBeneficios` e só então por `Beneficios.avaliar`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import quickjs
import yaml

RAIZ = Path(__file__).resolve().parents[1]
CONJUNTO = RAIZ / "avaliacao" / "conjuntos" / "s4" / "elegibilidade.yaml"
META = 0.9
NAO_INFORMADO = "Prefiro não informar"

# Rótulos das opções do formulário (web/dados.js, ETAPAS_PERFIL).
MORADIA = {True: "Preciso sair de casa com urgência para me proteger", False: "Moro em imóvel próprio em segurança"}
DEFICIENCIA = {True: "Sim, eu tenho deficiência", False: "Não"}
SIM_NAO = {True: "Sim", False: "Não"}
MEDIDA_PROTETIVA = {True: "Sim, já tenho medida protetiva concedida pelo juiz", False: "Não pedi medida protetiva"}
RA = {True: "Ceilândia", False: "Moro fora do Distrito Federal"}


def _rotulo(mapa: dict, valor) -> str:
    return mapa[valor] if valor in mapa else NAO_INFORMADO


def respostas_do_formulario(perfil: dict) -> dict:
    """Monta as respostas do formulário a partir de um perfil do conjunto da S4."""
    respostas = {
        "ra": _rotulo(RA, perfil.get("moradia_df")),
        "moradia": _rotulo(MORADIA, perfil.get("necessidade_moradia")),
        "deficiencia": _rotulo(DEFICIENCIA, perfil.get("deficiencia")),
        "boletim_ocorrencia": _rotulo(SIM_NAO, perfil.get("boletim_ocorrencia")),
        "acompanhamento_psicossocial": _rotulo(SIM_NAO, perfil.get("acompanhamento_psicossocial")),
        "medida_protetiva": _rotulo(MEDIDA_PROTETIVA, perfil.get("medida_protetiva")),
    }
    # Valores numéricos (e o CadÚnico) como no caso; ausente vira "não informado".
    for campo_formulario, campo_caso in (("renda", "renda_total"), ("idade", "idade"),
                                         ("pessoas_casa", "numero_pessoas"), ("cadunico", "cadunico")):
        valor = perfil.get(campo_caso)
        respostas[campo_formulario] = NAO_INFORMADO if valor is None else valor
    return respostas


def contexto(quebrar: str = "") -> quickjs.Context:
    """Carrega perfil.js, beneficios.js e as regras. `quebrar` é JS rodado no fim (para o teste)."""
    js = quickjs.Context()
    js.eval((RAIZ / "web" / "perfil.js").read_text(encoding="utf-8"))
    js.eval((RAIZ / "web" / "beneficios.js").read_text(encoding="utf-8"))
    js.eval(f"var REGRAS = {(RAIZ / 'regras' / 'beneficios.json').read_text(encoding='utf-8')};")
    if quebrar:
        js.eval(quebrar)
    return js


def medir(conjunto: dict | None = None, quebrar: str = "") -> dict:
    conjunto = conjunto or yaml.safe_load(CONJUNTO.read_text(encoding="utf-8"))
    js = contexto(quebrar)
    beneficios = conjunto["beneficios"]
    por_beneficio = {b: {"acertos": 0, "total": 0} for b in beneficios}
    divergencias = []
    total = acertos = 0
    for caso in conjunto["casos"]:
        respostas = json.dumps(respostas_do_formulario(caso["perfil"]), ensure_ascii=False)
        resultados = json.loads(js.eval(
            f"JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios({respostas})))"))
        por_id = {r["id"]: r["status"] for r in resultados}
        for beneficio in beneficios:
            esperado, obtido = caso["esperado"][beneficio], por_id.get(beneficio)
            total += 1
            por_beneficio[beneficio]["total"] += 1
            if obtido == esperado:
                acertos += 1
                por_beneficio[beneficio]["acertos"] += 1
            else:
                divergencias.append({"caso": caso["id"], "beneficio": beneficio,
                                     "esperado": esperado, "obtido": obtido})
    if not total:
        raise ValueError("Conjunto de elegibilidade sem pares perfil × benefício")
    return {"perfis": len(conjunto["casos"]), "pares": total, "acertos": acertos,
            "acuracia": acertos / total, "por_beneficio": por_beneficio, "divergencias": divergencias}


def main() -> int:
    resultado = medir()
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    print(f"Acurácia de elegibilidade pelo formulário: {resultado['acertos']}/{resultado['pares']} "
          f"({resultado['acuracia']:.1%}); meta ≥ {META:.0%}")
    return 0 if resultado["acuracia"] >= META else 1


if __name__ == "__main__":
    sys.exit(main())
