# Tasks

## 1. Bolinha do chat (terça, 01/12)

- [ ] 1.1 Corrigir `.chat-head-info i` com `flex: none` e `aspect-ratio: 1`, como no design; verificação: novo teste em `tests/test_layout_celular.py` (marca `navegador`) confere largura igual à altura da bolinha nas 5 larguras de celular, e a captura em 320 px mostra a bolinha redonda

## 2. Localização: RAs e CEP (terça e quinta)

- [ ] 2.1 Conferir a lista oficial das 35 RAs do DF (fonte e data) contra as 17 RAs de `VIZINHAS` e as 18 de `RA_ORDENACAO` em `web/rede.js`, e registrar no design a fonte, a data e qualquer diferença de nome; verificação: o design tem a tabela das 35 RAs com a RA de ordenação de cada uma, e nenhuma RA oficial fica sem ordenação (terça)
- [ ] 2.2 Trocar `DadosRedeLilas.RAS_DF` pela lista de 35 RAs, usar essa lista na etapa "Localização" (select nativo mais "Moro fora do DF" e "Prefiro não informar") e no filtro da rede, tirar "Outra RA do DF" e o campo CEP do formulário e da tela de rede, e converter no aparelho o perfil antigo com CEP; levar as mesmas 35 RAs para `RAS_DO_SITE` (`app/orquestrador.py`, com as instruções de classificação), para `ras` em `regras/roteamento.json` e para a busca de RA da resposta local em `web/dados.js`, com o nome mais longo primeiro e pista de lugar nos nomes que são palavras comuns, como no design; verificação: testes em `tests/test_perfil.py` e `tests/test_pwa.py` cobrem a conversão de CEP do DF e de fora, a ausência do campo CEP no formulário e na rede e a mesma lista nas duas telas; `tests/test_orquestrar_contrato.py` e `tests/test_roteamento_regra.py` passam com as 35 RAs; e um teste com frases fictícias confirma "moro no Riacho Fundo II" → "Riacho Fundo II", "sou de Sobradinho 2" → "Sobradinho II", "moro em Água Quente" → "Água Quente", "moro no Gama" → "Gama", e "preciso de água quente", "isso é violência estrutural?" e "uma gama de serviços" → sem RA (quinta)
- [ ] 2.3 Mostrar os avisos da tabela "Avisos da tela de rede" do design e criar a matriz de testes com as 37 opções de RA mais o valor antigo "Outra RA do DF": para cada uma, a RA de ordenação, o primeiro grupo da lista, o aviso e o resultado de moradia no DF nos benefícios; verificação: a matriz passa em `tests/test_rede_js.py` e `tests/test_pwa.py`, e os testes de CEP na conversa continuam passando (quinta)

## 3. Perguntas de benefícios no formulário (terça e quinta)

- [x] 3.1 Escrever os textos das etapas `deficiencia`, `boletim_ocorrencia` e `acompanhamento_psicossocial` e as novas opções de `filhos` e `medida_protetiva`, e atualizar o `motivo` da etapa de idade (`web/dados.js`), que hoje diz que a deficiência é perguntada na tela de Benefícios, todos conferidos com a Lei 8.742/1993 (art. 20), a Lei Distrital 6.623/2020 (art. 1º, § 2º) e a Portaria SMDF 49/2026 (art. 5º), e registrar no design; verificação: o design tem cada pergunta, as opções, a explicação e a norma, revisados por outra pessoa da equipe (terça)
- [x] 3.2 Acrescentar as três etapas depois de "Medida Protetiva", ajustar as opções de `filhos` e `medida_protetiva`, converter os perfis antigos e fazer `Perfil.paraAvaliacaoBeneficios` devolver as quatro respostas, com a necessidade de moradia derivada de `moradia`, como no design; verificação: testes em `tests/test_perfil.py` cobrem cada conversão de perfil antigo, a derivação da moradia e o perfil antigo abrindo Benefícios sem pedir o formulário (quinta)
- [ ] 3.3 Remover o cartão de perguntas da tela de Benefícios e as funções dele, e acrescentar o atalho "Responder no formulário" em "faltam informações"; verificação: testes em `tests/test_pwa.py` confirmam que a tela não tem perguntas próprias, que o atalho abre a etapa certa, que mudar o boletim no formulário recalcula o Aluguel Social, e que "Apagar dados" remove as etapas novas (quinta)
- [ ] 3.4 Medir de novo a elegibilidade dos 80 casos da S4 passando pela conversão do formulário: para cada perfil de `avaliacao/conjuntos/s4/elegibilidade.yaml`, montar como respostas do formulário (os rótulos das opções) só os campos que esta mudança mexe (moradia, de onde sai a necessidade de moradia; deficiência; boletim de ocorrência; acompanhamento psicossocial; medida protetiva), manter renda, idade e número de pessoas com o valor numérico do caso, que `Perfil.paraAvaliacaoBeneficios` já aceita, passar por essa função e só então por `Beneficios.avaliar`, comparando com o mesmo gabarito. A renda e a idade ficam numéricas porque 17 dos 20 perfis usam valores de limite (ex.: 405,25, 810,50, 3243) que nenhuma faixa do formulário representa: a faixa mudaria o resultado sem erro na conversão nova. A medição atual (`scripts/medir_s4.py`) pula a conversão do formulário; verificação: acurácia ≥ 90% registrada no design com data, um caso com a conversão quebrada de propósito faz a medição cair, e `tests/test_beneficios.py` passa (quinta)

## 4. Fechamento (sexta, 04/12)

- [ ] 4.1 Rodar a suíte inteira (`uv run pytest -m ""`), incluindo a de risco/190, e `openspec validate s6-ajustes-perfil`, e entregar para a publicação final da `s6-producao` (tarefa 7.1); verificação: os dois passam, e o passo 6 do roteiro na URL publicada mostra os avisos novos

## Workflow follow-up

- Arquivar antes da `s6-producao`, já que a publicação final inclui esta mudança.
- Atualizar o status no `ROADMAP.md`.
