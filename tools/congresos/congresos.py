#!/usr/bin/env python3
"""Sección «Congresos» para las pedias médicas (ES/EN).

Uso:  python3 congresos.py <carpeta-del-repo> <clave-de-web>      (p. ej. ~/cardiolopedia cardiolopedia)
      python3 congresos.py --todas <carpeta-con-los-repos>

Qué hace, sin tocar nada más de la web:
  - crea congresos/index.html y en/congresses/index.html con la cabecera y el pie de la propia web
    (los copia de privacidad/ y en/privacy/), desde datos/<especialidad>.json;
  - añade «Congresos» al menú Explorar > Recursos y a la columna «Secciones» del pie de todas las páginas
    (solo la primera vez);
  - pone en la portada (ES y EN) una tarjeta con los 3 próximos congresos (se rehace en cada pasada);
  - añade las dos URL al sitemap.xml y al buscador (assets/search-es.json / search-en.json).
Es idempotente: se puede pasar cada semana. Los congresos ya celebrados se quitan al generar y,
entre pasadas, también se ocultan solos en el navegador (JS por fecha).

Mismo diseño y esquema de datos que la sección de Rheumatopedia (eventos-pedias/rheumatopedia/congresos_render.py).
"""
import datetime as dt
import html
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# Datos: los compartidos del proyecto si existen (los actualiza la tarea semanal); si no, la copia junto al script.
DATOS = next((d for d in [os.environ.get("CONGRESOS_DATOS"), "/mnt/project-files/eventos-pedias/datos", os.path.join(AQUI, "datos")]
              if d and os.path.isdir(d)), os.path.join(AQUI, "datos"))

# clave -> (dominio, nombre, [ficheros de datos], tema ES, tema EN, ejemplos para la descripción)
WEBS = {
    "cardiolopedia": ("cardiolopedia.com", "Cardiolopedia", ["cardiologia"], "cardiología", "cardiology",
                      "ESC Congress, ACC, AHA, EuroPCR, EHRA, Heart Failure y prevención cardiovascular",
                      "ESC Congress, ACC, AHA, EuroPCR, EHRA, Heart Failure and cardiovascular prevention"),
    "neurolopedia": ("neurolopedia.com", "Neurolopedia", ["neurologia"], "neurología", "neurology",
                     "AAN, EAN, Congreso Mundial de Neurología, ictus (ESOC, ISC), alzhéimer (AAIC), párkinson (MDS) y esclerosis múltiple (ECTRIMS)",
                     "AAN, EAN, World Congress of Neurology, stroke (ESOC, ISC), Alzheimer's (AAIC), Parkinson's (MDS) and multiple sclerosis (ECTRIMS)"),
    "pulmonopedia": ("pulmonopedia.com", "Pulmonopedia", ["neumologia"], "neumología", "respiratory medicine",
                     "ATS, ERS, CHEST, cáncer de pulmón (WCLC) y SEPAR",
                     "ATS, ERS, CHEST, lung cancer (WCLC) and SEPAR"),
    "oncolopedia": ("oncolopedia.com", "Oncolopedia", ["oncologia"], "oncología", "oncology",
                    "ASCO, ESMO, AACR, San Antonio (mama), ASH y EHA (hematología), ESTRO (radioterapia) y cáncer de pulmón (WCLC)",
                    "ASCO, ESMO, AACR, San Antonio (breast), ASH and EHA (haematology), ESTRO (radiotherapy) and lung cancer (WCLC)"),
    "hormonapedia": ("hormonapedia.com", "Hormonapedia", ["endocrinologia"], "endocrinología", "endocrinology",
                     "ENDO, Congreso Europeo de Endocrinología, ADA y EASD (diabetes), ATTD y obesidad (ECO)",
                     "ENDO, European Congress of Endocrinology, ADA and EASD (diabetes), ATTD and obesity (ECO)"),
    "uronephropedia": ("uronephropedia.com", "Uronephropedia", ["uronefrologia"], "urología y nefrología", "urology and nephrology",
                       "EAU, AUA, ERA, ASN Kidney Week, Congreso Mundial de Nefrología y cánceres genitourinarios",
                       "EAU, AUA, ERA, ASN Kidney Week, World Congress of Nephrology and genitourinary cancers"),
    "geneticapedia": ("geneticapedia.com", "Geneticapedia", ["genetica"], "genética", "genetics",
                      "ESHG, ASHG, ACMG y ESHRE (genética reproductiva)",
                      "ESHG, ASHG, ACMG and ESHRE (reproductive genetics)"),
    "microbiolopedia": ("microbiolopedia.com", "Microbiolopedia", ["microbiologia"], "microbiología y enfermedades infecciosas", "microbiology and infectious diseases",
                        "ESCMID Global, ASM Microbe, CROI (VIH) e IDWeek",
                        "ESCMID Global, ASM Microbe, CROI (HIV) and IDWeek"),
    "gastroenteropedia": ("gastroenteropedia.com", "Gastroenteropedia", ["gastroenterologia"], "aparato digestivo y hepatología", "gastroenterology and hepatology",
                          "DDW, UEG Week, EASL, AASLD, ECCO (enfermedad inflamatoria intestinal) y cánceres digestivos",
                          "DDW, UEG Week, EASL, AASLD, ECCO (inflammatory bowel disease) and gastrointestinal cancers"),
    "psycholopedia": ("psycholopedia.com", "Psycholopedia", ["psicologia"], "psicología y psiquiatría", "psychology and psychiatry",
                      "Congreso Europeo de Psicología, APA (psicología y psiquiatría), EPA, ECNP y Congreso Mundial de Psiquiatría",
                      "European Congress of Psychology, APA (psychology and psychiatry), EPA, ECNP and World Congress of Psychiatry"),
}

MES = {"es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
       "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]}
TIPO = {"es": {"internacional": "Internacional", "europeo": "Europa", "americano": "América", "nacional": "Nacional", "asia-pacifico": "Asia-Pacífico", "especializado": "Especializado"},
        "en": {"internacional": "International", "europeo": "Europe", "americano": "Americas", "nacional": "National", "asia-pacifico": "Asia-Pacific", "especializado": "Specialist"}}
MOD = {"presencial": ("Presencial", "In person"), "híbrido": ("Híbrido", "Hybrid"), "hibrido": ("Híbrido", "Hybrid"), "online": ("En línea", "Online")}
SLUG = {"es": "congresos/", "en": "en/congresses/"}
PLANTILLA = {"es": "privacidad/", "en": "en/privacy/"}

esc = lambda s: html.escape(str(s or ""), quote=True)


def fechas(lang, a, b):
    if not a:
        return "Fecha por anunciar" if lang == "es" else "Dates to be announced"
    A = dt.date.fromisoformat(a); B = dt.date.fromisoformat(b or a)
    m = MES[lang]
    if lang == "es":
        if A == B: return f"{A.day} de {m[A.month-1]} de {A.year}"
        if (A.month, A.year) == (B.month, B.year): return f"{A.day}-{B.day} de {m[A.month-1]} de {A.year}"
        if A.year == B.year: return f"{A.day} de {m[A.month-1]} - {B.day} de {m[B.month-1]} de {A.year}"
        return f"{A.day} de {m[A.month-1]} de {A.year} - {B.day} de {m[B.month-1]} de {B.year}"
    if A == B: return f"{A.day} {m[A.month-1]} {A.year}"
    if (A.month, A.year) == (B.month, B.year): return f"{A.day}-{B.day} {m[A.month-1]} {A.year}"
    if A.year == B.year: return f"{A.day} {m[A.month-1]} - {B.day} {m[B.month-1]} {A.year}"
    return f"{A.day} {m[A.month-1]} {A.year} - {B.day} {m[B.month-1]} {B.year}"


def cargar(ficheros, hoy):
    ev, vistos = [], set()
    for f in ficheros:
        for e in json.load(open(os.path.join(DATOS, f + ".json"), encoding="utf-8")):
            if e["id"] in vistos:
                continue
            vistos.add(e["id"])
            if e.get("fin") and e["fin"] < hoy:
                continue
            ev.append(e)
    ev.sort(key=lambda e: (e.get("inicio") or "9999", e["nombre"]))
    return ev


CIUDAD_EN = {"Milán": "Milan", "Sevilla": "Seville", "Lisboa": "Lisbon", "París": "Paris", "Gotemburgo": "Gothenburg", "Viena": "Vienna",
             "Ámsterdam": "Amsterdam", "Ciudad del Cabo": "Cape Town", "Nueva Orleans": "New Orleans", "Nueva York": "New York",
             "Basilea": "Basel", "Múnich": "Munich", "Róterdam": "Rotterdam", "Mineápolis": "Minneapolis", "Estocolmo": "Stockholm",
             "Copenhague": "Copenhagen", "Londres": "London", "Filadelfia": "Philadelphia", "Florencia": "Florence", "Belgrado": "Belgrade",
             "Washington D. C.": "Washington, D.C.", "Palma": "Palma", "Ginebra": "Geneva", "Bruselas": "Brussels", "Atenas": "Athens",
             "Praga": "Prague", "Varsovia": "Warsaw", "Berlín": "Berlin", "Edimburgo": "Edinburgh", "Estambul": "Istanbul", "Pekín": "Beijing",
             "Tokio": "Tokyo", "Seúl": "Seoul", "Montreal": "Montreal", "Copenhaguen": "Copenhagen", "Fráncfort": "Frankfurt", "Hamburgo": "Hamburg"}


def lugar(e, lang):
    c = e.get("ciudad", "")
    if lang == "en":
        c = e.get("ciudad_en") or CIUDAD_EN.get(c, c)
    return ", ".join(x for x in [c, e.get("pais_" + lang, "")] if x)


def tarjeta(e, lang, nivel="h3"):
    es = lang == "es"
    t = e.get("tipo", "internacional")
    ym = (e.get("inicio") or "")[:7]
    lu = lugar(e, lang)
    modl = MOD.get(e.get("modalidad", ""), ("", ""))[0 if es else 1]
    aviso = "" if e.get("verificado", True) else (' <span class="ev-tag">' + ("pendiente de confirmar" if es else "to be confirmed") + "</span>")
    tema = e.get("tema_" + lang, "")
    meta = esc(e.get("org", "")) + (" · " if e.get("org") and lu else "") + esc(lu) + (" · " + modl if modl else "") + f' · <span class="ev-tipo">{esc(TIPO[lang].get(t, t))}</span>'
    return (f'<article class="card ev" data-fin="{e.get("fin") or ""}" data-ym="{ym}" data-tipo="{t}">'
            f'<p class="ev-fecha">{esc(fechas(lang, e.get("inicio"), e.get("fin")))}{aviso}</p>'
            f'<{nivel}><a href="{esc(e["url"])}" rel="noopener" target="_blank">{esc(e["nombre"])}</a></{nivel}>'
            f'<p class="ev-meta">{meta}</p>' + (f'<p class="ev-tema">{esc(tema)}</p>' if tema else "") + "</article>")


CSS = ('<style>.ev[hidden],.ev-mes[hidden]{display:none!important}.ev-filtros{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}.ev-f{font:inherit;font-size:14px;font-weight:600;padding:7px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card,#fff);color:var(--ink);cursor:pointer}'
       '.ev-f.on{background:var(--accent);color:var(--onaccent,#fff);border-color:var(--accent)}.ev-mes{font-size:22px;margin:28px 0 12px}.ev{margin:0 0 12px;padding:18px 20px}.ev h3,.ev h4{margin:4px 0 6px;font-size:20px}'
       '.ev-fecha{margin:0;font-weight:700;color:var(--accent);font-size:14px;letter-spacing:.3px}.ev-meta,.ev-tema{margin:0;color:var(--mute,#5c6b70);font-size:15px}.ev-tema{margin-top:6px}'
       '.ev-tag{font-weight:600;color:var(--warnink,#8a5a14);background:var(--warnbg,#f6ecd9);border-radius:8px;padding:1px 8px;font-size:12px;margin-left:6px}</style>')
JS_FILTRO = ("<script>(function(){var hoy=new Date().toISOString().slice(0,10),t='';function f(){var vis={},n=0;document.querySelectorAll('.ev').forEach(function(a){var ok=(!a.dataset.fin||a.dataset.fin>=hoy)&&(!t||a.dataset.tipo===t);a.hidden=!ok;if(ok){vis[a.dataset.ym]=1;n++;}});"
             "document.querySelectorAll('.ev-mes').forEach(function(h){h.hidden=!vis[h.dataset.ym];});var v=document.getElementById('ev-vacio');if(v)v.hidden=n>0;}"
             "document.querySelectorAll('.ev-f').forEach(function(b){b.addEventListener('click',function(){t=b.dataset.t;document.querySelectorAll('.ev-f').forEach(function(x){x.classList.toggle('on',x===b);});f();});});f();})();</script>")
JS_PORTADA = ("<script>(function(){var hoy=new Date().toISOString().slice(0,10),n=0;document.querySelectorAll('#ev-portada .ev').forEach(function(a){var ok=(!a.dataset.fin||a.dataset.fin>=hoy)&&n<3;a.hidden=!ok;if(ok)n++;});})();</script>")


def textos(cfg, lang):
    dom, nombre, _, tes, ten, ejes, ejen = cfg
    if lang == "es":
        return (f"Congresos de {tes}",
                f"Calendario de congresos internacionales de {tes}: {ejes}. Fechas, sede y web oficial de cada uno. Se revisa cada semana.")
    return (f"{ten[0].upper() + ten[1:]} congresses",
            f"Calendar of international {ten} congresses: {ejen}. Dates, venue and official website for each one. Reviewed every week.")


def cuerpo(cfg, lang, ev, hoy):
    es = lang == "es"
    nombre = cfg[1]
    title, desc = textos(cfg, lang)
    tipos, cards, cur = [], [], None
    for e in ev:
        t = e.get("tipo", "internacional")
        if t not in tipos: tipos.append(t)
        ym = (e.get("inicio") or "")[:7]
        if ym != cur:
            cur = ym
            h = (MES[lang][int(ym[5:7]) - 1].capitalize() + f" {ym[:4]}") if ym else ("Fecha por anunciar" if es else "Dates to be announced")
            cards.append(f'<h2 class="ev-mes" data-ym="{ym}">{esc(h)}</h2>')
        cards.append(tarjeta(e, lang))
    chips = f'<button class="ev-f on" type="button" data-t="">{"Todos" if es else "All"}</button>' + "".join(
        f'<button class="ev-f" type="button" data-t="{t}">{esc(TIPO[lang].get(t, t))}</button>' for t in tipos)
    nota = (f"Fechas comprobadas en la web oficial de cada congreso; las marcadas «pendiente de confirmar» salen de otras fuentes. La lista se revisa cada semana (última revisión: {fechas('es', hoy, hoy)}). Confirma siempre fechas, sede e inscripción en la web del congreso. {nombre} no organiza ni patrocina estos eventos."
            if es else f"Dates checked on each congress's official website; those marked “to be confirmed” come from other sources. The list is reviewed every week (last review: {fechas('en', hoy, hoy)}). Always confirm dates, venue and registration on the congress website. {nombre} does not organise or sponsor these events.")
    return f'''<header class="phead wrap"><span class="eyebrow">{"Agenda" if es else "Calendar"}</span><h1>{esc(title)}</h1><p class="lead">{esc(desc)}</p></header>
{CSS}
<section class="wrap narrow section" style="padding-top:0">
<div class="ev-filtros" role="group" aria-label="{"Filtrar por ámbito" if es else "Filter by scope"}">{chips}</div>
<div id="ev-lista">{"".join(cards)}</div>
<p class="mini" id="ev-vacio" hidden>{"No hay congresos próximos en este filtro." if es else "No upcoming congresses for this filter."}</p>
<p class="mini" style="margin-top:24px">{esc(nota)}</p>
</section>
{JS_FILTRO}
'''


def jsonld(cfg, lang, ev, hoy):
    dom, nombre = cfg[0], cfg[1]
    title, desc = textos(cfg, lang)
    url = f"https://{dom}/{SLUG[lang]}"
    items = []
    for e in ev:
        if not e.get("inicio"):
            continue
        mod = e.get("modalidad", "")
        lu = lugar(e, "en") or e["nombre"]
        items.append({"@type": "Event", "name": e["nombre"], "startDate": e["inicio"], "endDate": e.get("fin") or e["inicio"],
                      "eventAttendanceMode": "https://schema.org/" + ("MixedEventAttendanceMode" if mod.startswith("h") else "OnlineEventAttendanceMode" if mod == "online" else "OfflineEventAttendanceMode"),
                      "eventStatus": "https://schema.org/EventScheduled", "url": e["url"],
                      "location": {"@type": "Place", "name": lu, "address": lu},
                      "organizer": {"@type": "Organization", "name": e.get("org", ""), "url": e["url"]}})
    g = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": f"https://{dom}/#org", "name": nombre, "url": f"https://{dom}/"},
        {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": title, "description": desc, "inLanguage": lang,
         "isPartOf": {"@type": "WebSite", "@id": f"https://{dom}/#web"}, "dateModified": hoy,
         "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": x} for i, x in enumerate(items)]}}]}
    return '<script type="application/ld+json">' + json.dumps(g, ensure_ascii=False) + "</script>"


def pagina(repo, cfg, lang, ev, hoy):
    dom, nombre = cfg[0], cfg[1]
    src = open(os.path.join(repo, PLANTILLA[lang], "index.html"), encoding="utf-8").read()
    title, desc = textos(cfg, lang)
    t_full = f"{title} · {nombre}"
    head, rest = src.split("<main id=\"main\">", 1)
    _, foot = rest.split("</main>", 1)
    # rutas: plantilla -> congresos (ambos a la misma profundidad)
    pe, pn = PLANTILLA["es"], PLANTILLA["en"]
    head = head.replace(f"https://{dom}/{pe}", f"https://{dom}/{SLUG['es']}").replace(f"https://{dom}/{pn}", f"https://{dom}/{SLUG['en']}")
    head = head.replace(f'href="../{pn}"', f'href="../{SLUG["en"]}"').replace(f'href="../../{pe}"', f'href="../../{SLUG["es"]}"')
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(t_full)}</title>", head, count=1, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + esc(desc), head, count=1)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + esc(t_full), head, count=1)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + esc(desc), head, count=1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: jsonld(cfg, lang, ev, hoy), head, count=1, flags=re.S)
    head = head.replace(' aria-current="page"', "")
    out = head + '<main id="main">\n' + cuerpo(cfg, lang, ev, hoy) + "</main>" + foot
    dest = os.path.join(repo, SLUG[lang], "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w", encoding="utf-8").write(out)


def enlazar(repo):
    """Añade «Congresos» junto a «Exámenes» en menú y pie de todas las páginas (una sola vez)."""
    n = 0
    for raiz, dirs, files in os.walk(repo):
        if "/.git" in raiz or "/_img" in raiz:
            continue
        for f in files:
            if not f.endswith(".html"):
                continue
            p = os.path.join(raiz, f)
            s = open(p, encoding="utf-8").read()
            if "<main" not in s:
                continue
            es = not (os.path.relpath(p, repo).startswith("en" + os.sep))
            if es:
                pat = r'(<li>)?<a href="([^"]*)examenes/">([^<]*)</a>(</li>)?'
                nuevo = lambda m: m.group(0) + ("<li>" if m.group(1) else "") + f'<a href="{m.group(2)}congresos/">Congresos</a>' + ("</li>" if m.group(4) else "")
                ya = "congresos/\">Congresos</a>"
            else:
                pat = r'(<li>)?<a href="([^"]*)exams/">([^<]*)</a>(</li>)?'
                nuevo = lambda m: m.group(0) + ("<li>" if m.group(1) else "") + f'<a href="{m.group(2)}congresses/">Congresses</a>' + ("</li>" if m.group(4) else "")
                ya = "congresses/\">Congresses</a>"
            if ya in s:
                continue
            # solo dentro de <header class="top"> (menú) y <footer> (pie)
            partes = re.split(r'(<header class="top">.*?</header>|<footer.*?</footer>)', s, flags=re.S)
            for i in range(1, len(partes), 2):
                partes[i] = re.sub(pat, nuevo, partes[i])
            t = "".join(partes)
            if t != s:
                open(p, "w", encoding="utf-8").write(t)
                n += 1
    return n


def portada(repo, cfg, lang, ev):
    es = lang == "es"
    p = os.path.join(repo, "index.html" if es else "en/index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\n?<!--congresos:ini-->.*?<!--congresos:fin-->", "", s, flags=re.S)
    prox = [e for e in ev if e.get("inicio")][:6]
    if not prox:
        open(p, "w", encoding="utf-8").write(s); return
    pre = "./" if es else "./"
    enlace = "congresos/" if es else "congresses/"
    tit = "Próximos congresos" if es else "Upcoming congresses"
    todos = "Ver todos los congresos →" if es else "See all congresses →"
    bloque = (f'\n<!--congresos:ini--><section class="wrap section" id="ev-portada">{CSS}<h2 class="gh">{tit}</h2><div class="grid">'
              + "".join(tarjeta(e, lang, "h3") for e in prox)
              + f'</div><p style="margin-top:6px"><a href="{pre}{enlace}">{todos}</a></p></section>{JS_PORTADA}<!--congresos:fin-->')
    i = s.rfind("</main>")
    s = s[:i].rstrip("\n") + bloque + "\n" + s[i:]
    open(p, "w", encoding="utf-8").write(s)


def sitemap(repo, cfg, hoy):
    p = os.path.join(repo, "sitemap.xml")
    if not os.path.exists(p):
        return
    s = open(p, encoding="utf-8").read()
    for lang in ("es", "en"):
        u = f"https://{cfg[0]}/{SLUG[lang]}"
        linea = f"<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>"
        if f"<loc>{u}</loc>" in s:
            s = re.sub(rf"<url><loc>{re.escape(u)}</loc><lastmod>[^<]*</lastmod></url>", linea, s)
        else:
            s = s.replace("</urlset>", linea + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


def buscador(repo, cfg, ev):
    for lang in ("es", "en"):
        p = os.path.join(repo, "assets", f"search-{lang}.json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        title, desc = textos(cfg, lang)
        u = "congresos/" if lang == "es" else "congresses/"
        d = [x for x in d if x.get("u") != u]
        d.append({"t": title, "d": desc, "u": u, "k": "Congresos eventos agenda" if lang == "es" else "Congresses events calendar",
                  "n": " ".join(e["nombre"] for e in ev)[:400]})
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def una(repo, clave, hoy=None):
    hoy = hoy or dt.date.today().isoformat()
    cfg = WEBS[clave]
    ev = cargar(cfg[2], hoy)
    for lang in ("es", "en"):
        pagina(repo, cfg, lang, ev, hoy)
        portada(repo, cfg, lang, ev)
    n = enlazar(repo)
    sitemap(repo, cfg, hoy)
    buscador(repo, cfg, ev)
    print(f"{clave}: {len(ev)} congresos, enlace añadido en {n} páginas")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--todas":
        for k in WEBS:
            r = os.path.join(sys.argv[2], k)
            if os.path.isdir(r):
                una(r, k)
    elif len(sys.argv) == 3:
        una(sys.argv[1], sys.argv[2])
    else:
        print(__doc__)
