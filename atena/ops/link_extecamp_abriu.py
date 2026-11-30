#!/usr/bin/env python3
"""O link público da Extecamp abriu: tira `urlInscricaoLead` do curso, e o agente volta a
mandar o link da Extecamp (`urlExtecamp`) em vez da LP (specs/08, "Link que o agente envia").

Roda igual na semente local e no VPS:
    python3 atena/ops/link_extecamp_abriu.py FEQ-1000              # mostra o diff, não grava
    python3 atena/ops/link_extecamp_abriu.py FEQ-1000 --aplicar    # grava via Versionamento
Depois de aplicar no VPS: `sudo systemctl restart atena` (o app relê a ontologia no boot).
"""
import sys
import json
import difflib
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from atena.ontologia.versionamento import Versionamento


def patch(texto, curso):
    d = json.loads(texto)
    c = next(x for x in d["@graph"] if x.get("@id") == f"feq:{curso}")
    # sem link da Extecamp no curso, tirar o campo deixaria o agente sem link nenhum
    assert "/curso/inscricao/" in c.get("urlExtecamp", ""), f"{curso} sem urlExtecamp de inscrição"
    c.pop("urlInscricaoLead", None)
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    curso = sys.argv[1].upper()
    v = Versionamento()
    antes = v.catalogo.read_text(encoding="utf-8")
    depois = patch(antes, curso)
    sys.stdout.writelines(difflib.unified_diff(
        json.dumps(json.loads(antes), ensure_ascii=False, indent=2).splitlines(True),
        depois.splitlines(True), "antes", "depois", n=1))
    if "--aplicar" in sys.argv:
        print(v.aplicar(depois, "vitor", f"{curso}: link público da Extecamp abriu, sai urlInscricaoLead"))
