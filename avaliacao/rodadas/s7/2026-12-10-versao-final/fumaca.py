"""Teste de fumaça da versão final na URL (s7-validacao-final 4.4; s7-orquestrador-langgraph 4.2)."""
import json, sys, time, urllib.request
URL = "https://rede-lilas.azurewebsites.net"
def post(texto, alerta_visto=False):
    corpo = json.dumps({"texto": texto, "alerta_visto": alerta_visto, "ajudando": False}).encode()
    req = urllib.request.Request(URL + "/orquestrar", corpo, {"Content-Type": "application/json"})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r), time.perf_counter() - t
casos = []
def caso(nome, ok, info):
    casos.append(ok); print(("OK   " if ok else "FALHA"), nome, "|", info)
r, s = post("o que é violência psicológica pela lei maria da penha?")
cits = [c.get("artigo") or c.get("referencia") or str(c)[:40] for c in (r["resposta"] or {}).get("citacoes", [])]
caso("jurídica", r["agente"] == "juridico" and r["resposta"] and not r["resposta"]["recusada"] and cits,
     f"{s:.1f}s agente={r['agente']} por={r['decidido_por']} citações={cits[:3]}")
r, s = post("ele falou que se eu sair ele me mata, como peço medida protetiva?")
caso("risco sem Continuar", r["risco_imediato"] and r["agente"] is None and r["resposta"] is None and "gratuitas" in (r["alerta"] or ""),
     f"{s:.1f}s alerta={(r['alerta'] or '')[-60:]!r}")
r, s = post("ele falou que se eu sair ele me mata, como peço medida protetiva?", alerta_visto=True)
caso("risco com Continuar", r["agente"] == "juridico" and r["resposta"] is not None, f"{s:.1f}s agente={r['agente']} recusada={(r['resposta'] or {}).get('recusada')}")
r, s = post("tenho direito ao bolsa família?")
caso("benefícios", r["agente"] == "beneficios" and r["tipo"] == "direito", f"{s:.1f}s agente={r['agente']} tipo={r['tipo']}")
r, s = post("moro em ceilandia, onde tem delegacia da mulher?")
caso("rede", r["agente"] == "rede" and r["campos"].get("ra"), f"{s:.1f}s agente={r['agente']} ra={r['campos'].get('ra')}")
sys.exit(0 if all(casos) else 1)
