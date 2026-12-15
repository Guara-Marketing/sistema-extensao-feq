# LP FCA-1300 — Gestão Tributária (Faculdade de Ciências Aplicadas)

Página estática, conteúdo idêntico ao artefato aprovado pelo Vitor (07/12/2026), com:
- pop-up de inscrição (nome, telefone, ciência "Formação de Especialistas, mensalidade
  R$ 625,72 no boleto") → Pixel `Lead` + `POST /webhook/ponte` (Atena, CAPI `Lead` com o mesmo
  `event_id`) → `https://ins.extecamp.unicamp.br/curso/inscricao/FCA-1300/013`;
- formulário "Ficou alguma dúvida?" → mesmo webhook (card no CRM, agente retorna);
- botão de WhatsApp → número WABA dos agentes, com "FCA-1300" no texto;
- telemetria de sessão → `/webhook/lp`.

Hospedagem: VM Google 34.148.79.198, Caddy, `~/lp-fca1300/`, domínio `fca1300.extensaounicamp.com.br`.
Deploy: `zsh lps/fca1300/deploy.sh` (lê o Pixel da FEQ do .env da Atena; o próprio da LP, 990614893837356, fica fixo em `config.js`). Imagens em `img/`.
Lado Atena: specs/08 § FCA-1300, `atena/ops/inserir_fca1300.py`, `atena/tests/test_fca1300.py`.
