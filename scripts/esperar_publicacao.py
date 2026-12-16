#!/usr/bin/env python3
"""Espera o App Service subir a imagem nova (s7-validacao-final, decisão 10, tarefa 7.4; #248).

Depois do `az webapp config container set`, o container antigo continua respondendo até o novo passar
no teste de partida, então a URL não diz qual versão está no ar. Este script lê o log da plataforma
(`..._docker.log`, pela API do Kudu, com o token do `az`) e espera, depois do horário `--desde`, a
linha que cria o container com a imagem pedida e, em seguida, "Site started". Falha se a plataforma
registrar uma partida malsucedida ou se o tempo acabar. O log da plataforma não tem dado da usuária:
os logs da aplicação continuam desligados.

    python3 -m scripts.esperar_publicacao --site rede-lilas --imagem redelilas.azurecr.io/rede-lilas:45253bf \\
        --desde 2026-12-10T14:29:57Z
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

LINHA = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.\d+)?Z\s+(.*)$")
# Partidas que a plataforma desiste de esperar ou que falham no teste de partida.
FALHAS = ("Site startup probe failed", "didn't respond to HTTP pings", "Container start failed", "ImagePullFailure")


def _instante(texto: str) -> datetime:
    return datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(timezone.utc)


def situacao(linhas: list[str], desde: datetime, imagem: str) -> tuple[str, str]:
    """('pronto' | 'falhou' | 'esperando', detalhe) a partir das linhas do log da plataforma."""
    criou = None
    for linha in linhas:
        achou = LINHA.match(linha.strip())
        if not achou:
            continue
        quando = _instante(achou[1] + "Z")
        if quando < desde:
            continue
        mensagem = achou[2]
        if f"Creating container with image: {imagem} " in mensagem + " ":
            criou = quando
        elif criou and any(f in mensagem for f in FALHAS):
            return "falhou", f"{achou[1]}Z {mensagem[:160]}"
        elif criou and mensagem.startswith("Site started"):
            return "pronto", f"container criado às {criou:%H:%M:%S} UTC e site no ar às {quando:%H:%M:%S} UTC"
    return "esperando", "container com a imagem pedida ainda não criado" if criou is None else "esperando o site subir"


def _token() -> str:
    return subprocess.run(["az", "account", "get-access-token", "--query", "accessToken", "-o", "tsv"],
                          check=True, capture_output=True, text=True).stdout.strip()


def _ler(url: str, token: str) -> bytes:
    pedido = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return resposta.read()


def linhas_recentes(site: str, desde: datetime) -> list[str]:
    """Linhas dos logs da plataforma atualizados depois de `desde` (um arquivo por instância e dia)."""
    token = _token()
    base = f"https://{site}.scm.azurewebsites.net"
    arquivos = json.loads(_ler(f"{base}/api/logs/docker", token))
    linhas = []
    for arquivo in arquivos:
        if _instante(arquivo["lastUpdated"]) >= desde and arquivo["href"].endswith("_docker.log"):
            linhas += _ler(arquivo["href"], token).decode("utf-8", "replace").splitlines()
    return sorted(linhas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site", required=True)
    parser.add_argument("--imagem", required=True, help="Nome completo da imagem, com a tag")
    parser.add_argument("--desde", required=True, help="Instante UTC da troca da imagem (ISO 8601)")
    parser.add_argument("--tempo-limite", type=float, default=900, help="Segundos de espera (padrão: 15 min)")
    parser.add_argument("--intervalo", type=float, default=15)
    args = parser.parse_args(argv)
    desde, fim = _instante(args.desde), time.monotonic() + args.tempo_limite
    while True:
        estado, detalhe = situacao(linhas_recentes(args.site, desde), desde, args.imagem)
        print(f"{datetime.now(timezone.utc):%H:%M:%S} UTC: {estado} ({detalhe})", flush=True)
        if estado != "esperando":
            return 0 if estado == "pronto" else 1
        if time.monotonic() > fim:
            print("Tempo esgotado: a imagem nova não subiu.")
            return 1
        time.sleep(args.intervalo)


if __name__ == "__main__":
    sys.exit(main())
