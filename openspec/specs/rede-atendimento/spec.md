# rede-atendimento Specification

## Purpose
Indicar onde a usuária pode buscar atendimento no Distrito Federal (rede de proteção e serviços de saúde), com a origem e a data dos dados. Amplia o RF06, que cobria só os estabelecimentos do CNES.

## Requirements

### Requirement: Rede de proteção e rede de saúde
A base SHALL incluir a lista curada da rede de proteção do DF (Casa da Mulher Brasileira, CEAMs, DEAMs, Defensoria Pública, entre outros), a lista curada de CRAS do DF e os serviços de saúde de referência para pessoas em situação de violência sexual, curados à mão, com o CNES como fonte do endereço e do telefone.

#### Scenario: Violência sexual recente
- **WHEN** a usuária relata violência sexual ocorrida nas últimas 72 horas
- **THEN** o sistema prioriza os serviços de saúde de referência e explica que o atendimento rápido permite profilaxias que dependem do tempo
- **AND** a explicação cita a Lei 12.845/2013 (atendimento imediato e obrigatório nos hospitais do SUS, com profilaxias) e orienta procurar o pronto-socorro de um hospital público

#### Scenario: Violência sexual sem tempo informado
- **WHEN** a mensagem fala de violência sexual sem dizer quando aconteceu
- **THEN** o sistema mostra os serviços de saúde primeiro e explica que, se tiver sido nas últimas 72 horas, o atendimento rápido é importante

#### Scenario: Busca por delegacia
- **WHEN** a usuária pergunta onde registrar ocorrência
- **THEN** o sistema lista as DEAMs e informa a possibilidade de registro em qualquer delegacia

#### Scenario: Busca por CRAS
- **WHEN** a usuária procura o CRAS e informa a RA
- **THEN** o sistema lista primeiro o CRAS da RA dela, ou o da RA mais próxima, com a fonte, a data de verificação e a recomendação de confirmar por telefone

### Requirement: Origem e atualidade do dado
Cada serviço exibido SHALL mostrar a fonte e a data de verificação (ou a competência do CNES), e o sistema MUST orientar a confirmar por telefone antes de se deslocar.

#### Scenario: Exibição de um serviço
- **WHEN** um serviço aparece na lista
- **THEN** ele mostra a fonte, a data de verificação e a recomendação de confirmar por telefone

### Requirement: Usuária fora do DF
Quando a localização informada estiver fora do DF, seja pela opção "Moro fora do DF" no perfil ou na tela de serviços, seja por um CEP de fora do DF escrito na conversa, o sistema SHALL informar que o mapa de serviços cobre só o DF e indicar o Ligue 180, mantendo disponíveis a orientação jurídica e a triagem.

#### Scenario: Opção "Moro fora do DF"
- **WHEN** o perfil tem "Moro fora do DF" e a usuária abre a tela de serviços
- **THEN** a tela explica que a lista cobre só o DF e indica o Ligue 180 antes da lista

#### Scenario: CEP de outro estado
- **WHEN** a usuária escreve um CEP de Goiânia na conversa
- **THEN** o sistema explica que a lista de serviços cobre só o DF, indica o Ligue 180 e continua respondendo perguntas jurídicas

### Requirement: Faixas de CEP do DF
A tabela de faixas de CEP SHALL conter as faixas do DF publicadas pela Busca Faixa de CEP dos Correios (70000-000 a 72799-999 e 73000-000 a 73699-999). Cada faixa MUST registrar a fonte e a data de verificação. CEPs de 72800-000 a 72999-999 MUST NOT ser tratados como do DF.

#### Scenario: Faixas com fonte
- **WHEN** a validação dos dados roda
- **THEN** toda faixa está dentro do DF, tem início menor ou igual ao fim, fonte dos Correios e data

#### Scenario: CEP entre as duas faixas
- **WHEN** a usuária informa o CEP 72800-000
- **THEN** o sistema trata o CEP como de fora do DF

#### Scenario: Faixas sobrepostas
- **WHEN** duas faixas da tabela se sobrepõem
- **THEN** a validação dos dados falha e aponta as duas linhas

### Requirement: Busca por Região Administrativa
O sistema SHALL listar os serviços mais próximos a partir da Região Administrativa, com nome, endereço, telefone e horário de funcionamento. A RA MUST vir do perfil ou da escolha na lista, e a distância aproximada MUST ser dada pela RA. O formulário e o filtro da tela de serviços MUST oferecer a mesma lista: as 37 RAs oficiais do DF (até a RA XXXVII, Ponte Alta, criada pela Lei Distrital 7.917/2026), cada uma com a fonte e a data de verificação registradas no design da mudança que alterar a lista. A fonte de cada RA MUST ser a lei de criação ou um documento oficial do GDF; uma RA conferida só em fonte secundária MUST ficar marcada como pendente, mais "Moro fora do DF" e "Prefiro não informar". Toda RA da lista MUST ter uma ordenação definida: a própria RA ou a RA mais próxima que tenha serviços.

#### Scenario: Busca por RA
- **WHEN** a usuária informa que mora em Ceilândia
- **THEN** o sistema lista primeiro os serviços localizados em Ceilândia e depois os mais próximos em outras RAs

#### Scenario: RA sem serviço próprio na lista
- **WHEN** a usuária informa que mora em Água Quente
- **THEN** o sistema lista primeiro os serviços da RA usada na ordenação de Água Quente e das vizinhas dela, e explica que mostra os locais mais próximos de Água Quente

#### Scenario: Todas as RAs ordenáveis
- **WHEN** o teste percorre as 37 RAs da lista
- **THEN** cada uma tem uma RA de ordenação, e a lista do formulário é igual à do filtro da tela de serviços

#### Scenario: Sem RA
- **WHEN** a usuária marcou "Prefiro não informar" ou o perfil não tem RA
- **THEN** a tela de serviços pede que ela escolha a RA para ver os locais mais próximos e mostra os plantões 24 horas primeiro

#### Scenario: Perfil antigo com "Outra RA do DF"
- **WHEN** o perfil salvo no aparelho tem "Outra RA do DF"
- **THEN** a tela de serviços age como sem RA, e os benefícios consideram que a usuária mora no DF

### Requirement: CEP só na conversa
O sistema SHALL retirar no aparelho o CEP escrito na conversa antes de qualquer envio, e conferir só no aparelho se esse CEP é do DF. Nenhuma requisição MUST conter o CEP da usuária, e o servidor MUST NOT devolver CEP da usuária. O formulário e a tela de serviços MUST NOT pedir CEP. Um perfil antigo com CEP salvo MUST ser convertido no aparelho, sem envio: CEP do DF vira "sem RA", e CEP de fora do DF vira "Moro fora do DF".

#### Scenario: CEP digitado na conversa
- **WHEN** a usuária escreve "meu cep é 72215-110, onde tem delegacia?"
- **THEN** o texto enviado ao servidor não contém o CEP, e a lista de serviços é ordenada pela RA do perfil, ou pede a RA se o perfil não tiver

#### Scenario: CEP de fora do DF na conversa
- **WHEN** a usuária escreve um CEP de Goiânia na conversa
- **THEN** o CEP não é enviado, e o sistema explica que a lista de serviços cobre só o DF e indica o Ligue 180

#### Scenario: Perfil antigo com CEP
- **WHEN** o perfil salvo no aparelho tem o CEP 72215-110 no lugar da RA
- **THEN** o perfil passa a não ter RA, nenhum CEP fica guardado, e nenhuma requisição é feita para a conversão
