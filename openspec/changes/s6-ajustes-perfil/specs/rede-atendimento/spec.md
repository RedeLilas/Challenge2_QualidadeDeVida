# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Usuária fora do DF
Quando a localização informada estiver fora do DF, seja pela opção "Moro fora do DF" no perfil ou na tela de serviços, seja por um CEP de fora do DF escrito na conversa, o sistema SHALL informar que o mapa de serviços cobre só o DF e indicar o Ligue 180, mantendo disponíveis a orientação jurídica e a triagem.

#### Scenario: Opção "Moro fora do DF"
- **WHEN** o perfil tem "Moro fora do DF" e a usuária abre a tela de serviços
- **THEN** a tela explica que a lista cobre só o DF e indica o Ligue 180 antes da lista

#### Scenario: CEP de outro estado
- **WHEN** a usuária escreve um CEP de Goiânia na conversa
- **THEN** o sistema explica que a lista de serviços cobre só o DF, indica o Ligue 180 e continua respondendo perguntas jurídicas

## REMOVED Requirements

### Requirement: Busca por Região Administrativa ou CEP
**Reason**: O CEP só dizia se o endereço era do DF, e a lista de RAs já tem "Moro fora do DF". A decisão de 01/12 retirou o CEP do formulário e da tela de serviços.
**Migration**: Substituída por "Busca por Região Administrativa". Perfis antigos com CEP são convertidos no aparelho, conforme "CEP só no aparelho".

### Requirement: CEP só no aparelho
**Reason**: O formulário e a tela de serviços deixaram de pedir CEP (decisão de 01/12). O CEP só aparece quando a usuária o escreve na conversa.
**Migration**: Substituída por "CEP só na conversa", que mantém a retirada do CEP antes do envio e acrescenta a conversão de perfis antigos com CEP.
