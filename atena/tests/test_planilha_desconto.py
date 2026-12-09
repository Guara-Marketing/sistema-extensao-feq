#!/usr/bin/env python3
"""Planilha de inscritos com desconto (FEQ-0480): só quem a Extecamp mostra inscrito
dentro da promoção, com o percentual certo para a forma de pagamento, e nada sem token."""
import os
import sys
import json
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ["WHATSAPP_TOKEN"] = ""
os.environ["PLANILHA_TOKEN"] = "segredo-teste"
import atena.core.estado as _E
_E.DEFAULT_DB = tempfile.mktemp(suffix=".db")
import atena.api.app as A


def _aluno(cid, nome, aba, desde, forma=None, curso="FEQ-0480"):
    A.EST.upsert_lead(cid, nome=nome, telefone="", curso=curso, fase="Inscrito",
                      extecamp_json=json.dumps({"aba": aba, "curso": curso, "turma": "009",
                                                "desde": desde}))
    if forma:
        A.GRW.add_inscricao(cid, curso, "009", json.dumps({"forma_pagamento": forma}))


def test_vazio_diz_que_esta_vazio():
    """Sem inscrição no período a rota responde a frase, não um arquivo vazio: na
    planilha, o IFERROR passa a significar só 'não conseguiu buscar'."""
    r = A.app.test_client().get("/planilha/feq-0480-desconto.tsv?t=segredo-teste")
    assert r.get_data(as_text=True).startswith("Nenhuma inscrição no FEQ-0480 desde 26/11/2026"), r.get_data(as_text=True)


def test_lista_da_promocao():
    _aluno("p1", "Ana Parcelada", "inscritos", "28/11/2026 10:00:00",
           "19 PARCELA(S) DE R$ 799,90 ATRAVÉS DE BOLETO BANCÁRIO")
    _aluno("p2", "Bia Vista", "matriculados", "27/11/2026 09:00:00",
           "01 PARCELA(S) DE R$ 13.987,39 À VISTA, ATRAVÉS DE BOLETO BANCÁRIO")
    _aluno("p3", "Caio Direto (DEFICIENCIA FISICA, OBS.)", "inscritos", "01/12/2026 08:00:00")
    _aluno("x1", "Antes da Promo", "inscritos", "24/11/2026 08:29:19")
    _aluno("x2", "Cancelou", "cancelados", "29/11/2026 08:00:00")
    _aluno("x3", "Outro Curso", "inscritos", "29/11/2026 08:00:00", curso="FEQ-1000")
    c = A.app.test_client()
    assert c.get("/planilha/feq-0480-desconto.tsv").status_code == 404
    assert c.get("/planilha/feq-0480-desconto.tsv?t=errado").status_code == 404
    linhas = [l.split("\t") for l in
              c.get("/planilha/feq-0480-desconto.tsv?t=segredo-teste").get_data(as_text=True).splitlines()]
    assert [l[0] for l in linhas] == ["Bia Vista", "Ana Parcelada", "Caio Direto"], linhas
    assert linhas[0][2] == "15% (à vista)" and linhas[1][2] == "7,64% (parcelado)", linhas
    assert linhas[2][2] == "7,64% se parcelado · 15% se à vista", linhas
    assert all(l[1] == "FEQ-0480" for l in linhas)


if __name__ == "__main__":
    test_vazio_diz_que_esta_vazio()
    test_lista_da_promocao()
    print("2/2 passaram.")
