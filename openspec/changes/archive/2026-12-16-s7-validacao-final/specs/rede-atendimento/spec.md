# Spec Delta

## MODIFIED Requirements

### Requirement: Busca por Região Administrativa
O sistema SHALL listar os serviços a partir da Região Administrativa, com nome, endereço, telefone e horário de funcionamento: primeiro os da RA, depois os das regiões vizinhas por fronteira e depois os demais do DF. A RA MUST vir do perfil ou da escolha na lista. A ordem MUST ser dada pela RA e pela fronteira entre as RAs, e não pela distância até a unidade (decisão da #215, 08/12/2026): a tela MUST chamar as vizinhas de "regiões vizinhas por fronteira" e MUST NOT dizer que elas são "próximas". O formulário e o filtro da tela de serviços MUST oferecer a mesma lista: as 37 RAs oficiais do DF (até a RA XXXVII, Ponte Alta, criada pela Lei Distrital 7.917/2026), cada uma com a fonte e a data de verificação registradas no design da mudança que alterar a lista. A fonte de cada RA MUST ser a lei de criação ou um documento oficial do GDF; uma RA conferida só em fonte secundária MUST ficar marcada como pendente, mais "Moro fora do DF" e "Prefiro não informar". Toda RA da lista MUST ter uma ordenação definida: a própria RA ou a RA com serviços em que ela entra no mapa agrupado.

#### Scenario: Busca por RA
- **WHEN** a usuária informa que mora em Ceilândia
- **THEN** o sistema lista primeiro os serviços localizados em Ceilândia, depois os das regiões vizinhas por fronteira e depois os demais do DF

#### Scenario: RA sem serviço próprio na lista
- **WHEN** a usuária informa que mora em Água Quente
- **THEN** o sistema lista primeiro os serviços da RA usada na ordenação de Água Quente (Recanto das Emas) e das vizinhas dela por fronteira, e explica que não há unidade em Água Quente e que mostra no topo as de Recanto das Emas e das regiões vizinhas por fronteira

#### Scenario: Vizinhas por fronteira de Planaltina
- **WHEN** a usuária informa que mora em Planaltina
- **THEN** o sistema lista Planaltina, Arapoanga (que ordena como Planaltina), o grupo de Sobradinho (Fercal e Sobradinho II), Paranoá, Itapoã e as demais do DF; o aviso diz "regiões vizinhas por fronteira"; o selo de Arapoanga diz "Perto de Planaltina", e os selos de Fercal e Itapoã dizem "Vizinha de Planaltina por fronteira", com a RA agrupada indicada ("Fercal, região de Sobradinho")

#### Scenario: Todas as RAs ordenáveis
- **WHEN** o teste percorre as 37 RAs da lista
- **THEN** cada uma tem uma RA de ordenação, e a lista do formulário é igual à do filtro da tela de serviços

#### Scenario: Sem RA
- **WHEN** a usuária marcou "Prefiro não informar" ou o perfil não tem RA
- **THEN** a tela de serviços pede que ela escolha a RA para ver primeiro os locais da sua região e mostra os plantões 24 horas primeiro

#### Scenario: Perfil antigo com "Outra RA do DF"
- **WHEN** o perfil salvo no aparelho tem "Outra RA do DF"
- **THEN** a tela de serviços age como sem RA, e os benefícios consideram que a usuária mora no DF
