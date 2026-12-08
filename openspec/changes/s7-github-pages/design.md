# Design

## Context

Veja `proposal.md` (Why). Estado atual (08/12):

- Repositório `RedeLilas/Challenge2_QualidadeDeVida`, público, com a `develop` como branch padrão e sem GitHub Pages configurado (`has_pages: false`).
- Material existente em `docs/semana 6/`: `Documentação técnica.pdf` (1,3 MB), `arquitetura.svg`, `mapa-arquitetura.html` (autocontido), `demonstracao/demonstracao.mp4` (3,4 MB) e 9 capturas em `demonstracao/imagens/`. Os relatórios da S3 e da S4 estão em Markdown em `docs/`. Os nomes têm espaço e acento.
- A PWA usa HTML, CSS e JS puros, com os tokens de cor e tipografia do `DESIGN.md`. A saída rápida do app (`web/app.js`) usa `location.replace(SITE_NEUTRO)`.
- O teste de acessibilidade com axe-core da S6 roda com a marca `navegador` (Playwright e Chromium), fora da suíte padrão.
- O único workflow de app é o `testes.yml`, que roda o pytest em PRs para a `develop` e a `main`.

## Goals / Non-Goals

**Goals:**
- Uma página principal, mais o mapa interativo já existente, publicadas por Actions, sem dependências novas.
- Reaproveitar os arquivos de `docs/` sem copiá-los para dentro do repositório.
- Checagens automáticas de links, recursos externos e acessibilidade.

**Non-Goals:**
- Blog, busca, idioma alternativo ou páginas por semana.
- Converter Markdown em HTML no build.
- Mudar qualquer coisa no app publicado no Azure.

## Decisions

### 1. HTML e CSS puros, sem gerador de site

O site fica em `site/index.html`, `site/estilo.css` e `site/saida.js`, com os tokens do `DESIGN.md` copiados como variáveis CSS e fonte do sistema (`system-ui`).

Alternativas consideradas:
- **Jekyll (padrão do Pages):** os temas carregam fontes e scripts de terceiros, e o Liquid seria mais uma coisa para a equipe aprender na última semana.
- **MkDocs ou Astro:** exigem um build em Python ou Node e uma dependência nova. Para uma página só, não compensam.

### 2. Montagem por script, com lista explícita de arquivos

`scripts/montar_site.py`, só com a biblioteca padrão, monta `_site/` (no `.gitignore`):

1. Copia `site/`.
2. Copia de `docs/` os arquivos de uma lista explícita no próprio script, com nomes sem espaço e sem acento (por exemplo, `docs/semana 6/Documentação técnica.pdf` vira `documentos/documentacao-tecnica.pdf`, e `docs/semana 6/mapa-arquitetura.html` vira `arquitetura/mapa.html`). Arquivo da lista que não existe faz a montagem falhar com o nome dele.
3. Roda as checagens da decisão 5 e termina com erro se alguma falhar.

Alternativa: apontar o Pages direto para `docs/`. Descartada porque publicaria tudo o que está em `docs/`, inclusive rascunhos e PDFs de leis, e os nomes com espaço e acento ficariam nas URLs.

Os relatórios em Markdown (S3, S4 e o relatório final, se for Markdown) são links para a página do arquivo no GitHub. O PDF da documentação técnica e o relatório final em PDF são copiados.

### 3. Workflow `pages.yml`

- `on: push` na `develop`, filtrado por `site/**`, `docs/**`, `scripts/montar_site.py` e `.github/workflows/pages.yml`, mais `workflow_dispatch`.
- `permissions: contents: read, pages: write, id-token: write`, ambiente `github-pages` e `concurrency: pages` sem cancelar a publicação em andamento.
- Etapas: `actions/checkout`, Python 3.12 (`actions/setup-python`, sem `uv sync`, porque o script só usa a biblioteca padrão), `python scripts/montar_site.py`, `actions/configure-pages`, `actions/upload-pages-artifact` (`path: _site`) e `actions/deploy-pages`.
- É separado do `testes.yml`, então uma falha no site não bloqueia nem altera a suíte do app (spec, "Publicação automática do site"). O `tests/test_site.py` roda também na suíte padrão, para pegar um link quebrado ainda no PR.
- **Configuração única:** em Settings → Pages → Source, escolher "GitHub Actions". Exige uma pessoa com administração no repositório da organização RedeLilas. O ambiente `github-pages` só aceita a branch padrão (`develop`), que é a do push. **Configurado em 08/12/2026 por Ana Beatriz (`@AnaMarques37`)** (`build_type: workflow`, `source.branch: develop`, `https_enforced: true`, URL `https://redelilas.github.io/Challenge2_QualidadeDeVida/`).

Alternativa: publicar a partir da `main`. Descartada porque a `main` está parada desde a S2 (último merge no PR #2), e todo o fluxo da equipe vai para a `develop`.

### 4. Diagrama do orquestrador como SVG versionado

Sem o `mermaid.js`, que seria script de terceiros ou um arquivo de 3 MB copiado para o repositório, o diagrama vai como SVG. `docs/orquestrador.svg` é exportado localmente do `docs/orquestrador.mmd` (gerado na `s7-orquestrador-langgraph`) com o `npx @mermaid-js/mermaid-cli`, e o comando fica no README. O texto Mermaid aparece num `<details>`, para leitor de tela. Se a `s7-orquestrador-langgraph` for cortada, a seção não aparece, e a lista de arquivos não inclui o diagrama.

Isso resolve a questão aberta do design da `s7-orquestrador-langgraph`.

### 5. Checagens do site (`tests/test_site.py`)

As funções de checagem ficam em `scripts/montar_site.py`, e o teste as chama sobre o `_site/` montado num diretório temporário:

- **Links relativos:** todo `href` e `src` relativo nos HTML e CSS aponta para um arquivo existente.
- **Sem terceiros:** nenhum `src`, `<link rel=stylesheet>`, `@import`, `url()`, `<iframe>`, `<video>`, `<source>` ou `poster` com URL absoluta de outro domínio. `<a href>` externo é permitido.
- **Sem coleta:** nenhum `<form>`, `document.cookie`, `localStorage`, `fetch` ou `XMLHttpRequest` nos arquivos do site.
- **Aviso:** o `index.html` tem `tel:190`, `tel:180` e o botão de saída rápida antes do `<main>`.
- **Métricas:** cada métrica da tabela "Métricas" do `ROADMAP.md` aparece na tabela do site.
- **Navegador (marca `navegador`):** axe-core no `index.html` e no mapa, nas larguras de 390 px e 1280 px, como na S6. Confere que todas as requisições da página vão só ao servidor local de teste e que nenhum cookie é criado. Também confere que a saída rápida não deixa a página no histórico: depois do clique, `history.length` não cresce, e `page.go_back()` não volta ao site.

### 6. Saída rápida e aviso

O botão é um `<a href="https://www.climatempo.com.br/…">` (o mesmo site neutro do app) com `rel="noreferrer"`. O `saida.js` intercepta o clique e usa `location.replace()`. Sem JS, o link ainda funciona, mas deixa a página no histórico. O aviso no topo diz: "Projeto acadêmico. Não substitui atendimento. Em perigo agora: ligue 190. Orientação: Ligue 180."

### 7. Vídeo e capturas

`<video controls preload="none" poster="…/1-interface.png">`, com a lista dos passos da demonstração em texto logo abaixo, a mesma do roteiro da S6. As capturas e o vídeo já são fictícios (demonstração da S6). Material novo passa pela revisão do PR (spec, "Somente material fictício no site").

## Risks / Trade-offs

- [O site explica o disfarce do app (nome "Anotações" e ícone discreto), e quem tem acesso ao celular da vítima pode aprender a reconhecê-lo] → Isso já é público no repositório e no `DESIGN.md`, e o projeto é acadêmico, sem usuárias reais. O site descreve a aparência discreta em texto, sem mostrar o ícone da tela inicial. O relatório final registra esse limite.
- [O título "Rede Lilás" fica no histórico do navegador de quem visita] → A saída rápida tira a página atual do histórico, mas não as visitas anteriores. O aviso do topo é para o caso raro de uma mulher em risco chegar ao site. O público do site é quem avalia o curso.
- [Configuração do Pages depende de administração na organização] → Primeira tarefa de terça. Sem ela, o workflow falha só no deploy, e o `_site/` fica como artefato do Actions para a apresentação.
- [Vídeo de 3,4 MB e PDF de 1,3 MB] → Dentro do limite do Pages (1 GB por site). `preload="none"` evita baixar o vídeo sem clique.
- [Métricas desatualizadas no site] → A tabela é escrita à mão e conferida contra o ROADMAP pelo teste. A atualização final é feita na sexta, junto com o relatório.

## Migration Plan

1. Configurar o Pages com a fonte "GitHub Actions" (terça).
2. PR com `site/`, o script, o workflow e os testes. Depois do merge na `develop`, o workflow publica.
3. Na sexta, um commit com as métricas finais e o relatório final dispara a nova publicação.
4. **Reversão:** desligar o Pages em Settings ou reverter o commit. O app não depende do site.

## Open Questions

- Créditos da equipe no site (nomes e papéis): a equipe decide na terça. Isso não muda as checagens nem as tarefas.
