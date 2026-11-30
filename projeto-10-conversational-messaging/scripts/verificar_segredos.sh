#!/usr/bin/env bash
# Procura dados que não podem ir para o GitHub. Rode na raiz do repositório antes de cada commit.
# Uso: bash scripts/verificar_segredos.sh [pasta]
PASTA="${1:-.}"
PADROES='arn:aws:[a-z0-9-]+:[a-z0-9-]*:[0-9]{12}|(^|[^0-9])[0-9]{12}([^0-9]|$)|instance/[0-9a-f]{8}-|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|aws_secret_access_key|BEGIN (RSA|EC|OPENSSH) PRIVATE KEY'
if grep -rInE --exclude-dir=.git --exclude='*.png' --exclude='*.jpg' --exclude='*.mp4' --exclude='verificar_segredos.sh' "$PADROES" "$PASTA"; then
  echo ""
  echo "ATENÇÃO: encontrei possíveis IDs ou segredos acima. Sanitize antes do commit."
  exit 1
fi
echo "Nenhum ID de conta, ID de instância, chave de acesso ou chave privada encontrado."
