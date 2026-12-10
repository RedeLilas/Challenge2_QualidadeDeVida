"""Partida a frio na URL, como na S5 (25/11): /saude, POST /transcrever vazio (503 carregando, 422 pronto)
e uma pergunta jurídica fictícia assim que /saude responde. Tempos a partir do 'az webapp start'."""
import json, sys, threading, time, urllib.request, urllib.error
URL = "https://rede-lilas.azurewebsites.net"
t0 = float(sys.argv[1])
def agora(): return time.time() - t0
def status(rota, corpo=None):
    req = urllib.request.Request(URL + rota, corpo, {"Content-Type": "application/json"} if corpo is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=8) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, b""
    except Exception as e: return None, str(e).encode()
marcas = {}
def juridica():
    corpo = json.dumps({"texto": "o que é violência psicológica pela lei maria da penha?", "alerta_visto": False, "ajudando": False}).encode()
    ini = agora(); req = urllib.request.Request(URL + "/orquestrar", corpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r: d = json.load(r)
    marcas["juridica_enviada"] = round(ini, 1); marcas["juridica_respondida"] = round(agora(), 1)
    marcas["juridica_citacoes"] = [c.get("artigo") for c in d["resposta"]["citacoes"]]
while agora() < 300 and not ("saude" in marcas and "whisper" in marcas and "juridica_respondida" in marcas):
    if "saude" not in marcas:
        s, b = status("/saude")
        if s == 200 and b"ok" in b:
            marcas["saude"] = round(agora(), 1); threading.Thread(target=juridica, daemon=True).start()
    if "saude" in marcas and "whisper" not in marcas:
        s, _ = status("/transcrever", b"")
        if s == 422: marcas["whisper"] = round(agora(), 1)
    time.sleep(1)
time.sleep(0.5); print(json.dumps(marcas, ensure_ascii=False))
