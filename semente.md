# Semente — sessão de edição do Sistema Atena FEQ

> **Para quem vai usar:** abra o Claude Code numa pasta vazia (ou na pasta do projeto, se já
> clonou), cole este arquivo inteiro na primeira mensagem e diga o que quer mudar.
> **Para o Claude que está lendo:** este é o seu briefing. Siga a seção "Primeiros passos" antes
> de qualquer edição e respeite as "Regras que não se negociam".
>
> ⚠️ O repositório é **PÚBLICO**. Este arquivo não traz segredos e nada com segredo deve ser
> commitado. A chave do servidor e os tokens são entregues por fora, em canal seguro.

---

## 1. O que é o sistema

**Atena**: CRM operado por agentes de IA que capta alunos para os cursos de extensão da FEQ
Unicamp (e do Instituto de Economia, curso ECO-1100). Os leads chegam por Meta/Google Ads e pelas
landing pages; a Atena conversa pelo WhatsApp Business Cloud, qualifica o lead, faz a inscrição na
Extecamp e acompanha até a matrícula. A **Central de Operação** é a interface web que a equipe usa.

- Produção (Central): **https://feq.guaramedia.com.br** (fallback: https://144.33.22.236.sslip.io)
- Site público dos cursos: **https://cursos-extensao.feq.unicamp.br**. Desde 10/12/2026 é um
  **espelho estático** servido pela mesma VM (o WordPress da FEQ caiu com "erro crítico" em
  09/12/2026 e o SIFEQ apontou o DNS para o nosso IP). Home, LPs de cada turma, obrigado e
  contatos são gerados pela Atena a partir da ontologia (ver § 5b).
- Stack: Python 3 + Flask (servido por waitress) + SQLite + ontologia JSON-LD/SHACL. Sem framework pesado.
- Contexto completo: **`CLAUDE.md`** na raiz do repo (lido automaticamente pelo Claude Code) e
  as **specs em `specs/`, que são a fonte da verdade**.

## 2. Onde as coisas estão

| O quê | Onde |
|---|---|
| Código | GitHub **`Guara-Marketing/sistema-extensao-feq`**, branch `main` |
| Clone HTTPS | `https://github.com/Guara-Marketing/sistema-extensao-feq.git` |
| Servidor | VM Oracle Cloud **`144.33.22.236`**, Ubuntu x86_64, 1 GB RAM, usuário SSH `ubuntu` |
| Chave SSH | arquivo `.pem` da empresa → salvar em **`~/.ssh/oracle-b.key`** com `chmod 600` |
| App no servidor | `/home/ubuntu/atena-feq` (venv em `.venv`), serviço systemd **`atena`** na porta 8095 |
| HTTPS | serviço **`caddy`**; config em `/etc/caddy/Caddyfile` + `/etc/caddy/*.caddy` |
| Segredos de produção | `/home/ubuntu/atena-feq/.env` (**só existe no servidor**) |
| Banco de produção | `/home/ubuntu/atena-feq/atena/data/atena.db` (SQLite em modo WAL) |
| Ontologia viva | `atena/ontologia/catalogo.jsonld` + `versoes/` **no servidor** (o Injetor grava nela) |
| Site público (espelho) | gerado em `atena/data/site_estatico/` no servidor; Caddy em `/etc/caddy/cursos-extensao.caddy` |
| Home do site | template `atena/web/home/` (`home.html`, `pid.svg`, `kit/home.css`, `kit/home.js`) + renderizador `atena/growth/home.py` |
| Logs | `sudo journalctl -u atena -n 200 --no-pager` |
| Outros sistemas na VM | regras em `atena/ops/GUIA_novo_sistema_no_vps.md` |

## 3. Acessos que a pessoa precisa ter (checar antes de começar)

1. **GitHub**: conta convidada como colaboradora (permissão *Write*) em
   `Guara-Marketing/sistema-extensao-feq`. Sem isso dá para clonar (o repo é público), mas não dá
   para fazer push. Autenticar a máquina com `gh auth login`.
2. **Servidor**: a chave `.pem` em `~/.ssh/oracle-b.key` (`chmod 600 ~/.ssh/oracle-b.key`).
3. **Central**: um usuário criado por um supervisor em Configurações → Usuários (para conferir
   as mudanças em produção pelo navegador).
4. Máquina local: `git`, `python3` (3.11+), `rsync`, `ssh`, `zsh`, e o `gh` CLI. No macOS, o
   WeasyPrint (PDF do guia do curso) precisa de `brew install pango`.

## 4. Primeiros passos (Claude: faça nesta ordem e relate o resultado)

```bash
# 1. clonar (pule se já estiver dentro do repo)
git clone https://github.com/Guara-Marketing/sistema-extensao-feq.git
cd sistema-extensao-feq

# 2. ambiente local
python3 -m venv .venv && source .venv/bin/activate
pip install flask requests rdflib pyshacl waitress weasyprint

# 3. testes (todos devem passar antes de qualquer mudança)
for f in atena/tests/test_*.py; do python3 "$f" >/dev/null 2>&1 && echo "ok  $f" || echo "FALHOU $f"; done
python3 atena/ontologia/validar.py

# 4. acesso ao GitHub (push)
gh auth status && gh repo view Guara-Marketing/sistema-extensao-feq --json viewerPermission

# 5. acesso ao servidor (somente leitura)
ssh -i ~/.ssh/oracle-b.key ubuntu@144.33.22.236 'systemctl is-active atena caddy; free -h; df -h /'
curl -s -o /dev/null -w "%{http_code}\n" https://feq.guaramedia.com.br/
```

Depois disso, **leia `CLAUDE.md` e a spec da área que vai mexer** antes de propor qualquer código.

### Rodar a Central localmente

```bash
ATENA_DEV=1 python3 atena/api/app.py     # http://localhost:8095 · login operador/operador
```

`ATENA_DEV=1` **desliga o agendador** (não envia nada a lead, não publica LP, não chama Meta).
**Nunca rode localmente sem ele** e **nunca copie o `.env` de produção para a máquina local**:
em 09/07/2026 uma instância local com tokens reais reenviou template a ~28 leads.

## 5. Fluxo de trabalho — Método da Lobeira (Local → GitHub → VM → Semente)

1. Entender o pedido → ler a spec em `specs/` e o código envolvido → **se o comportamento muda,
   atualizar a spec antes de codar**.
2. Implementar o mínimo que resolve. Python stdlib + flask + requests; sem dependência nova sem motivo.
3. Deixar um teste reproduzível em `atena/tests/test_<area>.py` (scripts com `assert`, sem
   framework) e rodar a suíte da área.
4. Atualizar `CLAUDE.md` § 9/10 se a mudança é relevante para quem vem depois.
5. **Ao terminar cada entrega**: commit em `main` → `git push origin main` → deploy → conferir em produção.
6. Se mudou algo que quem chega precisa saber (acesso, caminho, regra, pegadinha), **atualizar
   esta semente** no mesmo commit ou logo depois.

```bash
zsh atena/ops/deploy_vps.sh 144.33.22.236 ubuntu
ssh -i ~/.ssh/oracle-b.key ubuntu@144.33.22.236 'systemctl is-active atena && sudo journalctl -u atena -n 30 --no-pager'
curl -s -o /dev/null -w "%{http_code}\n" https://feq.guaramedia.com.br/
```

O deploy faz rsync do código, **reinicia o serviço** (a Central cai por alguns segundos) e
**preserva** `.env`, `atena/data/` e a ontologia viva do servidor. Dependência Python nova **não**
é instalada pelo deploy: instale antes no `.venv` do servidor
(`ssh ... '~/atena-feq/.venv/bin/pip install <pacote>'`). Não há `requirements.txt`; as versões
de produção estão fixadas (pyshacl 0.31.0, weasyprint 69.0).

## 5b. Mexer no site público (home e espelho)

- A home é uma página estática com marca da FEQ: hero escuro com P&ID animado próprio (reator
  de leito fixo, flash, compressor e reciclo), carrossel de cursos com filtros, manifesto,
  3 passos, professores, depoimentos e FAQ. Cursos, preços, prazos e áreas vêm da ontologia
  (`home.py`, `AREAS` liga código de curso → área que aparece no título).
- **Linguagem visual igual à das LPs**: tudo de **canto reto** (botão, card, filtro, foto — só os
  pontinhos de status são redondos), títulos em **Space Grotesk**, texto em **Inter**, grifos como
  **traço de giz** verde-água (filtro SVG `#giz` no `home.html`). Não volte para a Montserrat nem
  para a lente: foram tirados para não ficar igual ao portal do PET EQ.
- Ver localmente, depois de editar:

```bash
python3 -m atena.growth.home            # autoteste do template ("home ok")
python3 -m atena.growth.site_estatico   # regenera atena/data/site_estatico/
python3 -m http.server 8097 --bind 127.0.0.1 --directory atena/data/site_estatico
```

- Publicar = o deploy normal + regenerar no servidor (o tick horário também regenera sozinho):

```bash
zsh atena/ops/deploy_vps.sh 144.33.22.236 ubuntu
ssh -i ~/.ssh/oracle-b.key ubuntu@144.33.22.236 'cd /home/ubuntu/atena-feq && .venv/bin/python3 -m atena.growth.home && .venv/bin/python3 -m atena.growth.site_estatico'
```

- Mudança visual na home **vai a público**: mostre capturas (desktop e celular) e peça OK antes
  de publicar. Spec: `specs/17-fluxo-consolidado-lp.md` § 3e.

## 6. Regras que não se negociam

- **Mensagem a lead sempre passa pelo Revisor.** Nenhum caminho novo pode enviar WhatsApp,
  gastar verba de anúncio ou inscrever alguém sem a trava/aprovação existente (`specs/07`).
- **Ação irreversível nunca depende só do LLM** (opt-out, descarte, inscrição): precisa de trava
  determinística na borda.
- **Não sobrescrever** no servidor: `.env`, `atena/data/`, `atena/ontologia/catalogo.jsonld`,
  `atena/ontologia/versoes/`. Mudança de catálogo (preço, turma, link) vai pelo **Injetor** na
  Central (`/api/injetor/...`), não por edição de arquivo.
- **Segredos**: só via `os.environ`; nunca em commit, log, chat ou mensagem. O repo é público.
- **PII de lead** (nome, telefone, e-mail, CPF) não sai do servidor e não vai para commit.
- Dedupe de lead **sempre por telefone** (só dígitos). Fuso **America/Sao_Paulo**; script fora do
  pacote precisa `import atena` para herdar o fuso.
- Fase do funil: nunca compare por lista de strings; use `estado.alcancou(fase, "Inscrito")`.
- Em texto público da FEQ, nunca "especialização": o termo é **"formação de especialistas"**.
- Confirmar com a pessoa antes de: reiniciar a VM, mexer no `.env` de produção, apagar dados,
  disparar campanha, publicar LP manualmente ou qualquer ação visível para leads.

## 7. Pegadinhas conhecidas

- **Banco em WAL**: consulte o arquivo vivo (`sqlite3 ~/atena-feq/atena/data/atena.db "..."`);
  copiar o `.db` sem o `-wal` mostra dados velhos.
- **`.env` de produção tem valor com espaço** (`WP_APP_PASSWORD`): `source .env` trunca. O app usa
  parser próprio; script avulso deve ler o arquivo do mesmo jeito.
- Para checar se um segredo está configurado, faça `grep` no **arquivo** `.env` (sem imprimir o
  valor), não em `/proc/<pid>/environ`.
- O tick horário republica sozinho a LP cuja renderização mudar: mudança em template de LP vai ao
  ar no WordPress em até 1h depois do deploy. **Enquanto o WP estiver fora do ar** (desde
  09/12/2026) esse deploy bate no nosso Caddy e falha sem efeito; o que vale é o espelho estático,
  que o mesmo tick regenera.
- O Caddy desta VM **não tem `reload`**: mudança em bloco de `/etc/caddy/*.caddy` exige
  `sudo systemctl restart caddy` (derruba Central e site por ~1 s).
- CSS e JS da home levam `?v=<hash>` (sha1 do `home.css` + `home.js`): o navegador pega a versão
  nova sozinho, não precisa limpar cache.
- As fotos dos ex-alunos vieram do WP já recortadas em círculo (cantos brancos no arquivo); o CSS
  mostra só o quadrado do meio. Foto nova deve vir quadrada.
- `auto_aprovar` volta a OFF a cada restart do serviço (decisão de governança); religar na Central.
- A VM tem 1 GB de RAM; `atena/ops/recursos.py` avisa na Central quando disco/RAM/CPU apertam.
- O IP `3.218.159.36` era o servidor antigo (apagado): o deploy recusa esse IP.

## 8. Mapa rápido do código (`atena/`)

| Pasta | Papel |
|---|---|
| `api/app.py` | Flask: rotas da Central, webhooks Meta/WhatsApp, agendador `_operacoes` (tick 60s) |
| `web/` | SPA da Central (HTML/JS/CSS) |
| `core/` | estado SQLite, orquestrador (máquina de estados), auth, contatos |
| `agentes/` | cérebro LLM (com fallback determinístico) |
| `revisor/` | Revisor (fail-closed) de toda mensagem ao lead |
| `transporte/` | WhatsApp Business Cloud |
| `ontologia/` | catálogo de cursos JSON-LD + SHACL + serviço de consulta + Injetor |
| `growth/` | Growth Engine, LPs no WordPress, CAPI, funil, PDF do guia; `home.py` + `site_estatico.py` geram o site público |
| `web/home/` | template da home do site público (HTML, P&ID em SVG, CSS e JS) |
| `coleta/` | coleta e robô de inscrição na Extecamp |
| `ops/` | deploy, backup, scripts de manutenção, monitor de recursos |
| `tests/` | testes por área (`python3 atena/tests/test_<area>.py`) |
