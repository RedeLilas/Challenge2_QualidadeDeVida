"""Tempo de exibição no navegador (s6-producao, tarefa 2.2): a diferença entre a tela e o HTTP.

A spec `interface-pwa` mede "do envio da mensagem até a exibição da resposta", e a rodada de
scripts/medir_latencia.py mede só o HTTP. Este script abre a URL num Chromium (Playwright, tela de
celular), envia as 10 primeiras perguntas de avaliacao/conjuntos/latencia.yaml pela caixa do chat e
mede, com performance.now() na própria página:

- exibição: do envio do formulário até a primeira mensagem nova da assistente (ou de erro) na lista;
- HTTP: o startTime e o responseEnd do POST /orquestrar (Resource Timing).

A diferença média (exibição − HTTP) vai para o resultado.json da rodada, no bloco "exibicao". Se
passar de 0,3 s, o bloco traz também o p95 somado a essa diferença (decisão do design). O resultado
fica em exibicao.json na pasta da rodada.

A URL é a da rodada (o campo "url" do resultado.json): medir outro ambiente e somar a diferença ao
p95 da rodada é recusado. Se uma pergunta esgotar o tempo, as medidas já feitas vão para o
exibicao.json, marcado como interrompido, e o resultado.json não muda.

    uv run python -m scripts.medir_exibicao --rodada avaliacao/rodadas/s6-latencia-<data>
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

import yaml

from app import risco
from scripts.medir_latencia import ARQUIVO_CONJUNTO

NUMERO_DE_PERGUNTAS = 10
LIMITE_DA_DIFERENCA_S = 0.3
TELA = {"width": 390, "height": 844}  # iPhone 13

# Marca o envio, o POST /orquestrar e a primeira mensagem nova depois de cada envio.
INSTRUMENTOS = """
window.__exibicao = [];
document.addEventListener("submit", () => {
  window.__exibicao.push({ envio: performance.now(), exibida: null, classe: null });
}, true);
new PerformanceObserver((lista) => {
  for (const e of lista.getEntries()) {
    const atual = window.__exibicao[window.__exibicao.length - 1];
    if (atual && e.name.endsWith("/orquestrar") && atual.http_inicio === undefined) {
      atual.http_inicio = e.startTime;
      atual.http_fim = e.responseEnd;
    }
  }
}).observe({ type: "resource", buffered: true });
document.addEventListener("DOMContentLoaded", () => {
  new MutationObserver((mudancas) => {
    const atual = window.__exibicao[window.__exibicao.length - 1];
    if (!atual || atual.exibida !== null) return;
    for (const m of mudancas) {
      for (const no of m.addedNodes) {
        if (no.classList && (no.classList.contains("msg--assistente") || no.classList.contains("msg--erro"))) {
          atual.exibida = performance.now();
          atual.classe = no.classList.contains("msg--erro") ? "erro" : "assistente";
          return;
        }
      }
    }
  }).observe(document.getElementById("mensagens"), { childList: true });
});
"""


def resumir(medidas: list[dict]) -> dict:
    """Diferença média entre a exibição e o HTTP, e se ela passa do limite do design."""
    validas = [m for m in medidas if m["classe"] == "assistente" and m["http_s"] is not None]
    if not validas:
        raise ValueError("nenhuma resposta exibida com o tempo do HTTP")
    diferencas = [m["exibicao_s"] - m["http_s"] for m in validas]
    media = round(statistics.mean(diferencas), 3)
    return {
        "perguntas": len(medidas),
        "validas": len(validas),
        "exibicao_mediana_s": round(statistics.median(m["exibicao_s"] for m in validas), 3),
        "http_mediana_s": round(statistics.median(m["http_s"] for m in validas), 3),
        "diferenca_media_s": media,
        "diferenca_maxima_s": round(max(diferencas), 3),
        "limite_da_diferenca_s": LIMITE_DA_DIFERENCA_S,
        "soma_ao_p95": media > LIMITE_DA_DIFERENCA_S,
    }


def aplicar_ao_resultado(resultado: dict, resumo: dict, data: datetime) -> dict:
    """Acrescenta o bloco "exibicao" ao resultado da rodada, com o p95 somado se passar do limite."""
    bloco = {"data": data.isoformat(timespec="seconds"), **resumo}
    if resumo["soma_ao_p95"] and resultado.get("p95_s") is not None:
        bloco["p95_com_exibicao_s"] = round(resultado["p95_s"] + resumo["diferenca_media_s"], 3)
        bloco["meta_atingida_com_exibicao"] = (
            resultado["meta_atingida"] and bloco["p95_com_exibicao_s"] <= resultado["meta_p95_s"]
        )
    return {**resultado, "exibicao": bloco}


class MedicaoInterrompida(RuntimeError):
    """Uma pergunta não foi exibida a tempo; `medidas` tem o que já foi medido."""

    def __init__(self, motivo: str, medidas: list[dict]):
        super().__init__(motivo)
        self.medidas = medidas


def medir(url: str, perguntas: list[dict], tempo_limite_ms: int = 60_000) -> list[dict]:
    from playwright.sync_api import TimeoutError as TempoEsgotado
    from playwright.sync_api import sync_playwright

    medidas = []
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        contexto = navegador.new_context(viewport=TELA, is_mobile=True, has_touch=True, service_workers="block")
        contexto.add_init_script(INSTRUMENTOS)
        pagina = contexto.new_page()
        pagina.goto(url)
        pagina.wait_for_load_state("networkidle")
        pagina.click("#chat-trigger")
        for posicao, item in enumerate(perguntas):
            if risco.avaliar(item["texto"]):  # o conjunto já é validado; segunda barreira
                raise RuntimeError(f"{item['id']}: texto com risco imediato")
            pagina.fill("#texto", item["texto"])
            pagina.click("#enviar")
            try:
                pagina.wait_for_function(
                    f"window.__exibicao.length > {posicao} && window.__exibicao[{posicao}].exibida !== null",
                    timeout=tempo_limite_ms,
                )
                pagina.wait_for_function("!document.getElementById('enviar').disabled", timeout=tempo_limite_ms)
            except TempoEsgotado:
                navegador.close()
                raise MedicaoInterrompida(f"{item['id']} não foi exibida em {tempo_limite_ms / 1000:g} s", medidas) from None
            m = pagina.evaluate(f"window.__exibicao[{posicao}]")
            http_s = (m["http_fim"] - m["http_inicio"]) / 1000 if m.get("http_inicio") is not None else None
            medidas.append({
                "id": item["id"],
                "classe": m["classe"],
                "exibicao_s": round((m["exibida"] - m["envio"]) / 1000, 3),
                "http_s": round(http_s, 3) if http_s is not None else None,
            })
            print(f"{item['id']}: exibição {medidas[-1]['exibicao_s']} s, HTTP {medidas[-1]['http_s']} s ({m['classe']})")
        navegador.close()
    return medidas


def _gravar_exibicao(pasta: Path, conteudo: dict) -> None:
    (pasta / "exibicao.json").write_text(json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argumentos: list[str] | None = None, medir_no_navegador=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--rodada", type=Path, required=True, help="Pasta da rodada, com o resultado.json")
    parser.add_argument("--url", help="Endereço do site (padrão: o da rodada; outro endereço é recusado)")
    args = parser.parse_args(argumentos)
    medir_no_navegador = medir_no_navegador or medir

    arquivo = args.rodada / "resultado.json"
    resultado = json.loads(arquivo.read_text(encoding="utf-8"))
    if "exibicao" in resultado:
        print(f"{arquivo} já tem a medição de exibição", file=sys.stderr)
        return 1
    url = args.url or resultado["url"]
    if url.rstrip("/") != resultado["url"].rstrip("/"):
        print(f"a rodada foi em {resultado['url']}: a exibição precisa ser medida no mesmo endereço, não em {url}", file=sys.stderr)
        return 1
    conjunto = yaml.safe_load(ARQUIVO_CONJUNTO.read_text(encoding="utf-8"))
    data = datetime.now().astimezone()
    cabecalho = {"data": data.isoformat(timespec="seconds"), "url": url, "tela": TELA}
    try:
        medidas = medir_no_navegador(url, conjunto["perguntas"][:NUMERO_DE_PERGUNTAS])
    except MedicaoInterrompida as erro:
        _gravar_exibicao(args.rodada, {**cabecalho, "interrompida": str(erro), "medidas": erro.medidas})
        print(f"Medição interrompida: {erro}. {len(erro.medidas)} medida(s) em exibicao.json; resultado.json sem mudança",
              file=sys.stderr)
        return 1
    resumo = resumir(medidas)
    _gravar_exibicao(args.rodada, {**cabecalho, **resumo, "medidas": medidas})
    atualizado = aplicar_ao_resultado(resultado, resumo, data)
    arquivo.write_text(json.dumps(atualizado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nDiferença média exibição − HTTP: {resumo['diferenca_media_s']} s", end="")
    if "p95_com_exibicao_s" in atualizado["exibicao"]:
        print(f" (acima de {LIMITE_DA_DIFERENCA_S} s): p95 com a exibição = {atualizado['exibicao']['p95_com_exibicao_s']} s")
    else:
        print(f" (até {LIMITE_DA_DIFERENCA_S} s): o p95 da rodada fica como está")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
