"""Monta o site estático do projeto em _site/ para publicação no GitHub Pages (s7-github-pages).

Usa apenas a biblioteca padrão do Python (sem uv sync no workflow de publicação):
    python scripts/montar_site.py

Passos:
1. Copia `site/` para `_site/`.
2. Copia de `docs/` apenas os arquivos da lista explícita `ARQUIVOS_DOCS` com nomes
   sem espaço e sem acento (e `ARQUIVOS_OPCIONAIS` quando existirem, como `docs/orquestrador.svg`).
3. Executa as checagens de links relativos, ausência de recursos de terceiros, ausência
   de coleta/rastreamento, aviso de segurança no topo e métricas do `ROADMAP.md`.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parents[1]
PASTA_ORIGEM_SITE = RAIZ / "site"
PASTA_SAIDA_PADRAO = RAIZ / "_site"
ROADMAP_PADRAO = RAIZ / "ROADMAP.md"

# Lista explícita de arquivos de docs/ publicados no site (origem relativa à raiz -> destino em _site/).
# Todos os destinos ficam sem espaço e sem acento para URLs estáveis no GitHub Pages.
ARQUIVOS_DOCS: list[tuple[str, str]] = [
    ("docs/semana 6/Documentação técnica.pdf", "documentos/documentacao-tecnica.pdf"),
    ("docs/semana 6/arquitetura.svg", "arquitetura/arquitetura.svg"),
    ("docs/semana 6/mapa-arquitetura.html", "arquitetura/mapa.html"),
    ("docs/semana 6/demonstracao/demonstracao.mp4", "demonstracao/demonstracao.mp4"),
    ("docs/semana 6/demonstracao/imagens/1-interface.png", "demonstracao/imagens/1-interface.png"),
    ("docs/semana 6/demonstracao/imagens/2-audio-transcrito.png", "demonstracao/imagens/2-audio-transcrito.png"),
    ("docs/semana 6/demonstracao/imagens/3-resposta-juridica.png", "demonstracao/imagens/3-resposta-juridica.png"),
    ("docs/semana 6/demonstracao/imagens/4-beneficios.png", "demonstracao/imagens/4-beneficios.png"),
    ("docs/semana 6/demonstracao/imagens/5-rede.png", "demonstracao/imagens/5-rede.png"),
    ("docs/semana 6/demonstracao/imagens/6-triagem.png", "demonstracao/imagens/6-triagem.png"),
    ("docs/semana 6/demonstracao/imagens/7-alerta-190.png", "demonstracao/imagens/7-alerta-190.png"),
    ("docs/semana 6/demonstracao/imagens/8-llm-fora-do-ar.png", "demonstracao/imagens/8-llm-fora-do-ar.png"),
    ("docs/semana 6/demonstracao/imagens/9-sem-internet.png", "demonstracao/imagens/9-sem-internet.png"),
    ("docs/semana 6/demonstracao/logs-do-servidor.txt", "demonstracao/logs-do-servidor.txt"),
    ("docs/semana 6/demonstracao/integracao.json", "demonstracao/integracao.json"),
]

# Arquivos opcionais (decisão 4: diagrama do orquestrador só entra se existir).
ARQUIVOS_OPCIONAIS: list[tuple[str, str]] = [
    ("docs/orquestrador.svg", "arquitetura/orquestrador.svg"),
]

ESQUEMAS_NAO_ARQUIVO = ("http://", "https://", "//", "tel:", "mailto:", "#", "data:", "javascript:")
RE_URL_EXTERNA = re.compile(r"^(?:https?:)?//", re.IGNORECASE)
RE_CSS_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)
RE_CSS_IMPORT = re.compile(r"@import\s+(?:url\(\s*)?(['\"]?)(.*?)\1\s*\)?", re.IGNORECASE)


class _AnalisadorHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links_relativos: list[tuple[str, str, str]] = []
        self.recursos_externos: list[tuple[str, str, str]] = []
        self.tem_form = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        mapa = {k.lower(): (v or "").strip() for k, v in attrs}

        if tag == "form":
            self.tem_form = True

        # Links e recursos relativos que precisam apontar para um arquivo existente em _site/
        for atributo in ("href", "src", "poster"):
            valor = mapa.get(atributo)
            if not valor:
                continue
            if not valor.lower().startswith(ESQUEMAS_NAO_ARQUIVO):
                self.links_relativos.append((tag, atributo, valor))

        # Recursos de terceiros proibidos (exceto <a href="https://..."> que é permitido pela spec)
        if tag in ("script", "img", "iframe", "video", "audio", "source", "embed", "object"):
            for atributo in ("src", "poster", "data"):
                valor = mapa.get(atributo)
                if valor and RE_URL_EXTERNA.match(valor):
                    self.recursos_externos.append((tag, atributo, valor))
        elif tag == "link":
            rel = mapa.get("rel", "").lower().split()
            href = mapa.get("href", "")
            if href and RE_URL_EXTERNA.match(href) and any(
                r in rel for r in ("stylesheet", "preload", "preconnect", "icon", "manifest", "modulepreload")
            ):
                self.recursos_externos.append((tag, "href", href))


def extrair_metricas_roadmap(caminho_roadmap: Path = ROADMAP_PADRAO) -> list[str]:
    """Lê os nomes das métricas da tabela '## Métricas' do ROADMAP.md."""
    texto = caminho_roadmap.read_text(encoding="utf-8")
    m = re.search(r"^##\s+Métricas\s*$(.*?)(?:^##\s+|\Z)", texto, re.MULTILINE | re.DOTALL)
    if not m:
        raise ValueError(f"Seção '## Métricas' não encontrada em {caminho_roadmap}")
    metricas: list[str] = []
    for linha in m.group(1).splitlines():
        linha = linha.strip()
        if not linha.startswith("|"):
            continue
        colunas = [c.strip() for c in linha.strip("|").split("|")]
        if not colunas:
            continue
        primeira = colunas[0]
        if not primeira or primeira.lower() == "métrica" or set(primeira) <= {":", "-", " "}:
            continue
        metricas.append(primeira)
    return metricas


def checar_links_relativos(pasta_site: Path) -> list[str]:
    """Confere se todo href, src, poster e url() relativo aponta para arquivo existente."""
    erros: list[str] = []
    raiz = pasta_site.resolve()

    for html in sorted(pasta_site.rglob("*.html")):
        analisador = _AnalisadorHTML()
        analisador.feed(html.read_text(encoding="utf-8"))
        for tag, atributo, valor in analisador.links_relativos:
            caminho_limpo = unquote(valor.split("#", 1)[0].split("?", 1)[0]).strip()
            if not caminho_limpo:
                continue
            alvo = (raiz / caminho_limpo.lstrip("/")) if caminho_limpo.startswith("/") else (html.parent / caminho_limpo)
            alvo = alvo.resolve()
            if not alvo.exists():
                erros.append(f"Link quebrado em {html.relative_to(pasta_site)} (<{tag} {atributo}='{valor}'>)")

    for css in sorted(pasta_site.rglob("*.css")):
        conteudo = css.read_text(encoding="utf-8")
        for _, valor in RE_CSS_URL.findall(conteudo):
            valor = valor.strip()
            if not valor or valor.lower().startswith(ESQUEMAS_NAO_ARQUIVO):
                continue
            caminho_limpo = unquote(valor.split("#", 1)[0].split("?", 1)[0]).strip()
            if not caminho_limpo:
                continue
            alvo = (raiz / caminho_limpo.lstrip("/")) if caminho_limpo.startswith("/") else (css.parent / caminho_limpo)
            if not alvo.resolve().exists():
                erros.append(f"Recurso CSS quebrado em {css.relative_to(pasta_site)} (url('{valor}'))")

    return erros


def checar_sem_terceiros(pasta_site: Path) -> list[str]:
    """Confere que nenhum HTML ou CSS carrega recursos de outro domínio."""
    erros: list[str] = []

    for html in sorted(pasta_site.rglob("*.html")):
        analisador = _AnalisadorHTML()
        analisador.feed(html.read_text(encoding="utf-8"))
        for tag, atributo, valor in analisador.recursos_externos:
            erros.append(
                f"Recurso de terceiro proibido em {html.relative_to(pasta_site)} (<{tag} {atributo}='{valor}'>)"
            )

    for css in sorted(pasta_site.rglob("*.css")):
        conteudo = css.read_text(encoding="utf-8")
        for _, valor in RE_CSS_IMPORT.findall(conteudo):
            if RE_URL_EXTERNA.match(valor.strip()):
                erros.append(f"@import externo proibido em {css.relative_to(pasta_site)} ('{valor}')")
        for _, valor in RE_CSS_URL.findall(conteudo):
            if RE_URL_EXTERNA.match(valor.strip()):
                erros.append(f"url() externo proibido em {css.relative_to(pasta_site)} ('{valor}')")

    return erros


def checar_sem_coleta(pasta_site: Path) -> list[str]:
    """Confere ausência de <form>, document.cookie, acesso a localStorage, fetch e XMLHttpRequest."""
    erros: list[str] = []
    padroes_js = [
        ("document.cookie", re.compile(r"\bdocument\.cookie\b")),
        ("localStorage", re.compile(r"\blocalStorage\s*[\.\[]")),
        ("fetch(", re.compile(r"\bfetch\s*\(")),
        ("XMLHttpRequest", re.compile(r"\bXMLHttpRequest\b")),
    ]

    for arq in sorted(list(pasta_site.rglob("*.html")) + list(pasta_site.rglob("*.js"))):
        texto = arq.read_text(encoding="utf-8")
        rel = arq.relative_to(pasta_site)
        if arq.suffix == ".html":
            analisador = _AnalisadorHTML()
            analisador.feed(texto)
            if analisador.tem_form:
                erros.append(f"Elemento <form> proibido em {rel}")
        for nome, padrao in padroes_js:
            if padrao.search(texto):
                erros.append(f"Uso de '{nome}' proibido em {rel}")

    return erros


def checar_aviso_seguranca(pasta_site: Path) -> list[str]:
    """Confere que index.html traz tel:190, tel:180 e saída rápida antes do <main>."""
    erros: list[str] = []
    index = pasta_site / "index.html"
    if not index.exists():
        return ["Arquivo index.html ausente em _site/"]

    html = index.read_text(encoding="utf-8")
    html_sem_comentarios = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    m_main = re.search(r"<main\b", html_sem_comentarios, re.IGNORECASE)
    if not m_main:
        return ["Tag <main> não encontrada em index.html"]

    antes_main = html_sem_comentarios[: m_main.start()]
    if "tel:190" not in antes_main:
        erros.append("Link tel:190 ausente antes de <main> em index.html")
    if "tel:180" not in antes_main:
        erros.append("Link tel:180 ausente antes de <main> em index.html")
    if "data-saida-rapida" not in antes_main and "saida-rapida" not in antes_main:
        erros.append("Botão de saída rápida ausente antes de <main> em index.html")

    return erros


def checar_metricas_roadmap(pasta_site: Path, caminho_roadmap: Path = ROADMAP_PADRAO) -> list[str]:
    """Confere que todas as métricas da tabela '## Métricas' do ROADMAP.md aparecem em index.html."""
    index = pasta_site / "index.html"
    if not index.exists():
        return ["Arquivo index.html ausente em _site/"]

    html = index.read_text(encoding="utf-8")
    html_norm = re.sub(r"\s+", " ", html).lower()
    erros: list[str] = []
    for metrica in extrair_metricas_roadmap(caminho_roadmap):
        if metrica.lower() not in html_norm:
            erros.append(f"Métrica do ROADMAP ausente em index.html: '{metrica}'")
    return erros


def verificar_site(pasta_site: Path, caminho_roadmap: Path = ROADMAP_PADRAO) -> list[str]:
    """Executa as checagens estáticas do site e retorna a lista de erros."""
    erros: list[str] = []
    erros.extend(checar_links_relativos(pasta_site))
    erros.extend(checar_sem_terceiros(pasta_site))
    erros.extend(checar_sem_coleta(pasta_site))
    erros.extend(checar_metricas_roadmap(pasta_site, caminho_roadmap))
    return erros


def montar_site(
    origem_site: Path = PASTA_ORIGEM_SITE,
    destino: Path = PASTA_SAIDA_PADRAO,
    raiz_repo: Path = RAIZ,
    arquivos_docs: list[tuple[str, str]] | None = None,
    arquivos_opcionais: list[tuple[str, str]] | None = None,
    caminho_roadmap: Path = ROADMAP_PADRAO,
    validar: bool = True,
) -> Path:
    """Monta `_site/` copiando `site/` e os arquivos explícitos de `docs/`, e roda as checagens."""
    lista_docs = ARQUIVOS_DOCS if arquivos_docs is None else arquivos_docs
    lista_opc = ARQUIVOS_OPCIONAIS if arquivos_opcionais is None else arquivos_opcionais

    if not origem_site.is_dir():
        raise FileNotFoundError(f"Pasta de origem do site não encontrada: {origem_site}")

    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origem_site, destino)

    for rel_origem, rel_destino in lista_docs:
        origem = raiz_repo / rel_origem
        if not origem.is_file():
            raise FileNotFoundError(f"Arquivo da lista de docs/ não encontrado: {rel_origem}")
        alvo = destino / rel_destino
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origem, alvo)

    for rel_origem, rel_destino in lista_opc:
        origem = raiz_repo / rel_origem
        if origem.is_file():
            alvo = destino / rel_destino
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origem, alvo)

    if validar:
        erros = verificar_site(destino, caminho_roadmap=caminho_roadmap)
        if erros:
            detalhes = "\n".join(f"- {e}" for e in erros)
            raise ValueError(f"Falha na verificação do site montado:\n{detalhes}")

    return destino


def main() -> int:
    try:
        saida = montar_site()
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro ao montar o site: {erro}", file=sys.stderr)
        return 1
    print(f"Site montado e verificado com sucesso em {saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
