"""Aviso de mudança no modelo do provedor (s7-validacao-final, decisão 8, tarefa 7.3).

Lê a página pública de changelog da API do DeepSeek, acha a versão mais recente do modelo Flash e
compara com a versão registrada em avaliacao/modelo_producao.txt. O nome `deepseek-flash` não fixa
uma versão, então a troca do modelo pelo provedor só aparece no changelog.

Regra de extração (revisão do PR #249 e do PR #253):
- uma versão é `DeepSeek-V[0-9]+(\\.[0-9]+)*-Flash-[0-9]{4}`, sem outro dígito logo depois;
- o texto é lido sem <script> e <style>, com uma quebra entre blocos (parágrafo, célula, título) e
  sem separador dentro de um bloco, para uma versão partida por <code> ou <strong> voltar inteira;
- as entradas do changelog são os títulos "Date: ...", e a mais recente vem primeiro. A leitura para
  no fim do <article>: o índice lateral e o rodapé da página repetem os títulos e não contam;
- a entrada mais antiga que cita a versão registrada é a que a introduziu. Uma versão citada nela ou
  antes dela é anterior e não conta (por exemplo, a V4.1 em "passa de V4.1-Flash-1017 para
  V4.2-Flash-1209" depois de a equipe registrar a V4.2, ou uma nota sobre o desligamento de uma versão
  antiga). Uma versão que só aparece nas entradas mais novas é mudança, mesmo que entradas sobre outro
  assunto venham antes dela. A ordem não usa os 4 dígitos do fim, que são mês e dia e não ordenam
  entre anos. Se a registrada não aparece na página, vale a primeira entrada que cita o Flash;
- limites: uma volta para uma versão anterior não é detectada, e uma versão nova citada só na entrada
  que introduziu a registrada (página sem o histórico dela) também não;
- se a página não abre, o script termina com erro (o workflow falha e o GitHub avisa);
- se a página abre sem nenhuma entrada "Date:" ou sem versão em nenhuma entrada, o caso é "ilegível" e também
  pede uma issue. Ele nunca é tratado como "versão igual", para a verificação não ficar em silêncio
  se a página mudar de formato.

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
PADRAO_VERSAO = re.compile(r"DeepSeek-V[0-9]+(?:\.[0-9]+)*-Flash-[0-9]{4}(?![0-9])")
TITULO_DE_ENTRADA = re.compile(r"\s*Date:", re.IGNORECASE)
# Tags que separam blocos de texto: entre elas entra uma quebra de linha.
BLOCOS = {"p", "div", "li", "ul", "ol", "td", "th", "tr", "table", "br", "section", "article",
          "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote"}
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
    """Lê o texto visível, sem <script> e <style>, separado nas seções de cada <h2>.

    Para no fim do <article>: o que vem depois (índice lateral, rodapé) repete títulos das entradas e
    seria lido como parte da entrada mais antiga. Uma página sem <article> é lida inteira.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.secoes: list[dict] = [{"titulo": "", "partes": []}]  # a primeira é o que vem antes do 1º <h2>
        self._ignorar = 0
        self._no_h2 = False
        self._fim_do_artigo = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if self._fim_do_artigo:
            return
        if tag in ("script", "style"):
            self._ignorar += 1
        elif tag == "h2":
            self.secoes.append({"titulo": "", "partes": []})
            self._no_h2 = True
        if tag in BLOCOS:
            self.secoes[-1]["partes"].append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self._fim_do_artigo:
            return
        if tag == "article":
            self._fim_do_artigo = True
            return
        if tag in ("script", "style") and self._ignorar:
            self._ignorar -= 1
        elif tag == "h2":
            self._no_h2 = False
        if tag in BLOCOS:
            self.secoes[-1]["partes"].append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignorar or self._fim_do_artigo:
            return
        self.secoes[-1]["partes"].append(data)
        if self._no_h2:
            self.secoes[-1]["titulo"] += data


def _secoes(html: str) -> list[tuple[str, str]]:
    leitor = _Texto()
    leitor.feed(html)
    leitor.close()
    return [(s["titulo"], "".join(s["partes"])) for s in leitor.secoes]


def texto_da_pagina(html: str) -> str:
    return "".join(texto for _, texto in _secoes(html))


def entradas(html: str) -> list[str]:
    """Texto de cada entrada "Date: ..." do changelog, a mais recente primeiro."""
    return [texto for titulo, texto in _secoes(html) if TITULO_DE_ENTRADA.match(titulo)]


def versoes(texto: str) -> list[str]:
    return PADRAO_VERSAO.findall(texto)


def extrair_versao(html: str) -> str | None:
    """Primeira versão do Flash no texto da página, ou None. Usada nos testes da extração; não decide
    se o modelo mudou (isso é do comparar, pelo histórico das entradas)."""
    encontradas = versoes(texto_da_pagina(html))
    return encontradas[0] if encontradas else None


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
    citadas = [versoes(texto) for texto in entradas(html)]  # por entrada, a mais recente primeiro
    if not any(citadas):
        return Resultado(ILEGIVEL, registrada, None)
    com_a_registrada = [i for i, vs in enumerate(citadas) if registrada in vs]
    if not com_a_registrada:
        # A registrada não aparece na página: vale a primeira entrada que cita o Flash.
        return Resultado(DIFERENTE, registrada, next(vs for vs in citadas if vs)[0])
    # A entrada mais antiga que cita a registrada é a que a introduziu. Uma versão citada nela ou antes
    # dela é anterior à registrada; uma versão que só aparece nas entradas mais novas é mudança.
    estreia = max(com_a_registrada)
    anteriores = {v for vs in citadas[estreia:] for v in vs}
    for vs in citadas[:estreia]:
        novas = [v for v in vs if v != registrada and v not in anteriores]
        if novas:
            return Resultado(DIFERENTE, registrada, novas[0])
    return Resultado(IGUAL, registrada, registrada)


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
            f"   `uv run --env-file .env python -m scripts.rodada rodar desenvolvimento --changelog \"{resultado.na_pagina} (<data da entrada>)\"`",
            "3. Compare com a última rodada de desenvolvimento em `avaliacao/rodadas/`.",
            "4. Num PR, atualize `avaliacao/modelo_producao.txt` com a versão nova e registre a comparação.",
            "",
            "A verificação não usa a chave do LLM nem envia perguntas ao provedor (s7-validacao-final, decisão 8).",
        ])
    return "\n".join([
        "A página do changelog da API do DeepSeek abriu, mas não foi possível ler a versão:",
        "a página não tem entradas \"Date: ...\" ou nenhuma versão no formato",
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
        "   desenvolvimento (`uv run --env-file .env python -m scripts.rodada rodar desenvolvimento --changelog ...`)",
        "   e compare com a última rodada.",
        "3. Se só o formato mudou, ajuste `PADRAO_VERSAO` ou `TITULO_DE_ENTRADA` em",
        "   `scripts/changelog_deepseek.py` e o teste dele.",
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
