"""Home de cursos-extensao.feq.unicamp.br (espelho estático, specs/17 §3d).

O desenho está em atena/web/home/home.html (linguagem do portal do PET EQ: P&ID animado,
lente, carrossel, manifesto, depoimentos em fileiras); aqui
só se preenche cada {{CHAVE}} com a ontologia: cursos abertos, preço, prazo, horas,
professores e depoimentos. O tick horário regenera, então prazo vencido ou preço
novo chegam sozinhos. Nada de número escrito à mão no template.
"""
import datetime
import hashlib
import html
import pathlib
import re
import shutil

from atena.growth import ponte as P
from atena.core.contatos import INSTAGRAM

RAIZ = pathlib.Path(__file__).resolve().parents[1] / "web" / "home"
TEMPLATE = RAIZ / "home.html"
PID = RAIZ / "pid.svg"          # o P&ID do hero, rotulado para a FEQ
ESPEC = "Formação de Especialistas"
_UP = P._UPLOADS

# Três professores da FEQ com retrato de estúdio (foto e cargo já publicados nas páginas
# dos cursos — PROFESSOR_FOTOS/PROFESSOR_BIO). Edneu e Eduardo saíram em 10/12/2026: fotos fracas.
PROFESSORES = ["Flavio Vasconcelos da Silva", "Leonardo Vasconcelos Fregolente",
               "Savio Souza Venancio Vianna"]
# O depoimento em destaque e o número que ele mesmo traz (quote-stat). Some se o texto
# sair da ontologia: o número nunca aparece sem a frase que o sustenta.
DEPOIMENTO = {"nome": "Juliana Panizza", "trecho": "Dois meses depois", "stat": "2 meses",
              "stat_n": 2, "stat_un": "meses", "stat_txt": "do fim do curso ao emprego de analista de projetos"}
# A última linha do título ("para quem trabalha com …") alterna entre as áreas dos cursos
# abertos; sob a lente, a foto do curso. Curso aberto sem área aqui fica fora do hero (e só dele).
AREAS = {
    "FEQ-0480": "inteligência artificial", "FEQ-0360": "segurança de processos",
    "FEQ-1000": "processos químicos", "FEQ-0670": "simulação molecular",
    "FEQ-0295": "reservatórios", "FEQ-0331": "análise de riscos",
    "FEQ-0580": "otimização", "FEQ-0499": "eficiência energética",
    "FEQ-1150": "controle de processos",
}
FOTO_FECHO = f"{_UP}/2024/01/engenharia-de-processos-1.jpg"
LOGO = P.LOGO_URL_DEFAULT
CREDITOS = "Fotos: FEQ Unicamp"


def _e(v):
    # travessão dos cargos ("Engenheiro — Petrobras") vira vírgula: a página tem o seu ritmo
    return html.escape(str(v or "").replace(" — ", ", "), quote=True)


def _preco(c):
    """Mesma ordem do card antigo da home: oferta promocional > parcelado > à vista."""
    pr, p = (c.get("promocao") or {}), (c.get("plano") or {})
    o = (pr.get("ofertas") or [{}])[0]
    if o.get("n") and o.get("valor_parcela"):
        return f'{o["n"]}x de {P._moeda(o["valor_parcela"])}'
    if p.get("n") and p.get("valor_parcela"):
        return f'{p["n"]}x de {P._moeda(p["valor_parcela"])}'
    if p.get("a_vista"):
        return f'{P._moeda(p["a_vista"])} à vista'
    return ""


def _cursos(g, ont, hoje):
    out = []
    for m in g.cursos():
        try:
            c = P._plano_exibicao(ont.curso(m["curso"]) or {})
            cap = ont.captavel(m["curso"], hoje) or {}
        except Exception:
            continue
        out.append({"m": m, "c": c, "codigo": m["curso"], "aberto": bool(cap.get("captavel")),
                    "recuperavel": bool(cap.get("recuperavel")),
                    "url": f'/{P.slug_lp(m["curso"], m["turma"])}/',
                    "nome": c.get("nome") or m["curso"], "horas": c.get("carga_horas")})
    # abertos primeiro; dentro deles, o prazo mais próximo primeiro
    return sorted(out, key=lambda k: (not k["aberto"], k["c"].get("inscricoes_fim") or "9"))


def _prazo(k):
    if k["c"].get("continuo"):
        return "inscrições contínuas"
    d = P._ddmm(k["c"].get("inscricoes_fim"))
    return f"inscrições até {d}" if d else ""


def _faixa(hs):
    hs = sorted(h for h in hs if h)
    return (hs[0], hs[-1]) if hs else ("", "")


def _situacao(k):
    """Os três estados da spec 17 §3d: preço só com turma aberta."""
    if k["aberto"]:
        return _preco(k["c"])
    return "Fora do prazo: peça uma vaga" if k["recuperavel"] else "Lista de espera"


def _tipo(k):
    t = k["c"].get("tipo") or ""
    return "Formação de especialistas" if t == ESPEC else ("Difusão" if "Difus" in t else "Extensão")


def _grupos(k):
    g = ["especialistas" if k["c"].get("tipo") == ESPEC else "extensao"]
    if not k["aberto"] and not k["recuperavel"]:
        g.append("espera")
    return " ".join(g)


def _card(k):
    c = k["c"]
    img = P.CURSO_IMAGEM.get(k["codigo"], FOTO_FECHO)
    tags = "".join(f"<li>{_e(t)}</li>" for t in (_tipo(k), f'{k["horas"]} horas' if k["horas"] else "") if t)
    if k["aberto"]:
        status = f'<span class="status" data-status="aberto">{_e(_prazo(k).capitalize())}</span>'
    else:
        status = f'<span class="status">{_e(_situacao(k))}</span>'
    return (f'        <li class="cf-slide" data-cf-slide data-name="{_e(k["nome"])}" data-grupos="{_grupos(k)}">'
            f'<article class="card"><div class="card-media"><img src="{img}" alt="" loading="lazy" draggable="false"></div>'
            f'<div class="card-body"><ul class="tags">{tags}</ul><h3>{_e(k["nome"])}</h3>'
            f'<p class="preco">{_e(_situacao(k)) if k["aberto"] else ""}</p>'
            f'<p class="fatos">{_e(c.get("formato_aulas_resumo") or "")}</p>'
            f'<div class="card-foot">{status}<a href="{k["url"]}" draggable="false">Ver o curso'
            f'<span class="visually-hidden"> {_e(k["nome"])}</span></a></div></div></article></li>')


def _hero(abertos):
    """Frase do título, foto sob a lente e atalho do curso: um trio por curso aberto com área."""
    itens = [k for k in abertos if k["codigo"] in AREAS]
    frases, fotos, chips = [], [], []
    for i, k in enumerate(itens):
        on = " is-on" if i == 0 else ""
        img = P.CURSO_IMAGEM.get(k["codigo"], FOTO_FECHO)
        frases.append(f'            <span class="phrase{on}" data-phrase>{_e(AREAS[k["codigo"]])}.</span>')
        fotos.append(f'      <div class="photo{on}" data-photo><img src="{img}" alt="" data-hero '
                     f'loading="{"eager" if i == 0 else "lazy"}"></div>')
        chips.append(f'        <a class="chip-curso{on}" data-chip href="{k["url"]}"><b>{_e(k["codigo"])}</b>'
                     f'{_e(_prazo(k))} →<span class="visually-hidden">: {_e(k["nome"])}</span></a>')
    return itens, "\n".join(frases), "\n".join(fotos), "\n".join(chips)


def _professores():
    out = []
    for n in PROFESSORES:
        foto, bio = P.PROFESSOR_FOTOS.get(n), P.PROFESSOR_BIO.get(n) or {}
        if not foto:
            continue
        nome = re.sub(r"\s*\(.*?\)", "", n)
        out.append(f'        <li class="prof"><div class="prof-foto"><img src="{foto}" alt="{_e(nome)}" loading="lazy"></div>'
                   f'<strong>{_e(nome)}</strong><span>{_e(bio.get("cargo"))}</span></li>')
    return "\n".join(out)


def _citacao(texto, limite=40, desde=""):
    """Trecho de até `limite` palavras, cortado em fim de frase (com reticências se cortou).
    `desde`: começa na frase que contém esse trecho (o número do destaque tem de estar à vista)."""
    frases = re.split(r"(?<=[.!?])\s+", texto.strip())
    i = next((n for n, f in enumerate(frases) if desde and desde in f), 0)
    antes, frases = ("… " if i else ""), frases[i:]
    out = []
    for f in frases:
        if len(" ".join(out + [f]).split()) > limite:
            break
        out.append(f)
    if not out:
        return antes + " ".join(frases[0].split()[:limite]) + "…"
    return antes + " ".join(out) + ("" if len(out) == len(frases) else " …")


def _depoimentos(cursos):
    vistos, todos = set(), []
    for k in cursos:
        for d in k["c"].get("depoimentos") or []:
            if d.get("nome") and d.get("texto") and d["nome"] not in vistos:
                vistos.add(d["nome"])
                todos.append(d)
    return todos


def _destaque(deps):
    alvo = DEPOIMENTO
    for d in deps:
        if d["nome"] == alvo["nome"] and d.get("foto") and alvo["trecho"] in d["texto"]:
            return ('    <div class="container featured">'
                    f'<figure><blockquote>{_e(_citacao(d["texto"], desde=alvo["trecho"]))}</blockquote>'
                    f'<figcaption class="person"><img src="{d["foto"]}" alt="" width="56" height="56" loading="lazy">'
                    f'<span><strong>{_e(d["nome"])}</strong><span>{_e(d.get("cargo"))}</span></span></figcaption></figure>'
                    f'<dl class="big-stat"><dt>{_e(alvo["stat_txt"])}</dt>'
                    f'<dd data-count="{alvo["stat_n"]}" data-suffix=" {alvo["stat_un"]}">{_e(alvo["stat"])}</dd></dl></div>')
    return ""


def _marquees(deps):
    outros = [d for d in deps if d["nome"] != DEPOIMENTO["nome"]]
    if not outros:
        return ""

    def card(d):
        foto = f'<img src="{d["foto"]}" alt="" loading="lazy">' if d.get("foto") else ""
        return (f'<li class="mcard"><blockquote>“{_e(_citacao(d["texto"], 32))}”</blockquote>'
                f'<p class="who">{foto}<span><strong>{_e(d["nome"])}</strong><span>{_e(d.get("cargo"))}</span></span></p></li>')

    def row(lista, rev):
        cards = "".join(card(d) for d in lista)
        return (f'      <div class="row{" row--rev" if rev else ""}"><ul class="track">{cards}</ul>'
                f'<ul class="track" aria-hidden="true">{cards}</ul></div>')
    # ponytail: as duas fileiras levam todos os depoimentos (a 2ª em ordem inversa): com 6 cartões,
    # metade por fileira não cobre uma tela de 1920px e a fileira mostraria um buraco no loop
    return row(outros, False) + "\n" + row(outros[::-1], True)


def _faq(cursos):
    abertos = [k for k in cursos if k["aberto"]]
    sem_grad = [k["codigo"] for k in abertos if k["c"].get("requisito") in ("medio", "nenhum")]
    taxa = {}
    for k in abertos:
        t = (k["c"].get("plano") or {}).get("taxa")
        if t:
            taxa.setdefault(k["c"].get("tipo") == ESPEC, set()).add(P._moeda(t))
    req = "Na formação de especialistas e na maioria dos cursos de extensão, sim: graduação concluída em qualquer área."
    if sem_grad:
        req += f" Aceitam ensino médio: {', '.join(sem_grad)}."
    tx = []
    if taxa.get(False):
        tx.append(f"{' ou '.join(sorted(taxa[False]))} nos cursos de extensão e difusão")
    if taxa.get(True):
        tx.append(f"{' ou '.join(sorted(taxa[True]))} na formação de especialistas")
    itens = [
        ("Preciso ter graduação para fazer o curso?", req),
        ("As aulas do curso são ao vivo?", "Todos os cursos são a distância. Parte deles tem aulas ao vivo, que ficam "
         "gravadas; outros são só gravados. O formato de cada um está na página do curso."),
        ("Quanto custa a inscrição no curso?", f"A taxa é de {' e de '.join(tx)}. O curso é pago em boletos "
         "mensais ou à vista, com os valores na página dele." if tx else
         "A taxa e os valores de cada curso estão na página dele."),
        ("Que documento o curso dá no fim?", "A Extecamp, a escola de extensão da Unicamp, emite o certificado. "
         "Os cursos de difusão dão uma declaração de frequência."),
    ]
    return "\n".join(f'        <details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>' for q, a in itens)


def _rodape(esp, ext):
    def col(titulo, links):
        lis = "".join(f'<li><a href="{u}">{_e(t)}</a></li>' for t, u in links)
        return f'    <div class="footer-col"><h3>{titulo}</h3><ul>{lis}</ul></div>'
    return "\n".join([
        col("Formação de especialistas", [(k["codigo"], k["url"]) for k in esp[:4]]),
        col("Extensão", [(k["codigo"], k["url"]) for k in ext if k["aberto"]][:5]),
        col("A Extensão", [("Como funciona", "#como-funciona"), ("Professores", "#professores"),
                           ("Ex-alunos", "#depoimentos"), ("Dúvidas", "#duvidas")]),
        col("Contato", [("Secretaria", "/contatos/"), ("Instagram", f"https://www.instagram.com/{INSTAGRAM.lstrip('@')}/")]),
    ])


def render(g, ont, hoje=None, head_extra="", body_extra=""):
    hoje = hoje or datetime.date.today()
    cursos = _cursos(g, ont, hoje)
    esp = [k for k in cursos if k["c"].get("tipo") == ESPEC]
    ext = [k for k in cursos if k["c"].get("tipo") != ESPEC]
    abertos = [k for k in cursos if k["aberto"]]
    h_min, h_max = _faixa(k["horas"] for k in abertos)
    e_min, e_max = _faixa(k["horas"] for k in esp if k["aberto"])
    x_min, x_max = _faixa(k["horas"] for k in ext if k["aberto"])
    itens, frases, fotos, chips = _hero(abertos)
    assert itens, "home: nenhum curso aberto com área em AREAS (o título do hero ficaria sem frase)"
    datados = sorted(k["c"]["inscricoes_fim"] for k in abertos
                     if not k["c"].get("continuo") and k["c"].get("inscricoes_fim"))
    lede = []
    if e_min:
        lede.append(f"formação de especialistas, de {e_min} a {e_max} horas")
    if x_min:
        lede.append(f"cursos de extensão e difusão, de {x_min} a {x_max} horas")
    deps = _depoimentos(cursos)
    vals = {
        "HEAD_EXTRA": head_extra, "BODY_EXTRA": body_extra, "LOGO": LOGO,
        "PID": PID.read_text().strip(),
        "N_ABERTOS": len(abertos), "N_ESP": len([k for k in esp if k["aberto"]]),
        "H_MIN": h_min, "H_MAX": h_max,
        "FRASES": frases, "HERO_FOTOS": fotos, "HERO_CHIPS": chips,
        "AREAS_TXT": ", ".join(AREAS[k["codigo"]] for k in itens),
        "CURSOS_LEDE": (" e ".join(lede).capitalize() + ". Arraste para ver todos.") if lede else "",
        "CARDS": "\n".join(_card(k) for k in cursos),
        "PROFS": _professores(),
        "DESTAQUE": _destaque(deps), "MARQUEES": _marquees(deps),
        "FAQ": _faq(cursos),
        "CLOSE_LINE": (f"Inscrições abertas em {len(abertos)} cursos; o próximo prazo termina em "
                       f"{P._ddmm(datados[0])}." if datados else f"Inscrições abertas em {len(abertos)} cursos."),
        "FOOTER_COLS": _rodape(esp, ext), "ANO": hoje.year, "CREDITOS": CREDITOS,
        # o CSS/JS mudam sem mudar de nome: o hash do conteúdo fura o cache do visitante
        "V": hashlib.sha1(b"".join((RAIZ / "kit" / f).read_bytes() for f in ("home.css", "home.js"))).hexdigest()[:8],
    }
    out = TEMPLATE.read_text()
    for k, v in vals.items():
        out = out.replace("{{%s}}" % k, str(v))
    faltou = re.findall(r"\{\{[A-Z_0-9]+\}\}", out)
    assert not faltou, f"home: chaves sem valor {faltou}"
    return out


_IMG_RE = re.compile(r'<img ([^>]*?)src="(/wp-content/uploads/[^"]+)"([^>]*)>')


def otimizar_imagens(html_txt, saida, largura=900):
    """Cópias leves das fotos do WordPress (a risk.png tem 2 MB) em assets/img/otm, com
    width/height no <img> (sem salto de layout). Foto que não está no espelho fica como está."""
    from PIL import Image
    saida, otm = pathlib.Path(saida), pathlib.Path(saida) / "assets" / "img" / "otm"
    otm.mkdir(parents=True, exist_ok=True)

    def troca(m):
        antes, src, depois = m.groups()
        orig = saida / src.lstrip("/")
        if not orig.exists():
            return m.group(0)
        if orig.stat().st_size < 150_000:          # logo e retratos já leves: só ganham width/height
            if "width=" in antes + depois:
                return m.group(0)
            w, h = Image.open(orig).size
            return f'<img {antes}src="{src}" width="{w}" height="{h}"{depois}>'
        destino = otm / f"{orig.stem}-{orig.suffix.lstrip('.')}.jpg"   # offshore.jpg ≠ offshore.webp
        if not destino.exists() or destino.stat().st_mtime < orig.stat().st_mtime:
            im = Image.open(orig)
            im = im.convert("RGBA") if im.mode in ("P", "LA") else im
            if im.mode == "RGBA":                       # PNG com transparência: fundo branco
                fundo = Image.new("RGB", im.size, "white")
                fundo.paste(im, mask=im.split()[-1])
                im = fundo
            im = im.convert("RGB")
            im.thumbnail((largura, largura))
            im.save(destino, "JPEG", quality=80, optimize=True, progressive=True)
        w, h = Image.open(destino).size
        dim = "" if "width=" in antes + depois else f' width="{w}" height="{h}"'
        return f'<img {antes}src="/assets/img/otm/{destino.name}"{dim}{depois}>'
    return _IMG_RE.sub(troca, html_txt)


def copiar_assets(saida):
    """A kit da página (CSS/JS/fotos) vai junto: o Caddy serve /assets/ do espelho."""
    destino = pathlib.Path(saida) / "assets"
    shutil.copytree(RAIZ / "kit", destino, dirs_exist_ok=True)


if __name__ == "__main__":   # auto-checagem: python3 -m atena.growth.home
    assert _citacao("Um dois. Três quatro.", 3) == "Um dois. …"
    assert _citacao("Curta.") == "Curta."
    assert _citacao("A b. Dois meses c. D e.", 4, desde="Dois meses") == "… Dois meses c. …"
    assert _situacao({"aberto": False, "recuperavel": True, "c": {}}).startswith("Fora do prazo")
    assert _situacao({"aberto": False, "recuperavel": False, "c": {}}) == "Lista de espera"
    # a FEQ não usa "especialização" (soa lato sensu): o termo é "formação de especialistas"
    assert "specializa" not in TEMPLATE.read_text()
    assert _citacao(" ".join(["x"] * 50), 40).endswith("…")
    from atena.growth.db import Growth
    from atena.ontologia.servico import Ontologia
    h = render(Growth(), Ontologia())
    assert "[" not in re.sub(r"<[^>]+>|<script.*?</script>", "", h, flags=re.S), "colchete vira placeholder na kit"
    print("home ok:", len(h), "bytes")
