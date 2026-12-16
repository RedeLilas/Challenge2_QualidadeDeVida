# Proposal

## Why

O material do projeto está espalhado pelo repositório: documentação técnica, mapa da arquitetura, vídeo de demonstração, relatórios da S3 e da S4 e, nesta semana, o relatório final. Quem avalia o projeto precisa navegar por pastas e arquivos Markdown para encontrar o que procura. O mapa interativo (`docs/semana 6/mapa-arquitetura.html`) nem pode ser aberto pelo GitHub, que mostra só o código-fonte. O repositório é público e ainda não tem GitHub Pages. Um site estático do projeto reúne esse material numa URL só, com link para o app no Azure, e serve de apoio à apresentação de sexta.

Métricas do ROADMAP: nenhuma é medida aqui. O site **mostra** os valores medidos (tabela de métricas) e o roteiro de apresentação. Entregável do curso da S7: relatório final e apresentação.

## What Changes

- **Site estático do projeto** em HTML e CSS puros, na pasta `site/`, com a identidade visual do `DESIGN.md`. O site tem estas seções: o que é a Rede Lilás e para quem, como funciona (alerta de 190 por regra, conversa com agentes, RAG com citação, triagem, benefícios e rede), arquitetura (SVG e mapa interativo), diagrama do orquestrador (vem da `s7-orquestrador-langgraph`, se ela for publicada), demonstração (vídeo e capturas fictícias), métricas, documentos e links para o app e o repositório.
- **Montagem no build:** um script monta o site copiando de `docs/` os arquivos que já existem (vídeo, PDF, SVG, mapa e capturas), sem duplicá-los no repositório.
- **Publicação automática:** um workflow do GitHub Actions publica o site no GitHub Pages a cada push na `develop` que mexa no `site/`, em `docs/` ou no próprio workflow, e também por disparo manual.
- **Sem terceiros:** nenhuma fonte, script, CDN, analytics ou cookie de terceiros. Tudo é servido pelo próprio Pages.
- **Aviso acadêmico:** o site informa com clareza que é um projeto acadêmico que não substitui atendimento e usa apenas casos fictícios. Como funciona exclusivamente como documentação pública do projeto (o app continua no Azure com 190, Ligue 180 e saída rápida), a faixa fixa de emergência/saída rápida não entra no GitHub Pages (decisão de 08/12).
- **Testes do site:** links internos válidos, ausência de recursos externos e acessibilidade com axe-core, com a marca `navegador` já existente.

## Capabilities

### New Capabilities

- `site-projeto`: o site público de apresentação do projeto. Cobre o conteúdo mínimo, a publicação automática, a ausência de recursos de terceiros, o aviso acadêmico de que não substitui atendimento, os links válidos, a acessibilidade e o uso só de material fictício.

### Modified Capabilities

Nenhuma. O app (PWA e API) não muda.

## Impact

- **Arquivos novos:** `site/` (HTML, CSS e imagens locais da equipe), `scripts/montar_site.py`, `.github/workflows/pages.yml` e `tests/test_site.py`, com uma parte de navegador.
- **Arquivos alterados:** `README.md` (link do site e como montar localmente) e `ROADMAP.md`.
- **Configuração do GitHub:** em Settings → Pages, a fonte precisa ser "GitHub Actions". Uma pessoa com permissão de administração no repositório da RedeLilas faz essa troca, que fica registrada no design.
- **Dependências:** nenhuma nova no Python. O workflow usa as actions oficiais `actions/configure-pages`, `actions/upload-pages-artifact` e `actions/deploy-pages`.
- **Privacidade (LGPD):** o site não coleta nada: não tem formulário, cookie, analytics nem recurso de terceiros, então a visita só chega ao próprio GitHub, que hospeda o site. Todo o conteúdo é fictício (capturas e vídeo da demonstração da S6). Os créditos da equipe só entram se a equipe decidir (design).
- **Segurança da usuária:** o site explica abertamente o disfarce do app (nome "Anotações" e ícone discreto), que já é público no repositório. O risco e a mitigação estão no design. O site de documentação informa que é projeto acadêmico e não substitui atendimento; o app no Azure continua inalterado, com 190, Ligue 180 e saída rápida.
- **Fora desta mudança:** hospedar a PWA no Pages; domínio próprio; site em outro idioma; gerador de site estático (Jekyll, MkDocs etc.); converter os relatórios Markdown em HTML (o site leva ao arquivo no GitHub). **Ordem de corte:** se faltar tempo, o site sai só com a página inicial, os links para os documentos e o aviso acadêmico, sem o mapa e o vídeo embutidos.
