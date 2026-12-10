# Tasks

## 1. Usabilidade (SUS) — preparação e primeira rodada (terça, 08/12)

- [x] 1.1 Escrever em `avaliacao/usabilidade/` o roteiro (tarefas T1 a T7 do design), o cartão da persona fictícia e o questionário SUS em português com a fonte da tradução; verificação: a frase de risco do cartão vem dos casos fictícios versionados e dispara a regra (`risco.avaliar`), e nenhum item do roteiro pede dado ou relato da participante
- [x] 1.2 Criar `scripts/calcular_sus.py` e o teste dele; verificação: o teste cobre a nota 100 do cenário da spec, uma resposta com item em branco ou fora de 1 a 5 separada como inválida e os campos do `resultado.json` (válidas, inválidas, média, mediana, mínimo, máximo e meta)
- [x] 1.3 Fazer a primeira rodada de sessões na URL publicada e digitar as respostas em `avaliacao/rodadas/s7-sus/respostas.csv`; verificação: cada sessão tem registro com código, data, aparelho e resultado de cada tarefa, sem nome, e `calcular_sus.py` roda sobre o CSV parcial **(duas sessões em 08/12, S01 e S02, sem nome; `calcular_sus.py` roda. O registro ficou incompleto: a S01 não tem dados e a S02 não tem o resultado por tarefa, e isso está declarado no design, decisão 1, e vai para as limitações)**

## 2. Recuperação do RAG — desenvolvimento (terça, 08/12)

- [x] 2.1 Escrever, sem o Claude, pelo menos 8 perguntas novas de desenvolvimento da categoria "crime", com artigo aceito, fonte e conferência por uma segunda pessoa, em `avaliacao/conjuntos/desenvolvimento_crime.yaml` (decisão 3); verificação: `scripts/validar_conjuntos.py crime` passa, cada pergunta tem `autor` e conferência, e o hash de `oficial.yaml` continua igual ao do congelamento
- [x] 2.2 Criar `scripts/medir_recuperacao.py` (recall@5 por categoria, sem LLM) e rodar a linha de base; verificação: o teste do script passa com um índice pequeno de exemplo, e o design registra o recall@5 atual por categoria

## 3. Pendências da S6 (terça, 08/12)

- [ ] 3.1 Decidir a #214 com alguém da área jurídica e a #215 em equipe, e registrar as decisões no design; verificação: o design tem as duas decisões com a data, e cada issue tem um comentário com a decisão
- [x] 3.2 Medir a regra da #213 com o DeepSeek no desenvolvimento, com e sem ela, e decidir; verificação: o design registra acertos de citação, recusas e detalhes inventados das duas versões e a decisão, e a #213 recebe o resultado

## 4. Recuperação, correções e segunda rodada do SUS (quinta, 10/12)

- [x] 4.1 Implementar e medir as candidatas A, B e C da decisão 3 e manter a vencedora pelo critério do design; verificação: o design tem a tabela de recall@5 por categoria das quatro versões, as 10 perguntas fora do tema do desenvolvimento continuam recusadas, e a suíte padrão e a de risco/190 passam
- [ ] 4.2 Aplicar as decisões das tarefas 3.1 e 3.2 (a #214 com a pergunta de desenvolvimento do design, e o texto de fronteira da #215, se for o caso) e reproduzir o achado 5 no Safari; verificação: cada mudança tem teste, a pergunta da #214 não afirma que o art. 1º fala em identidade de gênero, e o resultado do achado 5 está no design
- [x] 4.3 Fazer a segunda rodada do SUS e corrigir as falhas de uso encontradas que não mexam no alerta de 190, na saída rápida ou na ausência de histórico; verificação: `calcular_sus.py` grava o `resultado.json` com pelo menos 5 respostas válidas ou o número real declarado, e cada correção tem PR com teste **(10/12: sem segunda rodada, porque a coleta parou com as sessões de 08/12; a correção dos rótulos do 190 e do 180 entrou como exceção aprovada à regra do alerta, no PR #245; design, decisão 1, "Decisões de 10/12")**
- [ ] 4.4 Publicar a versão final no Azure (com a `s7-orquestrador-langgraph`, se ela estiver pronta) e registrar a versão da imagem; verificação: o smoke test na URL passa (pergunta jurídica, frase de risco com "Continuar", benefícios e rede), e o design registra a imagem como a "versão final"

## 5. Métricas na versão final (quinta, 10/12)

- [ ] 5.1 Refazer a rodada oficial (as duas versões, no mesmo dia) e os 4 envios ao corretor como na decisão 4; verificação: `scripts.rodada` confere o hash do congelamento, `scripts/conferir.py` aceita os retornos (ou o design registra a rejeição), e a precisão e a fidelidade estão no design ao lado da S3
- [ ] 5.2 Rodar `medir_s4.py` e `medir_s6_elegibilidade.py` na versão final e medir o tempo até o 190 no iPhone e no Android, com 10 frases por texto e o tempo de cada uma; verificação: as rodadas estão em `avaliacao/rodadas/s7/`, e o design tem a tabela do 190 com data, aparelho, navegador, taxa de quadros e tempo por frase

## 6. Relatório e apresentação (sexta, 11/12)

- [ ] 6.1 Rodar `medir_latencia.py` e `medir_exibicao.py` na URL com a imagem final; verificação: o `resultado.json` tem todos os campos da spec, e o design registra o p95 e a versão da imagem
- [ ] 6.2 Escrever `docs/semana 7/Relatório final.md` e exportar o PDF, com as seções da spec "Conteúdo do relatório final"; verificação: cada métrica da tabela "Metas de qualidade" tem valor, data e versão (ou o motivo de não ter sido medida de novo), a seção de limitações tem os quatro itens do cenário da spec, mais o viés das colegas, o achado 6, o disfarce público e, da `s7-rede-mapa`, o histórico do Maps (a busca pelo endereço fica no Maps e na conta Google, fora do alcance da saída rápida), a área de transferência (a saída rápida não a apaga, e o teclado pode guardar o endereço copiado) e em qual rodada do SUS os botões "Ver no mapa" e "Copiar endereço" já existiam, e o relatório tem o custo mensal com a data dos preços, o construir × comprar e o monitoramento, drift e retreino (decisões 8 e 9)
- [ ] 6.3 Preparar a apresentação em `docs/semana 7/` pela rubrica (decisão 7: diagrama ML × LLM × regras, alternativas, demonstração com casos de erro e modo degradado local, perguntas prováveis por área) e atualizar a tabela de métricas e o registro de decisões do `ROADMAP.md`; verificação: `docs/semana 7/` tem a lista que liga os 8 critérios da rubrica a slides ou à demonstração, o ensaio cronometrado registrado tem no máximo 15 minutos, os valores da apresentação, do relatório e do ROADMAP são iguais, a suíte inteira (`uv run pytest -m ""`) passa, `uv run python -m scripts.serie_qualidade --conferir` passa (o painel de qualidade tem as rodadas da versão final), e `openspec validate --all` passa

- [ ] 6.4 Medir os tokens por pergunta (`usage`: entrada, saída e cache) com o código da versão final e as perguntas de `latencia.yaml`, rodando localmente, e calcular o custo do LLM com a página de preços do DeepSeek (decisão 9); verificação: `avaliacao/rodadas/s7-custo/resultado.json` tem os tokens de cada pergunta, a média, a data da consulta dos preços e a versão da imagem, e o log de produção não muda

## 7. Monitoramento e automação (quinta, 10/12, e sexta, 11/12)

- [x] 7.1 (quinta) Ligar o teste de saúde em `/saude`, criar o grupo de ações por e-mail e os alertas de 5xx, tempo de resposta e saúde com os limites da decisão 8, e um orçamento com alerta no Cost Management; antes de fixar o alerta de tempo, mandar uma transcrição e conferir se as chamadas de saúde entram na métrica (decisão 8); verificação: o design registra o limite, a janela e a agregação do alerta de tempo e se o disparo depois de publicar é esperado, `az monitor metrics alert list` mostra as três regras, o teste do grupo de ações chega por e-mail, e `az webapp log show` mostra os logs HTTP e da aplicação desligados, sem Application Insights no grupo de recursos
- [x] 7.2 (quinta) Publicar o Grafana como segundo web app no plano B3, com identidade gerenciada (Monitoring Reader no grupo de recursos), fontes e painéis versionados em `monitoramento/grafana/` e acesso anônimo desligado; verificação: abrir o painel sem login leva à tela de login, os dois painéis da decisão 8 mostram dados, nenhum painel tem texto, IP ou query string, e a memória do plano fica abaixo de 85%
- [x] 7.3 (quinta) Criar `.github/workflows/changelog-deepseek.yml` e `avaliacao/modelo_producao.txt`; verificação: um teste do script de comparação cobre versão igual (sem issue), versão diferente (com issue) e página sem versão reconhecível (com issue dizendo que não conseguiu ler), o workflow não usa segredo além do `GITHUB_TOKEN`, e uma execução manual com a versão atual termina sem abrir issue
- [ ] 7.4 (sexta, depois das medições da versão final) Criar `.github/workflows/publicar.yml` só com `workflow_dispatch`, OIDC, aprovação no environment `producao` e teste de fumaça (decisão 10); verificação: uma execução aprovada republica a tag da versão final sem mudar o comportamento, uma execução sem aprovação não muda a imagem, e o teste de fumaça falha quando aponta para uma URL errada
- [ ] 7.5 (sexta, primeiro corte) Montar em `monitoramento/airflow/` o DAG local de retreino (validar, reindexar, recall@5 no desenvolvimento, comparar com a linha de base); verificação: uma execução local completa grava o recall@5 ao lado da linha de base, e o README da pasta diz como subir e que não é publicado

## Workflow follow-up

- Atualizar o site (`s7-github-pages`, tarefa 4.1) com as métricas finais e os links do relatório e da apresentação.
- Arquivar a `s7-validacao-final` depois da publicação final e atualizar o status no ROADMAP. A `s7-orquestrador-langgraph` é arquivada antes, se publicada.
- Se uma métrica ficar abaixo da meta, registrar no ROADMAP o valor, a causa provável e a ação.
- Se a 7.4 ou a 7.5 for cortada, o requisito "Publicação automatizada com aprovação" sai da delta de `plataforma` antes do arquivamento (no caso da 7.4), e o relatório e a apresentação mostram o desenho como trabalho futuro.
