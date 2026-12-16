## ADDED Requirements

### Requirement: Monitoramento sem dados da usuária
A versão publicada SHALL ter alertas por e-mail para erros 5xx, tempo de resposta alto e falha no teste de saúde (`/saude`), calculados só com as métricas agregadas da plataforma. O monitoramento MUST NOT ligar os logs HTTP, os logs da aplicação na plataforma nem o Application Insights, e painéis e alertas MUST NOT mostrar texto de pergunta, IP ou query string. O painel de monitoramento, se publicado, MUST exigir login.

#### Scenario: Erros 5xx acima do limite
- **WHEN** a versão publicada devolve erros 5xx acima do limite definido no design
- **THEN** a equipe recebe um e-mail com o nome do alerta e o valor da métrica, sem texto de pergunta nem IP

#### Scenario: Site fora do ar
- **WHEN** o teste de saúde em `/saude` falha
- **THEN** a equipe recebe um e-mail do alerta de saúde

#### Scenario: Logs continuam desligados
- **WHEN** a configuração de logs do site publicado é conferida depois da criação dos alertas e do painel
- **THEN** os logs HTTP e os logs da aplicação continuam desligados, e não existe recurso do Application Insights ligado ao site

#### Scenario: Painel sem login
- **WHEN** alguém abre o painel de monitoramento publicado sem estar logado
- **THEN** o painel pede login e não mostra nenhum gráfico

### Requirement: Aviso de mudança no modelo do provedor
A equipe SHALL ser avisada quando a versão do modelo de produção publicada no changelog do provedor mudar em relação à versão registrada na última rodada, para medir de novo no conjunto de desenvolvimento. A verificação MUST NOT usar a chave do LLM nem enviar perguntas ao provedor.

#### Scenario: Versão nova no changelog
- **WHEN** a verificação agendada encontra no changelog uma versão diferente da registrada
- **THEN** uma issue é aberta com a versão registrada, a versão nova e a instrução de rodar o conjunto de desenvolvimento

#### Scenario: Versão igual
- **WHEN** a versão do changelog é igual à registrada
- **THEN** nenhuma issue é aberta

#### Scenario: Versão ilegível
- **WHEN** a página do changelog abre, mas não traz nenhuma versão reconhecível
- **THEN** uma issue é aberta dizendo que a versão não pôde ser lida, e o caso não é tratado como "versão igual"

### Requirement: Publicação automatizada com aprovação
A publicação de uma nova versão SHALL poder ser feita por um pipeline que monta a imagem, envia ao registro e troca a imagem do site, sem senha do Azure guardada no GitHub. O pipeline MUST esperar a aprovação de uma pessoa da equipe antes de trocar a imagem e MUST falhar se o teste de fumaça na URL não passar.

#### Scenario: Publicação aprovada
- **WHEN** uma pessoa da equipe aprova a publicação no pipeline
- **THEN** o site passa a usar a imagem nova, e o pipeline registra a tag publicada

#### Scenario: Sem aprovação
- **WHEN** ninguém aprova a publicação
- **THEN** a imagem do site não muda

#### Scenario: Teste de fumaça falha
- **WHEN** `/saude` ou a pergunta jurídica fictícia do teste de fumaça falha depois da troca
- **THEN** o pipeline termina com falha e mostra a tag anterior para a reversão
