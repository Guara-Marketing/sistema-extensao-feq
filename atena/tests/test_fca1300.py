#!/usr/bin/env python3
"""
FCA-1300 (Gestão Tributária, Faculdade de Ciências Aplicadas) — curso fora da FEQ com
LP própria (specs/08 § "Cursos fora da FEQ", 07/12/2026).

O que trava aqui:
  1. o código FCA é reconhecido em todo lugar (CODE_RE) e o agente se apresenta pela FCA;
  2. o contato da secretaria é o da FCA (sem afirmar WhatsApp não confirmado);
  3. o modal da LP entra pelo /webhook/ponte SEM estar em cursos_metas, grava CAPI Lead
     com o event_id do Pixel e devolve o formulário oficial da Extecamp;
  4. o lead da LP externa fica FORA da régua e da Verificação (não temos ADM Cursos da FCA);
  5. o agente não promete guia em PDF (não há identidade da FCA no guia) nem os 10% da FEQ.
"""
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

os.environ["ATENA_DEV"] = "1"
for k in ("META_ADS_TOKEN", "META_CAPI_TOKEN", "META_PIXEL_ID", "WHATSAPP_TOKEN"):
    os.environ[k] = ""

import atena  # noqa: F401  (fuso BRT)
from atena.ontologia.servico import Ontologia, CODE_RE, normalizar_codigo, instituicao_do_codigo
from atena.core.contatos import secretaria_texto, orientacao_matriculado, chave_secretaria
from atena.core.estado import Estado
from atena.agentes.ingestao import Ingestao
from atena.growth.db import Growth
from atena.growth.meta_ads import MetaAds
from atena.growth import ponte, funil
from atena.growth.pdf_guia import instituto
from atena.agentes import cerebro

ok = 0


def check(c, msg):
    global ok
    assert c, "FALHOU: " + msg
    ok += 1
    print("  ok:", msg)


ONT = Ontologia()
COD = "FCA-1300"

# 1) código e identidade -----------------------------------------------------------
achados = [normalizar_codigo(p, n) for p, n in
           CODE_RE.findall("Olá! Vim da página do curso FCA-1300 e quero saber mais.")]
check(achados == [COD], "CODE_RE reconhece FCA-1300 (texto do botão de WhatsApp da LP)")
check([normalizar_codigo(p, n) for p, n in CODE_RE.findall("fca 1300")] == [COD],
      "separador frouxo também vale para FCA")
check("Faculdade de Ciências Aplicadas" in instituicao_do_codigo(COD)
      and "FEQ" not in instituicao_do_codigo(COD), "agente se apresenta pela FCA, não pela FEQ")

# 2) catálogo ------------------------------------------------------------------------
c = ONT.curso(COD)
check(c is not None and c["tipo"] == "Formação de Especialistas", "FCA-1300 no catálogo como Formação de Especialistas")
check(c["plano"]["n"] == 20 and c["plano"]["valor_parcela"] == "625.72"
      and c["plano"]["a_vista"] == "12514.39", "20x R$ 625,72 · à vista R$ 12.514,39 (dados da LP)")
check(c["plano"]["taxa"] == "", "taxa de inscrição NÃO inventada (a LP não a publica)")
check("cartão de crédito" in c["plano"]["formas"] and "boleto" in c["plano"]["formas"],
      "meios da mensalidade declarados (boleto 20x, cartão 12x, à vista)")
check(c["url_inscricao"] == "https://ins.extecamp.unicamp.br/curso/inscricao/FCA-1300/013",
      "link de inscrição exatamente o da turma 013")
check(c["requisito"] == "superiorCompleto" and c["carga_horas"] == 362 and c["vagas"]["max"] == 40,
      "requisito superior completo · 362h · 40 vagas")
check(c["pagina_curso"] == "https://fca1300.extensaounicamp.com.br/", "página do curso exposta ao agente")
check(ONT.captavel(COD, __import__("datetime").date(2026, 12, 7))["captavel"],
      "captável em 07/12/2026 (inscrições até 19/02/2027)")

# 3) contatos ------------------------------------------------------------------------
check(chave_secretaria(COD) == "secretaria_fca" and chave_secretaria("ECO-1100") == "secretaria_ie"
      and chave_secretaria("FEQ-0480") == "secretaria", "secretaria escolhida pelo prefixo")
t = secretaria_texto(COD)
check("extensao@fca.unicamp.br" in t and "3701-6757" in t and "WhatsApp" not in t,
      "contato da FCA, sem chamar de WhatsApp um número não confirmado")
check("extfeq" not in orientacao_matriculado(COD), "matriculado do FCA-1300 não é mandado à secretaria da FEQ")

# 4) /webhook/ponte com LP externa ---------------------------------------------------
est, g, ads = Estado(":memory:"), Growth(":memory:"), MetaAds()
ing = Ingestao(est, ONT)
check(all(m["curso"] != COD for m in g.cursos()), "FCA-1300 fora de cursos_metas (sem WP, Growth nem coleta)")
eid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
r = ponte.processar({"nome": "Ana Tributos", "telefone": "(19) 98765-4321", "curso": COD,
                     "event_id": eid, "fbp": "fb.1.z", "ip": "10.0.0.9", "ua": "UA",
                     "url": "https://fca1300.extensaounicamp.com.br/?utm_source=fb",
                     "utm": {"utm_source": "fb", "utm_campaign": "fca1300"},
                     "optin_ciencia_mensalidade": True}, est, g, ads, ing, ont=ONT)
check(r["ok"] and r["externa"] and r["novo"] and r["aberto"], "lead da LP externa aceito (card novo, curso aberto)")
check(r["redirect"] == c["url_inscricao"], "devolve o formulário oficial da Extecamp como destino")
lead = est.get_lead(r["card_id"])
check(lead["curso"] == COD and lead["nome"] == "Ana Tributos" and lead["optin_fonte"] == "lp_fca1300",
      "card com curso, nome digitado e fonte lp_fca1300")
evs = g.eventos(card_id=r["card_id"])
check(len(evs) == 1 and evs[0]["tipo"] == "lp_externa", "evento de funil lp_externa (não etapa1/inicio_inscricao)")
check(funil.EVENTO_CAPI["lp_externa"] == "Lead" and evs[0]["capi"] == eid,
      "CAPI Lead com o MESMO event_id do Pixel (dedup navegador × servidor)")
check("lp_externa" not in funil.RECUPERAR_APOS_H, "fora da régua de recuperação (não há como verificar a inscrição)")
r2 = ponte.processar({"nome": "Ana Tributos", "telefone": "19987654321", "curso": COD},
                     est, g, ads, ing, ont=ONT)
check(r2["ok"] and r2["card_id"] == r["card_id"] and not r2["novo"],
      "reenvio do mesmo telefone não cria card novo (e não dispara 2º contato)")
check(len(g.eventos(card_id=r["card_id"])) == 1, "reenvio do modal não gera 2º Lead na Meta")
check(not ponte.processar({"telefone": "123", "curso": COD}, est, g, ads, ing, ont=ONT)["ok"],
      "telefone inválido recusado também na LP externa")
check(not ponte.processar({"telefone": "19987654300", "curso": "FCA-9999"}, est, g, ads, ing, ont=ONT)["ok"],
      "outro código FCA fora da lista de LPs externas é recusado")

# 5) prompt do agente ----------------------------------------------------------------
check(instituto(COD) is None, "sem guia em PDF da FCA (fail-closed, sem identidade da FEQ)")
mat = cerebro._bloco_material({"curso": c})
check("NÃO tem guia em PDF" in mat and c["pagina_curso"] in mat, "agente manda a página do curso em vez de prometer PDF")
check("anexo_guia=true" in cerebro._bloco_material({"curso": ONT.curso("FEQ-0480")}),
      "cursos da FEQ seguem com o guia em PDF")
desc = cerebro._bloco_descontos({"curso": c})
check("NÃO se aplica" in desc and "TODOS os cursos da Extensão FEQ dão 10%" not in desc,
      "os 10% de ex-aluno da FEQ não são prometidos no FCA-1300")
check("TODOS os cursos da Extensão FEQ dão 10%" in cerebro._bloco_descontos({"curso": ONT.curso("FEQ-0480")}),
      "regra dos 10% continua para a FEQ")

print(f"\ntest_fca1300: {ok} checks OK")
