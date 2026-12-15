#!/usr/bin/env python3
"""FEQ-0499 turma 006 e FEQ-0331 turma 005: o cadastro alcança a Extecamp (varredura
do ADM Cursos em 15/12/2026, links públicos conferidos abrindo o formulário).

- FEQ-0499: sai o alerta "sem turma aberta"; entram link, janela de inscrição, vagas
  (mín. 20 / máx. 40) e o 1º boleto. A LP deixa o modo lista de espera.
- FEQ-0331: 004 -> 005 (inscrições desde 25/11/2026); sai `urlInscricaoLead`, então o
  agente volta a mandar o link da Extecamp em vez da LP.
Nos dois, `cursos_metas` passa à turma nova (zera a contagem da turma anterior).

Roda igual na semente local e no VPS:
    python3 atena/ops/turmas_0499_0331.py              # mostra o diff, não grava
    python3 atena/ops/turmas_0499_0331.py --aplicar    # grava via Versionamento + Growth
Depois de aplicar no VPS: `sudo systemctl restart atena` (o app relê a ontologia no boot);
o tick horário republica as duas LPs.
"""
import sys
import json
import difflib
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from atena.ontologia.versionamento import Versionamento

URL = "https://ins.extecamp.unicamp.br/curso/inscricao/{}/{}"
TURMAS = {   # dados lidos de curso.asp / inscritos.asp no ADM Cursos
    "FEQ-0499": {"turma": "006", "insc": ("2026-08-20", "2027-02-06"),
                 "aulas": ("2027-03-06", "2027-05-22"), "vagas": (20, 40), "boleto": "2027-02-07"},
    "FEQ-0331": {"turma": "005", "insc": ("2026-11-25", "2027-02-11"),
                 "aulas": ("2027-02-26", "2027-08-01"), "vagas": (15, 60), "boleto": "2027-02-12"},
}


def patch(texto):
    d = json.loads(texto)
    for curso, t in TURMAS.items():
        c = next(x for x in d["@graph"] if x.get("@id") == f"feq:{curso}")
        c["urlExtecamp"] = URL.format(curso, t["turma"])
        c["janelaInscricao"] = {"@type": "feq:JanelaTemporal", "inicio": t["insc"][0], "fim": t["insc"][1]}
        c["janelaOferecimento"] = {"@type": "feq:JanelaTemporal", "inicio": t["aulas"][0], "fim": t["aulas"][1]}
        c["vagasMin"], c["vagasMax"] = t["vagas"]
        c["dataBoleto"] = t["boleto"]
        c.pop("alertaCatalogo", None)
        c.pop("urlInscricaoLead", None)
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    v = Versionamento()
    antes = v.catalogo.read_text(encoding="utf-8")
    depois = patch(antes)
    sys.stdout.writelines(difflib.unified_diff(
        json.dumps(json.loads(antes), ensure_ascii=False, indent=2).splitlines(True),
        depois.splitlines(True), "antes", "depois", n=1))
    if "--aplicar" in sys.argv:
        if depois != antes:
            print(v.aplicar(depois, "vitor", "FEQ-0499/006 e FEQ-0331/005 abertas na Extecamp"))
        from atena.growth.db import Growth
        g = Growth()
        for curso, t in TURMAS.items():
            print(curso, "cursos_metas:", g.set_oferecimento(curso, t["turma"], URL.format(curso, t["turma"])))
