"""Aviso de mudança no modelo do provedor (s7-validacao-final, decisão 8, tarefa 7.3).

Lê a página pública de changelog da API do DeepSeek, acha a versão mais recente do modelo Flash e
compara com a versão registrada em avaliacao/modelo_producao.txt. O nome `deepseek-flash` não fixa
uma versão, então a troca do modelo pelo provedor só aparece no changelog.

Regra de extração (revisão do PR #249):
- procura no texto da página todas as ocorrências de `DeepSeek-V[0-9]+(\\.[0-9]+)*-Flash-[0-9]{4}`;
- a versão atual é a primeira, porque o changelog lista a mais recente primeiro;
- se a página não abre, o script termina com erro (o workflow falha e o GitHub avisa);
- se a página abre sem nenhuma ocorrência, o caso é "ilegível" e também pede uma issue. Ele nunca é
  tratado como "versão igual", para a verificação não ficar em silêncio se a página mudar de formato.

Não usa a chave do LLM nem envia perguntas ao provedor. Só a biblioteca padrão, para o workflow rodar
sem instalar as dependências da aplicação.

    python -m scripts.changelog_deepseek                      # só mostra o resultado
    python -m scripts.changelog_deepseek --saida <pasta>      # grava issue.md quando há issue

Dentro do GitHub Actions, as saídas `abrir_issue`, `situacao` e `titulo` vão para $GITHUB_OUTPUT.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.request
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL_CHANGELOG = "https://api-docs.deepseek.com/updates"
ARQUIVO_REGISTRADA = RAIZ / "avaliacao" / "modelo_producao.txt"
PADRAO_VERSAO = re.compile(r"DeepSeek-V[0-9]+(?:\.[0-9]+)*-Flash-[0-9]{4}")
TEMPO_LIMITE_S = 30

IGUAL = "igual"
DIFERENTE = "diferente"
ILEGIVEL = "ilegivel"


@dataclass(frozen=True)
class Resultado:
    situacao: str  # igual, diferente ou ilegivel
    registrada: str
    na_pagina: str | None

    @property
    def abrir_issue(self) -> bool:
        return self.situacao != IGUAL


class _Texto(HTMLParser):
    """Junta o texto visível da página, sem o conteúdo de <script> e <style>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self._ignorar = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style"):
            self._ignorar += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._ignorar:
            self._ignorar -= 1

    def handle_data(self, data: str) -> None:
        if not self._ignorar:
            self.partes.append(data)


def texto_da_pagina(html: str) -> str:
    leitor = _Texto()
    leitor.feed(html)
    leitor.close()
    # Sem separador: uma versão partida por tags inline (<code>, <strong>) volta a ficar inteira.
    return "".join(leitor.partes)


def extrair_versao(html: str) -> str | None:
    """Primeira versão do Flash no texto da página, ou None se não houver nenhuma."""
    achada = PADRAO_VERSAO.search(texto_da_pagina(html))
    return achada.group(0) if achada else None


def ler_registrada(caminho: Path = ARQUIVO_REGISTRADA) -> str:
    """A versão registrada: a primeira linha que não está vazia nem começa com #."""
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#"):
            if not PADRAO_VERSAO.fullmatch(linha):
                raise ValueError(f"{caminho}: {linha!r} não tem o formato DeepSeek-V<n>-Flash-<4 dígitos>")
            return linha
    raise ValueError(f"{caminho}: nenhuma versão registrada")


def comparar(registrada: str, html: str) -> Resultado:
    na_pagina = extrair_versao(html)
    if na_pagina is None:
        return Resultado(ILEGIVEL, registrada, None)
    return Resultado(IGUAL if na_pagina == registrada else DIFERENTE, registrada, na_pagina)


def titulo_da_issue(resultado: Resultado) -> str | None:
    if resultado.situacao == DIFERENTE:
        return f"Modelo do DeepSeek mudou no changelog: {resultado.registrada} para {resultado.na_pagina}"
    if resultado.situacao == ILEGIVEL:
        return "Não foi possível ler a versão do modelo no changelog do DeepSeek"
    return None


def corpo_da_issue(resultado: Resultado, url: str, hoje: date) -> str | None:
    if resultado.situacao == IGUAL:
        return None
    comum = [
        f"- Página: {url}",
        f"- Verificação: {hoje.isoformat()} (workflow `changelog-deepseek.yml`)",
        f"- Versão registrada em `avaliacao/modelo_producao.txt`: `{resultado.registrada}`",
    ]
    if resultado.situacao == DIFERENTE:
        return "\n".join([
            "O changelog da API do DeepSeek mostra uma versão do modelo Flash diferente da registrada.",
            "O `deepseek-flash` de produção pode ter mudado sem nenhuma mudança no nosso código.",
            "",
            *comum,
            f"- Versão mais recente no changelog: `{resultado.na_pagina}`",
            "",
            "## O que fazer",
            "",
            "1. Confira na página a data e o que a entrada nova diz.",
            "2. Rode o conjunto de desenvolvimento com a versão nova:",
            f"   `uv run python -m scripts.rodada rodar desenvolvimento --changelog \"{resultado.na_pagina} (<data da entrada>)\"`",
            "3. Compare com a última rodada de desenvolvimento em `avaliacao/rodadas/`.",
            "4. Num PR, atualize `avaliacao/modelo_producao.txt` com a versão nova e registre a comparação.",
            "",
            "A verificação não usa a chave do LLM nem envia perguntas ao provedor (s7-validacao-final, decisão 8).",
        ])
    return "\n".join([
        "A página do changelog da API do DeepSeek abriu, mas nenhuma versão no formato",
        "`DeepSeek-V<números e pontos>-Flash-<4 dígitos>` foi encontrada no texto.",
        "Este caso não é tratado como \"versão igual\": o provedor pode ter trocado o modelo,",
        "ou a página pode ter mudado de formato.",
        "",
        *comum,
        "",
        "## O que fazer",
        "",
        "1. Abra a página e veja qual é a versão mais recente do modelo.",
        "2. Se a versão mudou, siga o mesmo caminho de uma versão nova: rode o conjunto de",
        "   desenvolvimento (`uv run python -m scripts.rodada rodar desenvolvimento --changelog ...`)",
        "   e compare com a última rodada.",
        "3. Se só o formato mudou, ajuste `PADRAO_VERSAO` em `scripts/changelog_deepseek.py` e o teste dele.",
    ])


def buscar_pagina(url: str = URL_CHANGELOG, tempo_limite: float = TEMPO_LIMITE_S) -> str:
    """Baixa a página. Erro HTTP ou de rede sobe como exceção: a página que não abre é falha."""
    pedido = urllib.request.Request(url, headers={"Accept": "text/html"})
    with urllib.request.urlopen(pedido, timeout=tempo_limite) as resposta:
        conjunto = resposta.headers.get_content_charset() or "utf-8"
        return resposta.read().decode(conjunto, errors="replace")


def _escrever_saidas(resultado: Resultado, titulo: str | None) -> None:
    destino = os.environ.get("GITHUB_OUTPUT")
    if not destino:
        return
    with open(destino, "a", encoding="utf-8") as saida:
        saida.write(f"abrir_issue={'true' if resultado.abrir_issue else 'false'}\n")
        saida.write(f"situacao={resultado.situacao}\n")
        saida.write(f"titulo={titulo or ''}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=URL_CHANGELOG)
    parser.add_argument("--registrada", type=Path, default=ARQUIVO_REGISTRADA)
    parser.add_argument("--saida", type=Path, help="pasta onde gravar issue.md, se houver issue")
    args = parser.parse_args(argv)

    registrada = ler_registrada(args.registrada)
    try:
        html = buscar_pagina(args.url)
    except OSError as erro:  # inclui URLError, HTTPError e tempo esgotado
        print(f"A página do changelog não abriu ({args.url}): {erro}", file=sys.stderr)
        return 1

    resultado = comparar(registrada, html)
    titulo = titulo_da_issue(resultado)
    print(f"registrada: {resultado.registrada}")
    print(f"no changelog: {resultado.na_pagina or '(nenhuma versão reconhecível)'}")
    print(f"situação: {resultado.situacao}")

    if resultado.abrir_issue and args.saida:
        args.saida.mkdir(parents=True, exist_ok=True)
        corpo = corpo_da_issue(resultado, args.url, date.today())
        (args.saida / "issue.md").write_text(corpo + "\n", encoding="utf-8")
    _escrever_saidas(resultado, titulo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
