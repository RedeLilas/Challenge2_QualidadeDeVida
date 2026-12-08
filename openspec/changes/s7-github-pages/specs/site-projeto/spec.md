# Spec Delta

## Purpose

Apresentar o projeto Rede Lilás numa URL pública e estática, que reúne a explicação da solução, a arquitetura, a demonstração, as métricas e os documentos, com link para o app publicado, sem coletar dados de quem visita.

## ADDED Requirements

### Requirement: Conteúdo mínimo do site
O site SHALL ter as seções: o que é o projeto e para quem, como funciona, arquitetura, demonstração, métricas, documentos e links para o app publicado e para o repositório. A tabela de métricas MUST mostrar, para cada métrica, a meta, o valor medido e a data da medição, ou "não medido".

#### Scenario: Página inicial
- **WHEN** alguém abre a URL do site
- **THEN** a página mostra todas as seções, e o link do app leva à URL publicada no Azure

#### Scenario: Métrica sem medição
- **WHEN** uma métrica do ROADMAP ainda não tem valor medido
- **THEN** a tabela do site mostra "não medido" para ela, e não um valor estimado

### Requirement: Publicação automática do site
O site SHALL ser publicado no GitHub Pages por um workflow a cada push na `develop` que altere o site, os documentos ou o workflow, e por disparo manual. Uma falha na publicação do site MUST NOT afetar o app publicado nem os testes do app.

#### Scenario: Push com mudança no site
- **WHEN** um commit que altera o site entra na `develop`
- **THEN** o workflow monta o site e publica a nova versão no GitHub Pages

#### Scenario: Falha na montagem
- **WHEN** a montagem do site falha
- **THEN** a versão anterior do site continua no ar, e o app no Azure não muda

### Requirement: Sem recursos de terceiros nem rastreamento
O site MUST NOT carregar scripts, folhas de estilo, fontes, imagens, vídeos ou iframes de outro domínio, e MUST NOT usar cookies, analytics ou formulários. Links que a pessoa escolhe seguir (app, repositório, órgãos públicos) são permitidos.

#### Scenario: Recurso externo no HTML
- **WHEN** um arquivo do site montado carrega um recurso de `http://` ou `https://` de outro domínio
- **THEN** o teste do site falha e aponta o arquivo e o recurso

#### Scenario: Visita ao site
- **WHEN** a página é aberta num navegador
- **THEN** nenhum cookie é criado, e todas as requisições vão só ao domínio do site

### Requirement: Aviso de segurança no site
Toda página do site SHALL mostrar no topo o 190 e o Ligue 180, o aviso de que é um projeto acadêmico que não substitui o atendimento, e um botão de saída rápida que troca a página por um site neutro sem deixá-la no histórico de voltar.

#### Scenario: Página aberta
- **WHEN** qualquer página do site é aberta
- **THEN** o 190, o Ligue 180, o aviso acadêmico e o botão de saída rápida aparecem antes do conteúdo

#### Scenario: Saída rápida
- **WHEN** a pessoa aciona a saída rápida
- **THEN** o navegador vai para o site neutro, e o botão de voltar não leva de volta ao site do projeto

### Requirement: Links internos válidos
Todo link e recurso relativo do site montado SHALL apontar para um arquivo que existe no site montado.

#### Scenario: Arquivo de documentação movido
- **WHEN** um arquivo de `docs/` usado pelo site é movido ou renomeado
- **THEN** a montagem ou o teste do site falha e aponta o link quebrado

### Requirement: Acessibilidade do site
As páginas do site SHALL atender ao WCAG 2.1 nível AA. O vídeo da demonstração MUST ter um texto alternativo que descreva os passos mostrados.

#### Scenario: Auditoria automatizada
- **WHEN** a auditoria de acessibilidade roda nas páginas do site montado
- **THEN** não há violações de nível A ou AA

#### Scenario: Vídeo da demonstração
- **WHEN** a seção de demonstração é lida por um leitor de tela
- **THEN** há uma descrição em texto dos passos do vídeo

### Requirement: Somente material fictício no site
O site MUST conter só casos, capturas, áudios e vídeos fictícios, e MUST NOT conter relatos reais, dados pessoais de vítimas ou dados de quem participou do teste de usabilidade.

#### Scenario: Captura de tela nova
- **WHEN** uma captura ou vídeo é adicionado ao site
- **THEN** o texto mostrado vem dos casos fictícios versionados, e a revisão do PR confere isso
