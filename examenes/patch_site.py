"""Enlaza la sección de exámenes desde el resto de la web (idempotente). Uso: python3 patch_site.py <site>"""
import glob, os, re, sys, json
S = sys.argv[1]; os.chdir(S)
n = 0
for f in glob.glob("**/index.html", recursive=True) + ["404.html"]:
    s = open(f, encoding="utf-8").read(); o = s
    if "examenes/\">Exámenes tipo test" not in s and "exams/\">Exams" not in s:
        if f.startswith("en/"):
            s = re.sub(r'(<a href="((?:\./)?(?:\.\./)*(?:en/)?)quiz/">Quiz</a>)', r'\1<a href="\2exams/">Exams</a>', s)
            s = re.sub(r'(<li><a href="((?:\./)?(?:\.\./)*(?:en/)?)quiz/">Quiz</a>)<a href="[^"]*exams/">Exams</a>(</li>)', r'\1\3<li><a href="\2exams/">Exams</a></li>', s)
        else:
            s = re.sub(r'(<a href="(/|(?:\./)?(?:\.\./)*)quiz/">Quiz</a>)', r'\1<a href="\2examenes/">Exámenes tipo test</a>', s)
            s = re.sub(r'(<li><a href="((?:\./)?(?:\.\./)*)quiz/">Quiz</a>)<a href="[^"]*examenes/">Exámenes tipo test</a>(</li>)', r'\1\3<li><a href="\2examenes/">Exámenes tipo test</a></li>', s)
    if s != o: open(f, "w", encoding="utf-8").write(s); n += 1
print("páginas enlazadas:", n)
# tarjetas en «Todos los temas»
for f, old, new in [
    ("temas/index.html", '<a class="card" href="../quiz/"><span class="tag">Quiz</span><h3>Pon a prueba lo que sabes</h3><span class="more">→</span></a>',
     '<a class="card" href="../examenes/"><span class="tag">Exámenes</span><h3>Exámenes tipo test para estudiantes y profesionales</h3><span class="more">→</span></a>'),
    ("en/topics/index.html", '<a class="card" href="../quiz/"><span class="tag">Quiz</span><h3>Test what you know</h3><span class="more">→</span></a>',
     '<a class="card" href="../exams/"><span class="tag">Exams</span><h3>Multiple-choice exams for students and professionals</h3><span class="more">→</span></a>')]:
    s = open(f, encoding="utf-8").read()
    if new not in s: s = s.replace(old, old + new); open(f, "w", encoding="utf-8").write(s); print("tarjeta", f)
# aviso en el quiz general
for f, anchor, add in [
    ("quiz/index.html", '<div class="wrap narrow"><div class="filters" id="quiz-modes">', '<div class="wrap narrow"><p class="note">¿Estudias o trabajas en salud? Prueba los <a href="../examenes/">exámenes tipo test</a>: más de 200 preguntas con cuatro respuestas y explicación.</p></div>\n'),
    ("en/quiz/index.html", '<div class="wrap narrow"><div class="filters" id="quiz-modes">', '<div class="wrap narrow"><p class="note">Studying or working in health? Try the <a href="../exams/">multiple-choice exams</a>: over 200 questions with four answers and an explanation.</p></div>\n')]:
    s = open(f, encoding="utf-8").read()
    if add not in s and anchor in s: s = s.replace(anchor, add + anchor, 1); open(f, "w", encoding="utf-8").write(s); print("aviso", f)
