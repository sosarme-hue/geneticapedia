"""Exámenes tipo test (muestra gratuita de 5 preguntas) dentro de la web generada.

build.py lo llama al final, antes del sitemap: python3 examenes/post.py <dist>
- Genera /examenes/ y /en/exams/ con el motor de /mnt/project-files/examenes-pedias (copiado aquí).
- Enlaza el examen en el pie, en «Todos los temas», en el quiz y en la portada (ES/EN), y en el buscador.
Las 211 preguntas completas NO van aquí (repo público): están en medpedia.net y en
/mnt/project-files/examenes-pedias/geneticapedia/. Aquí solo las 5 gratuitas.
"""
import json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(sys.argv[1])
c = json.load(open(os.path.join(H, "config.json"), encoding="utf-8"))
c["site"], c["questions"] = OUT, os.path.join(H, "preguntas")
tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8"); json.dump(c, tmp, ensure_ascii=False); tmp.close()
subprocess.run([sys.executable, os.path.join(H, "build.py"), tmp.name], check=True)
subprocess.run([sys.executable, os.path.join(H, "patch_site.py"), OUT], check=True)
os.unlink(tmp.name)
def sub(f, a, b):
    p = os.path.join(OUT, f); s = open(p, encoding="utf-8").read()
    if b not in s:
        assert a in s, (f, a[:60]); s = s.replace(a, b, 1); open(p, "w", encoding="utf-8").write(s)
sub("quiz/index.html", '<a href="../examenes/">exámenes tipo test</a>: más de 200 preguntas con cuatro respuestas y explicación.', '<a href="../examenes/">exámenes tipo test</a>: 5 preguntas gratuitas de muestra, y el examen completo de más de 200 preguntas en <a href="https://medpedia.net/">Medpedia</a>.')
sub("en/quiz/index.html", '<a href="../exams/">multiple-choice exams</a>: over 200 questions with four answers and an explanation.', '<a href="../exams/">multiple-choice exams</a>: 5 free sample questions, and the full exam of over 200 questions on <a href="https://medpedia.net/">Medpedia</a>.')
ES = '<section class="wrap section" id="examenes" style="padding-bottom:0"><div class="dark2" style="padding:clamp(22px,4vw,36px);border-radius:18px;display:flex;flex-wrap:wrap;gap:18px 32px;align-items:center;justify-content:space-between"><div style="flex:1 1 420px"><span class="eyebrow" style="color:var(--gold)">Nuevo · Para estudiantes y profesionales</span><h2>Exámenes tipo test de genética</h2><p>Prueba gratis 5 preguntas de muestra, con cuatro respuestas, explicación y un enlace a la ficha para repasar. El examen completo de genética, con más de 200 preguntas en diez bloques y el resultado en tu correo, está en <a href="https://medpedia.net/" style="color:inherit;font-weight:700">Medpedia</a> con la suscripción anual (45 €/año, todas las especialidades).</p></div><div class="actions" style="margin:0"><a class="btn primary" style="background:var(--gold);border-color:var(--gold);color:#fff" href="./examenes/">Hacer el examen de muestra →</a><a class="btn" href="https://medpedia.net/">Suscribirse en Medpedia</a></div></div></section>\n'
EN = '<section class="wrap section" id="exams" style="padding-bottom:0"><div class="dark2" style="padding:clamp(22px,4vw,36px);border-radius:18px;display:flex;flex-wrap:wrap;gap:18px 32px;align-items:center;justify-content:space-between"><div style="flex:1 1 420px"><span class="eyebrow" style="color:var(--gold)">New · For students and professionals</span><h2>Genetics multiple-choice exams</h2><p>Try 5 free sample questions, with four answers, an explanation and a link to the article to review. The full genetics exam, with over 200 questions across ten topics and your result by email, is on <a href="https://medpedia.net/" style="color:inherit;font-weight:700">Medpedia</a> with the annual subscription (€45/year, all specialties).</p></div><div class="actions" style="margin:0"><a class="btn primary" style="background:var(--gold);border-color:var(--gold);color:#fff" href="./exams/">Take the sample exam →</a><a class="btn" href="https://medpedia.net/">Subscribe on Medpedia</a></div></div></section>\n'
MAPA = '<section class="section wrap" id="mapa">'
sub("index.html", MAPA, ES + MAPA)
sub("en/index.html", MAPA, EN + MAPA)
for f, e in [("assets/search-es.json", {"t": "Exámenes tipo test de genética", "d": "5 preguntas gratuitas de muestra con explicación. El examen completo de más de 200 preguntas, en Medpedia.", "u": "examenes/", "k": "Exámenes", "n": ""}),
             ("assets/search-en.json", {"t": "Genetics multiple-choice exams", "d": "5 free sample questions with explanations. The full exam of over 200 questions, on Medpedia.", "u": "exams/", "k": "Exams", "n": ""})]:
    p = os.path.join(OUT, f); d = json.load(open(p, encoding="utf-8"))
    if not any(x["u"] == e["u"] for x in d): d.append(e); json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
print("exámenes: ok")
