# Rede Lilás: Roadmap do Challenge 2

Guia de desenvolvimento da equipe (Ana Beatriz, Léo Alec, Rafaella Borges, Túlio Celeri e Vítor Gonçalves). Este arquivo diz **o que fazer em cada semana**. **O que o sistema deve fazer** está em `openspec/specs/`, e **como cada entrega é feita** está em `openspec/changes/<mudança>/`.

- **Escopo:** Distrito Federal. Legislação federal (Lei Maria da Penha, Fonar, benefícios federais) + normas distritais. Rede de serviços apenas do DF.
- **Stack:** Python (FastAPI) + PWA; LLM local nos testes, DeepSeek em produção; deploy na S5.
- **Validação:** sem entrevistas nem usuárias reais. Casos fictícios, gabarito da equipe com fonte, correção só por LLM externo (declarada no relatório), SUS com colegas.
- **Dias de trabalho:** terça, quinta e sexta.

---

## Como usar o OpenSpec

Instalação (uma vez por máquina, sem `sudo`):

```bash
curl -fsSL https://openspec.dev/cli/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"   # adicionar também ao ~/.zshrc
```

| Quando | Comando no Claude Code | O que faz |
| :--- | :--- | :--- |
| Antes de decidir algo | `/opsx:explore` | Conversa para explorar opções sem gerar arquivos |
| Terça, início da semana | `/opsx:propose s3-nome-da-mudanca` | Cria proposta, design, specs e tarefas da mudança |
| Durante a semana | `/opsx:apply` | Implementa as tarefas da mudança |
| Plano mudou | `/opsx:update` | Ajusta os artefatos da mudança |
| Mudança concluída | `/opsx:archive` | Move para `archive/` e atualiza `openspec/specs/` |

Comandos úteis no terminal: `openspec list`, `openspec view`, `openspec validate --all`, `openspec show <mudança>`.

---

## Rotina semanal

- **Terça, começo do dia (30 min):** revisar o status, rodar `/opsx:propose` para as mudanças da semana (lista abaixo), distribuir as tarefas entre as pessoas.
- **Terça, quinta e sexta:** cada tarefa cabe em um dia e termina com um teste ou verificação objetiva.
- **Sexta, fim do dia:** arquivar as mudanças concluídas, atualizar a coluna **Status** abaixo e fazer a entrega do curso.

### Uma mudança está pronta quando

1. Todas as tarefas do `tasks.md` estão marcadas.
2. Os testes passam, **incluindo a suíte de risco/190**.
3. `openspec validate <mudança>` passa.
4. A versão com a mudança está publicada na URL de teste (a partir da S5).
5. A mudança foi arquivada.

---

## Plano semana a semana

### S1: Problema, stakeholders, riscos e métricas (26–30/10) ✅

| Mudança | Status |
| :--- | :--- |
| Definições do projeto (`docs/Challenge 2 - Definições do Projeto Semana 1.md`) | Entregue |
| `s1-definicoes-base`: definições convertidas em 9 specs | Arquivada em 10/11 (a tarefa 2.1, leitura das specs pela equipe, não foi feita) |

### S2: Base de conhecimento e recuperação (ter 03, qui 05, sex 06/11) ✅

**Entregável do curso:** primeiro mecanismo de RAG.
**Pronto quando:** uma pergunta jurídica é respondida com o artigo citado, e o alerta de 190 dispara por regra. A verificação na URL publicada fica para a S5, junto com o deploy.

| Mudança | Status |
| :--- | :--- |
| `s2-plataforma-base`: backend, PWA mínima com saída rápida, cliente de LLM, CI e primeiro deploy | Arquivada em 24/11 (backend, PWA e decisão de LGPD concluídos; Dockerfile, CI, publicação e decisão da plataforma (3.1, 3.2, 3.3 e 4.1) movidos para a `s5-deploy`) |
| `s2-alerta-risco-190`: regras compartilhadas PWA + backend, suíte sem falso negativo | Arquivada em 24/11 (medição no celular do tempo até o alerta (2.3) movida para a `s6-producao`) |
| `s2-rag-juridico`: Lei Maria da Penha por artigo, embeddings locais, resposta com citação e recusa | Arquivada em 24/11 (verificação na URL publicada (2.4) movida para a `s5-deploy`) |
| `s2-fontes-df`: rede de proteção do DF, normas federais e distritais, notas do Fonar | Arquivada em 24/11 (6/6) |
| `s2-base-juridica-unificada`: 16 normas na raiz com o `e5-base` em memória, filtro por eixo, remove `backend/` (Chroma) | Arquivada em 24/11 (9/9; revisão da equipe feita, suíte de risco/190 passando) |

**Decisões da S2** (registradas em `archive/2026-11-24-s2-plataforma-base/design.md`):
- [x] Plataforma de deploy: adiada para a S5 (decisão de 09/11) e decidida em 24/11 na `s5-deploy`: Azure App Service Linux B3 em brazilsouth, com Docker
- [x] Tratamento LGPD do DeepSeek: opção (c), risco declarado com uso só de casos fictícios (decisão de 09/11)

### S3: Comparação LLM x RAG (ter 10, qui 12, sex 13/11)

**Entregável do curso:** respostas baseadas em evidências.
**Pronto quando:** o relatório comparativo mostra **precisão jurídica ≥ 90%** e **fidelidade às fontes** (100% citadas, ≤ 5% sem suporte) da versão com RAG, medidas com o modelo de produção.

| Mudança (propor na terça, 10/11) | Status |
| :--- | :--- |
| `s3-base-legal-ampliada`: Código Penal ampliado, guarda (Código Civil e CPC), correção da leitura de artigos como "1.584" e nova calibração do limite | Arquivada em 15/11 (10/10; limite mantido em 0,81) |
| `s3-avaliacao-llm-vs-rag`: 30 perguntas com gabarito e fonte, 10 extras fora do tema, correção só por LLM externo, declarada no relatório | Arquivada em 15/11 (19/19; relatório em `docs/Relatório S3 - Comparação LLM x RAG.md`) |
| `s3-triagem-fonar`: perguntas adaptadas do Fonar e regras de nível de urgência | Arquivada em 15/11 (8/8) |
| `s3-frontend-e-perfil`: navegação e telas do site; perfil guardado só no navegador, com função de apagar; Benefícios e Onde buscar ajuda exigem o formulário | Arquivada em 15/11 (12/12) |
| `s3-beneficios`: regras de 3 benefícios federais + 1 distrital | Arquivada em 15/11 (7/7) |

**Resultado (rodada oficial de 15/11, versão com RAG):** precisão de 16/30 (53,3%), abaixo da meta de 90%; 3,9% das afirmações sem suporte, dentro da meta de 5%; 27/30 respostas citadas, abaixo de 100% (as 3 sem citação são recusas do sistema). A S3 foi fechada com a meta de precisão não atingida (ver registro de decisões de 15/11).

**Adiantar para a S4** (que perde a sexta por feriado): definir o contrato comum dos agentes (entrada, saída, citações) no design de `s3-beneficios`.

### S4: Sistema multiagentes (ter 17, qui 19/11; sexta 20/11 é feriado) ✅

**Entregável do curso:** primeiro sistema multiagentes.
**Pronto quando:** **acurácia de elegibilidade ≥ 90%** e **sensibilidade para risco alto = 100%** nos casos fictícios.

| Mudança (propor na terça, 17/11) | Status |
| :--- | :--- |
| `s4-orquestrador-agentes`: rota `/orquestrar` (regra + LLM), agentes jurídico, benefícios, triagem e rede, várias perguntas, "Continuar" depois do alerta de 190, modo "ajudando outra pessoa"; casos fictícios e medição das duas metas | Concluída em 19/11 (27/27); arquivada em 24/11 |
| `s4-rede-atendimento`: CEP → RA por tabela local no navegador, CRAS da Sedes-DF, saúde de referência (SES-DF + CNES); Ligue 180 fora do DF | Concluída em 19/11 (15/15); arquivada em 24/11 |
| `s4-rag-beneficios`: RAG só para explicar benefícios (eixos `beneficios` e `df`), apelidos das normas na verificação de citação, limite próprio | Concluída em 19/11 (11/11): testada, não medida; arquivada em 24/11 |

**Ordem de corte da S4:** 1) `s4-rag-beneficios` inteira (vai para a S6); 2) refinamento das perguntas sugeridas; 3) serviços de saúde do CNES. **Nunca cortar:** alerta de 190, saída rápida, ausência de histórico, citação de fontes e a medição das duas metas da S4.

### S5: Multimodalidade (ter 24 e qui 26/11; só 2 dias de trabalho)

**Entregável do curso:** agentes multimodais.
**Pronto quando:** uma pergunta por áudio é respondida de ponta a ponta (decisão de 24/11: não exige a URL publicada).
**Só texto e áudio:** sem fotos. A `s5-documento-foto` saiu do plano, e o requisito "Leitura de documento fotografado" sai da spec `conversa` com a `s5-entrada-audio` (decisão de 24/11).

| Mudança (proposta na terça, 24/11) | Status |
| :--- | :--- |
| `s5-entrada-audio` (terça): botão de microfone, transcrição com Whisper (faster-whisper `small`, int8) no servidor da aplicação, sem serviço externo e sem guardar o áudio; regra de risco sobre o texto transcrito no navegador; transcrição na caixa para conferir; limites de 30 s e 1 MB; medição da memória com o RAG | Arquivada em 27/11 (12/12; publicada na URL de teste com a `s5-deploy`) |
| `s5-deploy` (quinta): decisão da plataforma e do Docker (primeira tarefa), torch só para CPU, modelos no build, vetores no build se couber, CI, publicação e verificação na URL; recebe as pendências de deploy da S2 | Arquivada em 27/11 (9/9). Plataforma decidida em 24/11: Azure App Service Linux B3 em brazilsouth, com Docker. Publicada em 24/11 em https://rede-lilas.azurewebsites.net; partida a frio e memória medidas em 25/11; suíte inteira e `openspec validate --all` passando em 25/11. Roteiro na URL verificado num iPhone 13 e num Android em 25/11 (3.3) |

**Antes da quinta:** memória medida (`s5-entrada-audio` 5.1), aprovação de gasto, dono da conta e do cartão e acessos (lista no design da `s5-deploy`). Em 24/11, nenhuma plataforma que caiba na memória (~3,1 GB estimados) é gratuita sem cartão; o HF Spaces exige o PRO (US$ 9/mês) para Spaces Docker.
**Atenção:** a API do DeepSeek só aceita texto. O áudio precisa do Whisper no servidor, o que aumenta a memória exigida no deploy.

**Ordem de corte da S5** (a semana tem 2 dias, e o deploy depende de conta e gasto aprovados):
1. Workflow de CI (vai para a S6)
2. Vetores gerados no build (vão para a S6; a partida a frio fica mais longa)
3. `Dockerfile`, se a plataforma escolhida for sem Docker (vai para a S6)
4. Gravações reais no iPhone (ficam os casos do Android e a voz sintética)
5. Publicação na URL (vai para a `s6-producao`; a semana fecha pelo critério de pronto, e as duas mudanças ficam abertas)
6. Pergunta por áudio inteira (último corte: é o entregável da semana; vai para a S6)

**Nunca cortar:** alerta de 190, saída rápida, ausência de histórico e citação de fontes. Se o áudio entrar, entra sem guardar o arquivo e sem nada nos logs.
**Cabe na semana?** O áudio cabe na terça se a equipe dividir as frentes (servidor, navegador, casos e medição). O deploy na quinta cabe só se a aprovação de gasto e a conta estiverem prontas antes; sem isso, a publicação vai para a S6 (item 5).

### S6: Integração completa (ter 01, qui 03, sex 04/12) ✅

**Entregável do curso:** aplicação funcional.
**Pronto quando:** **tempo até o 190 ≤ 2 s** e **95% das respostas em até 10 s** no ambiente publicado.

| Mudança (proposta na terça, 01/12) | Status |
| :--- | :--- |
| `s6-producao`: roteiro ponta a ponta na URL publicada (iPhone, Android e computador), medição de latência (p95), medição no celular do tempo até o alerta de 190 (≤ 2 s; vem de `s2-alerta-risco-190` 2.3, e no áudio conta a partir da chegada da transcrição), PWA instalável com nome e ícone discretos, auditoria WCAG 2.1 AA, correções críticas e publicação final | Arquivada em 03/12 (12/12) |
| `s6-ajustes-perfil`: bolinha do cabeçalho do chat, CEP fora do formulário e da tela de rede, as 37 RAs no formulário e no filtro com avisos para "fora do DF" e "sem RA", e as 4 perguntas de benefícios levadas ao formulário | Arquivada em 03/12 (11/11) |

**Resultado:** as duas metas foram atingidas. O alerta de 190 aparece em cerca de 0,4 s por texto no iPhone e no Android (03/12, valor aproximado). O p95 das respostas é de 4,31 s, com a exibição na tela (01/12, imagem `1ba6c19`, anterior à versão final). Versão final publicada em 03/12: imagem `f0118de`.

**Ordem de corte da S6:**
1. Correções WCAG que não bloqueiam o uso (vão para a S7)
2. Medição do tempo de exibição no navegador (fica só o tempo HTTP, declarado)
3. As 4 perguntas no formulário (o cartão atual fica até a S7)
4. Áudio na medição do 190 (fica o texto, declarado)

**Nunca cortar:** medição do 190 por texto, rodada do p95, alerta de 190, saída rápida, ausência de histórico e citação de fontes.

### S7: Testes e refinamento (ter 08, qui 10, sex 11/12) ✅

**Entregável do curso:** relatório final + apresentação.
**Pronto quando:** todas as métricas medidas, **SUS ≥ 70** e relatório com a seção de limitações.

| Mudança (proposta na terça, 08/12) | Status |
| :--- | :--- |
| `s7-validacao-final`: SUS com colegas (terça e quinta), melhoria da recuperação do RAG calibrada no desenvolvimento e rodada oficial refeita, todas as métricas na versão final, pendências da S6 (#213, #214, #215 e achado 5), monitoramento (alertas, Grafana e aviso de mudança do DeepSeek), custo, publicação com aprovação e DAG de retreino no Airflow (demonstração), relatório final e apresentação conferida com a rubrica (sexta) | Arquivada em 16/12 (24/24) |
| `s7-orquestrador-langgraph`: o orquestrador reescrito em LangGraph para aprender a ferramenta, sem mudar o contrato do `/orquestrar`, sem checkpointer e sem LangSmith, com diagrama gerado do código | Arquivada em 16/12 (9/9; PR #239, publicada em 10/12 com a versão final) |
| `s7-github-pages`: site estático de documentação do projeto no GitHub Pages (apresentação, arquitetura, demonstração, métricas e documentos), sem recursos de terceiros | Arquivada em 16/12 (8/8; PR #241) |
| `s7-rede-mapa`: "Ver no mapa" (Google Maps, busca só pelo endereço, com aviso sobre o histórico do Maps) e "Copiar endereço" nos cartões da tela "Onde buscar ajuda", antes da segunda rodada do SUS | Arquivada em 16/12 (5/5): botões e testes no PR #238; conferência no iPhone e no Android em 10/12 (#236), com 7 de 11 endereços no lugar certo. As limitações entram no relatório final (tarefa 6.2 da `s7-validacao-final`) |

**Resultado:** 5 das 6 metas da apresentação foram atingidas na versão final (imagem `45253bf`, 10/12). A fidelidade ficou abaixo da meta. O critério do SUS não foi cumprido como medida: houve uma única resposta válida (nota 90), declarada nas limitações. O relatório e a apresentação estão prontos, e o ensaio completo levou 15 minutos, no limite da rubrica.

**Pendência da S3:** melhorar a recuperação do RAG (5 das 30 perguntas oficiais sem o artigo aceito no top 5, 4 delas de "isso é crime?") e refazer a rodada oficial de precisão, declarada como refeita no relatório. Entra na `s7-validacao-final`.

**Ordem de corte da S7:**
1. DAG de retreino no Airflow (fica o desenho no slide)
2. Publicação pelo GitHub Actions (fica o comando do README, e o desenho vai para os trabalhos futuros)
3. `s7-rede-mapa` (sai primeiro o "Ver no mapa"; se nem o "Copiar endereço" couber, a mudança vai para os trabalhos futuros)
4. Grafana (ficam os alertas do Azure Monitor)
5. `s7-orquestrador-langgraph` (se não estiver publicada até quinta à tarde, as métricas finais são medidas na versão atual)
6. Mapa e vídeo embutidos no site (fica a página com o aviso, os documentos e as métricas)
7. Melhoria do RAG e rodada oficial refeita (o relatório usa o 16/30 da S3, com a causa)
8. #215 e achado 5 de acessibilidade (vão para as limitações)

**Nunca cortar:** SUS, métricas na versão final, relatório com a seção de limitações, apresentação, alertas do Azure Monitor, alerta de 190, saída rápida, ausência de histórico e citação de fontes.

---

## Métricas

| Métrica | Meta | Medida em | Versão final (`45253bf`, 10/12) |
| :--- | :--- | :--- | :--- |
| Precisão jurídica | ≥ 90% corretas | S3 | 90,0% (27/30), com recusa como acerto (decisão de 11/12); sem RAG, 50,0% (15/30). Atingida, sem folga |
| Fidelidade às fontes | 100% citadas; ≤ 5% sem suporte | S3 | 86,7% citadas (26/30) e 13,3% sem suporte (18/135), com outro corretor. Abaixo da meta |
| Acurácia de elegibilidade | ≥ 90% | S4 | 100% (80/80). Atingida |
| Sensibilidade para risco alto | 100% (nenhum falso negativo) | S2 (190), S4 (triagem) | 100% (82/82). Atingida |
| Tempo até o 190 | ≤ 2 s | S6: cerca de 0,4 s (03/12) | 22 ms de mediana em simulação; ~0,4 s nos celulares (03/12). Atingida |
| Tempo de resposta | p95 ≤ 10 s | S6: 4,31 s (01/12) | 4,62 s com a exibição na tela. Atingida |
| Usabilidade (SUS com colegas) | ≥ 70 | S7 | 90, com 1 resposta válida (08/12): indicação, não medida |

## Ordem de corte se atrasar

Cada semana tem a própria ordem na sua seção (S4 e S5). No projeto:

1. Pergunta por áudio
2. Benefício distrital (ficam só os federais)
3. Perguntas sugeridas

A leitura de documento por foto saiu do projeto em 24/11.

**Nunca cortar:** alerta de 190, saída rápida, ausência de histórico e citação de fontes.

## Registro de decisões

| Data | Decisão |
| :--- | :--- |
| 03/11 | Escopo: DF, com legislação federal + normas distritais |
| 03/11 | Sem entrevistas; validação com casos fictícios, LLM juiz + revisão em dupla; SUS com colegas |
| 03/11 | Stack: Python (FastAPI) + PWA; Ollama nos testes e DeepSeek em produção; deploy desde a S2 |
| 03/11 | OpenSpec com CLI + Claude Code; tarefas distribuídas a cada semana, sem donos fixos |
| 09/11 | LGPD: opção (c), API oficial do DeepSeek só com casos fictícios e risco declarado no relatório |
| 09/11 | Modelo de produção e da comparação LLM x RAG: `deepseek-flash`, sem raciocínio; cada rodada registra nome, data e versão do changelog |
| 09/11 | Deploy adiado para a S5, com a plataforma em aberto; critério 4 de pronto vale a partir da S5 |
| 09/11 | Base legal ampliada antes das perguntas (Código Penal e guarda); limite de similaridade recalibrado só com as perguntas de desenvolvimento |
| 09/11 | Avaliação da S3: 30 perguntas com gabarito e fonte e 10 extras fora do tema, relatadas à parte; meta de 27 em 30 e fidelidade com 100% citadas e até 5% sem suporte; perguntas e gabaritos escritos e conferidos pela equipe |
| 09/11 | Correção por um único LLM externo, de outra empresa que não o DeepSeek, sem revisão humana das notas, com essa limitação declarada no relatório |
| 09/11 | Triagem sem pontuação, só no navegador, em três níveis e com o resultado "não foi possível descartar risco alto"; a usuária nunca vê "risco baixo" |
| 09/11 | Benefícios com regras versionadas, só no navegador, e quarto resultado "faltam informações"; lista de CRAS fica para a S4 |
| 10/11 | Perfil entra na S3: formulário que inclui idade e estado civil, guardado só no navegador, sem banco de dados, com função para apagar os dados rapidamente |
| 10/11 | O chatbot funciona sem o formulário; Benefícios e Onde buscar ajuda exigem o preenchimento |
| 10/11 | Nova mudança de front-end na S3 |
| 10/11 | `s1-definicoes-base` arquivada; a S3 altera as specs só nos pontos em conflito |
| 10/11 | A S3 mantém base legal com guarda, avaliação, triagem, front-end com perfil e benefícios, com cerca de 19 horas extras do grupo até quinta de manhã |
| 12/11 | Método da avaliação (#9): 30 perguntas oficiais e 10 extras, correção por um único LLM externo, sem a revisão em dupla prevista em 03/11 |
| 15/11 | Corretor da avaliação: Gemini 4 Argon (Google), com busca na web e memória desligadas |
| 15/11 | Limite de similaridade mantido em 0,81 depois da recalibração com as perguntas de desenvolvimento (#22) |
| 15/11 | S3 fechada com a meta de precisão não atingida (16/30 com RAG; meta de 27/30). O resultado real fica no relatório, sem ajuste na rodada oficial. A melhoria da recuperação, sobretudo dos artigos do Código Penal ("isso é crime?"), fica para a S7; uma nova rodada oficial terá de ser declarada como refeita |
| 17/11 | S4 com três mudanças: `s4-orquestrador-agentes`, `s4-rede-atendimento` e `s4-rag-beneficios`, esta a primeira a cortar |
| 17/11 | Orquestrador no servidor (`/orquestrar`): regra por palavras-chave e, na dúvida, LLM com lista fechada; reserva no jurídico. Benefícios, triagem e rede continuam no navegador, e o perfil nunca sai do aparelho |
| 17/11 | Alerta de 190 com "Continuar com minha pergunta": texto com sinal de risco só vai ao servidor depois do toque, e o 190 continua visível acima da resposta |
| 17/11 | CEP convertido em RA só no navegador, por tabela montada à mão com a Busca Faixa de CEP dos Correios; CEP digitado no chat é retirado antes do envio |
| 17/11 | CRAS pela página de unidades da Sedes-DF; saúde de referência pelos nomes da SES-DF, com endereço do CNES; urgência de violência sexual no pronto-socorro de hospital público (Lei 12.845/2013) |
| 17/11 | Medição da S4 por regra, com casos escritos com o Claude e conferidos por uma pessoa que não os escreveu; RAG de benefícios testado, não medido, sem corretor externo |
| 19/11 | Elegibilidade 79/80 (98,75%) antes da correção #110 e 80/80 (100%) depois; risco alto 38/38 (100%); roteamento: 28/30 em 17/11 e 29/30 e 28/30 em duas rodadas de 19/11; RAG testado, não medido |
| 19/11 | Teste manual da S4: "direito" só para os 4 benefícios com regra ou com marca de "tenho direito?"; respostas da conversa (jurídico e benefícios) com até 5 frases curtas; o `/juridico` da S3 não muda |
| 24/11 | S2 e S4 arquivadas. Pendências de deploy da S2 (Dockerfile, CI, publicação, decisão da plataforma e verificação na URL) vão para a `s5-deploy`; a medição no celular do tempo até o alerta vai para a `s6-producao` |
| 24/11 | S5 com só 2 dias de trabalho (terça 24/11 e quinta 26/11) e só texto e áudio, sem fotos: a `s5-documento-foto` sai do plano, e o requisito "Leitura de documento fotografado" é removido da spec `conversa` |
| 24/11 | Mudanças da S5: `s5-entrada-audio` (terça) e `s5-deploy` (quinta). Pronto quando uma pergunta por áudio é respondida de ponta a ponta, sem exigir a URL publicada |
| 24/11 | Transcrição com Whisper no servidor da aplicação (faster-whisper, `small` em int8, `base` de reserva por variável de ambiente), sem serviço externo e sem guardar o áudio. Descartados: Web Speech API (envia a voz ao Google ou à Apple) e Whisper no navegador |
| 24/11 | Exceção à decisão de 17/11: o áudio vai ao servidor antes da regra de risco, porque a regra precisa de texto. O servidor só transcreve (sem regra, sem LLM, sem guardar, sem log); a regra roda no navegador assim que a transcrição chega, e o texto com risco só vai ao orquestrador depois do "Continuar". No áudio, os ≤ 2 s até o 190 contam a partir da chegada da transcrição |
| 24/11 | Transcrição colocada na caixa de texto para a usuária conferir antes de enviar; limites de 30 s e 1 MB |
| 24/11 | Casos de áudio fictícios em `tests/audios/`, lidos por membros da equipe que concordaram ou gerados por voz sintética; nenhuma voz ou relato real |
| 24/11 | Plataforma de deploy e uso de Docker: decisão na quinta (26/11), como primeira tarefa da `s5-deploy`. Achado de 09/11 conferido: Spaces Docker no HF exigem o PRO (US$ 9/mês) |
| 24/11 | Plataforma decidida antes de quinta (#120, #131): Azure App Service Linux B3 em brazilsouth, com Docker, pago pelo crédito do Azure for Students; plano B: HF Spaces com PRO, com a mesma imagem. Revisável. Imagem no Azure Container Registry Basic, puxada por identidade gerenciada; sem logs HTTP nem da aplicação |
| 25/11 | Partida a frio no Azure: do container iniciado, `/saude` em 6,1 s, Whisper em ~14 s e índice (vetores do build) em ~38 s; 1,4 a 1,6 GB em uso de 7 GB. Publicar com uma mudança de configuração por vez |
| 01/12 | S6 com duas mudanças: `s6-producao` (testes, medições e publicação final) e `s6-ajustes-perfil` (perfil, RAs, CEP e benefícios) |
| 01/12 | CEP sai do formulário e da tela de rede: ele só dizia se o endereço era do DF. Descartados: API externa (o CEP sairia do aparelho, contra a decisão de 17/11) e tabela CEP → RA (sem fonte oficial). A retirada de CEP na conversa continua |
| 01/12 | Formulário e filtro da rede com as 35 RAs do DF; sai "Outra RA do DF"; "Moro fora do DF" mostra o Ligue 180 na tela de rede |
| 01/12 | As 4 perguntas da tela de Benefícios vão para o formulário: deficiência, boletim de ocorrência e acompanhamento psicossocial viram etapas, sem bloquear Benefícios; a necessidade de moradia vem da etapa "Moradia" |
| 01/12 | Lista oficial conferida (#171): o DF tem 37 RAs, não 35. 26 de Setembro (XXXVI) e Ponte Alta (XXXVII) foram criadas pelas Leis Distritais 7.918 e 7.917, de 03/07/2026; ordenam como Taguatinga e Gama, pela Administração que transfere o acervo. Formulário, filtro, conversa e servidor passam a ter as 37 |
| 08/12 | S7 com três mudanças: `s7-validacao-final`, `s7-orquestrador-langgraph` e `s7-github-pages`. O LangGraph entra para a equipe aprender a ferramenta, sem ser necessário ao projeto, e é a primeira mudança a cortar |
| 08/12 | LangGraph só no orquestrador: mesmo contrato e mesmos testes, risco como primeiro nó e sem LLM, sem checkpointer e com o LangSmith desligado. O RAG não vira grafo, e o `app/llm.py` continua sendo o único cliente do LLM |
| 08/12 | GitHub Pages com o site do projeto, não com a PWA: o app continua só no Azure. Site em HTML e CSS puros, publicado por Actions a partir da `develop`, sem recursos de terceiros |
| 08/12 | SUS em papel, anônimo (só código da sessão), com persona fictícia e pelo menos 5 colegas em duas rodadas (terça e quinta) |
| 08/12 | Melhoria da recuperação escolhida por recall@5 no desenvolvimento, com pelo menos 8 perguntas novas de "isso é crime?" escritas pela equipe sem o Claude; o conjunto oficial não muda, e a nova rodada é declarada como refeita |
| 08/12 | Achado 6 de acessibilidade (canal de emergência por texto) vai para as limitações do relatório final |
| 08/12 | `s7-orquestrador-langgraph` mesclada (PR #239). Na revisão, o rastreamento do LangSmith passou a ser desligado pelo código, e não só pelo aviso no README. A publicação (tarefa 4.2) passou para a #230, junto com a versão final de quinta. A ordem de corte 1 deixa de valer: se a publicação com o grafo der problema, o merge é revertido antes das medições |
| 08/12 | Perguntas novas de "crime" (#226) em `avaliacao/conjuntos/desenvolvimento_crime.yaml`, com conferência obrigatória; o `desenvolvimento.yaml` continua com 15 perguntas e 10 extras |
| 08/12 | #215: a ordem da rede continua por fronteira entre as RAs, não por distância; a tela diz "regiões vizinhas por fronteira" em vez de "próximas" |
| 08/12 | Endereço no mapa (`s7-rede-mapa`): link de busca do Google Maps só com o endereço, sem o nome da unidade, com aviso de que a busca pode ficar no histórico do Maps, e "Copiar endereço" como alternativa sem o Maps. Sem mapa embutido e sem chave de API; a saída rápida não muda |
| 08/12 | GitHub Pages funciona como documentação pública do projeto: removida a faixa fixa de 190/180 e saída rápida apenas do Pages (mantendo-se intacta na aplicação no Azure), preservando o aviso acadêmico de que não substitui atendimento no cabeçalho e adotando a paleta lilás da identidade visual da Rede Lilás |
| 08/12 | Rubrica da apresentação final (8 critérios, 0 a 3) guardada em `docs/semana 7/`. Entram na `s7-validacao-final`: alertas do Azure Monitor só com métricas agregadas (os logs continuam desligados), Grafana no mesmo plano B3 com login, workflow que avisa quando o changelog do DeepSeek muda, custo mensal com tokens medidos, publicação pelo GitHub Actions com OIDC e aprovação (depois da versão final) e DAG de retreino no Airflow só local, para aprender a ferramenta |
| 08/12 | Sem canário nem teste A/B: o B3 não tem slots de implantação. A equivalência do LangGraph é apresentada como comparação em sombra fora da produção, e o "retreino" do projeto é reindexar e recalibrar no desenvolvimento. Por isso a meta no critério "Monitoramento, drift e retreino" da rubrica é 2, e a sombra dentro do container vai para os trabalhos futuros (revisão do PR #249) |
| 10/12 | SUS: a coleta para com as duas sessões de 08/12 (abaixo das 5 previstas), sem segunda rodada; o relatório declara a amostra e a limitação. O texto do alerta de 190 muda só para dizer que o 190 e o 180 são gratuitos e 24 horas (achado da S01, PR #245), como exceção aprovada à regra da tarefa 4.3, antes da versão final |
| 10/12 | Tempo até o 190 da versão final (`45253bf`) por simulação na URL (22 ms de mediana com CPU 4×; 622 ms no pior caso, com as regras sem carregar, CPU 6× e internet lenta), sem nova medição nos celulares. O relatório declara a simulação e mostra a medição aproximada nos aparelhos de 03/12 (~0,4 s) |
| 10/12 | Recuperação do RAG jurídico: o nome do crime (rubrica) na primeira linha dos trechos do Código Penal (candidata B da decisão 3 da `s7-validacao-final`), com o top 5 mantido. No desenvolvimento, o recall@5 de "crime" foi de 10/12 para 11/12, sem piorar outra categoria, e as 10 extras continuam recusadas com o `deepseek-flash`. A busca híbrida (C) piorou uma categoria, e o top 8 (A) é igual à base no top 5 |
| 10/12 | Conferência de "Ver no mapa" e "Copiar endereço" no iPhone 11 (Safari) e no Moto G75 (Chrome), na versão final (#236): os dois botões funcionam, e 7 de 11 endereços caíram no lugar certo. CRAS Paranoá, Fercal e Guará ficam sem pino, e o CRAS Estrutural cai no Gama, com os mesmos endereços que a SEDES publica. A equipe trata isso como limitação do relatório e não corrige a base agora |
| 11/12 | Na precisão jurídica, a recusa do sistema e a do modelo contam como acerto, porque encaminhar para a Defensoria e o Ligue 180 quando não há base na lei é o comportamento desejado. Decisão final, tomada depois da rodada oficial: `scripts/conferir.py` e a spec de avaliação passam a usar a regra, os `resultado.yaml` foram recalculados das correções gravadas (com a regra original guardada à parte) e o relatório declara a mudança. Versão final: 27/30 (90,0%; pela regra original, 19/30) |
| 11/12 | A apresentação final conta 6 metas, sem a usabilidade, porque o SUS teve uma única resposta válida; 5 das 6 foram atingidas, e a usabilidade aparece nas limitações |
| 16/12 | O `deepseek-flash` mudou da `DeepSeek-V4.1-Flash-1017` para a `1214` em 14/12, detectado pelo workflow (#271). Nas 15 perguntas de desenvolvimento, sem sinal de piora (12 com artigo aceito nas duas versões): o sistema não muda, e `avaliacao/modelo_producao.txt` passa para a 1214. As métricas finais continuam sendo as de 10/12, medidas com a 1017 |
| 16/12 | S7 encerrada: ensaio completo em 15 minutos (limite da rubrica) e as quatro mudanças arquivadas. Fica em aberto a conferência da área jurídica sobre a frase de proteção no texto da #214 |
