# Spec Delta

## MODIFIED Requirements

### Requirement: Perfil opcional e mínimo
O sistema SHALL oferecer um formulário de perfil com apenas: Região Administrativa, situação de moradia, renda total aproximada da casa, número de pessoas da casa, inscrição no CadÚnico, vínculo com o INSS, número de filhos, existência de medida protetiva, registro de boletim de ocorrência, deficiência da usuária ou de dependente, acompanhamento psicossocial na rede, idade e estado civil. O perfil MUST NOT pedir nome, CPF, documento, endereço ou CEP, e MUST ficar armazenado apenas no aparelho. As etapas de boletim de ocorrência, deficiência e acompanhamento psicossocial MUST NOT ser exigidas para abrir Benefícios e Onde buscar ajuda.

#### Scenario: Uso sem perfil
- **WHEN** a usuária nunca preenche o perfil
- **THEN** a conversa e a triagem continuam disponíveis, e Benefícios e Onde buscar ajuda pedem o formulário antes de abrir

#### Scenario: Perfil não sai do aparelho
- **WHEN** a usuária salva o perfil
- **THEN** os dados ficam só no armazenamento local do navegador, não são gravados no servidor e não são enviados ao LLM

#### Scenario: Perfil depois de fechar o aplicativo
- **WHEN** a usuária salva o perfil, fecha a PWA e a abre de novo sem ter acionado a saída rápida ou apagado os dados
- **THEN** o perfil continua disponível, e nenhuma conversa anterior aparece

#### Scenario: Prefiro não informar
- **WHEN** a usuária marca "prefiro não informar" em um campo
- **THEN** o formulário é aceito como preenchido, e nenhum valor é inventado para esse campo

#### Scenario: Perfil salvo antes das novas etapas
- **WHEN** o perfil salvo no aparelho não tem as etapas de boletim de ocorrência, deficiência e acompanhamento psicossocial
- **THEN** Benefícios e Onde buscar ajuda abrem sem pedir o formulário de novo, e essas etapas são tratadas como não informadas

#### Scenario: Novas etapas apagadas com o perfil
- **WHEN** a usuária toca em "Apagar dados" ou na saída rápida
- **THEN** as respostas de boletim de ocorrência, deficiência e acompanhamento psicossocial são apagadas junto com o resto do perfil
