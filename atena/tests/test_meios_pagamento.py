#!/usr/bin/env python3
"""Meios de pagamento: taxa × mensalidades (secretaria, 14/12/2026 — Guilherme/Vitor).

Trava o que o agente errou de 09 a 14/12/2026: cartão oferecido para as mensalidades
(só a taxa aceita), 15% à vista fora do FEQ-0480. Ver cerebro._bloco_meios e
atena/ops/mensalidades_boleto.py.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import atena  # noqa: F401  (fuso BRT)
from atena.ontologia.servico import Ontologia
from atena.agentes.cerebro import _bloco_meios

o = Ontologia()
ok = 0


def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1
    print("  ok", msg)


c0360 = o.curso("FEQ-0360")
check("boleto" in c0360["plano"]["mensalidades_meios"]
      and "cartão" in c0360["plano"]["taxa_meios"], "0360: taxa aceita cartão, mensalidade só boleto")
check(o.curso("FEQ-1150")["plano"]["mensalidades_meios"] == "", "1150 fica de fora (à vista, aguarda secretaria)")
check(o.curso("FCA-1300")["plano"]["mensalidades_meios"] == "", "FCA-1300 fora (aceita cartão nas mensalidades)")

b = _bloco_meios({"curso": c0360})
check("Mensalidades podem ser pagas com: somente boleto" in b, "prompt separa mensalidades da taxa")
check("NÃO tem desconto para pagamento à vista" in b, "0360 sem desconto à vista no prompt")
check("NÃO tem desconto para pagamento à vista" not in _bloco_meios({"curso": o.curso("FEQ-0480")}),
      "0480 mantém o desconto à vista")

print(f"test_meios_pagamento: {ok} checks ok")
