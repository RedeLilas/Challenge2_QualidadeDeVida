# Rede Lilás

Apoio a mulheres em situação ou risco de violência doméstica no Distrito Federal: reconhecer violações de direitos, avaliar o risco e encontrar benefícios e serviços de acolhimento. Definições em `docs/`, plano semanal em `ROADMAP.md` e mudanças em `openspec/changes/`.

## Preparar o ambiente

Requisitos: Python 3.12+ e [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

Na primeira execução, o modelo de embeddings `intfloat/multilingual-e5-base` (cerca de 1,1 GB) é baixado do Hugging Face para o cache local. Os embeddings rodam no próprio processo, sem serviço externo.

O GitHub Actions roda a mesma suíte (`uv run pytest`, com Python 3.12) em todo PR para a `develop` ou a `main` (`.github/workflows/testes.yml`). PR em rascunho não roda.

## Rodar o servidor

O LLM é configurado por `LLM_BASE_URL`, `LLM_MODEL` e `LLM_API_KEY`. Nos testes locais usamos o [Ollama](https://ollama.com):

```bash
cp .env.example .env                 # .env não é versionado
ollama pull qwen2.5:7b-instruct
uv run --env-file .env uvicorn app.main:app --reload --no-access-log
curl localhost:8000/saude            # {"status":"ok"}
```

Sempre use `--no-access-log`: o access log do uvicorn grava a query string e o IP de quem acessa. O log da aplicação (`app/logs.py`) registra só método, rota, status, duração e tipo de erro.

Para conferir o LLM sem subir o servidor (só com perguntas fictícias):

```bash
uv run --env-file .env python -m app.llm "O que é violência patrimonial?"
```

`LLM_TIMEOUT` (opcional, padrão 30) é quantos segundos o servidor espera o LLM antes de responder que não consegue agora, sem tentar de novo. Se mudar, ajuste `TEMPO_LIMITE_MS` em `web/app.js` para um pouco acima desse valor: a tela precisa esperar mais que o servidor.

`LLM_THINKING` (opcional) liga ou desliga o raciocínio do modelo: com `disabled` ou `enabled`, a chamada envia esse parâmetro do DeepSeek; sem a variável, nada é enviado, como o Ollama espera.

Para usar o DeepSeek, troque as variáveis no `.env` (veja o bloco comentado em `.env.example`): modelo `deepseek-flash` com `LLM_THINKING=disabled`. Nenhum código muda. A chave fica só no `.env` de cada máquina e nunca é versionada. Pela decisão de LGPD (opção (c), em `openspec/changes/archive/2026-11-24-s2-plataforma-base/design.md`), só casos fictícios vão ao DeepSeek.

## Rodar com Docker

O `Dockerfile` monta a aplicação num único container, o mesmo usado no deploy. A imagem já traz o Whisper, o modelo de embeddings e os vetores do índice, e o container sobe com `HF_HUB_OFFLINE=1`, sem baixar modelos. A imagem tem cerca de 3,6 GB, e o primeiro build leva alguns minutos.

```bash
docker build -t rede-lilas .
docker run --rm -p 8000:8000 --env-file .env rede-lilas
curl localhost:8000/saude            # {"status":"ok"}
```

- A chave do LLM entra só em execução (`--env-file .env` ou variável secreta da plataforma), nunca na imagem. O `.dockerignore` deixa `.env` e `.env.*` fora do build.
- `PORT` (padrão 8000) troca a porta, por exemplo `-e PORT=7860` no Hugging Face Spaces.
- Para usar outro modelo do Whisper, passe o mesmo valor no build: `docker build --build-arg WHISPER_MODELO=base -t rede-lilas .`.
- Antivírus que inspecionam HTTPS, como o Kaspersky, podem fazer o build falhar de vez em quando com `CERTIFICATE_VERIFY_FAILED` ao baixar os modelos. Rodar o build de novo costuma resolver; as camadas já prontas ficam em cache.

## Publicar no Azure

A plataforma é o Azure App Service Linux, plano B3, na região brazilsouth, pago pelo crédito do Azure for Students do Túlio (decisão e medições em `openspec/changes/archive/2026-11-27-s5-deploy/design.md`). Só quem tem acesso a essa assinatura consegue rodar os comandos abaixo.

**Situação em 09/12:** o site está no ar em https://rede-lilas.azurewebsites.net, com a imagem `ee92580` (publicada em 07/12). No mesmo plano está o Grafana do monitoramento, em https://rede-lilas-grafana.azurewebsites.net, com login. O teste de saúde, os alertas e o orçamento também estão ativos (veja [Monitoramento](#monitoramento)). O site foi recriado em 30/11 para as medições da S6 e a apresentação. Ele ficou apagado de 27/11 a 30/11 para poupar crédito. A ideia é apagar de novo depois da S7 (11/12), conforme a seção [Apagar o site](#apagar-o-site-para-não-gastar-crédito). Enquanto o plano existir, o B3 custa ~US$ 1,60 por dia, e o registro de imagens `redelilas.azurecr.io` (Basic) custa ~US$ 5 por mês.

**Regras que valem sempre:**

- Uma mudança de configuração por vez. Depois de cada uma, espere "Site started" no log da plataforma (`LogFiles/..._docker.log`, pela API do Kudu) antes da próxima. Em 25/11, duas mudanças seguidas derrubaram o site por ~5 minutos.
- A chave do DeepSeek vem do `.env` local e entra só como configuração do site. Nunca na imagem, no repositório ou num comando salvo.
- Não ligar os logs HTTP, os logs da aplicação nem o Application Insights.
- A assinatura de estudante bloqueia o build na nuvem (`az acr build`): a imagem é montada no Docker local e enviada ao registro.
- No Git Bash do Windows, rode `export MSYS_NO_PATHCONV=1` antes dos comandos que recebem IDs `/subscriptions/...`. No `curl` do Windows com o Kaspersky, use `--ssl-no-revoke`.

### Recriar o site

São ~10 a 15 minutos. Use a tag do commit da `develop` como versão da imagem.

```bash
TAG=$(git rev-parse --short HEAD)

# 1. Imagem: build local e envio ao registro (~2 min cada)
docker build -t redelilas.azurecr.io/rede-lilas:$TAG .
az acr login --name redelilas
docker push redelilas.azurecr.io/rede-lilas:$TAG

# 2. Plano B3 (4 núcleos, 7 GB)
az appservice plan create -g rede-lilas -n rede-lilas-plano --is-linux --sku B3 -l brazilsouth

# 3. Site com a imagem
az webapp create -g rede-lilas -p rede-lilas-plano -n rede-lilas \
  --container-image-name redelilas.azurecr.io/rede-lilas:$TAG

# 4. O site puxa a imagem com identidade gerenciada, sem senha do registro
PRINCIPAL=$(az webapp identity assign -g rede-lilas -n rede-lilas --query principalId -o tsv)
ACR=$(az acr show -n redelilas --query id -o tsv)
az role assignment create --assignee "$PRINCIPAL" --role AcrPull --scope "$ACR"
az webapp config set -g rede-lilas -n rede-lilas --generic-configurations '{"acrUseManagedIdentityCreds": true}'

# 5. Configurações (a chave vem do .env e não aparece no terminal)
LLM_API_KEY=$(grep '^LLM_API_KEY=' .env | cut -d= -f2-)
az webapp config appsettings set -g rede-lilas -n rede-lilas -o none --settings \
  WEBSITES_PORT=8000 WEBSITES_ENABLE_APP_SERVICE_STORAGE=false \
  LLM_BASE_URL=https://api.deepseek.com LLM_MODEL=deepseek-flash LLM_THINKING=disabled \
  LLM_API_KEY="$LLM_API_KEY"

# 6. Sempre ligado, só HTTPS, sem FTP
az webapp config set -g rede-lilas -n rede-lilas --always-on true --ftps-state Disabled \
  --http20-enabled true --min-tls-version 1.2
az webapp update -g rede-lilas -n rede-lilas --https-only true
```

Se o nome `rede-lilas` tiver sido tomado por outra pessoa enquanto o site estava apagado, use outro nome e avise a equipe, porque a URL muda.

O container só tenta subir na primeira requisição ao site. Se o `..._docker.log` ainda não existir depois de um passo, abra `/saude` uma vez.

**Conferir:** `/saude` responde, a página abre no celular, a transcrição do caso A1 (`tests/audios/a1.webm`) volta certa e uma pergunta jurídica fictícia volta com o art. 7º citado. Depois de cada publicação, a primeira transcrição leva ~25 s; as seguintes, ~8 s.

### Publicar uma nova versão

Com o site no ar: monte e envie a imagem como no passo 1 e troque a imagem do site.

```bash
az webapp config container set -g rede-lilas -n rede-lilas \
  --container-image-name redelilas.azurecr.io/rede-lilas:$TAG
```

O container antigo continua respondendo até o novo passar no teste de saúde, então o site não sai do ar. Os navegadores recebem a interface nova quando a versão do cache em `web/sw.js` muda.

**Pelo GitHub Actions, com aprovação** (`.github/workflows/publicar.yml`, decisão 10 da `s7-validacao-final`). Em Actions, abra "Publicar no Azure" e clique em "Run workflow" na `develop`.
- Sem a entrada `tag`, o workflow monta a imagem do commit no runner e a envia ao registro. Com a `tag` de uma imagem que já está no registro, ele só republica essa versão. É assim que se volta para uma versão anterior.
- Depois, o workflow espera a aprovação no environment `producao`. Sem aprovação, o site não muda.
- Com a aprovação, ele troca a imagem, espera o container novo no log da plataforma (`scripts/esperar_publicacao.py`) e roda o teste de fumaça (`scripts/fumaca.py`).
- Se o teste de fumaça falhar, a imagem nova já está no ar: rode o workflow de novo com a `tag` anterior.

O teste de fumaça também roda à mão: `uv run python -m scripts.fumaca --url https://rede-lilas.azurewebsites.net`.

Configuração feita uma vez só: login por OIDC, sem senha guardada no GitHub. O aplicativo do Entra ID confia só nos tokens da `develop` e do environment `producao`, e só pode enviar imagens ao registro e mexer no site.

```bash
REPO=RedeLilas/Challenge2_QualidadeDeVida
# O GitHub manda no sujeito do token os números da organização e do repositório, além dos nomes.
SUJEITO="repo:RedeLilas@$(gh api orgs/RedeLilas --jq .id)/Challenge2_QualidadeDeVida@$(gh api repos/$REPO --jq .id)"
APP=$(az ad app create --display-name rede-lilas-github --query appId -o tsv)
az ad sp create --id "$APP" -o none
for nome_sujeito in "develop:ref:refs/heads/develop" "producao:environment:producao"; do
  az ad app federated-credential create --id "$APP" -o none --parameters "{\"name\": \"${nome_sujeito%%:*}\",
    \"issuer\": \"https://token.actions.githubusercontent.com\", \"subject\": \"$SUJEITO:${nome_sujeito#*:}\",
    \"audiences\": [\"api://AzureADTokenExchange\"]}"
done
ACR=$(az acr show -n redelilas --query id -o tsv); SITE=$(az webapp show -g rede-lilas -n rede-lilas --query id -o tsv)
az role assignment create --assignee "$APP" --role AcrPush --scope "$ACR" -o none
az role assignment create --assignee "$APP" --role Reader --scope "$ACR" -o none   # o `az acr` lê o registro pelo ARM
az role assignment create --assignee "$APP" --role "Website Contributor" --scope "$SITE" -o none
gh variable set AZURE_CLIENT_ID -R "$REPO" -b "$APP"
gh variable set AZURE_TENANT_ID -R "$REPO" -b "$(az account show --query tenantId -o tsv)"
gh variable set AZURE_SUBSCRIPTION_ID -R "$REPO" -b "$(az account show --query id -o tsv)"
```

O environment `producao` é criado em Settings > Environments, com quem aprova em "Required reviewers" e só a `develop` em "Deployment branches".

### Apagar o site para não gastar crédito

O B3 custa ~US$ 1,60 por dia, com o site ligado ou parado. A cobrança só para quando o plano é apagado (ou rebaixado para o F1, que não roda a aplicação).

```bash
az webapp delete -g rede-lilas -n rede-lilas   # apaga também o plano, se for o último site nele
```

A atribuição AcrPull da identidade apagada fica sobrando no registro; remova-a com `az role assignment list --scope "$ACR"` e `az role assignment delete --ids <id>`. O registro e as imagens continuam.

Se o Grafana do monitoramento estiver no mesmo plano, apagar só o `rede-lilas` não apaga o plano, e a cobrança continua. Apague o Grafana antes e limpe os alertas e as atribuições, como no passo 10 de [`monitoramento/README.md`](monitoramento/README.md#10-apagar-depois-da-s7).

### Monitoramento

Os alertas por e-mail, o teste de saúde em `/saude`, o orçamento e o Grafana no mesmo plano são criados pelo roteiro de [`monitoramento/README.md`](monitoramento/README.md), uma mudança por vez, como as regras acima. Ao recriar o site, rode o passo 1 do roteiro (teste de saúde) de novo: ele é uma configuração do site e some com ele.

## Orquestrador (LangGraph)

O `POST /orquestrar` é montado como um grafo de estados do [LangGraph](https://github.com/langchain-ai/langgraph) (`s7-orquestrador-langgraph`). A equipe usa o LangGraph para aprender a ferramenta: o fluxo e o contrato são os mesmos de antes. Versão usada: `langgraph` 1.2.25, que traz o `langchain-core` 1.9.2 e o `langsmith` 0.16.10 (fixadas no `uv.lock`).

O grafo fica no fim de `app/orquestrador.py`:

| Nó | O que faz |
| :--- | :--- |
| `risco` | Primeiro nó. Roda a regra de risco imediato, sem LLM |
| `so_alerta` | Com risco e sem o toque em "Continuar": devolve só o alerta de 190, e o grafo termina sem chamar o LLM nem o índice |
| `classificacao` | Subgrafo: `regra` (palavras-chave); se a regra não decide, `llm` (lista fechada, temperatura 0); saída válida vai para `travas`, inválida ou LLM fora do ar vai para `reserva` (jurídico). Os scripts de medição usam o mesmo subgrafo, por `classificar()` |
| `fora_do_tema`, `juridico`, `explicacao_beneficios`, `no_aparelho` | Um deles é escolhido pelo agente da classificação. `no_aparelho` cobre benefícios ("tenho direito?"), triagem e rede, que respondem no navegador |
| `montar` | Registra no log só quem decidiu e o agente, e monta a resposta |

- **Sem checkpointer e sem store:** o grafo não guarda nada da conversa entre pedidos (spec `privacidade-seguranca`, "Sem estado da conversa no servidor").
- **Cliente do LLM e índice fora do estado:** vão pelo contexto de execução (`context=Contexto(...)`), então nunca entram no estado do grafo.
- **LangSmith desligado pelo código:** o `langsmith` vem como dependência do LangGraph. O orquestrador desliga o rastreamento para o processo inteiro (`langsmith.configure(enabled=False)`) e também em cada chamada ao grafo (`langsmith.tracing_context(enabled=False)`), então o texto das conversas não vai para o LangSmith mesmo que `LANGSMITH_TRACING` esteja definida (revisão do PR #239). Mesmo assim, não defina `LANGSMITH_TRACING`, `LANGSMITH_TRACING_V2`, `LANGCHAIN_TRACING` nem `LANGCHAIN_TRACING_V2` no `.env`, no Docker ou no Azure. `tests/test_orquestrador_grafo.py` confere, com e sem a variável definida, que nenhum pedido abre conexão de rede.
- **Sem nova tentativa automática:** um erro do LLM sobe do grafo até a rota, que devolve 503.

O diagrama do grafo está em [`docs/orquestrador.mmd`](docs/orquestrador.mmd) (texto Mermaid; num bloco ` ```mermaid ` de um Markdown, o GitHub mostra o desenho). Ele é gerado do próprio código, e um teste falha se o arquivo estiver desatualizado. Depois de mudar o grafo:

```bash
uv run python -m scripts.diagrama_orquestrador             # grava docs/orquestrador.mmd
uv run python -m scripts.diagrama_orquestrador --conferir  # só confere
```

## Pergunta por áudio

O botão de microfone da conversa grava até 30 s, só na memória da aba, e envia o áudio a `POST /transcrever`, no próprio servidor. O servidor transcreve com o Whisper ([faster-whisper](https://github.com/SYSTRAN/faster-whisper), modelo `small` em int8 na CPU, português fixo) e devolve só o texto. O áudio nunca vai a serviço externo, não é gravado em disco e não aparece nos logs. A regra de risco roda no navegador sobre o texto: com sinal de risco, o 190 aparece na hora; sem risco, o texto vai para a caixa, para conferir e enviar.

- O servidor carrega o Whisper ao subir, em segundo plano. Na primeira vez em cada máquina, ele baixa o modelo, cerca de 0,5 GB. Até a carga terminar, a rota responde que a transcrição está iniciando.
- `WHISPER_MODELO` (opcional, padrão `small`) troca o modelo; `base` é a reserva, mais rápida e menos precisa. `WHISPER_THREADS` (opcional) limita as threads, por exemplo `2` para medir como numa máquina de 2 vCPUs.
- A telemetria do onnxruntime (usado pelo filtro de silêncio) fica desligada pelo próprio código (`ORT_DISABLE_TELEMETRY=1`).

Os casos fictícios de áudio (A1 a A7, voz sintética) estão em `tests/audios/`. O `LEIAME.md` dessa pasta explica como gerá-los de novo ou trocar por uma gravação da equipe. Os testes que usam o Whisper de verdade ficam fora do `uv run pytest` e rodam com:

```bash
uv run pytest -m whisper
```

## Layout no celular

Os testes que medem o layout num navegador de verdade (saída rápida inteira no cabeçalho e chat dentro da tela, de 320 a 430 px de largura) também ficam fora do `uv run pytest`. Eles precisam do Chromium do Playwright, instalado uma vez por máquina:

```bash
uv run playwright install chromium
uv run pytest -m navegador
```

## Medir o tempo de resposta

A meta é 95% das respostas em até 10 s no ambiente publicado. O script envia as 50 perguntas fictícias de `avaliacao/conjuntos/latencia.yaml` para `POST /orquestrar`, uma por vez, com o mesmo corpo que a PWA envia. Antes, ele confere `/saude` e descarta 3 perguntas de aquecimento. O resultado (mediana, p95, máximo e o tempo de cada pergunta) vai para `avaliacao/rodadas/s6-latencia-<data>/resultado.json`.

```bash
uv run python -m scripts.medir_latencia --url https://rede-lilas.azurewebsites.net \
  --versao-imagem <tag ou commit da imagem publicada> --modelo <LLM_MODEL do App Service>
```

- Depois da rodada, `uv run python -m scripts.medir_exibicao --rodada avaliacao/rodadas/s6-latencia-<data>` mede num Chromium o tempo até a resposta aparecer na tela, em 10 perguntas, e acrescenta a diferença para o HTTP ao `resultado.json` (somada ao p95 se passar de 0,3 s). Ele usa a URL da rodada e recusa outra. Se uma pergunta esgotar o tempo, grava o parcial em `exibicao.json` sem mexer no `resultado.json`.
- `--limite 5` faz um ensaio curto. Ele grava em `avaliacao/rodadas/s6-latencia-<data>-ensaio/` (ou na pasta de `--saida`), nunca na pasta da rodada oficial. As pastas `-ensaio` ficam fora do git (`.gitignore`).
- Se a rodada for interrompida (Ctrl+C ou erro inesperado), o que já foi medido é gravado como resultado parcial, marcado como interrompido.
- O conjunto é recusado se alguma pergunta disparar a regra de risco: com o alerta, a PWA não envia o texto sem o toque em "Continuar".
- A rodada oficial gasta crédito do DeepSeek (50 perguntas curtas). Rode uma vez e, no máximo, um ensaio antes.
- No ensaio local com o Ollama, use o `qwen2.5:7b-instruct`. Com modelos que raciocinam antes de responder, como o `gemma4`, as requisições esgotam o tempo, porque o `LLM_THINKING` só vale para o DeepSeek.

## Base jurídica (RAG)

18 normas federais e distritais, listadas em `dados/fontes/fontes.yaml`, cada uma com um eixo: `juridico`, `beneficios`, `saude` ou `df`.

| Pasta | Conteúdo |
|---|---|
| `dados/fontes/raw/` | HTML original de cada coleta, guardado byte a byte |
| `dados/fontes/dispositivos/` | dispositivos extraídos (`.jsonl`), por norma e data da coleta |
| `dados/fontes/relatorios/` | relatório de alterações de cada coleta |
| `dados/leis/` | trechos que alimentam o índice, um arquivo por norma |

Tudo é versionado. O índice é montado em memória a partir de `dados/leis/` quando a aplicação inicia, o que leva cerca de 30 s na CPU. Para subir mais rápido (no deploy, por exemplo), gere antes os vetores dos trechos:

```bash
uv run python -m app.rag.indice   # grava dados/indice/vetores.npz (fora do git)
```

Com o arquivo presente, o índice carrega em menos de 1 s. Os vetores só são usados se os trechos de `dados/leis/` e o modelo forem os mesmos de quando o arquivo foi gerado; senão, o índice é montado na hora, como sem o arquivo. A aplicação nunca grava esse arquivo: ele é gerado só pelo comando acima.

### Consultar

```bash
uv run python -m app.rag.buscar "ele quebrou minhas coisas, isso é violência?"
uv run python -m app.rag.buscar "tenho direito a auxílio-aluguel?" --eixo df --eixo beneficios -k 3
```

O número entre colchetes é a similaridade de cosseno (quanto maior, mais parecido). A orientação jurídica busca só no eixo `juridico`.

### Atualizar as normas

```bash
uv run python -m app.rag.coleta                      # baixa todas as normas de fontes.yaml
uv run python -m app.rag.coleta --norma <id> --norma <id>            # só essas normas, num relatório
uv run python -m app.rag.coleta --norma <id> --arquivo pagina.html   # usa um HTML já baixado
uv run python -m app.rag.coleta --reprocessar        # relê o HTML salvo com o leitor atual, sem baixar
uv run python -m app.rag.ingestao                    # gera os trechos em dados/leis/
uv run pytest
```

A coleta não altera os trechos: revise `dados/fontes/relatorios/<data>.md` antes de rodar a ingestão. Para incluir uma norma, adicione-a a `fontes.yaml` (com `eixo`) e rode a coleta e a ingestão.

## Site do projeto (GitHub Pages)

O site estático de apresentação do projeto (sem scripts de terceiros, cookies ou formulários) é publicado em https://redelilas.github.io/Challenge2_QualidadeDeVida/ pelo workflow `.github/workflows/pages.yml` a cada push na `develop` que altera `site/`, `docs/` ou `scripts/montar_site.py`.

Para montar e visualizar localmente (só precisa do Python 3.12+, sem dependências extras):

```bash
python scripts/montar_site.py
python -m http.server -d _site
```

O script copia os arquivos de `site/` e uma lista explícita de artefatos de `docs/` para `_site/` (fora do git) e roda as checagens de links relativos, ausência de recursos de terceiros, ausência de coleta e métricas do `ROADMAP.md`. Se `docs/orquestrador.mmd` for atualizado na S7, exporte o SVG versionado com:

```bash
npx @mermaid-js/mermaid-cli -i docs/orquestrador.mmd -o docs/orquestrador.svg
```
