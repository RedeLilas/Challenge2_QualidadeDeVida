# Proposal

## Why

A S7 fecha o projeto. O critério de pronto é: **todas as métricas medidas, SUS ≥ 70 e relatório com a seção de limitações**. O entregável do curso é o relatório final mais a apresentação de sexta (11/12). Situação em 08/12:

- **SUS nunca medido:** a spec `avaliacao` ("Usabilidade com colegas") define o teste, mas ainda não há roteiro, questionário nem forma de cálculo.
- **Precisão jurídica abaixo da meta desde a S3:** 16/30 com RAG, para uma meta de 27/30. Em 5 perguntas, o artigo aceito não estava no top 5, e 4 delas são de "isso é crime?". A decisão de 15/11 deixou para a S7 a melhoria da recuperação e uma nova rodada oficial, que tem de ser declarada como refeita.
- **Medições feitas em versões anteriores:** elegibilidade e risco alto (S4), tempo até o 190 (S6, valor aproximado, sem o tempo de cada frase) e p95 (S6, imagem anterior à versão final). A versão final da S7 muda o orquestrador (`s7-orquestrador-langgraph`) e corrige pendências.
- **Rubrica da apresentação final (recebida em 08/12):** 8 critérios de 0 a 3. Hoje o projeto não tem alertas, painel, CD, nem análise de custo e de construir × comprar, e o critério "Monitoramento, drift e retreino" fica no 1 (só logs).
- **Pendências da S6 no milestone da S7:** #213 (explicar por que a lei se aplica), #214 (mulheres trans e jurisprudência do STJ), #215 (regiões próximas de Planaltina) e os achados de acessibilidade 5 (Tab no Safari) e 6 (canal de emergência por texto).

Métricas do ROADMAP afetadas: **todas**. Esta mudança mede ou mede de novo cada uma na versão final e mede o **SUS ≥ 70** pela primeira vez.

## What Changes

- **Teste de usabilidade (SUS) com colegas**, terça e quinta: roteiro de tarefas com a persona fictícia Juliana, cartão com os dados fictícios para o formulário, questionário SUS anônimo em português, cálculo por script e registro das observações sem nomes.
- **Melhoria da recuperação do RAG jurídico**, calibrada só com as perguntas de desenvolvimento, com foco em "isso é crime?". Depois, **nova rodada oficial de precisão e fidelidade**, com o conjunto oficial congelado e sem mudança, as duas versões no mesmo dia e a correção pelo mesmo LLM externo, declarada no relatório como refeita, ao lado do resultado da S3.
- **Métricas na versão final publicada:** elegibilidade e risco alto (scripts da S4 e da S6), p95 na URL (script da S6) e tempo até o 190 no iPhone e no Android, com o tempo de cada frase. Em 10/12, a equipe decidiu medir o tempo até o 190 por simulação na URL, com a imagem final, e manter a medição aproximada nos aparelhos de 03/12 (design, decisão 5). Cada valor registra a data e a versão da imagem.
- **Pendências:** medir a regra da #213 com o DeepSeek no conjunto de desenvolvimento e decidir; decidir a #214 e evitar a afirmação falsa sobre o art. 1º; decidir a #215 e, se a regra por fronteira ficar, explicar isso na tela; reproduzir o achado 5. O achado 6 (canal por texto) vai para a seção de limitações.
- **Correções vindas do SUS** que não ponham em risco o alerta de 190, a saída rápida ou a conversa, cada uma com teste.
- **Relatório final** (Markdown e PDF em `docs/semana 7/`) e **apresentação** de sexta, com a tabela de métricas, o SUS, a rodada refeita, o aprendizado com o LangGraph, o custo mensal, o construir × comprar, o monitoramento e a seção de limitações. A apresentação é conferida com a rubrica do curso (`docs/semana 7/Rubrica da apresentação final.jpeg`).
- **Monitoramento sem dados da usuária:** alertas por e-mail do Azure Monitor (5xx, tempo de resposta e teste de saúde em `/saude`), painel no Grafana publicado no mesmo plano B3, com login, e um workflow agendado que avisa quando o changelog do DeepSeek muda de versão.
- **Custo:** tokens por pergunta medidos na versão final, custo mensal (B3, ACR e LLM) e orçamento com alerta.
- **Automação:** pipeline de publicação no GitHub Actions com OIDC, aprovação e teste de fumaça, depois da versão final; DAG de retreino no Airflow, só local, como demonstração para aprender a ferramenta.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities

- `avaliacao`: requisitos novos para o roteiro e o cálculo do SUS, para a rodada oficial refeita e declarada, para as métricas medidas na versão final, com data e versão, para o conteúdo mínimo do relatório final (com custo e monitoramento) e para a apresentação conferida com a rubrica.
- `plataforma`: requisitos novos para o monitoramento sem dados da usuária, para o aviso de mudança no modelo do provedor e para a publicação automatizada com aprovação.
- `orientacao-juridica`: requisito novo para as perguntas sobre mulheres trans e identidade de gênero (decisão da #214, 08/12/2026).
- `rede-atendimento`: o requisito "Busca por Região Administrativa" passa a dizer que a ordem segue a fronteira entre as RAs, e não a distância, e que a tela chama as vizinhas de "regiões vizinhas por fronteira" (decisão da #215, 08/12/2026).

## Impact

- **Arquivos novos:** `avaliacao/usabilidade/` (roteiro, cartão da persona e questionário SUS), `scripts/calcular_sus.py` e o teste dele, rodadas em `avaliacao/rodadas/` (SUS, oficial refeita, desenvolvimento, latência, elegibilidade e risco), `docs/semana 7/` (rubrica, relatório final em Markdown e PDF e apresentação), `avaliacao/modelo_producao.txt`, `.github/workflows/changelog-deepseek.yml`, `.github/workflows/publicar.yml`, `monitoramento/grafana/` e `monitoramento/airflow/`.
- **Arquivos alterados:** `app/rag/` (só a recuperação, com parâmetros calibrados no desenvolvimento); possivelmente `app/rag/resposta.py` (#213 e #214, só se a medição aprovar); `web/rede.js` (#215, texto na tela); `ROADMAP.md` e `README.md`.
- **Dependências:** nenhuma nova no `pyproject.toml`. O Grafana e o Airflow rodam nas imagens oficiais, fora da aplicação. Na nuvem: alertas do Azure Monitor, um segundo web app no plano B3 (sem custo de plano a mais) e uma identidade gerenciada com credencial federada para o GitHub. O corretor continua sendo o Gemini 4 Argon (decisão de 15/11), com busca na web e memória desligadas.
- **Privacidade (LGPD):** o SUS é anônimo, sem nome, e-mail ou turma, e as respostas ficam guardadas só com um código sequencial. Quem participa usa os dados fictícios do cartão da persona e não fala de experiências pessoais, porque o roteiro não pede relatos (spec "Usabilidade com colegas"). O DeepSeek e o corretor recebem só perguntas fictícias dos conjuntos versionados (decisões de 09/11). A ferramenta do questionário está no design. O monitoramento usa só métricas agregadas, sem texto, IP ou query string; os logs HTTP, os logs da aplicação e o Application Insights continuam desligados (decisão da S5). O workflow do changelog lê uma página pública e não usa a chave. O pipeline de publicação não guarda senha do Azure no GitHub.
- **Segurança da usuária:** nenhuma correção pode mudar o alerta de 190, a saída rápida ou a ausência de histórico sem a suíte de risco/190. Uma frase de risco usada no SUS vem dos casos fictícios. Na tarefa do alerta, o roteiro avisa quem participa de que a frase é fictícia.
- **Fora desta mudança:** validação com especialistas da rede ou com usuárias reais (vai para as limitações); jurisprudência na base, se a equipe decidir não incluí-la (#214); canal de emergência por texto (achado 6, para as limitações); contagem dos rótulos de roteamento em produção, canário e teste A/B (trabalhos futuros); Airflow publicado; orquestrador em LangGraph (`s7-orquestrador-langgraph`); site do projeto (`s7-github-pages`).
- **Ordem de corte da S7:** 1) DAG do Airflow (fica o desenho no slide); 2) pipeline de publicação (fica o comando do README e o desenho); 3) `s7-rede-mapa`; 4) Grafana (ficam os alertas); 5) publicação da `s7-orquestrador-langgraph`; 6) mapa e vídeo no site (a página mínima fica); 7) melhoria do RAG e rodada refeita (o relatório usa o 16/30 da S3, com a causa); 8) #215 e achado 5 (vão para as limitações). **Nunca cortar:** SUS, métricas na versão final, relatório com limitações, apresentação, alertas, alerta de 190, saída rápida, ausência de histórico e citação de fontes.
