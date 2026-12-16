# Proposal

## Why

Na tela "Onde buscar ajuda", cada cartão mostra o endereço da unidade só como texto. Para chegar lá, a usuária precisa selecionar o endereço, copiar e colar num app de mapa. No celular, esse passo é difícil, e alguns endereços do DF (quadras, áreas especiais, rodovias) não são fáceis de digitar. A primeira rodada do SUS acontece na terça (08/12). Se esta mudança entrar antes da segunda rodada (quinta, 10/12), a segunda rodada já mede o recurso.

O cuidado está na segurança da usuária, não no código. Uma busca no Google Maps fica no histórico do Maps e da conta Google, fora do alcance da saída rápida e do "Apagar dados". Por isso, a mudança traz dois caminhos: abrir no mapa com aviso, e copiar o endereço, que não deixa rastro no Maps.

Métrica do ROADMAP afetada: **Usabilidade (SUS com colegas, meta ≥ 70)**. A mudança não mexe no alerta de 190, na saída rápida, na conversa nem nas outras métricas.

## What Changes

- **Botão "Ver no mapa"** em cada cartão da tela "Onde buscar ajuda". Ele abre o Google Maps por uma URL de busca, sem chave de API. A busca leva só o endereço da unidade, sem o nome (ex.: sem "DEAM" ou "Casa da Mulher"), para que a lista de buscas recentes do Maps não diga que tipo de serviço foi procurado.
- **Aviso curto junto do botão:** o Maps abre fora deste app, e a busca pode ficar no histórico do Maps.
- **Botão "Copiar endereço"** em cada cartão. Ele copia só o endereço, sem o nome da unidade, e confirma na tela que copiou. Se o navegador não deixar copiar, a tela diz isso e não finge que copiou.
- **Sem requisição nova:** a tela não carrega mapa, tile nem script de terceiros. O Google só recebe algo quando a usuária toca em "Ver no mapa".
- Nova versão do cache do app (`web/sw.js`).

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities

- `rede-atendimento`: novo requisito "Endereço no mapa e cópia do endereço", com a busca só pelo endereço, o aviso sobre o histórico do Maps, a cópia sem o nome da unidade e nenhuma requisição a terceiros antes do toque.

## Impact

- **Arquivos alterados:** `web/app.js` (cartões de `renderizarLocais`), `web/styles.css` (botões e aviso do cartão), `web/sw.js` (versão do cache), `tests/test_pwa.py` (link, aviso e cópia), `ROADMAP.md`.
- **API e servidor:** nada muda. Nenhuma rota nova.
- **Dependências:** nenhuma.
- **Privacidade (LGPD):** nenhum dado da usuária sai do aparelho. A URL do Maps leva só o endereço público da unidade, que já está na tela. O app já usa `Referrer-Policy: no-referrer` (`app/main.py` e `<meta name="referrer">`), então o Google não recebe a URL do app. A conta Google da usuária, se houver, pode guardar a busca: isso está no aviso e no design.
- **Segurança da usuária:** quem tem acesso ao celular pode ver no Maps um endereço buscado, ou ver o endereço na área de transferência (alguns teclados guardam o histórico do que foi copiado). A busca sem o nome da unidade reduz o que essa pessoa entende, mas o pino no mapa ainda mostra o lugar. O aviso diz isso antes do toque, e o "Copiar endereço" dá uma saída sem o Maps. O alerta de 190, a saída rápida e a ausência de histórico do app não mudam.
- **Fora desta mudança:** mapa embutido na tela; rota, distância ou tempo de deslocamento; Apple Maps, Waze ou `geo:`; os serviços que aparecem na conversa (só a tela "Onde buscar ajuda" muda); corrigir os endereços imprecisos da base (ex.: "DF 150 Km 12", "corredor D"). **Ordem de corte:** se faltar tempo, entra só o "Copiar endereço", que não tem o risco do histórico do Maps. Se nem ele couber, a mudança vai para os trabalhos futuros do relatório.
