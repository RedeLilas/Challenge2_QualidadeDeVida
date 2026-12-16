# plataforma Specification

## Purpose
Garantir a base técnica comum: trocar o provedor de LLM (local nos testes, DeepSeek em produção) sem mudar código, manter segredos fora do repositório e publicar a aplicação continuamente desde a S2.

## Requirements

### Requirement: Provedor de LLM configurável
O backend SHALL acessar o LLM por uma interface única compatível com a API da OpenAI, e a troca entre o modelo local e o de produção MUST ser feita apenas por variáveis de ambiente, inclusive o controle do raciocínio do modelo.

#### Scenario: Troca para produção
- **WHEN** as variáveis `LLM_BASE_URL` e `LLM_MODEL` apontam para o DeepSeek
- **THEN** o sistema passa a usar o DeepSeek sem nenhuma alteração de código

#### Scenario: Provedor indisponível
- **WHEN** o provedor de LLM não responde
- **THEN** o sistema informa que não consegue responder agora e indica o Ligue 180, e o alerta de 190 continua funcionando

#### Scenario: Raciocínio desligado
- **WHEN** a variável de controle do raciocínio pede o raciocínio desligado
- **THEN** a chamada ao modelo envia o parâmetro que desliga o raciocínio

#### Scenario: Variável de raciocínio ausente
- **WHEN** a variável de controle do raciocínio não está definida
- **THEN** a chamada ao modelo não envia esse parâmetro, e o modelo local continua funcionando

### Requirement: Segredos fora do repositório
Chaves de API e demais segredos SHALL ser lidos de variáveis de ambiente e MUST NOT ser versionados.

#### Scenario: Verificação do repositório
- **WHEN** o repositório é inspecionado
- **THEN** não há chaves de API em nenhum arquivo versionado, e existe um `.env.example` sem valores reais

### Requirement: Implantação contínua
A aplicação SHALL estar publicada em uma URL de teste a partir da S5, a partir de um único container, e cada mudança concluída a partir da S5 MUST estar publicada antes de ser arquivada.

#### Scenario: Mudança concluída
- **WHEN** uma mudança é arquivada a partir da S5
- **THEN** a versão com essa mudança está acessível na URL de teste

#### Scenario: Mudança concluída antes da S5
- **WHEN** uma mudança é arquivada antes da S5
- **THEN** o arquivamento não depende de publicação

### Requirement: Decisão de privacidade do provedor registrada
O uso de um provedor de LLM em produção SHALL ser precedido de uma decisão registrada no design sobre transferência internacional de dados (LGPD, art. 33), incluindo como o texto é tratado antes do envio.

#### Scenario: Ativar o DeepSeek em produção
- **WHEN** a equipe configura o DeepSeek no ambiente publicado
- **THEN** existe um design arquivado com a decisão de privacidade correspondente

### Requirement: Modelos locais incluídos na publicação
A versão publicada SHALL trazer, desde o build, o modelo de embeddings e o modelo de transcrição, e MUST NOT baixar modelos ao subir ou ao responder.

#### Scenario: Subir sem acesso ao repositório de modelos
- **WHEN** a aplicação publicada sobe com o download de modelos bloqueado (modo offline do Hugging Face)
- **THEN** o índice do RAG e a transcrição ficam prontos, e `/saude`, uma pergunta jurídica e uma transcrição respondem normalmente

### Requirement: Partida a frio medida
O tempo da partida a frio da versão publicada SHALL ser medido e registrado no design: do início do processo até `/saude` responder e até o índice e a transcrição ficarem prontos.

#### Scenario: Registro da medição
- **WHEN** a versão é publicada pela primeira vez na plataforma escolhida
- **THEN** o design registra a data, a plataforma, o plano e os dois tempos medidos

#### Scenario: Pergunta durante a partida a frio
- **WHEN** uma pergunta chega antes de o índice ficar pronto
- **THEN** a pergunta espera o índice ou recebe a mensagem de indisponibilidade com o Ligue 180, e o alerta de 190 continua funcionando no aparelho

### Requirement: Chave do LLM só no ambiente publicado
A chave do LLM de produção SHALL ser configurada só como variável de ambiente secreta da plataforma e MUST NOT aparecer na imagem ou no pacote publicado, no repositório nem nos logs de build.

#### Scenario: Inspeção do pacote publicado
- **WHEN** a equipe procura a chave no pacote publicado (camadas da imagem ou arquivos do build) e nos logs de build
- **THEN** a chave não é encontrada, e a aplicação publicada responde usando a variável de ambiente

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
