#!/usr/bin/env zsh
# Deploy da LP do FCA-1300 (Gestão Tributária, FCA) na VM Google — specs/08 § FCA-1300.
# Uso (do Mac, na raiz do repo):  zsh lps/fca1300/deploy.sh
# Estático servido pelo Caddy em fca1300.extensaounicamp.com.br (HTTPS automático quando o
# registro A apontar para a VM). O Pixel é o mesmo das LPs da FEQ, lido do .env da Atena.
set -euo pipefail
KEY=~/.ssh/oracle-b.key
VM=34.148.79.198            # VM Google (e2-micro)
ATENA=144.33.22.236         # VPS Oracle da Atena (só leitura do META_PIXEL_ID)
DOM=fca1300.extensaounicamp.com.br
DIR=${0:A:h}
SSHO=(-i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15)

PIXEL=$(ssh $SSHO ubuntu@$ATENA "grep -E '^META_PIXEL_ID=' ~/atena-feq/.env | head -1 | cut -d= -f2- | tr -dc '0-9'")
[[ -n "$PIXEL" ]] || { echo "META_PIXEL_ID não encontrado no .env da Atena"; exit 1; }
echo "Pixel: $PIXEL"

TMP=$(mktemp -d)
cp -R $DIR/index.html $DIR/img $TMP/
sed "s/__META_PIXEL_ID__/$PIXEL/" $DIR/config.js > $TMP/config.js

ssh $SSHO ubuntu@$VM "mkdir -p ~/lp-fca1300"
rsync -az --delete -e "ssh $SSHO" $TMP/ ubuntu@$VM:~/lp-fca1300/
rm -rf $TMP

ssh $SSHO ubuntu@$VM "DOM=$DOM bash -s" <<'REMOTO'
set -euo pipefail
echo "--- portas 80/443 antes:"; sudo ss -tlnp | grep -E ':(80|443) ' || echo "(livres)"
if ! command -v caddy >/dev/null && [ ! -x /usr/local/bin/caddy ]; then
  echo "--- instalando caddy (binário estático, mesmo padrão da Oracle)"
  curl -fsSL -o /tmp/caddy "https://caddyserver.com/api/download?os=linux&arch=$(uname -m | sed -e 's/x86_64/amd64/' -e 's/aarch64/arm64/')"
  sudo install -m755 /tmp/caddy /usr/local/bin/caddy
  sudo setcap cap_net_bind_service=+ep /usr/local/bin/caddy
fi
CADDY=$(command -v caddy || echo /usr/local/bin/caddy)
sudo mkdir -p /etc/caddy
# Caddyfile principal só importa blocos; o nosso fica em arquivo próprio (não mexe nos outros)
[ -f /etc/caddy/Caddyfile ] || echo "import /etc/caddy/*.caddy" | sudo tee /etc/caddy/Caddyfile >/dev/null
sudo grep -q "import /etc/caddy/\*.caddy" /etc/caddy/Caddyfile || printf '\nimport /etc/caddy/*.caddy\n' | sudo tee -a /etc/caddy/Caddyfile >/dev/null
sudo tee /etc/caddy/fca1300.caddy >/dev/null <<BLOCO
$DOM {
	root * /home/ubuntu/lp-fca1300
	encode gzip
	file_server
	header /config.js Cache-Control "no-cache"
	header / Cache-Control "no-cache"
}
BLOCO
# o caddy precisa atravessar /home/ubuntu até a pasta da LP
chmod o+x /home/ubuntu; chmod -R o+rX /home/ubuntu/lp-fca1300
sudo $CADDY validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null
if ! systemctl list-unit-files caddy.service >/dev/null 2>&1 || ! systemctl cat caddy >/dev/null 2>&1; then
  sudo tee /etc/systemd/system/caddy.service >/dev/null <<UNIT
[Unit]
Description=Caddy (HTTPS)
After=network.target
[Service]
ExecStart=$CADDY run --config /etc/caddy/Caddyfile
Restart=always
RestartSec=3
MemoryMax=150M
[Install]
WantedBy=multi-user.target
UNIT
  sudo systemctl daemon-reload
fi
sudo systemctl enable caddy >/dev/null 2>&1
sudo systemctl restart caddy
sleep 2
echo "--- caddy: $(systemctl is-active caddy)"
curl -s -o /dev/null -w "--- local (Host $DOM): HTTP %{http_code}\n" -H "Host: $DOM" http://127.0.0.1/ || true
REMOTO

echo "IP para o registro A de $DOM: $VM"
# visto de fora: se der 000, a regra de firewall do Google Cloud (tcp:80,443) não está aberta
curl -s -m 10 -o /dev/null -w "--- externo (Host $DOM): HTTP %{http_code}\n" -H "Host: $DOM" http://$VM/ || true
