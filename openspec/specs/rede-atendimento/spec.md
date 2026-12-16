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

### Requirement: Endereço no mapa e cópia do endereço
Cada cartão da tela "Onde buscar ajuda" SHALL ter um link "Ver no mapa" e um botão "Copiar endereço". O link MUST abrir uma busca do Google Maps fora do app, numa nova aba, sem enviar a URL do app (sem referrer). A busca e o texto copiado MUST conter só o endereço da unidade, o CEP quando houver e "DF", e MUST NOT conter o nome nem o tipo da unidade. Cada cartão MUST mostrar, junto do link, o aviso de que o mapa abre fora do app e de que a busca pode ficar no histórico do Maps. A tela MUST NOT fazer requisição a terceiros antes de a usuária tocar em "Ver no mapa".

#### Scenario: Busca só pelo endereço
- **WHEN** a tela mostra o cartão do 1º Juizado de Violência Doméstica e Familiar
- **THEN** o link "Ver no mapa" aponta para `https://www.google.com/maps/search/?api=1&query=` com o endereço do cartão, e a URL não contém "Juizado" nem "Violência"

#### Scenario: Endereço sem "DF"
- **WHEN** a tela mostra o cartão do CRAS Paranoá, cujo endereço não diz "DF"
- **THEN** a busca termina com ", DF", para o Maps não procurar em outro estado

#### Scenario: Aviso junto do link
- **WHEN** a tela mostra qualquer cartão de serviço
- **THEN** o cartão mostra o aviso sobre o histórico do Maps, e o link "Ver no mapa" tem esse aviso como descrição acessível

#### Scenario: Link fora do app e sem referrer
- **WHEN** a usuária toca em "Ver no mapa"
- **THEN** o Maps abre numa nova aba ou no app do Maps, a tela do app continua aberta, e o link tem `rel="noopener noreferrer"`

#### Scenario: Nenhuma requisição antes do toque
- **WHEN** a usuária abre a tela "Onde buscar ajuda" e não toca em nenhum link
- **THEN** nenhuma requisição vai para um domínio diferente do app

#### Scenario: Copiar endereço
- **WHEN** a usuária toca em "Copiar endereço" no cartão da DEAM I
- **THEN** a área de transferência recebe o endereço e o CEP, sem "DEAM", e o cartão mostra "Endereço copiado"

#### Scenario: Navegador recusa a cópia
- **WHEN** o navegador não deixa copiar (por exemplo, sem permissão ou sem a API de área de transferência)
- **THEN** o cartão diz que não foi possível copiar e pede para selecionar o endereço, e não mostra "Endereço copiado"
