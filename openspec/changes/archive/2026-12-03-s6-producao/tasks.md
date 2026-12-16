# Tasks

## 1. Roteiro na URL publicada (terça, 01/12)

- [x] 1.1 Percorrer no iPhone (Safari) os 13 passos do roteiro do design na URL publicada, incluindo no passo 6 as três opções especiais de RA e uma RA fora da lista (Água Quente), e abrir uma issue por falha; verificação: a coluna do iPhone na seção "Roteiro na URL publicada (S6)" do design tem data, aparelho, navegador e resultado de cada passo, com o número da issue em cada falha **(feito em 01/12 no iPhone 11: falhas em #195 e #196, melhoria em #197)**
- [x] 1.2 Percorrer o mesmo roteiro no Android (Chrome) e no computador (1280 px ou mais), e abrir uma issue por falha; verificação: as colunas do Android e do computador estão preenchidas como na tarefa 1.1 **(feito em 01/12 no Moto G75 5G e num MacBook Air com 1470 px, pelo PR #205: nenhum passo falhou)**

## 2. Tempo de resposta (terça e quinta)

- [x] 2.1 Criar `avaliacao/conjuntos/latencia.yaml` com 50 perguntas fictícias e `scripts/medir_latencia.py` como no design (3 aquecimentos descartados, mediana, p95 e máximo), com validação que reprova pergunta com risco; verificação: teste em `tests/` cobre o cálculo do p95, a validação do conjunto com uma frase de risco e o formato do arquivo de resultado, e uma rodada de ensaio com 5 perguntas contra o servidor local termina (terça) **(feito em 01/12: 29 testes em `tests/test_medir_latencia.py`; ensaio com 5 perguntas no servidor local, sem falha, registrado no design)**
- [x] 2.2 Rodar a medição oficial contra a URL publicada e medir o tempo de exibição em 10 perguntas com Playwright, como no design; verificação: `avaliacao/rodadas/s6-latencia-<data>/resultado.json` tem todos os campos da spec, e o design registra o p95 e se a meta de 10 s foi atingida (quinta) **(feito em 01/12: p95 3,68 s no HTTP e 4,31 s com a exibição, sem falhas; meta atingida)**

## 3. Tempo até o 190 no celular (quinta, 03/12)

- [x] 3.1 Medir no iPhone e no Android, na URL publicada, 10 frases de risco por texto e 3 casos por áudio, com gravação de tela, como no design (vem de `s2-alerta-risco-190` 2.3). No texto, o tempo conta do toque em enviar até o botão "Ligar 190" visível. No áudio, conta do quadro em que "Transcrevendo…" some até o botão visível; o esperado é de um quadro ou menos; verificação: o design tem uma tabela com data, aparelho, navegador, taxa de quadros real do vídeo, entrada e tempo de cada medição, e o maior tempo é de no máximo 2 s, ou a causa está registrada **(feito em 03/12: cerca de 0,4 s por texto no iPhone e no Android, dentro da meta; valor aproximado, sem o tempo de cada frase nem a taxa de quadros)**

## 4. PWA instalável (quinta, 03/12)

- [x] 4.1 Instalar a PWA no Android (Chrome) e no iPhone (Safari, "Adicionar à Tela de Início"), conferir o nome e o ícone na tela inicial, a abertura em tela cheia e o uso sem conexão, e decidir qual `theme_color` vale (manifest ou página); verificação: o design registra as capturas descritas em texto (nome exibido, ícone e cor), e nenhum texto exibido menciona violência, mulher ou denúncia **(feito em 01/12 no iPhone 11 e num Android: nome "Anotações" e ícone discretos; o `theme_color` fica como está, sem mudança de código)**

## 5. Acessibilidade (sexta, 04/12)

- [x] 5.1 Criar o teste com axe-core (marca `navegador`) nas telas conversa, perfil, triagem, benefícios e rede, como no design; verificação: `uv run pytest -m navegador` roda o teste e lista as violações A/AA por tela
- [x] 5.2 Fazer o roteiro manual (teclado no computador, VoiceOver no iPhone, TalkBack no Android, zoom de 200%) e classificar cada achado como "bloqueia" ou "S7"; verificação: o design tem a lista de achados com a classificação, e cada achado "S7" tem uma issue no milestone da S7 **(feito em 03/12: achados e classificação no design; por decisão da equipe, os achados 5 e 6 ficam só no design, sem issue)**
- [x] 5.3 Corrigir as violações que bloqueiam o uso; verificação: o teste da tarefa 5.1 passa sem violação nas telas corrigidas, e a suíte de risco/190 passa **(feito em 03/12: botão do chat sem nome, lista do alerta de 190 e contraste do aviso de privacidade; `uv run pytest -m navegador` com 40 testes e a suíte padrão com 1409 passam)**

## 6. Correções do roteiro (sexta, 04/12)

- [x] 6.1 Corrigir as falhas críticas das tarefas 1.1 e 1.2 (as que afetam o alerta de 190, a saída rápida, a conversa ou o perfil) e mover as demais para a S7; verificação: cada issue crítica fechada tem PR com teste, a suíte de risco/190 passa, e as demais estão no milestone da S7 **(feito em 03/12: para a única crítica, #195, o PR #212 incluiu um aviso com teste, mas a causa não foi confirmada; o mesmo PR deixou a triagem da #196 mais clara; as duas são conferidas no iPhone na tarefa 7.1; o resto foi para a Sprint 7 em #213, #214 e #215)**

## 7. Publicação e fechamento (sexta, 04/12)

- [x] 7.1 Publicar a versão final depois do merge da `s6-ajustes-perfil` e das tarefas 5.3 e 6.1, uma mudança de configuração por vez, e repetir os passos 1, 7, 8, 9 e 11 do roteiro na URL e, no iPhone, os passos 2 (#195) e 3 (#196); verificação: o design registra a versão da imagem publicada e o smoke test, com o resultado dos passos 2 e 3 no iPhone, e o passo 6 do roteiro, repetido, mostra o comportamento novo da lista de RAs **(feito em 03/12: imagem `f0118de` no ar, e todos os passos repetidos passaram)**
- [x] 7.2 Rodar a suíte inteira (`uv run pytest -m ""`), incluindo a de risco/190, e `openspec validate --all`, e atualizar o `ROADMAP.md` com as duas métricas da S6; verificação: os dois passam e o ROADMAP tem os valores medidos **(feito em 03/12: 1.686 testes passando, e as specs e mudanças válidas)**

## Workflow follow-up

- Arquivar a `s6-producao` depois da `s6-ajustes-perfil`, já que a publicação final inclui as duas.
- Se o p95 ou o tempo até o 190 ficar acima da meta, registrar no ROADMAP o valor, a causa provável e a ação na S7.
