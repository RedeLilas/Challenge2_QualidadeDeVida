# Proposal

## Why

A aplicação está publicada desde 24/11 em https://rede-lilas.azurewebsites.net, mas só o roteiro curto da `s5-deploy` (3.3) foi conferido na URL. Ainda não houve teste ponta a ponta de todas as funções. As duas metas da S6 nunca foram medidas no ambiente publicado: **tempo até o 190 ≤ 2 s** e **95% das respostas em até 10 s**. A medição no celular do tempo até o alerta veio da `s2-alerta-risco-190` (2.3). A instalação como PWA e a auditoria WCAG 2.1 AA, previstas nas specs `interface-pwa` e `privacidade-seguranca`, também não foram verificadas.

Métricas do ROADMAP: **tempo até o 190 ≤ 2 s** e **tempo de resposta p95 ≤ 10 s** (critério de pronto da S6). Entregável do curso: aplicação funcional.

## What Changes

- **Roteiro ponta a ponta na URL publicada**, no iPhone (Safari), no Android (Chrome) e no computador. O roteiro cobre perfil, triagem, benefícios, direitos, rede de atendimento, conversa por texto e por áudio, alerta de 190 e "Continuar", modo "ajudando outra pessoa", saída rápida, apagar dados e uso sem conexão. Na rede, o roteiro inclui as três opções especiais de RA ("Outra RA do DF", "Moro fora do DF", "Prefiro não informar") e uma RA fora da lista do formulário (Água Quente). Cada problema vira uma issue.
- **Medição do tempo até o 190 no celular de verdade**, por texto e por áudio. No áudio, o tempo conta a partir da chegada da transcrição (decisão de 24/11).
- **Script de latência** contra a URL publicada, com perguntas fictícias, aquecimento descartado e registro do modelo e da data. Rodada oficial do p95.
- **PWA instalável** no Android e no iPhone, com o nome e o ícone discretos ("Anotações") conferidos na tela inicial.
- **Auditoria WCAG 2.1 AA**: automatizada (axe-core no Chromium) nas telas principais e manual (teclado, VoiceOver e TalkBack). As violações A/AA que bloqueiam o uso são corrigidas na semana, e as demais vão para a S7 com issue.
- **Correção dos problemas críticos** do roteiro, publicação final e smoke test na URL.
- Fechamento: suíte de risco/190, `openspec validate --all`, ROADMAP e arquivamento.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities

- `avaliacao`: a tabela de metas passa a incluir o tempo de resposta (p95 ≤ 10 s). A spec ganha o método de medição do p95 no ambiente publicado e do tempo até o 190 no celular, além do roteiro ponta a ponta registrado.
- `interface-pwa`: a acessibilidade passa a exigir, além da auditoria automatizada, navegação por teclado e leitura por leitor de tela nas telas principais. A instalação passa a ter cenário no iPhone.

## Impact

- **Arquivos novos:** `scripts/medir_latencia.py` e o teste dele; um teste de acessibilidade com axe-core (marca `navegador`); o resultado das rodadas em `avaliacao/rodadas/`.
- **Arquivos alterados:** `web/` (só as correções do roteiro e da auditoria), `README.md` (como medir), `ROADMAP.md`, o design desta mudança (roteiros preenchidos).
- **Dependências:** axe-core no teste de navegador. O design decide como ele entra (pacote Python ou arquivo no repositório).
- **Privacidade (LGPD):** as medições usam só perguntas e frases fictícias dos conjuntos versionados. Os aparelhos usados são da equipe. Nenhuma gravação de tela com dado real é guardada. A gravação de tela usada para medir o 190 mostra só frases fictícias e não vai para o repositório: só os tempos medidos entram no design.
- **Segurança da usuária:** nada muda no alerta de 190, na saída rápida nem na ausência de histórico. Qualquer correção que toque nesses pontos exige a suíte de risco/190 antes do merge.
- **Fora desta mudança:** perfil, CEP, lista de RAs e as 4 perguntas de benefícios (`s6-ajustes-perfil`); a bolinha do cabeçalho do chat (`s6-ajustes-perfil`); SUS com colegas, nova rodada oficial de precisão e melhoria da recuperação do RAG (S7); domínio próprio; correções WCAG que não bloqueiam o uso (S7).
