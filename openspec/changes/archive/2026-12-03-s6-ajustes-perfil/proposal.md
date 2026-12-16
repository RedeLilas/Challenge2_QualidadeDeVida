# Proposal

## Why

O uso da versão publicada mostrou quatro problemas no perfil e nas telas que dependem dele:

1. **Bolinha verde esticada.** O ponto de "online" no cabeçalho do chat fica oval em telas estreitas.
2. **CEP sem função prática.** O campo CEP do formulário só confere se o endereço é do DF. A RA continua vindo da lista, e a lista já tem "Moro fora do DF". Em 17/11 a equipe não achou fonte oficial de CEP por RA, e uma API externa mandaria o CEP para fora do aparelho, contra a decisão de 17/11.
3. **RAs faltando.** O formulário lista 12 RAs, e o filtro da tela de rede lista 17. O DF tem 37: as duas últimas, 26 de Setembro e Ponte Alta, foram criadas em 03/07/2026 (Leis Distritais 7.918 e 7.917). Quem mora numa RA fora da lista (ex.: Água Quente) precisa escolher "Outra RA do DF". Com essa opção, a rede aparece sem ordem por região e sem aviso, embora a ordenação já saiba tratar as 35 RAs. Quem escolhe "Moro fora do DF" não vê o aviso do Ligue 180 na tela de rede: hoje esse aviso só aparece por CEP de fora do DF.
4. **Quatro perguntas soltas em Benefícios.** Elas aparecem só na tela de Benefícios, depois do formulário. Três repetem campos do formulário (deficiência ≈ filhos, BO ≈ medida protetiva, necessidade de moradia ≈ moradia) e podem contradizê-lo. Só o acompanhamento psicossocial é nova. As respostas não são salvas, ao contrário do resto do perfil.

Decisões da equipe em 01/12: remover o CEP do formulário, listar todas as RAs oficiais e levar as perguntas que faltam para o formulário.

Métricas do ROADMAP: **acurácia de elegibilidade ≥ 90%**, medida de novo porque as respostas mudam de lugar, e o **SUS ≥ 70** da S7, porque a mudança reduz perguntas repetidas e opções vagas.

## What Changes

- Bolinha do cabeçalho do chat redonda em qualquer largura.
- **BREAKING (perfil salvo):** sai o campo CEP do formulário e da tela de rede. A retirada de CEP no texto da conversa continua, com a tabela de faixas do DF. Perfis antigos com CEP salvo são convertidos no aparelho.
- O formulário e o filtro da rede passam a listar as **37 RAs oficiais**, mais "Moro fora do DF" e "Prefiro não informar". Sai "Outra RA do DF". Perfis antigos com essa opção são tratados como sem RA na rede e como do DF nos benefícios.
- Tela de rede com aviso para cada caso: "Moro fora do DF" mostra o aviso do Ligue 180. Sem RA, a tela pede a RA e mostra os plantões 24 horas primeiro. Com uma RA sem serviço próprio, a tela explica que mostra a RA mais próxima.
- **Quatro perguntas no formulário:** entram as etapas de deficiência (da usuária ou de dependente), boletim de ocorrência (separado da medida protetiva) e acompanhamento psicossocial. A necessidade de moradia passa a vir da etapa "Moradia". O cartão de perguntas da tela de Benefícios sai.
- As novas etapas não são obrigatórias para abrir Benefícios. Sem resposta, o benefício afetado mostra "faltam informações" com um atalho para a etapa.
- Testes: matriz com as 39 opções de RA (rede e benefícios), conversão de perfis antigos, novas etapas e nova medição de elegibilidade.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities

- `rede-atendimento`: busca só por RA, com as 37 RAs e avisos para "fora do DF" e "sem RA". O CEP fica só na conversa, onde é retirado do texto.
- `privacidade-seguranca`: o perfil perde o CEP e ganha moradia, boletim de ocorrência, deficiência e acompanhamento psicossocial, todos guardados só no aparelho e apagáveis.
- `beneficios`: as respostas da avaliação vêm só do perfil, sem perguntas fora do formulário.

## Impact

- **Arquivos alterados no navegador:** `web/dados.js` (lista de RAs, etapas, textos e busca de RA na resposta local da conversa), `web/perfil.js` (campos, conversão de perfis antigos, mapeamento para benefícios), `web/app.js` (tela de rede, remoção do cartão de perguntas), `web/conversa.js` (`raValida`, que trata "Outra RA do DF"), `web/index.html` (campo CEP da rede, cartão de benefícios), `web/styles.css` (bolinha), `web/rede.js` (só se a lista de RAs exigir).
- **Arquivos alterados no servidor:** `app/orquestrador.py` (`RAS_DO_SITE`, a lista de RAs que o LLM pode devolver, e as instruções de classificação) e `regras/roteamento.json` (`ras`, os padrões de cada RA). Os testes exigem que essas listas sejam iguais a `RAS_DF`.
- **Testes:** `tests/test_rede_js.py`, `tests/test_perfil.py`, `tests/test_pwa.py`, `tests/test_beneficios.py`, `tests/test_layout_celular.py`, `tests/test_orquestrar_contrato.py`, `tests/test_roteamento_regra.py`, `tests/test_classificacao_llm.py` e `scripts/medir_s4.py` (medição a partir das respostas do formulário).
- **Sem mudança:** `/cep-ra` e `dados/cep_ra_df.csv`, que continuam para a conversa.
- **Privacidade (LGPD):** menos dado no formulário (sai o CEP). Entram deficiência (dado de saúde, sensível pelo art. 5º, II, da LGPD), boletim e acompanhamento psicossocial. Esses dados passam a ser guardados no aparelho, como o resto do perfil: antes, as respostas se perdiam ao sair da tela. Todos têm "Prefiro não informar", saem com "Apagar dados" e com a saída rápida, e nunca vão ao servidor nem ao LLM.
- **Segurança da usuária:** o alerta de 190, a saída rápida e a ausência de histórico não mudam. Quem mora fora do DF passa a ver o Ligue 180 também na tela de rede.
- **Fora desta mudança:** busca automática de RA por CEP ou GPS; distância em quilômetros; novos serviços na rede; mudanças nas regras de benefícios em `regras/beneficios.json`; os testes e medições da `s6-producao`.
