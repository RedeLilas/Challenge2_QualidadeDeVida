# Spec Delta

## ADDED Requirements

### Requirement: Perguntas de desenvolvimento de crime
As perguntas novas de desenvolvimento da categoria "crime", escritas na S7 para calibrar a recuperação, SHALL ficar em `avaliacao/conjuntos/desenvolvimento_crime.yaml`, separadas de `avaliacao/conjuntos/desenvolvimento.yaml`, que continua com 15 perguntas e 10 extras. O arquivo MUST ter pelo menos 8 perguntas, todas da categoria `crime`, com o mesmo gabarito das perguntas do tema (resposta esperada, pontos obrigatórios, normas aceitas e fonte), `autor` e conferência por outra pessoa (`revisor` e `fonte_conferida`). Cada entrada de `normas_aceitas` MUST citar um artigo: lei ou código sem o artigo aceitaria qualquer trecho dele na medição da recuperação. Os ids MUST NOT repetir os do conjunto de desenvolvimento, e nenhuma pergunta MUST repetir o texto de uma pergunta do conjunto oficial.

#### Scenario: Arquivo válido
- **WHEN** o arquivo tem 8 perguntas de "crime" com gabarito, autor e conferência por outra pessoa
- **THEN** `scripts/validar_conjuntos.py crime` passa, e `avaliacao/conjuntos/desenvolvimento.yaml` fica sem alteração

#### Scenario: Menos de 8 perguntas
- **WHEN** o arquivo tem 7 perguntas
- **THEN** a validação falha e informa que são esperadas pelo menos 8

#### Scenario: Sem conferência
- **WHEN** uma pergunta não tem revisor, ou o revisor é o próprio autor
- **THEN** a validação falha e aponta a pergunta

#### Scenario: Norma aceita sem artigo
- **WHEN** uma pergunta aceita "Decreto-Lei nº 2.848/1940", sem artigo
- **THEN** a validação falha e aponta a entrada

#### Scenario: Pergunta igual à do conjunto oficial
- **WHEN** o texto de uma pergunta é igual ao de uma pergunta de `oficial.yaml`, sem contar maiúsculas, acentos e espaços
- **THEN** a validação falha e aponta a pergunta, sem mostrar o texto da oficial

### Requirement: Roteiro do teste de usabilidade
O teste de usabilidade SHALL seguir um roteiro escrito e versionado, com tarefas na PWA publicada e um cartão com os dados de uma persona fictícia para o formulário. A meta é de pelo menos 5 colegas. Se a coleta terminar com menos, o resultado e o relatório final MUST declarar o número real de sessões e de respostas válidas, as rodadas feitas e a limitação da amostra. As observações da equipe MUST ser registradas só com o código da sessão.

#### Scenario: Preenchimento do perfil no teste
- **WHEN** a tarefa do roteiro pede para preencher o formulário
- **THEN** a participante usa os dados do cartão da persona fictícia, e o roteiro não pede nenhum dado dela

#### Scenario: Registro de uma sessão
- **WHEN** uma sessão termina
- **THEN** o registro tem o código da sessão, a data, o aparelho, o resultado de cada tarefa e as observações, sem nome nem contato

#### Scenario: Amostra abaixo da meta
- **WHEN** a coleta termina com menos de 5 respostas válidas
- **THEN** o design registra a decisão de parar com a data, e o relatório final declara o número de sessões e de respostas válidas, as rodadas feitas e que a média do SUS vem de uma amostra pequena

### Requirement: Cálculo do SUS
O SUS SHALL usar os 10 itens do questionário padrão em português, com escala de 1 a 5. A nota de cada participante é a soma de (item ímpar − 1) e (5 − item par), vezes 2,5. A meta MUST ser comparada com a média das notas.

#### Scenario: Cálculo de uma resposta
- **WHEN** o script recebe as respostas 5, 1, 5, 1, 5, 1, 5, 1, 5, 1
- **THEN** a nota calculada é 100

#### Scenario: Resposta incompleta
- **WHEN** uma resposta tem um item em branco ou fora de 1 a 5
- **THEN** o script a separa como inválida, não a usa na média e informa o código dela

#### Scenario: Resultado do SUS
- **WHEN** o cálculo termina
- **THEN** o resultado registra o número de respostas válidas e inválidas, a média, a mediana, o mínimo, o máximo e se a média atingiu 70

### Requirement: Rodada oficial refeita declarada
Uma nova rodada oficial de precisão e fidelidade depois do resultado da S3 SHALL usar o mesmo conjunto oficial, com hash conferido no congelamento, e ajustes calibrados só nas perguntas de desenvolvimento. O relatório MUST declarar a rodada como refeita e mostrar o resultado da S3 ao lado.

#### Scenario: Conjunto oficial igual ao da S3
- **WHEN** a rodada refeita é iniciada
- **THEN** o hash do conjunto oficial é igual ao do congelamento da S3, ou a rodada não executa

#### Scenario: Relatório com as duas rodadas
- **WHEN** o relatório final traz a precisão jurídica
- **THEN** ele mostra o resultado da S3 e o da rodada refeita, as datas, o que mudou no sistema entre as duas e a declaração de que a rodada foi refeita

### Requirement: Métricas medidas na versão final
Cada métrica da tabela "Metas de qualidade" SHALL ser medida na versão final publicada, com a data e a versão da imagem. Uma métrica não medida de novo MUST trazer a data e a versão da última medição e o motivo de não ter sido medida de novo.

#### Scenario: Métrica medida de novo
- **WHEN** a métrica é medida na versão final
- **THEN** o relatório registra o valor, a data, a versão da imagem e o arquivo da rodada

#### Scenario: Métrica não medida de novo
- **WHEN** uma métrica não é medida na versão final
- **THEN** o relatório registra o último valor, a data, a versão e o motivo, como "componente sem mudança desde a medição"

### Requirement: Conteúdo do relatório final
O relatório final SHALL trazer a tabela de metas com o valor obtido, a data e a versão de cada métrica, o resultado do SUS, o método de cada medição, as decisões que mudaram o plano, o custo mensal do serviço, a comparação entre construir e comprar, o monitoramento (alertas, drift e retreino) e a seção de limitações. Cada métrica abaixo da meta MUST trazer a causa provável e a ação.

#### Scenario: Seção de limitações
- **WHEN** o relatório final é entregue
- **THEN** a seção de limitações declara a falta de validação com especialistas e usuárias reais, a correção por LLM sem revisão humana das notas, o uso da API do DeepSeek com casos fictícios e as pendências não resolvidas da S7

#### Scenario: Métrica abaixo da meta no relatório final
- **WHEN** uma métrica fica abaixo da meta na versão final
- **THEN** o relatório registra o valor, a causa provável e a ação tomada ou o motivo para não agir

#### Scenario: Custo mensal
- **WHEN** o relatório final é entregue
- **THEN** o custo mensal soma a hospedagem, o registro de imagens e o LLM, este calculado com os tokens medidos por pergunta na versão final, e cada preço traz a data em que foi consultado

#### Scenario: Monitoramento, drift e retreino
- **WHEN** o relatório final é entregue
- **THEN** ele diz quais alertas existem, como a equipe percebe mudanças no modelo do provedor e nas normas, e que o "retreino" do projeto é reindexar e recalibrar no conjunto de desenvolvimento, e declara que não houve teste em produção (canário, A/B ou sombra)

### Requirement: Apresentação final conferida com a rubrica
A apresentação final SHALL cobrir os 8 critérios da rubrica da apresentação (`docs/semana 7/Rubrica da apresentação final.jpeg`), MUST terminar em até 15 minutos no ensaio cronometrado e MUST ter fala de todas as pessoas da equipe. A demonstração MUST mostrar o fluxo principal na URL publicada e pelo menos um caso de erro ou modo degradado, sem derrubar a versão publicada.

#### Scenario: Conferência com a rubrica
- **WHEN** a apresentação fica pronta
- **THEN** existe em `docs/semana 7/` uma lista que liga cada um dos 8 critérios da rubrica a um slide ou a um momento da demonstração

#### Scenario: Ensaio cronometrado
- **WHEN** a equipe ensaia a apresentação completa
- **THEN** o tempo do ensaio fica registrado e é de no máximo 15 minutos

#### Scenario: Modo degradado na demonstração
- **WHEN** a demonstração mostra o LLM indisponível
- **THEN** o caso é mostrado numa instância local sem a chave do LLM ou num vídeo, e a versão publicada não é alterada

## RENAMED Requirements

- FROM: `### Requirement: Recusa dentro do tema conta como erro`
- TO: `### Requirement: Recusa dentro do tema conta como acerto`

## MODIFIED Requirements

### Requirement: Recusa dentro do tema conta como acerto
Na medição de precisão, a recusa do sistema e a recusa do modelo em pergunta dentro do tema SHALL contar como acerto, qualquer que seja a nota do corretor (decisão da equipe de 11/12, tomada depois da rodada oficial da versão final). O resultado da rodada MUST trazer também a precisão pela regra original, com a recusa do sistema como erro. A meta é de 27 acertos em 30.

#### Scenario: Versão recusa uma pergunta do conjunto oficial
- **WHEN** o sistema recusa responder uma das 30 perguntas, ou o modelo responde que não sabe responder com segurança
- **THEN** a pergunta conta como certa para essa versão, mesmo que o corretor a tenha marcado como errada

#### Scenario: Precisão pela regra original
- **WHEN** uma rodada é conferida
- **THEN** o resultado traz, ao lado da precisão, quantas perguntas seriam certas com a recusa do sistema contando como erro
