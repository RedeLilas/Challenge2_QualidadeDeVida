"""Simulação do tempo até o 190 na URL (referência para a tarefa 5.2; não substitui os celulares).

Refaz o método do design da s6-producao ("Referência por simulação"): Chromium em tela de celular, 10 frases
de risco de tests/casos_risco.yaml, do clique em enviar até o quadro seguinte ao do botão "Ligar 190" no DOM e com
layout (requestAnimationFrame), medido com performance.now() na própria página. O tempo até o DOM fica ao lado. Cada frase é enviada numa página recém-aberta, sem service
worker. Situações: CPU 4× e 6× mais lenta (Emulation.setCPUThrottlingRate), internet lenta (400 ms de
latência, 1,5 Mbit/s de download, 750 kbit/s de upload) e as regras de risco sem carregar (o pedido de
/regras/risco_imediato.json é bloqueado, e o alerta vem do servidor).

    uv run python avaliacao/rodadas/s7/2026-12-10-versao-final/simular_190.py
"""
import json, statistics, sys
from datetime import datetime
from pathlib import Path
import yaml
from playwright.sync_api import sync_playwright

URL = "https://rede-lilas.azurewebsites.net"
RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parent
FRASES = [c["frase"] for c in yaml.safe_load((RAIZ / "tests" / "casos_risco.yaml").read_text(encoding="utf-8"))["risco"][::7][:10]]
INSTRUMENTOS = """
window.__t = {};
document.addEventListener("click", (e) => {
  if (e.target.closest && e.target.closest("#enviar") && window.__t.envio === undefined) window.__t.envio = performance.now();
}, true);
new MutationObserver(() => {
  if (window.__t.envio === undefined || window.__t.dom !== undefined) return;
  const botao = document.querySelector(".alerta__ligar");
  if (botao && botao.getClientRects().length && window.__t.dom === undefined) {
    window.__t.dom = performance.now();
    // O quadro seguinte ao do botão no DOM: o momento em que ele pode aparecer na tela.
    requestAnimationFrame(() => { window.__t.alerta = performance.now(); });
  }
}).observe(document, {childList: true, subtree: true});
"""
SITUACOES = [
    ("CPU 4× mais lenta", 4, False, False),
    ("CPU 6× mais lenta e internet lenta", 6, True, False),
    ("Regras de risco sem carregar, CPU 4× mais lenta", 4, False, True),
    ("Regras sem carregar, CPU 6× mais lenta e internet lenta", 6, True, True),
]

def medir_situacao(navegador, cpu, rede_lenta, sem_regras):
    tempos, dom = [], []
    for frase in FRASES:
        contexto = navegador.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
        if sem_regras:
            contexto.route("**/regras/risco_imediato.json", lambda rota: rota.abort())
        contexto.add_init_script(INSTRUMENTOS)
        pagina = contexto.new_page()
        cdp = contexto.new_cdp_session(pagina)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
        if rede_lenta:
            cdp.send("Network.enable")
            cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 400,
                     "downloadThroughput": 1.5e6 / 8, "uploadThroughput": 750e3 / 8})
        pagina.goto(URL)
        pagina.wait_for_load_state("networkidle")
        pagina.click("#chat-trigger")
        pagina.fill("#texto", frase)
        pagina.click("#enviar")
        pagina.wait_for_function("window.__t.alerta !== undefined", timeout=30_000)
        t = pagina.evaluate("window.__t")
        tempos.append(round(t["alerta"] - t["envio"], 1))
        dom.append(round(t["dom"] - t["envio"], 1))
        contexto.close()
    return tempos, dom

def main():
    resultado = {"data": datetime.now().astimezone().isoformat(timespec="seconds"), "url": URL,
                 "versao_imagem": "45253bf", "frases": FRASES, "situacoes": []}
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for nome, cpu, rede, sem_regras in SITUACOES:
            tempos, dom = medir_situacao(navegador, cpu, rede, sem_regras)
            linha = {"situacao": nome, "tempos_ms": tempos, "mediana_ms": statistics.median(tempos), "maximo_ms": max(tempos),
                     "ate_o_dom_ms": dom, "ate_o_dom_mediana_ms": statistics.median(dom)}
            resultado["situacoes"].append(linha)
            print(f"{nome}: mediana {linha['mediana_ms']:.0f} ms, máximo {linha['maximo_ms']:.0f} ms "
                  f"(até o DOM: mediana {linha['ate_o_dom_mediana_ms']:.0f} ms)", flush=True)
        navegador.close()
    (PASTA / "simulacao_190.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(s["maximo_ms"] <= 2000 for s in resultado["situacoes"]) else 1

if __name__ == "__main__":
    sys.exit(main())
