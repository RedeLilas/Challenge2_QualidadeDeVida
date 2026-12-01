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
