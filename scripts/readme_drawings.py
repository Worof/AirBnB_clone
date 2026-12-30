"""The still pictures of the README: the street, the map of the system and
the numbers. The houses are the site's own drawings from public/art, and the
numbers are counted from the code.
"""
import base64
import io
import json
import re
import subprocess
import sys
from pathlib import Path
from fontTools import subset, ttLib

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
INK, SOFT, LAGOON, MANGO = "#1C2B33", "#52646D", "#0B5D57", "#F6A821"
SKY, LINE, WHITE = "#DDEFEF", "#C7D3D5", "#FFFFFF"


def font(name, file, text):
    """Returns a font with only the letters that are used."""
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern", "tnum", "liga"]
    letters = ttLib.TTFont(PUBLIC / "fonts" / file)
    cut = subset.Subsetter(options)
    cut.populate(text="".join(sorted(set(text))) + " ")
    cut.subset(letters)
    letters.flavor = "woff2"
    data = io.BytesIO()
    letters.save(data)
    return "@font-face{{font-family:{};font-weight:200 900;src:url(data:" \
        "font/woff2;base64,{})}}".format(
            name, base64.b64encode(data.getvalue()).decode())


def picture(width, height, label, body, style=""):
    """Wraps drawings and texts in one SVG file."""
    text = re.sub(r"<[^>]*>", " ", body)
    fonts = font("G", "gabarito-latin-wght-normal.woff2", text) + font(
        "A", "atkinson-hyperlegible-next-latin-wght-normal.woff2", text)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" '
            'role="img" aria-label="{}"><style>{}text{{font-family:A,'
            'sans-serif;fill:{}}}.g{{font-family:G,sans-serif;font-weight:'
            '700}}{}</style>{}</svg>\n').format(
                width, height, label, fonts, INK, style, body)


def art(name, x, base, height):
    """Places one of the site's drawings, standing on the line `base`."""
    source = (PUBLIC / "art" / (name + ".svg")).read_text()
    box = [float(n) for n in re.search(
        r'viewBox="([^"]+)"', source).group(1).split()]
    width = box[2] * height / box[3]
    # The names inside a drawing have to stay unique on the street.
    source = re.sub(r'id="', 'id="{}-'.format(name), source)
    source = source.replace("url(#", "url(#{}-".format(name))
    inside = source[source.index(">") + 1:source.rindex("</svg>")]
    return '<svg x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{}" viewBox=' \
        '"{}">{}</svg>'.format(x, base - height, width, height, " ".join(
            str(n) for n in box), inside), width


def words(x, y, text, size=17, extra=""):
    """Writes a line."""
    return '<text x="{}" y="{}" font-size="{}" {}>{}</text>'.format(
        x, y, size, extra, text)


def cloud(x, y, size, seconds):
    """Draws a slow cloud."""
    return '<g class=c style="animation-duration:{}s"><path transform="' \
        'translate({} {}) scale({})" fill="#fff" d="M10 40a16 16 0 0 1 2-32 ' \
        '22 22 0 0 1 42-2 15 15 0 0 1 22 12 11 11 0 0 1 0 22z"/></g>'.format(
            seconds, x, y, size).replace("class=c", 'class="c"')


def hero(*_):
    """The street from the home page."""
    base, x, street = 470, 26, ""
    for name in ("townhouse", "gable", "lamp", "seaside", "bakery", "tree",
                 "arcade", "block", "rooftop"):
        drawing, width = art(name, x, base, 196)
        street += drawing
        x += width + 7
    body = '<rect width="1200" height="510" fill="{}"/>'.format(SKY)
    body += '<circle cx="1050" cy="104" r="40" fill="{}"/>'.format(MANGO)
    body += cloud(720, 60, 1.25, 26) + cloud(950, 120, .9, 34) + \
        cloud(860, 170, .7, 30)
    icon = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", (
        PUBLIC / "images" / "icon.svg").read_text())
    body += '<svg x="56" y="54" width="64" height="64" viewBox="0 0 32 32">' \
        '{}</svg>'.format(icon)
    body += words(134, 108, "hbnb", 66, 'class="g"')
    body += words(58, 172, "Search, book, host, and let five agents plan "
                  "the trip.", 26)
    body += words(58, 208, "A booking site grown from a command line, in "
                  "English and Arabic.", 21, 'fill="{0}" style="fill:{0}"'
                  .format(SOFT))
    body += '<rect y="{}" width="1200" height="40" fill="#fff"/><rect y="{}"' \
        ' width="1200" height="5" fill="{}"/>'.format(base, base, INK)
    (ROOT / "docs/readme/hero.svg").write_text(picture(
        1200, 510, "hbnb: a street of houses, and every door is a place to "
        "stay", body + street,
        "@keyframes d{from{transform:translateX(-24px)}to{transform:"
        "translateX(30px)}}.c{animation:d 30s ease-in-out infinite alternate}"
        "@media(prefers-reduced-motion:reduce){.c{animation:none}}"))
    print("hero")


# -- The system -------------------------------------------------------------


def box(x, y, width, height, title, lines=(), fill=WHITE, dark=False):
    """Draws a box with a title and some lines."""
    color = ' style="fill:#fff"' if dark else ""
    result = '<rect x="{}" y="{}" width="{}" height="{}" rx="8" fill="{}" ' \
        'stroke="{}" stroke-width="2"/>'.format(
            x, y, width, height, fill, fill if dark else INK)
    result += words(x + 16, y + 30, title, 21, 'class="g"' + color)
    for number, line in enumerate(lines):
        result += words(x + 16, y + 55 + number * 22, line, 16.5, color)
    return result


def arrow(path, label="", x=0, y=0, dashed=False, anchor="start"):
    """Draws an arrow with a word next to it."""
    return '<path d="{}" fill="none" stroke="{}" stroke-width="2.5" ' \
        'marker-end="url(#a)"{}/>'.format(
            path, LAGOON, ' stroke-dasharray="7 6"' if dashed else "") + (
                words(x, y, label, 16, 'text-anchor="{0}" style="fill:{1}"'
                      .format(anchor, LAGOON)) if label else "")


def architecture(*_):
    """Everything that runs, and what talks to what."""
    body = '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" ' \
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path ' \
        'd="M0 0L10 5L0 10z" fill="{}"/></marker></defs><rect width="1200" ' \
        'height="800" fill="#fff"/>'.format(LAGOON)
    body += box(30, 40, 270, 190, "Browser", (
        "Pages from the server,", "one plain JavaScript file",
        "Leaflet for the maps", "Answers appear while", "they are written"),
        SKY)
    body += '<rect x="400" y="40" width="420" height="500" rx="10" fill="' \
        '{0}" stroke="{1}" stroke-width="2"/>'.format("#F3F9F9", INK)
    body += words(420, 74, "Vercel, Frankfurt: one Flask app", 22,
                  'class="g"')
    for number, (title, line) in enumerate((
            ("Front door", "security.py: forms, limits, sign-in, CSP"),
            ("Pages", "catalog, stays, pay, host, messages, trips"),
            ("Assistant", "assistant.py: tools, cards, Confirm"),
            ("Trip planner", "planner.py: five agents, two threads"),
            ("Models", "ai.py: first answer wins, no answer = rules"),
            ("Languages", "arabic.py: 580 texts, right to left"))):
        body += box(420, 92 + number * 73, 380, 64, title, (line,))
    body += box(400, 610, 420, 150, "Neon Postgres", (
        "Users, places, bookings, messages, trips",
        "Refuses two bookings for one night",
        "Keeps only hashes of passwords and sessions",
        "Counts for the daily limits"), LAGOON, True)
    body += box(920, 40, 250, 118, "Language models", (
        "Gemini: three models,", "then Vercel AI Gateway,",
        "each one a backup"), MANGO)
    body += box(920, 196, 250, 140, "Free knowledge", (
        "Open-Meteo: weather", "Wikivoyage: things to do",
        "Wikipedia: the rest", "No keys needed"))
    body += box(920, 374, 250, 74, "Stripe", ("Test mode only, optional",))
    body += box(920, 486, 250, 74, "Mail", ("Any SMTP server, optional",))
    body += box(30, 300, 270, 118, "Loaded by the browser", (
        "Map tiles: OpenStreetMap", "Photos: Unsplash, or the",
        "site for uploaded ones"))
    body += box(30, 610, 270, 150, "GitHub", (
        "Every push: 261 tests on", "a real Postgres, and style",
        "Every Monday: 20 questions", "for the assistant"), SKY)
    body += arrow("M300 120H396", "HTTPS", 348, 110, anchor="middle")
    body += arrow("M396 170H304", "HTML, JSON", 348, 194, anchor="middle")
    body += arrow("M165 230V296")
    body += arrow("M820 100H916", "", 0, 0)
    body += arrow("M820 262H916") + arrow("M820 411H916")
    body += arrow("M820 523H916")
    body += arrow("M610 540V606", "SQL, and new migrations at each deploy",
                  622, 580)
    body += arrow("M165 610V500H396", "deploys every push", 178, 490)
    body += box(920, 610, 250, 150, "Demo accounts", (
        "One press, no email,", "a sample listing, and a", "guest who wrote",
        "Deleted after 24 hours"))
    (ROOT / "docs/readme/architecture.svg").write_text(picture(
        1200, 800, "The browser, the Flask app on Vercel, the Postgres "
        "database, the language models and the free sources of knowledge",
        body))
    print("architecture")


# -- The numbers ------------------------------------------------------------


def count_lines(*patterns):
    """Counts the lines of some files."""
    return sum(len(path.read_text(errors="replace").splitlines())
               for pattern in patterns for path in ROOT.glob(pattern))


def stats(*_):
    """Counts the project and draws the result."""
    from web import arabic, checks
    tests = subprocess.run(
        [sys.executable, "-c", "import unittest;print(unittest.TestLoader()"
         ".discover('tests').countTestCases())"], cwd=ROOT,
        capture_output=True, text=True, check=True).stdout.split()[-1]
    tables = len(re.findall(r"^create table", "\n".join(
        p.read_text() for p in (ROOT / "database/migrations").glob("*.sql")),
        re.M)) + 1  # setup_db.py keeps a list of the migrations.
    arabic_lines = count_lines("web/arabic.py")
    parts = [
        ("Website", count_lines("app.py", "setup_db.py", "web/*.py") -
         arabic_lines, LAGOON),
        ("Tests", count_lines("tests/**/*.py"), MANGO),
        ("Console and models", count_lines(
            "console.py", "models/**/*.py"), "#F19CAE"),
        ("Pages, styles, scripts", count_lines(
            "web/templates/*", "public/css/*", "public/js/*"), "#8FC1C4"),
        ("Arabic", arabic_lines, "#B9A7DC"),
        ("Database", count_lines("database/migrations/*"), INK)]
    numbers = [(tests, "automatic tests"),
               (str(len(checks.questions())), "questions to check the AI"),
               (str(len(arabic.TEXTS)), "texts in two languages"),
               (str(tables), "tables, in 7 migrations"),
               (str(len((ROOT / "requirements.txt").read_text().split(
                   "\n")) - 1), "Python packages")]
    (ROOT / "docs/readme/stats.json").write_text(json.dumps(
        {"numbers": {label: int(n) for n, label in numbers},
         "lines": {name: n for name, n, _ in parts}}, indent=1) + "\n")
    body = '<rect width="1200" height="330" fill="#fff"/>'
    for number, (value, label) in enumerate(numbers):
        x = 30 + number * 234
        body += words(x, 78, value, 66, 'class="g" style="fill:{}"'.format(
            LAGOON))
        body += words(x, 110, label, 18)
    total, x = sum(n for _, n, _ in parts), 30
    body += words(30, 178, "{:,} lines of code".format(total), 22,
                  'class="g"')
    for number, (name, value, color) in enumerate(parts):
        width = value / total * 1140
        body += '<rect x="{:.1f}" y="196" width="{:.1f}" height="40" fill="' \
            '{}"/>'.format(x, width - 3, color)
        x += width
        column, row = number % 3, number // 3
        body += '<rect x="{0}" y="{1}" width="18" height="18" fill="{2}"/>' \
            .format(30 + column * 380, 256 + row * 32, color)
        body += words(58 + column * 380, 271 + row * 32, "{}, {:,}".format(
            name, value), 18)
    (ROOT / "docs/readme/stats.svg").write_text(picture(
        1200, 330, ", ".join(" ".join(n) for n in numbers), body))
    print("stats", numbers, total)


DRAWINGS = {"hero": hero, "architecture": architecture, "stats": stats}
