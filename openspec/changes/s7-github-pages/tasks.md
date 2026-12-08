# Tasks

## 1. Configuração e montagem (terça, 08/12)

- [ ] 1.1 Em Settings → Pages do repositório da RedeLilas, escolher a fonte "GitHub Actions" e conferir que o ambiente `github-pages` aceita a `develop`; verificação: `gh api repos/RedeLilas/Challenge2_QualidadeDeVida/pages` responde com `build_type: workflow`, e o design registra a data e quem configurou
- [ ] 1.2 Criar `scripts/montar_site.py` com a lista explícita de arquivos de `docs/` e os nomes sem espaço e sem acento (decisão 2), mais as checagens de links, terceiros, coleta, aviso e métricas (decisão 5), e `tests/test_site.py` na suíte padrão; verificação: o teste passa com um `site/index.html` mínimo e falha num ensaio com um link quebrado, um `<script src="https://…">`, um item da lista que não existe e uma métrica do ROADMAP ausente

## 2. Conteúdo do site (terça e quinta)

- [ ] 2.1 Escrever `site/index.html`, `site/estilo.css` e `site/saida.js`, com o aviso de segurança e a saída rápida no topo, as seções da spec e os tokens do `DESIGN.md`; verificação: `python scripts/montar_site.py` monta `_site/` sem erro, e `python -m http.server -d _site` mostra todas as seções (terça)
- [ ] 2.2 Incluir a arquitetura (SVG e link para o mapa), a demonstração (vídeo com `preload="none"` e a lista de passos em texto), os documentos e a tabela de métricas com os valores do ROADMAP de 08/12 ("não medido" para o SUS); verificação: `tests/test_site.py` passa, e a tabela tem todas as métricas do ROADMAP (quinta)
- [ ] 2.3 Rodar o axe-core e as checagens de navegador (requisições só locais, sem cookie, saída rápida fora do histórico) com a marca `navegador`, em 390 px e 1280 px, e corrigir as violações; verificação: `uv run pytest -m navegador tests/test_site.py` passa sem violação A/AA (quinta)

## 3. Publicação (quinta, 10/12)

- [ ] 3.1 Criar `.github/workflows/pages.yml` como no design (decisão 3), abrir o PR e, depois do merge na `develop`, conferir a publicação; verificação: a execução do workflow termina com sucesso, a URL do Pages abre o site, e o link do app leva a https://rede-lilas.azurewebsites.net
- [ ] 3.2 Adicionar o link do site e o comando de montagem local no `README.md` e, se a `s7-orquestrador-langgraph` estiver publicada, exportar `docs/orquestrador.svg` e incluir a seção do diagrama (decisão 4); verificação: o comando do README monta o site, e `tests/test_site.py` passa com ou sem o diagrama na lista

## 4. Versão final (sexta, 11/12)

- [ ] 4.1 Atualizar a tabela de métricas com os valores finais da `s7-validacao-final` e incluir o relatório final e a apresentação nos documentos; verificação: o workflow publica a nova versão, `tests/test_site.py` passa, e cada valor do site é igual ao do ROADMAP

## Workflow follow-up

- Corte: se faltar tempo, publicar só a página inicial com o aviso de segurança, os links dos documentos e a tabela de métricas, sem o mapa e o vídeo embutidos (tarefa 2.2 reduzida).
- Arquivar depois da tarefa 4.1. Como o app no Azure não muda, a "Implantação contínua" da spec `plataforma` não se aplica. A publicação conferida é a do Pages.
- Atualizar o status no ROADMAP ao arquivar.
