#!/usr/bin/env python3
"""
Atena · Growth — espelho ESTÁTICO de cursos-extensao.feq.unicamp.br (09/12/2026).

O WordPress da FEQ caiu com "erro crítico" (500 em tudo, até wp-login). Este módulo
gera, das mesmas funções que o deploy WP usa (ponte.render & cia.), um site estático
que o Caddy da Atena serve no mesmo domínio quando o SIFEQ apontar o DNS para o VPS:

  /<slug-da-LP>/           as LPs de cada turma (+ slug legado, igual ao deploy WP)
  /thank-you-page-lp/      obrigado (path preservado: é o gatilho de conversão no GTM)
  /lp-pre-inscricao-orientacao/ · /contatos/
  /                        home nova: cabeçalho + grade de cursos da ontologia
  /wp-content/uploads/...  cópia das imagens que as páginas usam, MESMO path — assim
                           as URLs absolutas do HTML continuam valendo depois do DNS
  _redir.caddy             302 das páginas antigas -> LP (o que o plugin Redirection fazia)

  python3 -m atena.growth.site_estatico            # gera em atena/data/site_estatico
O tick horário chama `gerar` também, então preço/status que mudam na ontologia chegam
ao estático sem deploy. Nada aqui fala com o WordPress.
"""
import re
import sys
import pathlib
import tempfile
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from atena.growth import ponte
from atena.growth import wp_deploy_bridge as WP

SAIDA = pathlib.Path(__file__).resolve().parents[1] / "data" / "site_estatico"
DOMINIO = "https://cursos-extensao.feq.unicamp.br"
# O <head> do WP injetava o GTM em todas as páginas: GTM-WPXLCWJ (head code; tem o
# gatilho de conversão do /thank-you-page) e GTM-PV565RMB (plugin GTM4WP, campanha).
# ponytail: IDs lidos dos comentários de ponte.py, não do <head> vivo (site fora do ar);
# conferir no GTM se algum foi trocado depois de 24/11/2026.
GTM_IDS = ("GTM-WPXLCWJ", "GTM-PV565RMB")
_UPLOAD_RE = re.compile(re.escape(DOMINIO) + r"(/wp-content/uploads/[^\"'\s)<>]+)")


def _head_extra():
    gtm = "".join(
        "<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),"
        "event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),"
        "dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;"
        f"f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','{i}');</script>\n"
        for i in GTM_IDS)
    # Montserrat vinha do tema do WP; sem ela o texto cai no Helvetica
    return ('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800'
            '&display=swap" rel="stylesheet">\n'
            '<style>body{margin:0;font-family:Montserrat,"Helvetica Neue",Arial,sans-serif}</style>\n'
            + gtm)


def _com_head(html):
    """Documento completo da LP: injeta fonte + GTM antes do </head>."""
    return html.replace("</head>", _head_extra() + "</head>", 1)


def _documento(titulo, corpo, noindex=False):
    robots = '<meta name="robots" content="noindex, nofollow">\n' if noindex else ""
    return ('<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'{robots}<title>{titulo}</title>\n{_head_extra()}</head>\n<body>\n{corpo}\n</body>\n</html>\n')


def _home(g, ont):
    return _documento("Extensão FEQ Unicamp — Cursos",
                      ponte.home_cabecalho_html()
                      + '<div style="padding-top:5rem"><h1 id="cursos" style="font-size:2.2rem;'
                        'font-weight:800;color:#065BAA;text-align:center;margin:2rem 1rem 0">'
                      + WP.HOME_TITULO + '</h1>'
                      + (ponte.home_cursos_html(g, ont) or "") + '</div>')


def _escrever(saida, rota, html):
    arq = saida / rota.strip("/") / "index.html" if rota.strip("/") else saida / "index.html"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(html)


def _espelhar_uploads(saida, htmls):
    """Baixa cada /wp-content/uploads/... citado que ainda não temos. Enquanto o nginx
    antigo serve estáticos (o 500 é só no PHP), a origem é o próprio domínio; depois
    do DNS, o que já foi baixado fica e o resto aparece em `faltando`."""
    faltando = []
    for path in sorted({m for h in htmls for m in _UPLOAD_RE.findall(h)}):
        destino = saida / path.lstrip("/")
        if destino.exists():
            continue
        try:
            with urllib.request.urlopen(DOMINIO + path, timeout=30) as r:
                dados = r.read()
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(dados)
        except Exception as e:
            faltando.append(f"{path} ({e})")
    return faltando


def _redirecionamentos(cursos):
    """Mesmas regras do Redirection: 302 (LPs são noindex) e utm/gclid passam adiante."""
    turma = {m["curso"]: m["turma"] for m in cursos}
    return "".join(f"redir {s} /{WP._slug(c, turma[c])}/{{?query}} 302\n"
                   for src, c in WP.REDIRECIONAR.items() if c in turma
                   for s in (src.rstrip("/"), src.rstrip("/") + "/"))


def gerar(g, ont, est=None, saida=SAIDA):
    saida = pathlib.Path(saida)
    cursos = g.cursos()
    with tempfile.TemporaryDirectory() as tmp:     # renderizar exige pasta; não fica lixo por tick
        paginas = WP.renderizar(g, ont, cursos, tmp, est=est)
    htmls = []
    for p in paginas:
        htmls.append(_com_head(p["html"]))
        _escrever(saida, p["slug"], htmls[-1])
    for rota, titulo, corpo, noindex in (
            (WP.OBRIGADO_SLUG, "Obrigado", ponte.pagina_obrigado_html(), True),
            (ponte.ORIENTACAO_SLUG, "Pré-inscrição", ponte.pagina_orientacao_html(), True),
            (ponte.CONTATO_SLUG, "Contatos", ponte.pagina_contato_html(), False)):
        htmls.append(_documento(titulo, corpo, noindex))
        _escrever(saida, rota, htmls[-1])
    htmls.append(_home(g, ont))
    _escrever(saida, "", htmls[-1])
    (saida / "_redir.caddy").write_text(_redirecionamentos(cursos))
    return {"paginas": len(htmls), "lps": len(paginas),
            "faltando_uploads": _espelhar_uploads(saida, htmls), "saida": str(saida)}


if __name__ == "__main__":
    from atena.growth.db import Growth
    from atena.ontologia.servico import Ontologia
    import json
    print(json.dumps(gerar(Growth(), Ontologia()), ensure_ascii=False, indent=1))
