"""
Inscritos com desconto promocional (planilha "Controle Divulgação Extensão FEQ Unicamp",
aba "Inscritos com Desconto - 2026/2027").

A secretaria precisa saber, por aluno, qual desconto lançar no termo/boletos: o valor
promocional não aparece no formulário da Extecamp (spec 11, `promocao.como_aplicar`).
Fonte da verdade da inscrição é a COLETA da Extecamp (`leads.extecamp_json`); a janela
e os percentuais vêm da `promocao` da ontologia — prorrogou a promoção, a planilha segue.

A planilha puxa isto com =IMPORTDATA (o Google atualiza sozinho, ~1h): nenhuma
credencial Google no VPS.
"""
import re
import json
import datetime

ABAS_INSCRITO = ("inscritos", "matriculados")      # cancelado não recebe desconto


def _pct(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",") + "%"


def percentuais(c):
    """(parcelado, à vista) em % sobre o valor de tabela, derivados das ofertas."""
    tab = float((c.get("plano") or {}).get("valor_parcela") or 0)
    parc = vista = None
    for o in (c.get("promocao") or {}).get("ofertas", []):
        if o.get("a_vista") and o.get("desconto_pct"):
            vista = float(o["desconto_pct"])
        elif o.get("n") and o.get("valor_parcela") and tab:
            parc = (1 - float(o["valor_parcela"]) / tab) * 100
    return parc, vista


def nome_limpo(nome):
    """A Extecamp às vezes traz observação da secretaria no nome ('FULANO (DEFICIÊNCIA…)'):
    a planilha mostra só o nome. Parêntese sem fechar corta até o fim."""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*(\)|$)", " ", nome or "")).strip()


def _data(desde):
    try:
        return datetime.datetime.strptime((desde or "")[:10], "%d/%m/%Y").date()
    except ValueError:
        return None


def linhas(est, grw, ont, curso="FEQ-0480"):
    """[(nome, curso, desconto)] de quem se inscreveu na Extecamp dentro da promoção."""
    c = ont.curso(curso)
    pr = c.get("promocao") or {}
    if not pr.get("inicio"):
        return []
    ini = datetime.date.fromisoformat(pr["inicio"])
    fim = datetime.date.fromisoformat(pr["fim"]) if pr.get("fim") else datetime.date.max
    parc, vista = percentuais(c)
    out = []
    for l in est.conn.execute("SELECT card_id, nome, extecamp_json FROM leads"
                              " WHERE extecamp_json LIKE ?", (f'%"{curso}"%',)).fetchall():
        e = json.loads(l[2] or "{}")
        d = _data(e.get("desde"))
        if e.get("curso") != curso or e.get("aba") not in ABAS_INSCRITO or not d or not ini <= d <= fim:
            continue
        ficha = grw.get_inscricao(l[0]) or {}
        forma = (json.loads(ficha.get("dados_json") or "{}").get("forma_pagamento") or "").upper()
        if "VISTA" in forma and vista is not None:
            desc = _pct(vista) + " (à vista)"
        elif forma and parc is not None:
            desc = _pct(parc) + " (parcelado)"
        else:   # inscreveu-se direto na Extecamp: a forma só aparece no termo
            desc = " · ".join(x for x in (parc is not None and _pct(parc) + " se parcelado",
                                          vista is not None and _pct(vista) + " se à vista") if x)
        out.append((d, nome_limpo(l[1]), curso, desc))
    return [r[1:] for r in sorted(out)]


def tsv(rows):
    return "".join("\t".join(str(c).replace("\t", " ") for c in r) + "\n" for r in rows)


if __name__ == "__main__":
    c = {"plano": {"valor_parcela": "866.09"},
         "promocao": {"ofertas": [{"n": 19, "valor_parcela": "799.90"},
                                  {"a_vista": "13987.39", "desconto_pct": 15}]}}
    p, v = percentuais(c)
    assert _pct(p) == "7,64%" and _pct(v) == "15%", (p, v)
    assert nome_limpo("EZEQUIAS CARNEIRO (DEFICIENCIA, APENAS SEQUELAS.)") == "EZEQUIAS CARNEIRO"
    assert nome_limpo("ANA (OBS) SILVA") == "ANA SILVA" and nome_limpo("BIA (sem fechar") == "BIA"
    assert _data("27/11/2026 10:00:01") == datetime.date(2026, 11, 27) and _data("") is None
    print("ok")
