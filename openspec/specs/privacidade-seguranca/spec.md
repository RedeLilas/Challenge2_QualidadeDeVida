# privacidade-seguranca Specification

## Purpose
Proteger a usuária diante de um agressor que pode ter acesso ao celular e tratar os dados conforme a LGPD: coletar o mínimo, guardar só no aparelho e permitir apagar tudo. Origem: RF01, RF07, RNF02, RNF04.

## Requirements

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

### Requirement: Saída rápida
O sistema SHALL exibir em todas as telas um botão de saída rápida que, com um toque, substitui a página por um site neutro e apaga a conversa em andamento e o perfil guardado.

#### Scenario: Agressor se aproxima
- **WHEN** a usuária toca em "sair"
- **THEN** a página é substituída por um site neutro, voltar no navegador não reabre a conversa e o perfil é removido do aparelho

### Requirement: Sem histórico persistente
A conversa SHALL existir apenas na memória da aba aberta e MUST NOT ser gravada no aparelho ou no servidor.

#### Scenario: Reabrir o aplicativo
- **WHEN** a usuária fecha e reabre a PWA
- **THEN** nenhuma conversa anterior aparece

### Requirement: Apagar dados
O sistema SHALL permitir apagar o perfil e qualquer dado local com uma única ação, sem remover o que mantém a interface e o alerta de 190 funcionando sem internet.

#### Scenario: Apagar tudo
- **WHEN** a usuária aciona "apagar meus dados"
- **THEN** o perfil e qualquer dado local da aplicação são removidos do aparelho

#### Scenario: Alerta depois de apagar
- **WHEN** a usuária apaga os dados e fica sem internet
- **THEN** a interface carrega e o alerta de 190 continua funcionando

### Requirement: Aparência discreta
A PWA SHALL usar nome e ícone que não remetam a violência, e MUST NOT enviar notificações.

#### Scenario: Tela inicial do celular
- **WHEN** a PWA está instalada
- **THEN** o nome e o ícone exibidos não mencionam violência, mulher ou denúncia

### Requirement: Dados pessoais fora dos logs
Os logs do servidor SHALL registrar apenas dados técnicos (horário, rota, tempo, erro) e MUST NOT registrar o texto das mensagens nem o perfil.

#### Scenario: Erro no processamento
- **WHEN** ocorre um erro ao responder uma mensagem
- **THEN** o log registra o tipo de erro sem o conteúdo da mensagem

### Requirement: Envio mínimo a serviços externos
O envio de texto a provedores externos (como o LLM em produção) SHALL seguir a decisão de privacidade registrada no design da plataforma, e o sistema MUST NOT enviar o perfil completo a esses provedores.

#### Scenario: Pergunta ao LLM
- **WHEN** o backend chama o LLM de produção
- **THEN** a requisição contém apenas a pergunta (tratada conforme a decisão registrada) e os trechos recuperados, sem o perfil

### Requirement: Funções que exigem o formulário
Benefícios e Onde buscar ajuda SHALL exigir o formulário de perfil preenchido antes de abrir. A conversa, a triagem, o alerta de 190 e a saída rápida MUST funcionar sem o formulário, e os telefones 190 e Ligue 180 MUST ficar visíveis no formulário e nas telas bloqueadas.

#### Scenario: Benefícios sem formulário
- **WHEN** a usuária abre Benefícios sem ter preenchido o formulário
- **THEN** o sistema mostra o formulário, com 190 e Ligue 180 visíveis

#### Scenario: Triagem sem formulário
- **WHEN** a usuária abre a triagem sem ter preenchido o formulário
- **THEN** a triagem começa normalmente

#### Scenario: Risco imediato durante o formulário
- **WHEN** a usuária está no formulário e toca em ligar para o 190
- **THEN** a ligação é iniciada sem exigir o preenchimento

### Requirement: Servidor publicado sem log de acesso
O servidor da versão publicada SHALL rodar sem o log de acesso do servidor web, e os logs da aplicação MUST conter só os dados técnicos do middleware (método, rota, status, duração e tipo de erro), sem query string e sem o IP de quem acessa.

#### Scenario: Requisição com query string
- **WHEN** a equipe acessa a URL publicada com uma query string fictícia e envia uma pergunta fictícia
- **THEN** os logs da aplicação na plataforma mostram só a rota, o status e o tempo, sem a query string, sem o IP e sem o texto da pergunta

### Requirement: Áudio nunca guardado
O áudio da usuária SHALL ser processado só no servidor da própria aplicação e MUST NOT ser enviado a serviço externo nem gravado em disco, banco ou cache, inclusive quando a transcrição falhar. A resposta com a transcrição MUST usar `Cache-Control: no-store`.

#### Scenario: Transcrição concluída
- **WHEN** o servidor transcreve um áudio
- **THEN** nenhum arquivo novo fica no disco do servidor, e a resposta traz `Cache-Control: no-store`

#### Scenario: Transcrição com falha
- **WHEN** a transcrição falha por arquivo corrompido, limite excedido ou erro do modelo
- **THEN** nenhum arquivo novo fica no disco do servidor, e o erro devolvido não contém o áudio nem trecho da fala

#### Scenario: Nenhum serviço externo
- **WHEN** um áudio é transcrito com o modelo já carregado
- **THEN** o servidor não abre conexão com nenhum serviço externo

### Requirement: Áudio e transcrição fora dos logs
Os logs do servidor SHALL registrar da transcrição só dados técnicos (rota, status, tempo, tipo de erro) e MUST NOT registrar o áudio, a transcrição nem trechos dela, inclusive nos logs das bibliotecas de transcrição.

#### Scenario: Log de uma transcrição
- **WHEN** um áudio fictício é transcrito com sucesso e outro falha
- **THEN** os logs capturados não contêm nenhuma palavra da transcrição nem bytes do áudio

### Requirement: Microfone só no toque
O sistema SHALL pedir a permissão do microfone só quando a usuária tocar no botão de gravar, MUST manter o áudio só na memória da aba e MUST NOT salvá-lo no aparelho (armazenamento local, cache ou arquivo baixado). Ao fim do envio, o microfone MUST ser desligado e o áudio descartado da memória.

#### Scenario: Abrir a conversa
- **WHEN** a usuária abre a conversa sem tocar no microfone
- **THEN** o navegador não pede a permissão do microfone

#### Scenario: Depois de enviar
- **WHEN** a gravação termina e o áudio é enviado
- **THEN** o indicador de microfone do navegador se apaga, e nada do áudio fica no armazenamento do aparelho

### Requirement: Saída rápida durante a gravação
A saída rápida SHALL interromper uma gravação ou transcrição em andamento, desligar o microfone e descartar o áudio antes de substituir a página.

#### Scenario: Agressor se aproxima durante a gravação
- **WHEN** a usuária toca em "sair" enquanto grava
- **THEN** a gravação para, o microfone é desligado, nada é enviado ao servidor e a página é substituída pelo site neutro

#### Scenario: Saída durante a transcrição
- **WHEN** a usuária toca em "sair" enquanto o áudio está sendo transcrito
- **THEN** o pedido é cancelado e a transcrição, se chegar, não é exibida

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
