"""Build midashi.app/credits/ with the stroke-order drawing made from KanjiVG.

KanjiVG files: https://github.com/KanjiVG/kanjivg/tree/master/kanji
(copyright Ulrich Apel, CC BY-SA 3.0). Download the characters you want
into a folder, then run from the repo root:

    python3 tools/build_credits.py /path/to/kanjivg/kanji

The page is plain HTML and CSS: no scripts, nothing loaded from elsewhere.
"""
import os, re, sys

KVG = sys.argv[1] if len(sys.argv) > 1 else "kanjivg"
WORD = "見出し"          # drawn on a loop at the top of the page
STRIP = "見"             # shown stroke by stroke under it
STROKE_S = 0.42          # seconds per stroke
GAP_S = 0.12             # pause between strokes
HOLD_S = 2.4             # finished word stays up this long
FADE_S = 0.6


def strokes(ch):
    path = os.path.join(KVG, f"{ord(ch):05x}.svg")
    src = open(path, encoding="utf-8").read()
    return re.findall(r'<path id="kvg:[0-9a-f]+-s\d+"[^>]*\sd="([^"]+)"', src)


def start(d):
    x, y = re.match(r"[Mm]\s*([-\d.]+)[,\s]*([-\d.]+)", d).groups()
    return float(x), float(y)


def guide(x0):
    return (f'<rect x="{x0 + 2}" y="2" width="105" height="105" rx="6" class="cell"/>'
            f'<path d="M{x0 + 54.5} 4V105M{x0 + 4} 54.5H{x0 + 105}" class="cross"/>')


# The looping word
chars = [strokes(c) for c in WORD]
n = sum(len(s) for s in chars)
cycle = n * (STROKE_S + GAP_S) + HOLD_S + FADE_S
pct = lambda t: f"{100 * t / cycle:.2f}%"
keys, ghost, ink = [], [], []
i = 0
for k, paths in enumerate(chars):
    x0 = 109 * k
    ghost.append(guide(x0))
    for d in paths:
        t0 = i * (STROKE_S + GAP_S)
        keys.append(
            f"@keyframes s{i}{{0%,{pct(t0)}{{stroke-dashoffset:1;opacity:0}}"
            f"{pct(t0 + 0.01)}{{opacity:1}}{pct(t0 + STROKE_S)}{{stroke-dashoffset:0}}"
            f"{pct(cycle - FADE_S)}{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}}}"
            f".draw .s{i}{{animation-name:s{i}}}")
        tr = f' transform="translate({x0} 0)"' if x0 else ""
        ghost.append(f'<path d="{d}"{tr} class="ghost"/>')
        ink.append(f'<path d="{d}"{tr} pathLength="1" class="s{i}"/>')
        i += 1

word_svg = (f'<svg class="draw" viewBox="0 0 {109 * len(WORD)} 109" role="img" '
            f'aria-label="{WORD}, written stroke by stroke">'
            + "".join(ghost) + '<g class="ink">' + "".join(ink) + "</g></svg>")

# The strip: one cell per stroke, the new stroke in red with a dot where the brush starts
cells = []
paths = strokes(STRIP)
for j in range(len(paths)):
    done = "".join(f'<path d="{d}"/>' for d in paths[:j])
    x, y = start(paths[j])
    cells.append(
        f'<li><svg viewBox="0 0 109 109" aria-hidden="true">{guide(0)}'
        f'<g class="done">{done}</g><path d="{paths[j]}" class="now"/>'
        f'<circle cx="{x}" cy="{y}" r="5.5" class="dot"/></svg><span>{j + 1}</span></li>')
strip = (f'<ol class="strip" aria-label="{STRIP} in {len(paths)} strokes">' + "".join(cells) + "</ol>")

PAGE = open(os.path.join(os.path.dirname(__file__), "credits.template.html"), encoding="utf-8").read()
out = (PAGE.replace("{{KEYFRAMES}}", f".draw .ink path{{animation-duration:{cycle:.2f}s}}" + "".join(keys))
           .replace("{{WORD_SVG}}", word_svg)
           .replace("{{STRIP}}", strip)
           .replace("{{STROKES}}", str(n)))
os.makedirs("credits", exist_ok=True)
open("credits/index.html", "w", encoding="utf-8").write(out)
print(f"credits/index.html: {WORD} {n} strokes, {cycle:.1f}s loop; strip {STRIP} {len(paths)} cells")
