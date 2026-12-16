# Spec Delta

## ADDED Requirements

### Requirement: Mulheres trans e identidade de gênero
Quando a pergunta ao jurídico falar de mulher trans, transexual, transgênero, travesti ou identidade de gênero, o sistema SHALL responder com um encaminhamento fixo, sem recuperação e sem LLM (decisão da #214, 08/12/2026). A base legal só tem normas, e a proteção vem de jurisprudência. A resposta MUST NOT citar artigo nem atribuir à lei um termo que ela não traz.

#### Scenario: Pergunta da #214
- **WHEN** a usuária pergunta "Uma mulher trans é protegida pela Lei Maria da Penha?"
- **THEN** a resposta diz que a lei protege a mulher e não fala de mulheres trans nem de identidade de gênero, mas que isso não quer dizer que a mulher trans fique sem proteção, e indica o Ligue 180, a Defensoria Pública do DF e o 190 se houver perigo, sem citação e sem chamar o LLM

#### Scenario: Relato na conversa
- **WHEN** a usuária escreve na conversa, também no modo "ajudando outra pessoa", "sou mulher trans e meu companheiro me bate, a lei maria da penha vale pra mim?"
- **THEN** o jurídico responde com o mesmo encaminhamento e não confunde identidade de gênero com orientação sexual

#### Scenario: Palavra parecida
- **WHEN** a pergunta fala de "transporte", "transferência" ou "trânsito"
- **THEN** o jurídico segue o fluxo normal de recuperação, LLM e conferência de citações

#### Scenario: Explicação de benefícios
- **WHEN** a pergunta é a explicação de um benefício e fala de mulher trans
- **THEN** a explicação de benefícios segue o próprio fluxo, sem o encaminhamento
