#!/bin/sh
# Recusa subir sem a senha de admin ou sem a assinatura: sem a senha, o Grafana criaria o usuário
# admin com a senha "admin". As duas vêm da configuração do site, nunca da imagem.
set -eu

if [ -z "${GF_SECURITY_ADMIN_PASSWORD:-}" ] || [ "${GF_SECURITY_ADMIN_PASSWORD}" = "admin" ]; then
  echo "GF_SECURITY_ADMIN_PASSWORD não definida (ou igual a \"admin\"): defina na configuração do site." >&2
  exit 1
fi
if [ -z "${AZURE_SUBSCRIPTION_ID:-}" ]; then
  echo "AZURE_SUBSCRIPTION_ID não definida: defina na configuração do site." >&2
  exit 1
fi

exec /run.sh "$@"
