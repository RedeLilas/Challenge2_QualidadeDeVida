# Grafana do monitoramento (s7-validacao-final, decisão 8): a imagem oficial com as fontes, os painéis
# e o plugin Infinity dentro dela. Sem disco persistente: a cada início, o Grafana recria o banco e
# lê tudo do provisioning. Montar e enviar ao ACR como a imagem da aplicação (monitoramento/README.md).
FROM grafana/grafana:13.3.3

# Plugin Infinity (lê o JSON da série da qualidade no GitHub), instalado na montagem da imagem,
# não a cada início do container.
USER root
ENV GF_PATHS_PLUGINS=/var/lib/grafana-plugins
RUN mkdir -p "$GF_PATHS_PLUGINS" \
 && grafana cli --pluginsDir "$GF_PATHS_PLUGINS" plugins install yesoreyeram-infinity-datasource 4.1.8 \
 && chown -R 472:0 "$GF_PATHS_PLUGINS"

COPY provisioning/ /etc/grafana/provisioning/
COPY paineis/ /etc/grafana/paineis/
COPY --chmod=755 iniciar.sh /iniciar.sh
USER 472

# Acesso: só com login. Sem acesso anônimo, sem cadastro, sem painel público e sem snapshot externo.
ENV GF_AUTH_ANONYMOUS_ENABLED=false \
    GF_AUTH_BASIC_ENABLED=false \
    GF_USERS_ALLOW_SIGN_UP=false \
    GF_USERS_ALLOW_ORG_CREATE=false \
    GF_PUBLIC_DASHBOARDS_ENABLED=false \
    GF_SNAPSHOTS_EXTERNAL_ENABLED=false \
    GF_SECURITY_COOKIE_SECURE=true \
    GF_SECURITY_DISABLE_GRAVATAR=true \
    GF_SECURITY_ADMIN_USER=admin \
    # Sem log de requisições (teria IP) e sem chamadas do Grafana para fora além das fontes.
    GF_SERVER_ROUTER_LOGGING=false \
    GF_LOG_LEVEL=warn \
    GF_ANALYTICS_REPORTING_ENABLED=false \
    GF_ANALYTICS_CHECK_FOR_UPDATES=false \
    GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false \
    GF_NEWS_NEWS_FEED_ENABLED=false \
    # Sem a pré-instalação de plugins a cada início (sem disco, ela baixaria ~19 plugins do grafana.com
    # a cada reinício) e sem buscar no grafana.com a chave que confere a assinatura dos plugins (a
    # chave que vem com o Grafana basta).
    GF_PLUGINS_PREINSTALL_DISABLED=true \
    GF_PLUGINS_PUBLIC_KEY_RETRIEVAL_DISABLED=true \
    # Leitura do Azure Monitor com a identidade gerenciada do web app.
    GF_AZURE_MANAGED_IDENTITY_ENABLED=true

EXPOSE 3000
ENTRYPOINT ["/iniciar.sh"]
