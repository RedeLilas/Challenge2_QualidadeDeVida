## ADDED Requirements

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
