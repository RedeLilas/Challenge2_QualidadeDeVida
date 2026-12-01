# Spec Delta

## MODIFIED Requirements

### Requirement: Acessibilidade
A interface SHALL atender ao WCAG 2.1 nível AA nas telas principais (conversa, perfil, serviços). Além da auditoria automatizada, as telas principais MUST ser usáveis só pelo teclado e MUST ser lidas por leitor de tela (VoiceOver no iPhone e TalkBack no Android), incluindo o alerta de 190 e a saída rápida.

#### Scenario: Auditoria automatizada
- **WHEN** a auditoria de acessibilidade é executada nas telas principais
- **THEN** não há violações de nível A ou AA

#### Scenario: Navegação só pelo teclado
- **WHEN** a usuária navega pelas telas principais só com Tab, Shift+Tab, Enter e Esc
- **THEN** todo controle é alcançado em ordem lógica, com foco visível, e a saída rápida é alcançável em qualquer tela

#### Scenario: Alerta de 190 no leitor de tela
- **WHEN** o alerta de 190 aparece com o VoiceOver ou o TalkBack ligado
- **THEN** o leitor anuncia o alerta, e o botão "Ligar 190" tem nome acessível

### Requirement: Instalável
A aplicação SHALL ser instalável como PWA (manifest e service worker), com o nome e o ícone discretos definidos em `privacidade-seguranca`.

#### Scenario: Instalação no Android
- **WHEN** a usuária acessa a URL pelo Chrome no Android
- **THEN** o navegador oferece a opção de instalar o aplicativo

#### Scenario: Instalação no iPhone
- **WHEN** a usuária acessa a URL pelo Safari no iPhone e escolhe "Adicionar à Tela de Início"
- **THEN** o ícone e o nome exibidos na tela inicial são os discretos do manifest, e o aplicativo abre em tela cheia
