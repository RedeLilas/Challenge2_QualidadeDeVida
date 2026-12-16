# Spec Delta

## ADDED Requirements

### Requirement: Fluxo do orquestrador documentado a partir do código
O fluxo do orquestrador SHALL ter um diagrama gerado a partir do próprio código e versionado no repositório, mostrando a ordem das etapas: risco, classificação (regra, LLM e reserva) e agentes. O diagrama versionado MUST corresponder ao fluxo em execução.

#### Scenario: Diagrama desatualizado
- **WHEN** o fluxo do orquestrador muda e o diagrama versionado não é gerado de novo
- **THEN** o teste que compara o diagrama gerado com o versionado falha

#### Scenario: Risco antes da classificação no diagrama
- **WHEN** o diagrama é gerado
- **THEN** a etapa de risco aparece antes de qualquer etapa que chame o LLM, com um caminho direto ao fim para o alerta sem "Continuar"

### Requirement: Mesmo roteamento depois de mudar a implementação do orquestrador
Uma mudança na implementação do orquestrador que não mude as regras de encaminhamento SHALL manter o contrato do `POST /orquestrar` e as decisões tomadas pela regra.

#### Scenario: Contrato mantido
- **WHEN** as respostas de exemplo versionadas do `POST /orquestrar` são validadas depois da mudança
- **THEN** todas continuam válidas, sem alteração nos exemplos

#### Scenario: Decisões da regra mantidas
- **WHEN** a medição de roteamento da S4 roda só com a regra, sem chamar o LLM
- **THEN** cada caso decidido pela regra tem o mesmo agente que na rodada anterior à mudança
