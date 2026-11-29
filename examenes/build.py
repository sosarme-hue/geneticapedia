#!/usr/bin/env python3
"""Genera la sección «Exámenes tipo test» de una web «pedia» estática (ES + EN).

Uso:  python3 build.py <config.json>

La configuración indica la carpeta de la web, la carpeta de preguntas (ficheros q*.txt),
una página plantilla ES y otra EN (de la que se copian cabecera y pie), los textos y los bloques.
Las preguntas enlazan a fichas ES; la ficha EN se busca en su <link hreflang="en">.
Ver README.md para el formato de las preguntas.
"""
import html, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse import load

C = json.load(open(sys.argv[1]))
SITE, DOM = C["site"], C["domain"].rstrip("/")
QS = load(C["questions"])
# Solo los niveles públicos (p. ej. ["est"]); los profesionales van a medpedia.net con suscripción.
if C.get("public_levels"):
    QS = [q for q in QS if q["lvl"] in C["public_levels"]]
# Solo N preguntas gratuitas (p. ej. 5), repartidas entre bloques; el resto, con suscripción en medpedia.net.
if C.get("public_limit"):
    order = list(C["langs"][0]["cats"].keys()); pick, i = [], 0
    while len(pick) < C["public_limit"] and i < len(QS):
        for k in order:
            cand = [q for q in QS if q["cat"] == k and q not in pick]
            if cand and len(pick) < C["public_limit"]: pick.append(cand[0])
        i += 1
    QS = pick
TODAY = C["date"]

def rd(p): return open(os.path.join(SITE, p), encoding="utf-8").read()
def wr(p, s):
    p = os.path.join(SITE, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s)
def e(s): return html.escape(s, quote=True)

def page_info(rel):
    s = rd(rel + "index.html")
    t = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    en = re.search(r'hreflang="en" href="' + re.escape(DOM) + r'/([^"]*)"', s)
    return re.sub(r"<[^>]+>", "", html.unescape(t.group(1))).strip() if t else rel, (en.group(1) if en else None)

INFO = {}
for q in QS:
    if q["ref"] not in INFO:
        t_es, en = page_info(q["ref"])
        t_en = page_info(en)[0] if en and os.path.exists(os.path.join(SITE, en, "index.html")) else None
        INFO[q["ref"]] = (t_es, en, t_en)

def depth(path): return path.strip("/").count("/") + 1 if path.strip("/") else 0

def rebase(tpl_html, tpl_path, new_path):
    """Ajusta las rutas relativas ../ de la plantilla a la profundidad de la página nueva."""
    d0, d1 = depth(tpl_path), depth(new_path)
    def fix(m):
        attr, ups, rest = m.group(1), m.group(2), m.group(3)
        n = len(ups) // 3
        if n >= d0: return '%s="%s%s"' % (attr, "../" * (n - d0 + d1), rest)
        return m.group(0)
    return re.sub(r'(href|src)="((?:\.\./)*)([^"]*)"', fix, tpl_html)

def make_page(L, path, alt_path, title, desc, eyebrow, lead, body, extra_head="", scripts=""):
    tpl_path = L["template"]
    s = rebase(rd(tpl_path + "index.html"), tpl_path, path)
    head_end = s.index("</head>")
    head, rest = s[:head_end], s[head_end:]
    url, alt = DOM + "/" + path, DOM + "/" + alt_path
    es_url, en_url = (url, alt) if L["code"] == "es" else (alt, url)
    head = re.sub(r"<title>.*?</title>", "<title>%s · %s</title>" % (e(title), e(C["name"])), head, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % e(desc), head)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, head)
    head = re.sub(r'<link rel="alternate" hreflang="es"[^>]*>(<link rel="alternate" hreflang="[^"]*"[^>]*>)*',
                  '<link rel="alternate" hreflang="es" href="%s"><link rel="alternate" hreflang="en" href="%s"><link rel="alternate" hreflang="x-default" href="%s">' % (es_url, en_url, es_url), head)
    head = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s · %s">' % (e(title), e(C["name"])), head)
    head = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % e(desc), head)
    head = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, head)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": DOM + "/#org", "name": C["name"], "url": DOM + "/"},
        {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title, "description": desc, "inLanguage": L["code"],
         "isPartOf": {"@type": "WebSite", "@id": DOM + "/#web"}, "dateModified": TODAY,
         "audience": {"@type": "EducationalAudience", "educationalRole": L["audience"]}}]}
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False), head, flags=re.S)
    css = re.search(r'<link rel="stylesheet" href="((?:\.\./)*)assets/site\.css[^"]*">', head)
    head = head.replace(css.group(0), css.group(0) + '\n<link rel="stylesheet" href="%sassets/examenes.css?v=%s">' % (css.group(1), C["version"])) + extra_head
    # botón de idioma
    up = "../" * depth(path)
    rest = re.sub(r'<a class="lang" href="[^"]*"', '<a class="lang" href="%s%s"' % (up, alt_path), rest, count=1)
    # cuerpo
    main = '<main id="main">\n<header class="phead wrap"><span class="eyebrow">%s</span><h1>%s</h1><p class="lead">%s</p></header>\n%s\n</main>' % (e(eyebrow), e(title), lead, body)
    rest = re.sub(r'<main id="main">.*?</main>', lambda m: main, rest, count=1, flags=re.S)
    rest = rest.replace("</body>", scripts + "</body>")
    return head + rest

def qdata(L, path):
    out = []
    for i, q in enumerate(QS):
        t_es, en, t_en = INFO[q["ref"]]
        lang = q[L["code"]]
        r, t = (q["ref"], t_es) if L["code"] == "es" else (en, t_en)
        out.append({"id": i + 1, "c": q["cat"], "l": q["lvl"], "q": lang["q"], "o": lang["o"], "x": lang["x"], "r": r, "t": t})
    return out

def bank_html(L, path):
    up = "../" * depth(path)
    rnd = random.Random(7)
    parts = ['<nav class="bank-toc" aria-label="%s">' % e(L["tx"]["block"])]
    for k, lab in L["cats"].items():
        n = sum(1 for q in QS if q["cat"] == k)
        if n: parts.append('<a href="#%s">%s (%d)</a>' % (k, e(lab), n))
    parts.append("</nav>")
    num = 0
    for k, lab in L["cats"].items():
        items = [q for q in QS if q["cat"] == k]
        if not items: continue
        parts.append('<h2 id="%s">%s</h2><ol class="bq" start="%d">' % (k, e(lab), num + 1))
        for q in items:
            num += 1
            t_es, en, t_en = INFO[q["ref"]]
            lq = q[L["code"]]
            r, t = (q["ref"], t_es) if L["code"] == "es" else (en, t_en)
            order = list(range(4)); rnd.shuffle(order)
            letter = "ABCD"[order.index(0)]
            parts.append('<li><p class="q">%s <span class="pill">%s</span></p><ol class="op">%s</ol><details><summary>%s</summary><p><b>%s %s.</b> %s</p><p><a href="%s%s">%s %s →</a></p></details></li>' % (
                e(lq["q"]), e(L["levels"][q["lvl"]]), "".join("<li>%s</li>" % e(lq["o"][i]) for i in order),
                e(L["tx"]["showAnswer"]), e(L["tx"]["answerIs"]), letter, e(lq["x"]), up, r, e(L["tx"]["review"]), e(t)))
        parts.append("</ol>")
    return '<div class="wrap narrow bank">%s</div>' % "".join(parts)

N = len(QS)
for L in C["langs"]:
    other = [x for x in C["langs"] if x is not L][0]
    tx = L["tx"]
    # página del examen
    p, alt = L["path"], other["path"]
    data = {"lang": L["code"], "base": "../" * depth(p), "cats": L["cats"], "levels": L["levels"], "tx": None, "qs": qdata(L, p)}
    js_tx = L["jstx"]
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = ('<div class="wrap narrow">'
            '<div id="ex-app"><noscript><p>%s</p></noscript></div>'
            '<p class="ex-note">%s</p>'
            '</div>') % (tx["noscript"] % L["bankslug"], tx["note"] % L["bankslug"])
    scripts = ('<script id="ex-data" type="application/json">%s</script>\n<script>window.EX_TX=%s;</script>\n'
               '<script src="%sassets/examenes.js?v=%s" defer></script>\n') % (data_json, js_tx, "../" * depth(p), C["version"])
    wr(p + "index.html", make_page(L, p, alt, tx["title"], tx["desc"] % N, tx["eyebrow"], tx["lead"] % N, body, scripts=scripts))
    # banco de preguntas
    bp, balt = L["path"] + L["bankslug"], other["path"] + other["bankslug"]
    wr(bp + "index.html", make_page(L, bp, balt, tx["bankTitle"], tx["bankDesc"] % N, tx["eyebrow"], tx["bankLead"] % (N, "../"), bank_html(L, bp)))
print("ok", N, "preguntas")
