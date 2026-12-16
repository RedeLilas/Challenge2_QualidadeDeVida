# Tasks

## 1. Botões nos cartões (terça, 08/12, ou quinta, 10/12, antes da segunda rodada do SUS)

- [x] 1.1 Em `renderizarLocais` (`web/app.js`), acrescentar a cada cartão o link "Ver no mapa" (decisões 1, 2 e 4) e o aviso com `aria-describedby` (decisão 3). Estilizar em `web/styles.css` e subir a `VERSAO` do `web/sw.js`. Verificação: um teste em `tests/test_pwa.py` percorre os 67 cartões e confere o `href`, `target="_blank"`, `rel="noopener noreferrer"`, o `, DF` no CRAS Paranoá e no CRAS Fercal (onde "DF 150" é a rodovia), a ausência do nome e dos tipos da decisão 2 na busca, o aviso e o `aria-describedby`.
- [x] 1.2 Acrescentar o botão "Copiar endereço", com um só ouvinte no contêiner da lista e a linha `aria-live` de sucesso ou falha (decisão 5). Verificação: um teste em `tests/test_pwa.py`, com `navigator.clipboard` simulado no QuickJS, confere que o texto copiado é igual ao da busca: o da DEAM I tem o endereço e o CEP e não tem "DEAM", e o do CRAS Paranoá termina com ", DF". O mesmo teste confere que, com a promessa rejeitada, o cartão diz que não foi possível copiar e não diz "Endereço copiado".

## 2. Navegador e celular

- [x] 2.1 Criar um teste com a marca `navegador` para a tela "Onde buscar ajuda" no Chromium, em 375 px: nenhuma requisição a outro domínio ao abrir a tela, a cópia com a permissão concedida, a mensagem de falha com `navigator.clipboard` removido e nenhum cartão mais largo que a tela. Verificação: `uv run pytest -m navegador -k mapa` passa, e a suíte padrão (`uv run pytest`) e a de risco/190 continuam passando.
- [x] 2.2 Depois da publicação no Azure (tarefa 4.4 da `s7-validacao-final`), conferir no iPhone e no Android que "Ver no mapa" abre o Maps e que "Copiar endereço" cola o texto certo. Abrir 10 endereços, entre eles o CRAS Fercal, o CEPAV Girassol e o CRAS Paranoá. Verificação: o design registra a data, os aparelhos, os navegadores e quantos dos 10 endereços caíram no lugar certo.

## 3. Registro

- [x] 3.1 Registrar no `ROADMAP.md` o status da mudança e passar para a tarefa 6.2 da `s7-validacao-final` as limitações do relatório final: o histórico do Maps, a área de transferência e em qual rodada do SUS os botões já existiam. O relatório ainda não existe, e a 6.2 é quem o escreve. Verificação: `openspec validate s7-rede-mapa` passa, o ROADMAP tem o status da mudança, e a verificação da 6.2 cita os dois riscos e a rodada do SUS.
