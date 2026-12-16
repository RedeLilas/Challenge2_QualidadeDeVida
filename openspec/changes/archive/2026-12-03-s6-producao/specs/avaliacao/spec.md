# Spec Delta

## MODIFIED Requirements

### Requirement: Metas de qualidade
O relatório de avaliação SHALL medir e comparar com as metas:

| Métrica | Meta |
| :--- | :--- |
| Precisão jurídica | ≥ 90% corretas |
| Fidelidade às fontes | 100% com citação; ≤ 5% de afirmações sem suporte |
| Acurácia de elegibilidade | ≥ 90% de concordância com o gabarito |
| Sensibilidade para risco alto | 100% (nenhum falso negativo), verificada por regra |
| Tempo até o 190 | ≤ 2 s |
| Tempo de resposta | p95 ≤ 10 s no ambiente publicado |
| Usabilidade (SUS) | ≥ 70 |

#### Scenario: Meta não atingida
- **WHEN** uma métrica fica abaixo da meta
- **THEN** o relatório registra o valor obtido, a causa provável e a ação tomada ou o motivo para não agir

## ADDED Requirements

### Requirement: Medição do tempo de resposta no ambiente publicado
O tempo de resposta SHALL ser medido contra a URL publicada, com um conjunto fixo e versionado de perguntas fictícias, do envio da pergunta até a resposta completa. As requisições de aquecimento MUST ser descartadas e declaradas. Cada rodada MUST registrar data, URL, versão da imagem, modelo do LLM, número de perguntas, mediana, p95 e máximo. Perguntas com texto de risco MUST NOT entrar no conjunto.

#### Scenario: Rodada registrada
- **WHEN** a rodada de latência termina
- **THEN** o arquivo da rodada tem data, URL, versão da imagem, modelo, número de perguntas, aquecimentos descartados, mediana, p95 e máximo

#### Scenario: Pergunta com risco no conjunto
- **WHEN** o conjunto de latência contém uma frase que dispara a regra de risco imediato
- **THEN** a validação do conjunto falha antes da rodada

### Requirement: Medição do tempo até o 190 no celular
O tempo até o 190 SHALL ser medido em pelo menos um iPhone e um Android de verdade, na URL publicada, com frases fictícias de risco dos casos versionados. Por texto, o tempo MUST contar do toque em enviar até o botão "Ligar 190" visível. Por áudio, o tempo MUST contar da chegada da transcrição (o fim do aviso de que o áudio está sendo transcrito) até o botão visível. Cada medição MUST registrar data, aparelho, navegador, taxa de quadros da gravação, entrada (texto ou áudio) e o tempo.

#### Scenario: Medição por texto
- **WHEN** a equipe envia uma frase fictícia de risco imediato no celular e mede o tempo
- **THEN** o design registra o aparelho, o navegador e o tempo, e o tempo é de no máximo 2 segundos

#### Scenario: Medição por áudio
- **WHEN** a equipe grava uma frase fictícia de risco imediato e mede a partir da chegada da transcrição
- **THEN** o design registra o aparelho, o navegador e o tempo, e o tempo é de no máximo 2 segundos

### Requirement: Roteiro ponta a ponta na URL publicada
Antes do fechamento da S6, a equipe SHALL percorrer na URL publicada um roteiro escrito com todas as funções da PWA, em pelo menos um iPhone, um Android e um computador. O roteiro MUST registrar data, aparelho, navegador e o resultado de cada passo. Cada passo que falhar MUST gerar uma issue.

#### Scenario: Passo com falha
- **WHEN** um passo do roteiro não tem o resultado esperado
- **THEN** o roteiro registra a falha com o número da issue aberta

#### Scenario: Opções especiais de RA
- **WHEN** o roteiro chega à rede de atendimento
- **THEN** ele confere a lista e o aviso mostrados para cada opção especial da lista de RAs (como "Moro fora do DF" e "Prefiro não informar") e para uma RA sem serviço próprio (ex.: Água Quente)
