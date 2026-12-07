#!/usr/bin/env python3
"""Insere o FCA-1300 (Gestão Tributária, Faculdade de Ciências Aplicadas) no catálogo
(07/12/2026, pedido do Vitor). Curso FORA da FEQ com LP própria
(https://fca1300.extensaounicamp.com.br) — specs/08 § "Cursos fora da FEQ".

Fonte ÚNICA dos dados: a LP aprovada pelo Vitor. Nada aqui é inferido — o que a LP não
diz (taxa de inscrição, início das inscrições, descontos) fica fora do grafo, e o agente
responde "consultar a coordenação" em vez de inventar.

Roda igual na semente local e no VPS (as duas ontologias recebem a MESMA edição):
    python3 atena/ops/inserir_fca1300.py              # mostra o diff, não grava
    python3 atena/ops/inserir_fca1300.py --aplicar    # grava via Versionamento (rollback ok)
Idempotente: se o FCA-1300 já existe, substitui pelo registro abaixo.
Depois de aplicar no VPS: `sudo systemctl restart atena` (o app relê a ontologia no boot).
"""
import sys
import json
import difflib
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from atena.ontologia.versionamento import Versionamento
from atena.ontologia import validacao

ONT = pathlib.Path(__file__).resolve().parents[1] / "ontologia"

CODIGO = "FCA-1300"

# Termos novos do @context (o catálogo de produção não é sobrescrito pelo deploy,
# então o próprio script os acrescenta).
CONTEXTO = {"formasPagamento": "feq:formasPagamento", "urlPaginaCurso": "feq:urlPaginaCurso"}

_MODULOS = [
    {"t": "Módulo 1 · Introdução à Gestão de Tributos · Tributos Indiretos",
     "s": ["Direito Tributário", "Fundamentos Econômicos da Tributação",
           "Controladoria no ambiente fiscal e tributário", "Matemática Financeira aplicada",
           "ICMS", "IPI", "PIS e Cofins", "ISSQN", "Imposto de Importação e Exportação",
           "Simples Nacional"]},
    {"t": "Módulo 2 · Gestão Tributária · Reforma Tributária",
     "s": ["Regras de Transição: benefícios fiscais atuais, saldo credor e acumulado",
           "Regras de Transição: IPTU, ITCMD, IPVA e IS", "Gestão de Tributos Indiretos (IBS/CBS)",
           "Imposto Seletivo", "Planejamento Tributário na Transição"]},
    {"t": "Módulo 3 · Gestão Tributária · Introdução e Tributos Diretos",
     "s": ["Contabilidade Introdutória e Tributária",
           "IRPJ e CSLL no Lucro Real, Presumido e Arbitrado",
           "Tributos sobre Transferências Patrimoniais e Sucessórias (ITBI e ITCMD)"]},
    {"t": "Módulo 4 · Gestão Tributária · Auditoria de Tributos e Tópicos Avançados",
     "s": ["SPED", "Auditoria de Tributos Diretos (ECD e ECF)",
           "Auditoria de Tributos Indiretos (EFD)", "Incentivos fiscais",
           "Reorganização societária", "Contencioso fiscal",
           "Práticas de planejamento tributário"]},
    {"t": "TCC · Trabalho de Conclusão de Curso",
     "s": ["Projeto Tributário orientado pelo coordenador do curso, Prof. Otávio Cabello"]},
]

CURSO = {
    "@id": f"feq:{CODIGO}",
    "@type": "feq:Especializacao",
    "codigo": CODIGO,
    "nome": "Gestão Tributária",
    "modalidade": "A distância (100% online, aulas ao vivo)",
    "horarioAula": "terças e quintas 19h-22h",
    "formatoAulasResumo": "Aulas 100% online ao vivo",
    "formatoAulasDetalhe": ("Aulas 100% online ao vivo às terças e quintas-feiras, das 19h00 às "
                            "22h00, com corpo docente formado por pesquisadores e referências do "
                            "mercado. Portal exclusivo no ambiente Moodle/Unicamp para apoio às "
                            "atividades; a frequência é controlada pelo acesso ao Google Meet."),
    "professorResponsavel": "Otávio Gomes Cabello",
    "professoresAdicionais": [
        "Luciana Grillo", "Rodrigo Frota", "Carmine Rullo",
        "Evandro José Pereira Ferrero", "Arnaldo Marques de Oliveira Neto",
        "Caio Augusto Takano", "Cristiano Morini", "Daniel Henrique Dario Capitani",
        "Giovana Gubert Carrer", "Josué Pereira", "Márcio Maciel de Moraes",
        "Johan Hendrik Poker", "Marco Antônio Figueiredo Milani", "Rogerio Bezerra Ramos",
        "Silvio Hiroshi Nakao", "Alexandre Evaristo Pinto", "Bruno Figlioli", "Angelica Pigola",
    ],
    "publicoAlvo": ("Profissionais das áreas de contabilidade, administração, economia, direito, "
                    "engenharia e profissionais que atuam na área tributária ou afins."),
    "certificacao": ("Certificado de FORMAÇÃO DE ESPECIALISTA emitido pela Unicamp, através de "
                     "sua Diretoria Acadêmica (DAC), para o aluno aprovado."),
    "requisito": {"@type": "feq:RequisitoAcademico", "nivelMinimo": "feq:superiorCompleto"},
    "cargaHoraria": {"@type": "feq:Duracao", "horas": 362},
    "vagasMax": 40,
    "janelaInscricao": {"@type": "feq:JanelaTemporal", "fim": "2027-02-19"},
    "janelaOferecimento": {"@type": "feq:JanelaTemporal", "inicio": "2027-03-02", "fim": "2028-09-30"},
    "planoPagamento": {
        "@type": "feq:PlanoPagamento",
        "numParcelas": 20,
        "valorParcela": "625.72",
        "aVista": "12514.39",
        "formasPagamento": ("20 parcelas de R$ 625,72 no boleto bancário, com a primeira parcela "
                            "vencendo em 25/02/2027; ou R$ 12.514,39 em até 12 parcelas no cartão "
                            "de crédito; ou R$ 12.514,39 à vista, no boleto bancário (vencimento "
                            "25/02/2027) ou no cartão de crédito."),
    },
    "urlExtecamp": f"https://ins.extecamp.unicamp.br/curso/inscricao/{CODIGO}/013",
    "urlPaginaCurso": "https://fca1300.extensaounicamp.com.br/",
    "objetivo": ("Considerando o cenário tributário brasileiro o curso de especialização em Gestão "
                 "Tributária da Unicamp foi concebido para profissionais terem competência e "
                 "habilidades para lidar com o dinamismo, a complexidade e as oportunidades emergidas "
                 "da legislação tributária. O curso não é voltado apenas para ensinamentos das normas "
                 "tributárias de todos os principais tributos, mas também objetiva capacitar gestores "
                 "tributários capazes de aplicar uma gestão tributária plena, seja na eliminação ou "
                 "mitigação de riscos tributários ou no aproveitamento de redução e otimização de "
                 "tributos."),
    "conteudoProgramatico": ("4 módulos + TCC: (1) Introdução à Gestão de Tributos · Tributos "
                             "Indiretos; (2) Gestão Tributária · Reforma Tributária (IBS/CBS, Imposto "
                             "Seletivo e regras de transição); (3) Gestão Tributária · Introdução e "
                             "Tributos Diretos; (4) Gestão Tributária · Auditoria de Tributos e Tópicos "
                             "Avançados; TCC: Projeto Tributário orientado pelo coordenador. A Reforma "
                             "Tributária está em todas as disciplinas, com um módulo dedicado aos novos "
                             "tributos. Métodos: oficinas e exercícios práticos, aulas expositivas, "
                             "análise de casos reais de empresas, palestras com profissionais do "
                             "mercado, dinâmicas de discussão em grupo e seminários apresentados pelos "
                             "alunos."),
    "programaDetalheJson": json.dumps(_MODULOS, ensure_ascii=False),
    "avaliacaoTexto": ("Ser aprovado em todos os módulos, com forma de avaliação definida pelo "
                       "professor responsável (nota mínima 7,0 numa escala de 0 a 10); elaborar um TCC "
                       "ao final do curso, um Projeto Tributário orientado pelo coordenador do curso, "
                       "Prof. Otávio Cabello; ter frequência mínima de 75% em cada disciplina, "
                       "controlada pelo acesso dos estudantes ao ambiente do Google Meet."),
    "plataformaAula": "Google Meet (aulas ao vivo) e Moodle/Unicamp (portal de apoio)",
    "insightVenda": ("Curso da FACULDADE DE CIÊNCIAS APLICADAS (FCA, Limeira), não da Extensão FEQ. "
                     "Gancho: a Reforma Tributária (IBS, CBS, Imposto Seletivo) chegou e há um módulo "
                     "dedicado a ela. Turma reduzida (40 vagas), aulas ao vivo ter/qui 19h-22h. LP "
                     "própria (fca1300.extensaounicamp.com.br) que leva direto ao formulário da "
                     "Extecamp; NÃO temos acesso ao ADM Cursos da FCA — não há como verificar a "
                     "inscrição: pergunte ao lead se concluiu. Contato oficial: Extensão FCA, "
                     "extensao@fca.unicamp.br, (19) 3701-6757."),
    "wasDerivedFrom": "feq:fonteFca1300",
}


def patch(texto):
    d = json.loads(texto)
    for k, v in CONTEXTO.items():
        d["@context"].setdefault(k, v)
    g = [c for c in d["@graph"] if c.get("codigo") != CODIGO]
    g.append(CURSO)
    d["@graph"] = g
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    v = Versionamento()
    antes = v.catalogo.read_text(encoding="utf-8")
    depois = patch(antes)
    sys.stdout.writelines(difflib.unified_diff(
        json.dumps(json.loads(antes), ensure_ascii=False, indent=2).splitlines(True),
        depois.splitlines(True), "antes", "depois", n=1))
    ok, txt = validacao.validar(validacao.grafo_de_catalogo(json.loads(depois), ONT / "vocabulario.ttl"),
                                shapes_path=ONT / "shapes.ttl")
    print(f"\nSHACL: {'conforme' if ok else 'NÃO conforme'}")
    if not ok:
        print(txt[:2000])
        sys.exit(1)
    if "--aplicar" in sys.argv:
        print(v.aplicar(depois, "vitor", f"insere {CODIGO} (Gestão Tributária, FCA) — LP externa"))
