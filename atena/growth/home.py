"""Home de cursos-extensao.feq.unicamp.br (espelho estático, specs/17 §3d).

O desenho está em atena/web/home/home.html (feito com o design-taste-frontend); aqui
só se preenche cada {{CHAVE}} com a ontologia: cursos abertos, preço, prazo, horas,
professores e depoimentos. O tick horário regenera, então prazo vencido ou preço
novo chegam sozinhos. Nada de número escrito à mão no template.
"""
import datetime
import html
import pathlib
import re
import shutil

from atena.growth import ponte as P
from atena.core.contatos import INSTAGRAM

RAIZ = pathlib.Path(__file__).resolve().parents[1] / "web" / "home"
TEMPLATE = RAIZ / "home.html"
ESPEC = "Formação de Especialistas"
_UP = P._UPLOADS

# Três professores da FEQ com retrato de estúdio (foto e cargo já publicados nas páginas
# dos cursos — PROFESSOR_FOTOS/PROFESSOR_BIO). Edneu e Eduardo saíram em 10/12/2026: fotos fracas.
PROFESSORES = ["Flavio Vasconcelos da Silva", "Leonardo Vasconcelos Fregolente",
               "Savio Souza Venancio Vianna"]
# O depoimento em destaque e o número que ele mesmo traz (quote-stat). Some se o texto
# sair da ontologia: o número nunca aparece sem a frase que o sustenta.
DEPOIMENTO = {"nome": "Juliana Panizza", "trecho": "Dois meses depois",
              "stat": "2 meses", "stat_txt": "do fim do curso ao emprego de analista de projetos"}
FOTO_FAQ = f"{_UP}/2024/07/offshore.jpg"
FOTO_DEPOIMENTO = f"{_UP}/2024/08/risk.png"   # o curso dela: confiabilidade e segurança de processos
FOTO_EXTENSAO = f"{_UP}/2025/05/microscopio-eletronico-766x1024-1.jpeg"
FOTO_PASSOS = (f"{_UP}/2025/08/engineer-working-on-chip-development-"
               "2025-03-06-13-42-24-utc-scaled.jpg",
               f"{_UP}/2025/06/Modelo-Declaracao-Curso-de-Difusao-a-Distancia-1.pdf-2.png")
FOTO_FECHO = f"{_UP}/2024/01/engenharia-de-processos-1.jpg"
LOGO = P.LOGO_URL_DEFAULT
CREDITOS = "Fotos: FEQ Unicamp e Wikimedia Commons"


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


def _tile_especialista(k):
    c = k["c"]
    fatos = " · ".join(x for x in (f'{k["horas"]} horas' if k["horas"] else "",
                                   c.get("formato_aulas_resumo") or "", _prazo(k)) if x)
    preco = _situacao(k)
    img = P.CURSO_IMAGEM.get(k["codigo"], FOTO_FECHO)
    return (f'        <a class="tile span-4" href="{k["url"]}">'
            f'<span class="tile__media"><img src="{img}" alt="" loading="lazy"></span>'
            f'<span class="tile__head"><h3>{_e(k["nome"])}</h3></span>'
            f'<p class="tile__price"><strong>{_e(preco)}</strong></p>'
            f'<p class="tile__facts">{_e(fatos)}</p></a>')


def _linha_extensao(k):
    valor = _situacao(k)
    # ponytail: sem linha de fatos (horas/prazo): oito linhas com ela não cabem numa tela
    return (f'          <li><span class="rows__name"><a href="{k["url"]}">{_e(k["nome"])}</a></span>'
            f'<span class="rows__value">{_e(valor)}</span></li>')


def _fechados(ext):
    """Cursos sem turma: uma linha só, com link para a lista de espera de cada um."""
    f = [k for k in ext if not k["aberto"] and not k["recuperavel"]]
    if not f:
        return ""
    links = ", ".join(f'<a class="link" href="{k["url"]}">{_e(k["codigo"])}</a>' for k in f)
    return f'        <p class="t-small muted">Sem turma aberta, com lista de espera: {links}.</p>'


def _float(abertos):
    datados = [k for k in abertos if not k["c"].get("continuo") and k["c"].get("inscricoes_fim")]
    if not datados:
        return ""
    k = min(datados, key=lambda k: k["c"]["inscricoes_fim"])
    return ('<div class="ly-float"><div class="ly-float__row"><span class="ly-live">Próximo prazo</span>'
            f'<span>{P._ddmm(k["c"]["inscricoes_fim"])}</span></div>'
            f'<div class="ly-float__title">{_e(k["codigo"])}: {_e(k["nome"])}</div></div>')


def _professores():
    tiles = []
    for n in PROFESSORES:
        foto, bio = P.PROFESSOR_FOTOS.get(n), P.PROFESSOR_BIO.get(n) or {}
        if not foto:
            continue
        nome = re.sub(r"\s*\(.*?\)", "", n)
        # nome em <p>, não <h3>: um rosto não é seção da página
        tiles.append(f'          <div class="tile span-4" style="--tile-ratio: 1"><span class="tile__media">'
                     f'<img src="{foto}" alt="{_e(nome)}" loading="lazy"></span>'
                     f'<p class="t-card">{_e(nome)}</p>'
                     f'<p class="tile__facts">{_e(bio.get("cargo"))}</p></div>')
    return tiles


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


def _depoimento(cursos):
    alvo = DEPOIMENTO
    for k in cursos:
        for d in k["c"].get("depoimentos") or []:
            if d.get("nome") == alvo["nome"] and d.get("foto") and alvo["trecho"] in d.get("texto", ""):
                return ('      <div class="span-6 split-col">'
                        '<div class="section-head"><h2 id="dep-h">O que o curso mudou para uma ex-aluna</h2></div>'
                        f'<figure class="quote"><blockquote>{_e(_citacao(d["texto"], desde=alvo["trecho"]))}</blockquote>'
                        f'<div class="person"><img src="{d["foto"]}" alt="{_e(d["nome"])}" width="40" height="40" loading="lazy">'
                        f'<span><span class="person__name">{_e(d["nome"])}</span>'
                        f'<span class="person__role">{_e(d.get("cargo"))}</span></span></div></figure>'
                        f'<div class="split-col__end"><p class="t-stat">{_e(alvo["stat"])}</p>'
                        f'<p class="t-small muted">{_e(alvo["stat_txt"])}</p></div></div>'
                        '<div class="frame frame--photo frame--fill span-6 start-7">'
                        f'<img class="frame__img" src="{FOTO_DEPOIMENTO}" alt="Mãos preenchem uma matriz de '
                        'avaliação de risco numa prancheta" loading="lazy" data-source="client" '
                        'data-subject="segurança de processos"></div>')
    return ""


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
    return "\n".join(f'        <div class="faq__item"><h3>{_e(q)}</h3><p>{_e(a)}</p></div>' for q, a in itens)


def _rodape(esp, ext):
    def col(titulo, links):
        lis = "".join(f'<li><a href="{u}">{_e(t)}</a></li>' for t, u in links)
        return f'        <div class="span-2 footer__col"><h3>{titulo}</h3><ul>{lis}</ul></div>'
    curto = lambda k: k["codigo"]  # nomes completos quebram a coluna em 4 linhas
    return "\n".join([
        col("Formação de especialistas", [(curto(k), k["url"]) for k in esp[:4]]),
        col("Extensão", [(curto(k), k["url"]) for k in ext[:4]]),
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
    e_min, e_max = _faixa(k["horas"] for k in esp)
    x_min, x_max = _faixa(k["horas"] for k in ext if k["aberto"])
    prox = _float(abertos)
    datados = sorted(k["c"]["inscricoes_fim"] for k in abertos
                     if not k["c"].get("continuo") and k["c"].get("inscricoes_fim"))
    vals = {
        "HEAD_EXTRA": head_extra, "BODY_EXTRA": body_extra, "LOGO": LOGO,
        "N_ABERTOS": len(abertos), "H_MIN": h_min, "H_MAX": h_max, "FLOAT": prox,
        "ESP_SUB": f"Os programas mais longos, de {e_min} a {e_max} horas." if e_min else "",
        # ponytail: grade de 3; um 4º curso de formação de especialistas pede --h 2 na seção
        "ESPECIALISTAS": "\n".join(_tile_especialista(k) for k in esp[:3]),
        "EXT_FECHADOS": _fechados(ext), "FAQ_FOTO": FOTO_FAQ,
        "EXT_SUB": f"Cursos mais curtos, de {x_min} a {x_max} horas, sobre uma técnica ou ferramenta." if x_min else "",
        # ponytail: até 7 linhas abertas cabem numa tela; a 8ª pede --h 2 na seção
        "EXTENSAO": "\n".join(_linha_extensao(k) for k in [k for k in ext if k["aberto"] or k["recuperavel"]][:7]),
        "EXT_FOTO": FOTO_EXTENSAO,
        "PASSO1": FOTO_PASSOS[0], "PASSO3": FOTO_PASSOS[1],
        "PROFS": "\n".join(_professores()),
        "DEPOIMENTO": _depoimento(cursos),
        "FAQ": _faq(cursos),
        "CLOSE_LINE": (f"Inscrições abertas em {len(abertos)} cursos; o próximo prazo termina em "
                       f"{P._ddmm(datados[0])}." if datados else f"Inscrições abertas em {len(abertos)} cursos."),
        "CLOSE_FOTO": FOTO_FECHO,
        "FOOTER_COLS": _rodape(esp, ext), "ANO": hoje.year, "CREDITOS": CREDITOS,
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
