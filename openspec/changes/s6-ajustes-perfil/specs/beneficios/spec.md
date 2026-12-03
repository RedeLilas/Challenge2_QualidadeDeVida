# Spec Delta

## ADDED Requirements

### Requirement: Respostas da avaliação vindas do perfil
A avaliação de benefícios na tela de Benefícios SHALL usar só as respostas do formulário de perfil, sem perguntas exibidas apenas nessa tela. A necessidade de saída emergencial ou de permanecer no imóvel alugado MUST ser derivada da situação de moradia do perfil. Quando um requisito depende de uma etapa não respondida ou marcada como "Prefiro não informar", o resultado MUST ser "faltam informações", com o nome da etapa e um atalho para respondê-la no formulário.

#### Scenario: Sem perguntas fora do formulário
- **WHEN** a usuária abre a tela de Benefícios com o perfil preenchido
- **THEN** a tela mostra os resultados sem nenhuma pergunta própria, e cada resposta usada pode ser mudada no formulário

#### Scenario: Acompanhamento psicossocial não respondido
- **WHEN** a usuária atende aos demais requisitos do Aluguel Social e não respondeu a etapa de acompanhamento psicossocial
- **THEN** o Aluguel Social aparece como "faltam informações", com um atalho para a etapa de acompanhamento psicossocial

#### Scenario: Moradia deriva a necessidade
- **WHEN** a usuária marcou na moradia que precisa sair de casa com urgência
- **THEN** a avaliação do Aluguel Social considera atendida a necessidade de saída emergencial, sem perguntar de novo

#### Scenario: Resposta mudada no formulário
- **WHEN** a usuária muda no formulário a resposta de boletim de ocorrência de "Não" para "Sim" e volta a Benefícios
- **THEN** o resultado do Aluguel Social é recalculado com a nova resposta

## MODIFIED Requirements

### Requirement: Renda calculada no aparelho
O sistema SHALL pedir a renda total aproximada e o número de pessoas e calcular a renda per capita no aparelho, considerando a casa como ficará sem o agressor. O sistema MUST avisar que o CadÚnico precisa refletir essa mudança. A renda e o número de pessoas podem ser marcados numa opção ou digitados. Quando a opção marcada (faixa de renda ou "5 ou mais pessoas") tem valores dentro e fora do limite de um benefício, o resultado MUST ser "faltam informações", com um atalho para digitar o valor, e MUST NOT ser "não aplicável" por causa da renda.

#### Scenario: Casa sem o agressor
- **WHEN** a usuária informa a renda da casa sem o agressor
- **THEN** o cálculo usa esse valor e o resultado avisa que o CadÚnico precisa refletir a mudança

#### Scenario: Número de pessoas inválido
- **WHEN** o número de pessoas não é informado ou é menor que 1
- **THEN** as regras que dependem da renda per capita resultam em "faltam informações"

#### Scenario: Faixa de renda que cruza o limite
- **WHEN** a usuária tem 65 anos, mora sozinha e marca "Até R$ 600 por mês"
- **THEN** o BPC aparece como "faltam informações", com um atalho para a etapa de renda

#### Scenario: Valor aproximado digitado
- **WHEN** essa usuária digita R$ 300 na etapa de renda
- **THEN** o BPC aparece como "provável"

#### Scenario: Cinco ou mais pessoas na casa
- **WHEN** a usuária informa renda de R$ 1.500 e marca "5 ou mais pessoas"
- **THEN** o Bolsa Família aparece como "faltam informações", com um atalho para digitar o número de pessoas
