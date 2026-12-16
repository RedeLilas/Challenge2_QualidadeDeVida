# Spec Delta

## ADDED Requirements

### Requirement: Sem estado da conversa no servidor
O servidor SHALL tratar cada pedido do orquestrador sem guardar o texto, a classificação ou a resposta para pedidos seguintes, em memória ou em disco.

#### Scenario: Dois pedidos seguidos
- **WHEN** o servidor responde a um pedido e depois recebe outro
- **THEN** o processamento do segundo pedido não tem acesso a nenhum dado do primeiro

#### Scenario: Orquestrador sem armazenamento de estado
- **WHEN** o orquestrador é montado
- **THEN** ele não tem nenhum armazenamento de estado entre execuções configurado, e o teste que confere isso passa

### Requirement: Sem rastreamento externo da conversa
O servidor MUST NOT enviar o texto, a classificação, os trechos recuperados ou a resposta de uma conversa a serviços de rastreamento, observabilidade ou telemetria. O único serviço externo que recebe texto é o LLM, conforme a decisão registrada no design da plataforma.

#### Scenario: Dependência com rastreamento embutido
- **WHEN** uma biblioteca usada pelo orquestrador oferece rastreamento externo
- **THEN** o rastreamento fica desligado no servidor, e um teste confere que ele está desligado

#### Scenario: Pedido roteado
- **WHEN** o servidor responde a um pedido do orquestrador
- **THEN** nenhuma requisição sai do servidor para outro destino além do provedor do LLM configurado
