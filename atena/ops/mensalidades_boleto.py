#!/usr/bin/env python3
"""Mensalidades só no boleto (14/12/2026, secretaria — Vitor; ok do Guilherme).
A taxa de inscrição continua "boleto ou cartão de crédito" (meiosPagamentoTaxa); as
MENSALIDADES ganham o campo próprio meiosPagamentoMensalidades. Sem ele o agente
estendia o cartão da taxa às mensalidades (0360, 09–14/12/2026).

Escopo: cursos FEQ com plano de pagamento, MENOS o FEQ-1150 (difusão paga à vista em
parcela única; aguardando confirmação da secretaria). ECO-1100 e FCA-1300 não são da
FEQ e ficam de fora (o FCA-1300 aceita cartão nas mensalidades — formasPagamento).

Roda igual na semente local e no VPS:
    python3 atena/ops/mensalidades_boleto.py              # mostra o diff, não grava
    python3 atena/ops/mensalidades_boleto.py --aplicar    # grava via Versionamento (rollback ok)
Depois de aplicar no VPS: `sudo systemctl restart atena` (o app relê a ontologia no boot).
"""
import sys
import json
import difflib
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from atena.ontologia.versionamento import Versionamento

VALOR = "somente boleto (cartão de crédito não é aceito para as mensalidades)"
FORA = {"feq:FEQ-1150"}


def patch(texto):
    d = json.loads(texto)
    d["@context"]["meiosPagamentoMensalidades"] = "feq:meiosPagamentoMensalidades"
    for c in d["@graph"]:
        if (c.get("@id", "").startswith("feq:FEQ-") and c["@id"] not in FORA
                and c.get("planoPagamento")):
            c["planoPagamento"]["meiosPagamentoMensalidades"] = VALOR
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    v = Versionamento()
    antes = v.catalogo.read_text(encoding="utf-8")
    depois = patch(antes)
    sys.stdout.writelines(difflib.unified_diff(
        json.dumps(json.loads(antes), ensure_ascii=False, indent=2).splitlines(True),
        depois.splitlines(True), "antes", "depois", n=1))
    if "--aplicar" in sys.argv:
        print(v.aplicar(depois, "vitor", "mensalidades só no boleto (taxa segue boleto ou cartão)"))
