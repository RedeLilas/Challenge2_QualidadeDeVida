# Design

## Context

Os cartões da tela "Onde buscar ajuda" são montados em `renderizarLocais` (`web/app.js`), com `innerHTML` a partir de `servicosRedeDF`. Esses dados vêm de `dados/rede_protecao_df.csv`: 67 serviços, com nome, tipo, RA, endereço, CEP (em parte deles), telefone, horário, fonte e data. A base não tem coordenadas. Alguns endereços são imprecisos (ex.: "DF 150 Km 12", "corredor D" do HRL), e alguns não dizem "DF" (ex.: "Quadra 03, Área Especial 07, S/N Paranoá").

O app já manda `Referrer-Policy: no-referrer` (`app/main.py`) e tem `<meta name="referrer" content="no-referrer">` (`web/index.html`). O service worker (`web/sw.js`) só trata pedidos da mesma origem, então um link para o Google não passa por ele. A tela não faz hoje nenhuma requisição a terceiros.

A tela de rede é testada no QuickJS com um DOM mínimo (`tests/test_pwa.py`, `abrirComPerfil`), e o layout no Chromium com a marca `navegador` (`tests/test_layout_celular.py`).

Motivação e riscos para a usuária: ver `proposal.md`. Requisito e cenários: `specs/rede-atendimento/spec.md`.

## Goals / Non-Goals

**Goals:**
- Os dois botões em todos os cartões, com o mesmo texto no modo "estou ajudando outra pessoa".
- Testes automáticos para o link, o aviso, a ausência de nome na busca e a cópia; conferência manual no iPhone e no Android.
- Entrar antes da segunda rodada do SUS (quinta, 10/12).

**Non-Goals:**
- Mudar a saída rápida ou o "Apagar dados" (por exemplo, para limpar a área de transferência).
- Mexer nos serviços que a conversa mostra.
- Corrigir ou geocodificar os endereços da base.

## Decisions

### 1. Link de busca do Google Maps

`https://www.google.com/maps/search/?api=1&query=<busca>`, com a busca passada por `encodeURIComponent`. É a URL documentada do Google Maps para abrir uma busca sem chave de API. No Android, ela abre o app do Maps. No iPhone, abre o app do Google Maps se estiver instalado, ou o Maps na web.

Alternativas:
- **`geo:`:** só funciona no Android.
- **Apple Maps (`maps.apple.com`):** só é natural no iPhone. Escolher pelo navegador (user agent) é frágil e dobra os casos de teste.
- **OpenStreetMap:** a maioria dos celulares não tem um app que abra o link.
- **Mapa embutido na tela:** precisa de chave de API e faz requisições ao abrir a tela. Os tiles do mapa diriam a terceiros quais unidades a usuária viu, sem ela tocar em nada.

### 2. Busca só pelo endereço

A busca é `endereço`, mais `CEP` quando houver, mais `, DF` quando o endereço não terminar com o estado. O nome e o tipo da unidade ficam de fora.

O endereço termina com o estado quando acaba em "DF", depois de espaço, vírgula, barra ou hífen ("Brasília - DF", "Águas Claras/DF"), ou quando diz "Distrito Federal". Um "DF" no meio do endereço não conta: em "DF 150 Km 12 … Sobradinho" (CRAS Fercal) é a rodovia, e em "IGES-DF" (CEPAV Flor do Cerrado) é a instituição. Sem o `, DF`, o Maps poderia procurar Sobradinho na Bahia ou no Rio Grande do Sul (revisão do #238).

O nome tornaria a busca mais precisa, mas ficaria nas buscas recentes do Maps ("Delegacia Especial de Atendimento à Mulher"). Sem ele, quem olhar o histórico vê um endereço. O pino no mapa ainda pode mostrar o nome do lugar: o aviso diz isso de forma geral ("pode ficar no histórico"), e o "Copiar endereço" é a saída para quem não quer usar o Maps.

Os endereços da base mencionam no máximo um "Fórum" ou um hospital, que não dizem o tipo de serviço. O teste da tarefa 1.1 percorre os 67 serviços e confere que nenhuma busca contém o nome da unidade nem os tipos "DEAM", "CEAM", "CRAS", "CEPAV", "Juizado", "Defensoria", "Delegacia", "Violência" ou "Mulher".

### 3. Aviso em cada cartão

Uma linha curta abaixo dos botões, em cada cartão: "O mapa abre fora deste app, e a busca pode ficar no histórico do Maps." O link "Ver no mapa" aponta para essa linha com `aria-describedby`, para o leitor de tela ler o aviso junto do link.

Alternativas:
- **Aviso só no topo da tela:** quem rola até o vigésimo cartão não vê o aviso.
- **Confirmação antes de abrir:** mais um toque em todo uso e mais um diálogo para o leitor de tela. O aviso visível antes do toque cumpre o mesmo papel.

### 4. Link fora do app

`<a href="…" target="_blank" rel="noopener noreferrer">`. A tela do app fica aberta, e a usuária volta para ela ao fechar o Maps. O `noreferrer` repete, no link, o `no-referrer` que a página já tem.

### 5. Copiar endereço

O botão chama `navigator.clipboard.writeText` com exatamente o texto da busca, com o `, DF` quando ele for acrescentado, como pede a spec. Uma função só monta o texto para os dois botões. O `, DF` não revela nada e ajuda quem cola o endereço em outro app de mapa (revisões do #237 e do #238). O texto vem dos dados do serviço, não do DOM. Os cartões continuam montados por `innerHTML`, e um só ouvinte no contêiner da lista trata os botões pelo índice do serviço (`data-copiar`).

Uma linha com `aria-live="polite"` no cartão diz "Endereço copiado" quando a cópia dá certo. Se a API não existir ou a promessa falhar, a linha diz "Não foi possível copiar. Selecione o endereço acima." O `document.execCommand("copy")` não entra como plano B: está obsoleto e exigiria criar e selecionar um campo escondido.

### 6. Saída rápida sem limpar a área de transferência

A saída rápida não passa a apagar a área de transferência. `writeText` é assíncrono e pode pedir permissão em alguns navegadores. A saída rápida precisa trocar a página na hora, e ela está na lista "Nunca cortar". Além disso, apagar a área de transferência não apagaria o histórico do teclado. O risco vai para as limitações do relatório.

### 7. Testes

- **QuickJS (`tests/test_pwa.py`, suíte padrão):** para os 67 cartões, confere o `href`, o `rel`, o `target`, a ausência do nome e dos tipos na busca, o `, DF`, o aviso e o `aria-describedby`.
- **Chromium (`navegador`):**
  - nenhuma requisição a outro domínio ao abrir a tela;
  - a cópia dá certo com a permissão de área de transferência concedida;
  - a mensagem de falha aparece com `navigator.clipboard` removido;
  - o cartão não passa da largura da tela em 375 px.
- **Manual:** no iPhone e no Android, na URL publicada, conferir que "Ver no mapa" abre o Maps e que "Copiar endereço" cola o texto certo. Abrir 10 endereços, entre eles os imprecisos, e registrar aqui quantos caíram no lugar certo.

## Risks / Trade-offs

- [A busca fica no histórico do Maps e da conta Google, fora do alcance da saída rápida] → Busca sem o nome da unidade, aviso visível antes do toque e "Copiar endereço" como alternativa. O risco vai para as limitações do relatório final.
- [O teclado guarda o endereço copiado (ex.: histórico da área de transferência do Gboard)] → O texto copiado não tem o nome da unidade. O risco vai para as limitações. A saída rápida não muda (decisão 6).
- [Um endereço impreciso leva o Maps ao lugar errado] → O cartão já diz "Confirme por telefone antes de ir". A conferência manual registra quantos dos 10 endereços caíram no lugar certo. Corrigir a base fica fora desta mudança.
- [Sem internet, "Ver no mapa" não abre] → "Copiar endereço" funciona offline, e o resto da tela não muda.
- [A mudança entra depois da primeira rodada do SUS] → As duas rodadas usam a mesma tela, exceto os botões. O relatório diz em qual rodada os botões já existiam.

## Conferência no celular (10/12, tarefa 2.2, #236)

Feita na URL publicada, depois da versão final (#230), em dois aparelhos:

- iPhone 11, iOS 27.2.1, Safari;
- Moto G75, Android 16, Chrome.

Nos dois aparelhos, "Ver no mapa" abriu o Maps, e "Copiar endereço" colou o texto certo.

**7 dos 11 endereços caíram no lugar certo.** A tarefa pedia 10. O CEPAV Girassol, que a tarefa exigia, ficou de fora da primeira lista e foi conferido depois, nos mesmos aparelhos.

| Serviço | Resultado |
| :--- | :--- |
| CRAS Taguatinga | Lugar certo |
| CEPAV Azaleia | Lugar certo |
| DEAM I | Lugar certo |
| CRAS Samambaia Expansão | Lugar certo |
| CRAS Samambaia Sul | Lugar certo |
| CEPAV Girassol | Lugar certo: o pino fica no Hospital da Região Leste (HRL), onde o CEPAV funciona. O texto copiado também está certo |
| CEAM 102 Sul | Lugar certo: o pino fica na Estação do Metrô 102 Sul, onde o CEAM funciona. O Maps mostra a estação, não o CEAM, porque a busca não leva o nome da unidade (decisão 2) |
| CRAS Paranoá | Sem pino: o Maps só aproxima o mapa do Paranoá |
| CRAS Fercal | Sem pino: o Maps só aproxima o mapa da região |
| CRAS Guará | Sem pino: o Maps só aproxima o mapa do Guará |
| CRAS Estrutural | Lugar errado: o Maps aproxima o mapa do Gama, outra RA. O endereço ("Quadra 05 A/E 02 – Setor Oeste – Estrutural") tem "Setor Oeste", que também é nome de setor do Gama |

Os endereços que falharam são os mesmos que a SEDES publica, então o problema está nos dados da fonte, e não na montagem da busca. A equipe decidiu tratar as quatro falhas como limitação e não corrigir a base nesta mudança (Non-Goals). O CRAS Estrutural é o caso mais grave, porque leva a usuária a outra RA sem nenhum sinal de erro. O cartão já diz "Confirme por telefone antes de ir", e o "Copiar endereço" continua funcionando.

## Migration Plan

Não há migração de dados. Um PR para a `develop` com a nova `VERSAO` do `web/sw.js` e publicação no Azure junto com a versão final (tarefa 4.4 da `s7-validacao-final`). Para reverter: `git revert` e nova publicação.

## Open Questions

- Texto exato do aviso: o design propõe uma frase. A equipe pode ajustar a redação depois da segunda rodada do SUS, sem mudar a spec, desde que o aviso continue dizendo que o mapa abre fora do app e que a busca pode ficar no histórico.
