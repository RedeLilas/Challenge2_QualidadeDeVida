# Monitoramento

Alertas, painel e aviso de mudança do modelo, sem dados da usuária (`openspec/changes/archive/2026-12-16-s7-validacao-final/`, decisão 8; spec `plataforma`, "Monitoramento sem dados da usuária" e "Aviso de mudança no modelo do provedor"; issue #247).

O monitoramento usa só as **métricas agregadas** da plataforma. Os logs HTTP, os logs da aplicação e o Application Insights continuam desligados (decisão da S5), porque os logs HTTP trazem IP.

| Parte | Onde | Quem roda |
|---|---|---|
| Alertas por e-mail (5xx, tempo de resposta, teste de saúde) e orçamento | Azure, pelo [roteiro](#roteiro-no-azure) abaixo | Quem tem acesso à assinatura (Túlio) |
| Grafana com dois painéis | `grafana/`, publicado pelo roteiro | Quem tem acesso à assinatura (Túlio) |
| Aviso de versão nova do DeepSeek | `.github/workflows/changelog-deepseek.yml` e `scripts/changelog_deepseek.py` | GitHub Actions, uma vez por dia |
| Série da qualidade para o painel | `scripts/serie_qualidade.py`, que grava `avaliacao/rodadas/serie_qualidade.json` | Qualquer pessoa, depois de versionar uma rodada |

## Grafana

`grafana/Dockerfile` monta a imagem oficial `grafana/grafana` com tudo dentro dela: as fontes (`grafana/provisioning/datasources/`), os painéis (`grafana/paineis/`) e o plugin Infinity. Não precisa de disco persistente: a cada início, o Grafana recria o banco e lê tudo de novo. Os painéis não são editados pela interface. Uma mudança entra por PR e por uma imagem nova.

- **Site publicado** (`paineis/site.json`): requisições, respostas 5xx, tempo de resposta e teste de saúde do `rede-lilas`, e CPU e memória do plano B3. Lê o Azure Monitor com a identidade gerenciada do próprio web app do Grafana, que tem só o papel "Monitoring Reader" no grupo de recursos. O ID da assinatura vem da configuração do site (`AZURE_SUBSCRIPTION_ID`) e não fica no repositório.
- **Qualidade ao longo do tempo** (`paineis/qualidade.json`): precisão com e sem RAG, afirmações sem suporte, acerto do roteamento e p95, lidos de `avaliacao/rodadas/serie_qualidade.json` na `develop` do GitHub, pelo plugin Infinity. A fonte só aceita endereços deste repositório (`https://raw.githubusercontent.com/RedeLilas/Challenge2_QualidadeDeVida/`): o Infinity compara o endereço pelo começo. O p95 é o mesmo do ROADMAP e do relatório, com a exibição na tela somada quando a medição no navegador pede (4,31 s em 01/12).

**Acesso:** só com login. A imagem desliga o acesso anônimo, o cadastro, os painéis públicos, os snapshots externos e o basic auth da API. A senha de admin entra na hora, pela configuração do site (`GF_SECURITY_ADMIN_PASSWORD`). O `grafana/iniciar.sh` recusa subir sem ela, ou com a senha `admin`, e sem `AZURE_SUBSCRIPTION_ID`. O Grafana também não grava log de requisições (`GF_SERVER_ROUTER_LOGGING=false`). Ele não pré-instala plugins nem busca no grafana.com a chave das assinaturas a cada início, que a imagem desliga porque, sem disco, isso se repetiria a cada reinício. Também não envia estatísticas nem procura atualizações. No log de depuração de um container local (08/12), as únicas chamadas para fora eram as das duas fontes.

**Testar localmente** (as métricas do Azure não aparecem fora do Azure: a identidade gerenciada só existe no App Service):

```bash
docker build -t grafana-rede-lilas:local monitoramento/grafana
docker run --rm -p 3300:3000 -e GF_SECURITY_ADMIN_PASSWORD=uma-senha-local \
  -e AZURE_SUBSCRIPTION_ID=00000000-0000-0000-0000-000000000000 \
  -e GF_SECURITY_COOKIE_SECURE=false grafana-rede-lilas:local
# http://localhost:3300: sem login, /d/rede-lilas-site leva à tela de login
```

## Série da qualidade

Depois de versionar uma rodada nova (oficial, desenvolvimento, roteamento ou latência), grave a série de novo e versione o JSON no mesmo PR:

```bash
uv run python -m scripts.serie_qualidade
```

O arquivo tem só data, métrica, unidade, valor e a pasta da rodada, sem texto de pergunta nem de resposta. Uma rodada de outro tipo (o SUS, por exemplo) só entra no painel depois de o script ganhar a leitura dela.

Nenhum teste trava um PR com a série desatualizada, para não atrasar os PRs das rodadas de quinta. A conferência fica na tarefa 6.3, antes da apresentação:

```bash
uv run python -m scripts.serie_qualidade --conferir   # falha se faltar gravar a série de novo
```

## Aviso de mudança do DeepSeek

O workflow `changelog-deepseek.yml` lê https://api-docs.deepseek.com/updates uma vez por dia e compara as versões `DeepSeek-V<n>-Flash-<4 dígitos>` das entradas "Date: ..." com `avaliacao/modelo_producao.txt`. A entrada mais antiga que cita a versão registrada é a que a introduziu: uma versão citada só nas entradas mais novas é mudança, e as citadas nela ou antes dela são anteriores (o índice lateral e o rodapé, depois do artigo, não contam). Ele abre uma issue quando a versão muda ou quando a página não traz nenhuma versão reconhecível, e falha quando a página não abre. Uma issue aberta com o mesmo título não é repetida. Não usa a chave do LLM: o único segredo é o `GITHUB_TOKEN`.

Para rodar à mão: **Actions → Changelog do DeepSeek → Run workflow** (na `develop`). Localmente:

```bash
python -m scripts.changelog_deepseek
```

Quando a versão mudar, rode o conjunto de desenvolvimento com ela, compare com a última rodada e, no mesmo PR, troque a versão em `avaliacao/modelo_producao.txt`.

## Roteiro no Azure

Só quem tem acesso à assinatura (Túlio) roda esta parte, depois do merge do PR da preparação. Valem as regras do README principal ("Publicar no Azure"), em especial:

- **Uma mudança de configuração do site por vez.** Depois de cada uma (marcadas com ⏸ abaixo), espere "Site started" no log da plataforma do site que mudou, antes da próxima.
- Não ligar os logs HTTP, os logs da aplicação nem o Application Insights, nem no site da aplicação nem no do Grafana.
- No Git Bash do Windows, rode `export MSYS_NO_PATHCONV=1` antes, porque vários comandos recebem IDs `/subscriptions/...`.

Os alertas, o grupo de ações e o orçamento não mexem na configuração do site e não reiniciam nada.

### 0. Variáveis e estado inicial

```bash
RG=rede-lilas
SITE=rede-lilas
PLANO=rede-lilas-plano
GRAFANA=rede-lilas-grafana   # se o nome estiver tomado, use outro e avise a equipe
ACR_NOME=redelilas

SITE_ID=$(az webapp show -g $RG -n $SITE --query id -o tsv)
PLANO_ID=$(az appservice plan show -g $RG -n $PLANO --query id -o tsv)
RG_ID=$(az group show -n $RG --query id -o tsv)
ACR_ID=$(az acr show -n $ACR_NOME --query id -o tsv)

# Logs desligados e nenhum Application Insights, antes de começar
az webapp log show -g $RG -n $SITE
az resource list -g $RG --resource-type microsoft.insights/components -o table   # vazio
```

No `az webapp log show`, `applicationLogs.fileSystem.level` e `httpLogs.fileSystem.enabled` precisam estar `Off`/`false`.

### 1. Teste de saúde em `/saude` (⏸ mudança de configuração do site)

```bash
az webapp config set -g $RG -n $SITE --generic-configurations '{"healthCheckPath": "/saude"}'
```

⏸ Espere "Site started" no log do `rede-lilas` e confira que `/saude` responde `{"status":"ok"}`.

### 2. Conferir a métrica de tempo antes de fixar o alerta

O alerta de tempo tem dois problemas, descritos na decisão 8: uma única requisição lenta domina a média com tráfego baixo, e as chamadas a `/saude` (uma por minuto) podem diluir a média se entrarem na métrica. Antes de criar o alerta:

1. Deixe o site sem uso por 10 minutos, já com o teste de saúde ligado, e veja se aparecem requisições:

   ```bash
   az monitor metrics list --resource $SITE_ID --metric Requests HttpResponseTime \
     --interval PT1M --aggregation Total Average --offset 15m -o table
   ```

   Cerca de 1 requisição por minuto sem ninguém usando quer dizer que o teste de saúde entra na métrica. O "sempre ligado" também faz algumas chamadas.

2. Mande uma requisição lenta conhecida, a transcrição do caso A1 (áudio fictício). A primeira depois de cada publicação leva ~25 s:

   ```bash
   curl -s -X POST -H "Content-Type: audio/webm" --data-binary @tests/audios/a1.webm \
     https://rede-lilas.azurewebsites.net/transcrever
   ```

   Se a resposta for `503` com `iniciando`, espere um minuto e mande de novo.

3. Depois de 3 a 5 minutos (as métricas chegam com atraso), rode o comando do passo 1 de novo e anote o `HttpResponseTime` do minuto da transcrição e das janelas de 5 e 15 minutos em volta dele.

Com isso, escolha o limite e a janela do alerta de tempo. A métrica `HttpResponseTime` só aceita a média. O ponto de partida da decisão 8 é **média acima de 10 s em 15 minutos**. Se uma transcrição sozinha passar de 10 s na janela, o alerta vai disparar depois de cada publicação e no teste de fumaça. Nesse caso, ou a janela fica maior, ou o disparo fica registrado no design como esperado.

### 3. Grupo de ações por e-mail

Os e-mails entram na hora e não ficam no repositório.

```bash
ACOES=(); TESTE=()
for pessoa in pessoa1 pessoa2 pessoa3 pessoa4 pessoa5; do
  read -rp "E-mail de $pessoa (vazio para pular): " email
  if [ -n "$email" ]; then
    ACOES+=(--action email "$pessoa" "$email")
    TESTE+=(--add-action email "$pessoa" "$email")
  fi
done
# Sem nenhum e-mail, o grupo seria criado sem destinatário: nada é criado, e o bloco deve ser rodado de novo.
if [ ${#ACOES[@]} -eq 0 ]; then
  echo "Nenhum e-mail digitado; o grupo de ações não foi criado." >&2
else
  az monitor action-group create -g $RG -n rede-lilas-equipe --short-name redelilas "${ACOES[@]}"
  # Teste: cada endereço do grupo recebe um e-mail de teste
  az monitor action-group test-notifications create --action-group rede-lilas-equipe -g $RG \
    --alert-type metricstaticthreshold "${TESTE[@]}"
  AG_ID=$(az monitor action-group show -g $RG -n rede-lilas-equipe --query id -o tsv)
fi
```

Só siga para o passo 4 com o `AG_ID` preenchido (`echo "$AG_ID"`). Vazio, os alertas seriam criados sem ninguém para avisar.

Na Azure for Students, o `test-notifications create` falha com "Free subscription not supported". O grupo é criado mesmo assim. No lugar do teste, cada endereço recebe um e-mail de verificação com um código que vale **30 minutos**, e sem a verificação o endereço não recebe os alertas. Se o código vencer, remova e inclua o endereço de novo, para chegar um código novo:

```bash
az monitor action-group update -g $RG -n rede-lilas-equipe --remove-action pessoa1
az monitor action-group update -g $RG -n rede-lilas-equipe --add-action email pessoa1 "<e-mail>"
```

### 4. As três regras de alerta

Limites da decisão 8. No alerta de tempo, use o limite e a janela escolhidos no passo 2.

```bash
az monitor metrics alert create -g $RG -n rede-lilas-5xx --scopes "$SITE_ID" \
  --condition "total Http5xx > 5" --window-size 5m --evaluation-frequency 1m \
  --severity 2 --action "$AG_ID" \
  --description "Mais de 5 respostas 5xx em 5 minutos (s7-validacao-final, decisão 8)"

az monitor metrics alert create -g $RG -n rede-lilas-saude --scopes "$SITE_ID" \
  --condition "avg HealthCheckStatus < 100" --window-size 5m --evaluation-frequency 5m \
  --severity 1 --action "$AG_ID" \
  --description "Teste de saúde em /saude abaixo de 100% em 5 minutos (s7-validacao-final, decisão 8)"

az monitor metrics alert create -g $RG -n rede-lilas-tempo --scopes "$SITE_ID" \
  --condition "avg HttpResponseTime > 10" --window-size 15m --evaluation-frequency 5m \
  --severity 3 --action "$AG_ID" \
  --description "Tempo médio de resposta acima de 10 s em 15 minutos (s7-validacao-final, decisão 8)"

az monitor metrics alert list -g $RG -o table   # as três regras
```

A métrica `HealthCheckStatus` só existe em intervalos de 5 minutos, por isso o alerta de saúde é avaliado a cada 5 minutos.

### 5. Orçamento com alerta (Cost Management)

Pelo portal, em **Assinaturas → Azure for Students → Gerenciamento de Custos → Orçamentos → Adicionar**. Esse caminho já fixa o escopo da assinatura. O seletor de escopo da página de Orçamentos mostra primeiro a conta de cobrança e o grupo de gerenciamento raiz, que não servem.

- Nome `rede-lilas-dezembro`, mensal, valor **R$ 270**. A assinatura está em reais. Em dezembro, o B3 e o ACR custaram cerca de R$ 12 por dia: R$ 107 até 09/12 e uns R$ 215 até 18/12. O valor cobre a apresentação no dia 11 e também um adiamento para 18/12. O alerta de 80% chega por volta de 18/12, e o de 100% por volta de 22/12, com o plano ainda ligado: é o lembrete de apagar (passo 10).
- Alertas: só 80% e 100% do **custo real**, para o grupo de ações `rede-lilas-equipe` e o e-mail de quem cuida da assinatura. **Sem alerta de previsão:** a previsão supõe o plano ligado até o fim do mês (R$ 317 em 09/12) e dispararia na hora.
- O gasto do orçamento é atualizado com até um dia de atraso, então logo depois de criado ele mostra R$ 0.

Se a Azure for Students não deixar criar o orçamento ou o alerta, registre no design. Nesse caso, o custo fica só no relatório.

### 6. Imagem do Grafana

Monte e envie como a imagem da aplicação, com a tag do commit da `develop`. No Windows, confira antes que `git ls-files --eol monitoramento/grafana/` mostra `w/lf` em todos os arquivos (o `.gitattributes` força LF). Um `iniciar.sh` com CRLF faz o container sair na hora, com "exec /iniciar.sh: no such file or directory". Um checkout anterior a essa regra pode continuar com `w/crlf`. Nesse caso, apague os arquivos da pasta e restaure-os com `git checkout -- monitoramento/grafana`.

```bash
TAG=$(git rev-parse --short HEAD)
docker build --platform linux/amd64 -t $ACR_NOME.azurecr.io/grafana-rede-lilas:$TAG monitoramento/grafana
az acr login --name $ACR_NOME
docker push $ACR_NOME.azurecr.io/grafana-rede-lilas:$TAG
```

### 7. Web app do Grafana no mesmo plano B3

```bash
# Site com a imagem, no plano que já é pago
az webapp create -g $RG -p $PLANO -n $GRAFANA \
  --container-image-name $ACR_NOME.azurecr.io/grafana-rede-lilas:$TAG

# Identidade gerenciada: puxa a imagem (AcrPull) e lê as métricas só do grupo de recursos
GRAFANA_PRINCIPAL=$(az webapp identity assign -g $RG -n $GRAFANA --query principalId -o tsv)
az role assignment create --assignee "$GRAFANA_PRINCIPAL" --role AcrPull --scope "$ACR_ID"
az role assignment create --assignee "$GRAFANA_PRINCIPAL" --role "Monitoring Reader" --scope "$RG_ID"
az webapp config set -g $RG -n $GRAFANA --generic-configurations '{"acrUseManagedIdentityCreds": true}'
```

⏸ Espere o site do Grafana tentar subir. O container só tenta subir depois da primeira requisição à URL. Ele ainda vai parar, porque falta a senha. O log da plataforma (`..._docker.log`) mostra "Container exited with exit code 1", e a mensagem "GF_SECURITY_ADMIN_PASSWORD não definida" sai na saída do container. Se aparecer "exit code 255" em menos de 1 s, é o `iniciar.sh` com CRLF (passo 6).

```bash
# Configurações. A senha é digitada na hora e não aparece no terminal.
read -rsp "Senha de admin do Grafana: " GRAFANA_SENHA; echo
az webapp config appsettings set -g $RG -n $GRAFANA -o none --settings \
  WEBSITES_PORT=3000 WEBSITES_ENABLE_APP_SERVICE_STORAGE=false \
  AZURE_SUBSCRIPTION_ID="$(az account show --query id -o tsv)" \
  GF_SERVER_ROOT_URL="https://$GRAFANA.azurewebsites.net" \
  GF_SECURITY_ADMIN_PASSWORD="$GRAFANA_SENHA"
unset GRAFANA_SENHA
```

⏸ Espere "Site started" no log do Grafana.

```bash
az webapp config set -g $RG -n $GRAFANA --always-on true --ftps-state Disabled \
  --http20-enabled true --min-tls-version 1.2
```

⏸ Espere "Site started".

```bash
az webapp update -g $RG -n $GRAFANA --https-only true
```

⏸ Espere "Site started". Guarde a senha onde a equipe guarda as outras credenciais, nunca no repositório.

### 8. Verificações

**Grafana (tarefa 7.2):**

```bash
URL=https://$GRAFANA.azurewebsites.net
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' $URL/d/rede-lilas-site   # 302 para /login
curl -s -o /dev/null -w '%{http_code}\n' $URL/api/dashboards/uid/rede-lilas-site    # 401
curl -s -o /dev/null -w '%{http_code}\n' -u admin:admin $URL/api/search             # 401
az webapp log show -g $RG -n $GRAFANA   # logs desligados também no Grafana
```

- Numa janela anônima, abrir a URL leva à tela de login.
- Logado, os dois painéis da pasta "Rede Lilás" mostram dados. O painel de qualidade só mostra o que já está em `serie_qualidade.json` na `develop`.
- Se o painel do site mostrar erro de autorização ao ler a assinatura (`Microsoft.Resources/subscriptions/read`), registre no design. Não amplie o papel para a assinatura inteira sem decidir em equipe.
- Nenhum painel tem texto de pergunta, IP ou query string (as métricas não têm).
- Memória do plano depois de ligar o Grafana (espere uns 30 minutos de uso normal):

  ```bash
  az monitor metrics list --resource $PLANO_ID --metric MemoryPercentage \
    --interval PT5M --aggregation Average Maximum --offset 1h -o table
  ```

  **Se passar de 85%**, apague o Grafana (`az webapp delete -g $RG -n $GRAFANA --keep-empty-plan`) e remova as duas atribuições dele (passo 10). Ficam só os alertas.

**Alertas (tarefa 7.1):**

```bash
az monitor metrics alert list -g $RG -o table                       # rede-lilas-5xx, -saude e -tempo
az webapp log show -g $RG -n $SITE                                  # logs HTTP e da aplicação desligados
az resource list -g $RG --resource-type microsoft.insights/components -o table   # vazio
```

E o e-mail de teste do passo 3 chegou a cada endereço.

### 9. Registrar no design

Em `openspec/changes/archive/2026-12-16-s7-validacao-final/design.md`, na decisão 8, com a data:

- o resultado do passo 2 (o teste de saúde entra ou não na métrica, o tempo da transcrição) e o limite, a janela e a agregação do alerta de tempo, e se o disparo depois de publicar é esperado;
- as três regras criadas e o e-mail de teste recebido;
- o orçamento criado, ou o motivo de não existir;
- a URL do Grafana, a tag da imagem e a memória do plano (média e máxima) com o Grafana ligado.

Depois, marque a 7.1 e a 7.2 em `tasks.md` e na issue #247.

### 10. Apagar depois da S7

Com o Grafana no mesmo plano, apagar o site da aplicação **não** apaga mais o plano: o plano só some com o último site. Para parar a cobrança, apague os dois e limpe o que fica sobrando:

```bash
az webapp delete -g $RG -n $GRAFANA --keep-empty-plan
az webapp delete -g $RG -n $SITE        # agora apaga também o plano
az monitor metrics alert delete -g $RG -n rede-lilas-5xx
az monitor metrics alert delete -g $RG -n rede-lilas-saude
az monitor metrics alert delete -g $RG -n rede-lilas-tempo
# Atribuições das identidades apagadas (AcrPull no registro e Monitoring Reader no grupo)
az role assignment list --scope "$ACR_ID" -o table
az role assignment list --scope "$RG_ID" -o table
az role assignment delete --ids <id>
```

O grupo de ações e o orçamento não custam nada e podem ficar.

## DAG de retreino no Airflow (só local)

O retreino do RAG (validar, reindexar, medir o recall@5 e comparar com a linha de base) roda num Airflow local em modo standalone. Como subir e o que cada tarefa faz: [`airflow/README.md`](airflow/README.md). Ele não é publicado.
