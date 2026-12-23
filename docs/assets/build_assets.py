"""Draw the README pictures.  Run from the repo root: python3 docs/assets/build_assets.py

The hero and the terminal picture show recorded runs from docs/document_question_runs.json (made by document_map.py):
the questions, search text, passages, answers and the position of every passage are real.
social-preview.png is a 1280 x 640 capture of hero-light.svg.
"""
import json
import pathlib
import re
import textwrap

HERE = pathlib.Path(__file__).resolve().parent
RECORD = json.loads((HERE.parent / "document_question_runs.json").read_text())
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
ICON = re.sub(r"<title.*?</title>\n?", "", (HERE / "icon.svg").read_text().split(">", 1)[1].rsplit("</svg>", 1)[0])
THEMES = {
    "light": dict(slab="#f5f3f8", slab2="#ebe7f1", ink="#1d1d1f", soft="#5c5866", line="#d9d4e2", accent="#8a35c2", tint="#f1e3fb", card="#ffffff",
                  paper="#ffffff", rule="#cfc8da", glow="#bf5af2", warn="#a13d00", warntint="#fdeee3", shadow="#3b2a52", depth=".16"),
    "dark": dict(slab="#1b1821", slab2="#131118", ink="#f5f3f8", soft="#b0aaba", line="#3a3545", accent="#d08af8", tint="#3a2350", card="#25212d",
                 paper="#3a3546", rule="#665f75", glow="#bf5af2", warn="#ffb27a", warntint="#3b2618", shadow="#000000", depth=".5"),
}
FILES = {"docs/CONFIGURATION_GUIDE.md": "Configuration guide", "docs/VOICE_TRANSCRIPTION_GUIDE.md": "Voice guide",
         "docs/BUG_FIXES.md": "Bug notes", "docs/LARGER_MODELS.md": "Larger models"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, fill, size=22, weight=400, anchor="start", mono=False):
    spacing = -0.022 * size if size >= 40 else -0.01 * size if size >= 26 else 0
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"'
            + (f' letter-spacing="{spacing:.2f}"' if spacing else "") + (f' font-family="{MONO}"' if mono else "") + f">{esc(s)}</text>")


def rect(x, y, w, h, r, fill, stroke=None, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="2"' if stroke else "") + f"{extra}/>"


def svg(name, width, height, title, desc, draw):
    for theme, c in THEMES.items():
        defs = (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["slab"]}"/><stop offset="1" stop-color="{c["slab2"]}"/></linearGradient>'
                f'<filter id="s" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="10" stdDeviation="16" flood-color="{c["shadow"]}" flood-opacity="{c["depth"]}"/></filter>'
                f'<filter id="p" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="{c["shadow"]}" flood-opacity="{c["depth"]}"/></filter>'
                f'<marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse"><path d="M1 1l8 4-8 4z" fill="{c["soft"]}"/></marker></defs>')
        (HERE / f"{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="t d" font-family="{FONT}">\n'
            f'<title id="t">{esc(title)}</title>\n<desc id="d">{esc(desc)}</desc>\n{defs}\n' + "\n".join(draw(c)) + "\n</svg>\n")


# ---------------------------------------------------------------- hero

RUN, MAP = RECORD["runs"][0], RECORD["map"]
MOTION = ("<style>.r{animation:r .8s cubic-bezier(.22,1,.36,1) both}.f{animation:f .6s ease-out both}"
          "@keyframes r{from{opacity:0;transform:translateY(14px)}}@keyframes f{from{opacity:0}}"
          "@media (prefers-reduced-motion:reduce){.r,.f{animation:none}}</style>")


def at(seconds, kind, *parts):
    return f'<g class="{kind}" style="animation-delay:{seconds:.2f}s">' + "".join(parts) + "</g>"


def sheet(c, x, y, w, h, found=None):
    """One stored passage, drawn as a small page. A found one carries its rank."""
    rules = "".join(f'<path d="M{x - w / 2 + 7:.1f} {y - h / 2 + 11 + 8 * i:.1f}h{w - (14 if i < 2 else 22):.1f}" stroke="{c["rule"]}" stroke-width="2.5" stroke-linecap="round"/>' for i in range(3))
    if found:
        return (rect(x - w / 2, y - h / 2, w, h, 7, c["accent"], c["slab"])
                + text(x, y + 9, str(found), c["slab"], 26, 700, "middle"))
    return rect(x - w / 2, y - h / 2, w, h, 6, c["paper"], c["line"]) + rules


def passage_map(c, px, w, h):
    """Every stored passage at its real position (principal components of its embedding), and the four that were found."""
    tops = [p["text"][:60] for p in RUN["passages"]]
    back, front = [], []
    # both axes are turned round to suit the page; a principal component has no natural sign
    for p in sorted(MAP["passages"], key=lambda p: -p["xy"][1]):
        x, y = px(p["xy"])
        if p["start"] in tops:
            rank = tops.index(p["start"]) + 1
            front.append(at(1.5 + .16 * rank, "f", f'<path d="M{px(MAP["query"]["xy"])[0]:.1f} {px(MAP["query"]["xy"])[1]:.1f}L{x:.1f} {y:.1f}" stroke="{c["accent"]}" stroke-width="2.5" opacity=".55"/>'))
            front.append((rank, at(1.6 + .16 * rank, "f", sheet(c, x, y, w + 4, h + 4, rank))))
        else:
            back.append(sheet(c, x, y, w, h))
    qx, qy = px(MAP["query"]["xy"])
    lines = [f for f in front if isinstance(f, str)]
    pages = [f[1] for f in sorted((f for f in front if not isinstance(f, str)), reverse=True)]
    dot = at(1.2, "f", f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="26" fill="{c["glow"]}" opacity=".22"/><circle cx="{qx:.1f}" cy="{qy:.1f}" r="11" fill="{c["glow"]}" stroke="{c["slab"]}" stroke-width="3"/>')
    return ['<g filter="url(#p)">', *back, "</g>"] + lines + ['<g filter="url(#p)">', *pages, "</g>"] + [dot]


def excerpt(c, x, y, w, size):
    """Three lines of the first passage, word for word, around the one that answers the question."""
    lines = [s.strip() for s in RUN["passages"][0]["text"].splitlines()]
    i = lines.index("API Port: 7007")
    step = size * 1.75
    out = [f'<g filter="url(#s)">{rect(x, y, w, 62 + step * 3.1, 20, c["card"], c["line"])}</g>', rect(x + 18, y + 18, 34, 34, 8, c["accent"]),
           text(x + 35, y + 43, "1", c["slab"], 24, 700, "middle"), text(x + 64, y + 43, "CONFIGURATION_GUIDE.md", c["soft"], size - 2, 500)]
    for n, line in enumerate(lines[i - 1:i + 2]):
        ty = y + 66 + step * (n + .62)
        if n == 1:
            out.append(rect(x + 14, ty - size * 1.12, w - 28, size * 1.62, 8, c["tint"]))
        out.append(text(x + 26, ty, line, c["accent"] if n == 1 else c["soft"], size, 600 if n == 1 else 400, mono=True))
    return "".join(out)


def hero(c):
    px = lambda p: (872 - 510 * p[0], 296 + 424 * p[1])
    label = lambda x, y, s, anchor="start": text(x, y, s, c["soft"], 21, 500, anchor)
    return [MOTION, rect(0, 0, 1280, 640, 40, "url(#g)"), rect(1, 1, 1278, 638, 39, "none", c["line"]),
            f'<svg x="56" y="44" width="52" height="52" viewBox="0 0 512 512">{ICON}</svg>', text(124, 79, "Local LLM control panel", c["ink"], 27, 600),
            at(.1, "r", text(56, 196, "What is the", c["ink"], 62, 700), text(56, 264, "default API port?", c["ink"], 62, 700)),
            at(.8, "r", rect(56, 304, 424, 56, 28, c["tint"]), text(84, 340, "Search", c["accent"], 23, 600), text(172, 339, f'"{MAP["query"]["text"]}"', c["accent"], 22, 400, mono=True)),
            at(1.0, "f", f'<path d="M482 332C560 332 600 236 {px(MAP["query"]["xy"])[0] - 30:.0f} {px(MAP["query"]["xy"])[1] + 6:.0f}" fill="none" stroke="{c["accent"]}" stroke-width="3" stroke-linecap="round" stroke-dasharray="1 9"/>'),
            *passage_map(c, px, 34, 42),
            label(612, 78, "Configuration guide"), label(1226, 176, "Voice guide", "end"), label(654, 566, "Bug notes", "end"), label(836, 376, "Larger models"),
            at(2.7, "r", excerpt(c, 850, 414, 374, 22)),
            at(3.5, "r", text(56, 470, "The default API port", c["accent"], 50, 700), text(56, 528, "is 7007.", c["accent"], 50, 700)),
            at(3.9, "f", text(56, 580, "Answered by a 1.5B model on one Mac", c["soft"], 22, 500))]


def hero_phone(c):
    px = lambda p: (372 - 560 * p[0], 616 + 480 * p[1])
    label = lambda x, y, s, anchor="start": text(x, y, s, c["soft"], 27, 500, anchor)
    return [MOTION, rect(0, 0, 780, 1450, 56, "url(#g)"), rect(1, 1, 778, 1448, 55, "none", c["line"]),
            f'<svg x="48" y="48" width="64" height="64" viewBox="0 0 512 512">{ICON}</svg>', text(130, 92, "Local LLM control panel", c["ink"], 34, 600),
            at(.1, "r", text(48, 212, "What is the", c["ink"], 74, 700), text(48, 292, "default API port?", c["ink"], 74, 700)),
            *passage_map(c, px, 42, 52),
            label(48, 366, "Configuration guide"), label(732, 488, "Voice guide", "end"), label(292, 940, "Bug notes"), label(332, 712, "Larger models"),
            at(2.7, "r", excerpt(c, 48, 994, 684, 30)),
            at(3.5, "r", text(48, 1298, "The default API port", c["accent"], 62, 700), text(48, 1366, "is 7007.", c["accent"], 62, 700)),
            at(3.9, "f", text(48, 1416, "Answered by a 1.5B model on one Mac", c["soft"], 28, 500))]


# ---------------------------------------------------------------- architecture

def box(c, x, y, w, h, head, lines, mine, size=26, small=21):
    top = y + (h - size * 1.2 - len(lines) * small * 1.4) / 2 + size * .95
    body = "".join(text(x + w / 2, top + (i + 1) * small * 1.4 + 2, s, c["soft"], small, 400, "middle", mono="/" in s and " " not in s) for i, s in enumerate(lines))
    return rect(x, y, w, h, 20, c["tint"] if mine else c["card"], c["accent"] if mine else c["line"]) + text(x + w / 2, top, head, c["ink"], size, 700, "middle") + body


def arrow(c, d, both=False):
    return f'<path d="{d}" fill="none" stroke="{c["soft"]}" stroke-width="2.5" stroke-linecap="round" marker-end="url(#a)"' + (' marker-start="url(#a)"' if both else "") + "/>"


def legend(c, x, y, size=21):
    return (rect(x, y - 17, 22, 22, 6, c["tint"], c["accent"]) + text(x + 32, y, "this repository", c["soft"], size)
            + rect(x + 32 + size * 7.6, y - 17, 22, 22, 6, c["card"], c["line"]) + text(x + 64 + size * 7.6, y, "other projects", c["soft"], size))


def architecture(c):
    t = lambda x, y, s, anchor="start": text(x, y, s, c["soft"], 21, 400, anchor)
    return [rect(1, 1, 938, 878, 36, "url(#g)", c["line"]), text(40, 52, "Your Mac", c["ink"], 28, 700), legend(c, 500, 50),
            box(c, 40, 88, 400, 142, "Control panel", ["ui/ControlPanel.py", "Streamlit, port 7006"], True),
            box(c, 560, 88, 340, 142, "Tools", ["server/tools/", "18 tools in 8 groups"], True),
            arrow(c, "M448 136H550"), t(499, 122, "call", "middle"), arrow(c, "M552 184H450"), t(499, 214, "result", "middle"),
            arrow(c, "M84 240V376"), t(98, 296, "messages,"), t(98, 324, "tool list"), arrow(c, "M270 378V242"), t(284, 296, "tool call,"), t(284, 324, "or text"),
            box(c, 40, 388, 400, 142, "mlx-omni-server", ["/v1/chat/completions", "FastAPI, port 7007"], False),
            arrow(c, "M640 240V376"), t(626, 314, "query", "end"), arrow(c, "M740 378V242"), t(754, 314, "4 passages"),
            box(c, 560, 388, 340, 142, "Document search", ["server/tools/rag.py", "LangChain, 1,000 characters"], True),
            arrow(c, "M84 540V676"), t(98, 614, "prompt"), arrow(c, "M270 678V542"), t(284, 614, "tokens"),
            box(c, 40, 688, 400, 142, "MLX model", ["Qwen2.5 1.5B, 4-bit", "on the GPU, through mlx-lm"], False),
            arrow(c, "M640 540V676", True), t(626, 614, "text, vectors", "end"), arrow(c, "M820 540V676", True), t(806, 614, "nearest", "end"),
            box(c, 560, 688, 164, 142, "MiniLM-L6", ["384 numbers", "on the CPU"], False, 24), box(c, 736, 688, 164, 142, "Chroma", ["./chroma_db", "on disk"], False, 24),
            text(1142, 52, "Online", c["ink"], 28, 700, "middle"),
            box(c, 1030, 88, 224, 172, "Live data", ["Yahoo Finance", "CoinGecko", "DuckDuckGo"], False),
            arrow(c, "M908 160H1020", True), t(984, 142, "HTTPS", "middle"),
            box(c, 1030, 688, 224, 142, "Hugging Face", ["model files,", "first run only"], False),
            arrow(c, "M1142 838V856H240V840")]


def architecture_phone(c):
    t = lambda x, y, s, anchor="start": text(x, y, s, c["soft"], 18, 400, anchor)
    b = lambda y, head, lines, mine, x=28, w=424: box(c, x, y, w, 112, head, lines, mine, 23, 18)

    def link(y, down, up, x=0):
        return arrow(c, f"M{150 + x} {y + 8}V{y + 58}") + t(138 + x, y + 40, down, "end") + arrow(c, f"M{300 + x} {y + 60}V{y + 10}") + t(312 + x, y + 40, up)
    return [rect(1, 1, 478, 1090, 30, "url(#g)", c["line"]), text(28, 46, "Your Mac", c["ink"], 24, 700), legend(c, 28, 80, 18),
            b(104, "MLX model", ["Qwen2.5 1.5B, 4-bit", "on the GPU, through mlx-lm"], False), link(216, "tokens", "prompt"),
            b(284, "mlx-omni-server", ["/v1/chat/completions", "FastAPI, port 7007"], False), link(396, "tool call", "messages, tools"),
            b(464, "Control panel", ["ui/ControlPanel.py", "Streamlit, port 7006"], True), link(576, "call", "result"),
            b(644, "Tools", ["server/tools/", "18 tools in 8 groups"], True), link(756, "query", "4 passages"),
            b(824, "Document search", ["server/tools/rag.py", "LangChain, 1,000 characters"], True),
            arrow(c, "M130 944V976", True), arrow(c, "M350 944V976", True),
            box(c, 28, 984, 204, 84, "MiniLM-L6", ["384 numbers, CPU"], False, 21, 18), box(c, 248, 984, 204, 84, "Chroma", ["./chroma_db"], False, 21, 18),
            text(28, 1134, "Online", c["ink"], 24, 700),
            box(c, 28, 1152, 204, 124, "Live data", ["Yahoo Finance,", "CoinGecko,", "DuckDuckGo"], False, 21, 18),
            box(c, 248, 1152, 204, 124, "Hugging Face", ["model files,", "first run only"], False, 21, 18)]


# ---------------------------------------------------------------- flow charts: one tall column, read on any width

def flow(c, steps):
    """steps: (kind, heading, detail lines, side). side: (edge label, lines, is it a failure). Kinds: step, ask, end, title."""
    out, y, last = [], 24, None
    for kind, head, lines, side in steps:
        if kind == "title":
            out.append(text(18, y + 26, head, c["accent"], 24, 700))
            y, last = y + 48, None
            continue
        h = 58 + 27 * len(lines)
        if last:
            out.append(arrow(c, f"M186 {last + 4}V{y - 5}") + (text(200, (last + y) / 2 + 7, "yes" if asked else "", c["soft"], 20) if asked else ""))
        fill, stroke = {"step": (c["card"], c["line"]), "ask": (c["tint"], c["accent"]), "end": (c["accent"], None)}[kind]
        ink = c["slab"] if kind == "end" else c["ink"]
        out.append(rect(14, y, 344, h, 29 if kind != "step" else 16, fill, stroke) + text(186, y + 37, head, ink, 22, 650, "middle")
                   + "".join(text(186, y + 65 + 27 * i, s, c["soft"], 20, 400, "middle") for i, s in enumerate(lines)))
        if side:
            label, note, bad = side
            sh = 22 + 27 * len(note)
            top = y + h / 2 - sh / 2
            out.append(arrow(c, f"M362 {y + h / 2}H404") + (text(383, y + h / 2 - 10, label, c["soft"], 20, 400, "middle") if label else "")
                       + rect(410, top, 216, sh, 14, c["warntint"] if bad else c["card"], None if bad else c["line"])
                       + "".join(text(424, top + 31 + 27 * i, s, c["warn"] if bad else c["ink"], 20, 500) for i, s in enumerate(note)))
        last, asked, y = y + h, kind == "ask", y + h + 44
    return out, y - 20


TOOL_LOOP = [
    ("step", "You ask a question", ["with some tools switched on"], None),
    ("step", "First request to the model", ["temperature 0.7, 512 tokens,", "120 second limit"], ("", ["Server error:", "shown in the chat"], True)),
    ("ask", "Did it ask for a tool?", [], ("no", ["Asks again and", "streams the text"], False)),
    ("ask", "Are the arguments valid JSON?", [], ("no", ["Shows the raw text", "and skips this call"], True)),
    ("step", "Run the tool", ["price lookups: 5 to 10 s limit"], ("", ["Failure or unknown", "name: an error result,", "not a crash"], True)),
    ("ask", "Does the model need to see it?", [], ("no", ["Prices, tables and", "summaries: drawn as", "they came"], False)),
    ("step", "Second request, with the result", ["as a message with role: tool"], ("", ["Document results fail", "here with error 422"], True)),
    ("ask", "Did it write an answer?", [], ("no", ["Stops with a warning:", "one round of tools"], True)),
    ("end", "Answer in the chat", [], None)]
DOCUMENTS = [
    ("title", "Add a file", [], None),
    ("ask", "Is it PDF, text or Markdown?", [], ("no", ["Refused, with the", "file type named"], True)),
    ("step", "Cut it into passages", ["1,000 characters, 200 shared"], None),
    ("step", "Turn each into 384 numbers", ["all-MiniLM-L6-v2, on the CPU"], None),
    ("step", "Store them in Chroma", ["./chroma_db"], ("", ["Same file again:", "stored twice"], True)),
    ("title", "Ask", [], None),
    ("ask", "Did the model write a search?", ["tool_choice: required"], ("no", ["Stops: no search,", "no answer"], True)),
    ("step", "Find the 20 nearest passages", ["by distance between vectors"], ("", ["Nothing stored:", "stops"], True)),
    ("step", "Keep 4 that differ", ["maximal marginal relevance"], ("", ["The right passage", "can be dropped here"], True)),
    ("step", "The model reads the 4", ["and writes one sentence"], None),
    ("end", "Answer, with its sources", [], None)]


# ---------------------------------------------------------------- terminal

def terminal(c, width, size, columns):
    """A recorded run of examples/document_question.py. Passages are cut to one line, nothing else is changed."""
    run, char, step = RECORD["runs"][2], size * .602, size * 1.62
    rows = []
    add = lambda s, fill, weight=400, indent="": rows.extend((line, fill, weight) for line in textwrap.wrap(s, columns, subsequent_indent=indent))
    add(f'$ python examples/document_question.py "{run["question"]}"', c["ink"], 600, "    ")
    rows.append(None)
    add("tool_call", c["soft"])
    add(f'  {run["tool_call"]["name"]}', c["accent"], 600)
    add(f'  {run["tool_call"]["arguments"]}', c["accent"], 400, "  ")
    rows.append(None)
    add("passages", c["soft"])
    for n, p in enumerate(run["passages"], 1):
        start = next(s for s in p["text"].splitlines() if s.strip()).strip("# ")
        line = f'  {n}  {p["source"].removeprefix("docs/")}'
        rows.append((line, c["ink"], 400, start if len(line) + 6 + len(start[:26]) < columns else None))
    rows.append(None)
    add("answer", c["soft"])
    add(f'  {run["answer"]}', c["ink"], 600, "  ")
    y, out = 62 + step, []
    for row in rows:
        if row:
            out.append(text(28, y, row[0].replace(" ", "\u00a0"), row[1], size, row[2], mono=True))
            if len(row) > 3 and row[3]:
                room = columns - 38
                out.append(text(28 + 38 * char, y, row[3][:room - 1] + ("…" if len(row[3]) >= room else ""), c["soft"], size, mono=True))
        y += step if row else step * .6
    h = y - step + 34
    dots = "".join(f'<circle cx="{34 + 22 * i}" cy="30" r="6.5" fill="{c["line"]}"/>' for i in range(3))
    return [rect(1, 1, width - 2, h - 2, 18, "url(#g)", c["line"]), dots, text(width / 2, 36, f"recorded {run['measured_at'][:10]}", c["soft"], size - 1, 400, "middle"), *out], h


if __name__ == "__main__":
    story = (f'The question "{RUN["question"]}" becomes the search "{MAP["query"]["text"]}". It lands on a map of 29 stored passages, four are found, '
             f'the first contains the line API Port: 7007, and the model answers: {RUN["answer"]}')
    svg("hero", 1280, 640, "Local LLM control panel", story, hero)
    svg("hero-phone", 780, 1450, "Local LLM control panel", story, hero_phone)
    parts = ("On the Mac: the Streamlit control panel on port 7006, 18 tools in 8 groups, document search, mlx-omni-server on port 7007, the MLX model, "
             "the MiniLM embedding model and a Chroma database. Online: Yahoo Finance, CoinGecko and DuckDuckGo for live data, and Hugging Face for model files on the first run.")
    svg("architecture", 1270, 880, "How the parts fit together", parts, architecture)
    svg("architecture-phone", 480, 1290, "How the parts fit together", parts, architecture_phone)
    for name, title, steps in (("tool-loop", "What happens when the model asks for a tool", TOOL_LOOP), ("documents", "How a document becomes an answer", DOCUMENTS)):
        height = flow(THEMES["light"], steps)[1]
        words = " ".join(f"{head}. {' '.join(lines)}" + (f" ({side[0] or 'otherwise'}: {' '.join(side[1])})" if side else "") for _, head, lines, side in steps)
        svg(name, 640, height + 16, title, words, lambda c: [rect(1, 1, 638, height + 14, 30, "url(#g)", c["line"]), *flow(c, steps)[0]])
    for name, shape in (("document-run", (1000, 18, 86)), ("document-run-phone", (480, 16, 43))):
        height = round(terminal(THEMES["light"], *shape)[1])
        svg(name, shape[0], height, "A recorded document question", f'{RECORD["runs"][2]["question"]} {RECORD["runs"][2]["answer"]}', lambda c: terminal(c, *shape)[0])
