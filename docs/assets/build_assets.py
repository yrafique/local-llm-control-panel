"""Draw the README pictures.  Run from the repo root: python3 docs/assets/build_assets.py

The candles in the hero are real prices saved in hero_prices.json, which records when and how they were fetched.
"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
PRICES = json.loads((HERE / "hero_prices.json").read_text())
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
ICON = re.sub(r"<title.*?</title>\n", "", (HERE / "icon.svg").read_text().split(">", 1)[1].rsplit("</svg>", 1)[0])
THEMES = {
    "light": dict(card="#f6f8fa", ink="#1f2328", soft="#59636e", line="#d1d9e0", accent="#8a35c2", tint="#f0e2fb", box="#ffffff", up="#8a35c2", down="#8c959f"),
    "dark": dict(card="#161b22", ink="#f0f6fc", soft="#9ea7b0", line="#3d444d", accent="#d08af8", tint="#33204a", box="#0d1117", up="#bf5af2", down="#7d8590"),
}


def text(x, y, s, fill, size=24, weight=400, anchor="start", extra=""):
    spacing = ' letter-spacing="-0.6"' if size >= 30 else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{spacing}{extra}>{s}</text>'


def svg(name, height, title, desc, draw, width=640):
    for theme, c in THEMES.items():
        (HERE / f"{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}">\n<title id="t">{title}</title>\n<desc id="d">{desc}</desc>\n'
            f'<rect width="{width}" height="{height}" rx="{20 if width == 640 else 0}" fill="{c["card"]}"/>\n' + "\n".join(draw(c)) + "\n</svg>\n")


def candles(c, x, y, w, h, delay=None):
    low, high = min(PRICES["low"]), max(PRICES["high"])
    py = lambda v: y + (high - v) / (high - low) * h
    step, out = w / len(PRICES["x"]), []
    for i, (o, hi, lo, cl) in enumerate(zip(*(PRICES[k] for k in ("open", "high", "low", "close")))):
        cx, col = x + step * (i + .5), c["up"] if cl >= o else c["down"]
        style = f' class="s" style="animation-delay:{delay + i * .15:.2f}s"' if delay is not None else ""
        out.append(f'<g{style}><path d="M{cx:.1f} {py(hi):.1f}V{py(lo):.1f}" stroke="{col}" stroke-width="3" stroke-linecap="round"/>'
                   f'<rect x="{cx - step * .3:.1f}" y="{py(max(o, cl)):.1f}" width="{step * .6:.1f}" height="{max(4, abs(py(o) - py(cl))):.1f}" rx="4" fill="{col}"/></g>')
    return out


def hero(c):
    step = lambda delay, *parts: f'<g class="s" style="animation-delay:{delay}s">' + "".join(parts) + "</g>"
    code = f' font-family="{MONO}"'
    return ["<style>.s{animation:in .5s ease-out both}@keyframes in{from{opacity:0}}@media (prefers-reduced-motion:reduce){.s{animation:none}}</style>",
            f'<svg x="28" y="28" width="72" height="72" viewBox="0 0 512 512">{ICON}</svg>',
            text(118, 60, "Local LLM control panel", c["ink"], 34, 700),
            text(118, 94, "A model on your Mac that can use tools", c["soft"]),
            step(.2, f'<rect x="176" y="128" width="436" height="86" rx="22" fill="{c["box"]}" stroke="{c["line"]}" stroke-width="2"/>',
                 text(200, 164, "Show me the price history of Apple", c["ink"]), text(200, 194, "stock over the last 6 months", c["ink"])),
            step(1.1, f'<rect x="28" y="234" width="330" height="86" rx="22" fill="{c["tint"]}"/>',
                 text(52, 270, "get_stock_history", c["accent"], 24, 600, extra=code), text(52, 300, "AAPL, 6mo", c["accent"], 24, 400, extra=code)),
            step(1.9, f'<rect x="28" y="340" width="584" height="190" rx="22" fill="{c["box"]}" stroke="{c["line"]}" stroke-width="2"/>',
                 text(52, 380, "AAPL", c["ink"], 26, 700), text(52, 412, "$308.91", c["soft"]), text(52, 442, "to $342.12", c["soft"])),
            *candles(c, 200, 360, 390, 150, 2.2)]


def architecture(c):
    def box(x, y, w, h, head, lines, mine):
        fill, stroke, dash = (c["tint"], c["accent"], "") if mine else (c["box"], c["soft"], ' stroke-dasharray="7 6"')
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/>'
                + text(x + w / 2, y + 40, head, c["ink"], 26, 700, "middle")
                + "".join(text(x + w / 2, y + 72 + 30 * i, s, c["soft"], 24, 400, "middle") for i, s in enumerate(lines)))
    arrow = lambda d, both=False: (f'<path d="{d}" fill="none" stroke="{c["soft"]}" stroke-width="3" stroke-linecap="round" marker-end="url(#a)"'
                                   + (' marker-start="url(#a)"' if both else "") + "/>")
    return [f'<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M1 1l8 4-8 4z" fill="{c["soft"]}"/></marker></defs>',
            f'<rect x="28" y="26" width="22" height="22" rx="5" fill="{c["tint"]}" stroke="{c["accent"]}" stroke-width="2"/>', text(62, 46, "in this repository", c["soft"]),
            f'<rect x="300" y="26" width="22" height="22" rx="5" fill="{c["box"]}" stroke="{c["soft"]}" stroke-width="2" stroke-dasharray="5 4"/>', text(334, 46, "other projects", c["soft"]),
            box(24, 76, 268, 122, "Control panel", ["Streamlit chat,", "port 7006"], True), box(348, 76, 268, 122, "Tools", ["18 in 8 groups,", "one registry"], True),
            arrow("M298 137H342", True),
            arrow("M66 204V296"), text(80, 258, "ask", c["soft"]), arrow("M168 296V204"), text(182, 258, "tool call", c["soft"]),
            arrow("M482 204V296", True), text(498, 258, "fetch", c["soft"]),
            box(24, 302, 268, 122, "mlx-omni-server", ["OpenAI-style API,", "port 7007"], False), box(348, 302, 268, 122, "Data", ["prices, web search,", "your documents"], False),
            arrow("M158 430V474", True), box(24, 480, 268, 92, "MLX model", ["on the Mac's GPU"], False),
            box(348, 480, 268, 92, "orchestrate.sh", ["starts and stops both"], True)]


def social(c):
    return [f'<svg x="80" y="72" width="150" height="150" viewBox="0 0 512 512">{ICON}</svg>',
            text(266, 138, "Local LLM control panel", c["ink"], 72, 700), text(268, 200, "A model on your Mac that can use tools", c["soft"], 38),
            f'<rect x="80" y="286" width="440" height="270" rx="32" fill="{c["tint"]}"/>',
            text(120, 400, "get_stock_history", c["accent"], 36, 600, extra=f' font-family="{MONO}"'), text(120, 460, "AAPL, 6mo", c["accent"], 36, 400, extra=f' font-family="{MONO}"'),
            f'<rect x="560" y="286" width="640" height="270" rx="32" fill="{c["box"]}" stroke="{c["line"]}" stroke-width="2"/>', *candles(c, 590, 316, 580, 210)]


if __name__ == "__main__":
    svg("hero", 558, "Local LLM control panel",
        "A question about the last six months of Apple stock, the tool call the model chose, get_stock_history with AAPL and 6mo, "
        "and the seven price candles that came back, from 308.91 to 342.12 dollars.", hero)
    svg("architecture", 600, "How the parts fit together",
        "In this repository: a Streamlit control panel, a registry of 18 tools in 8 groups, and a start script. From other projects: "
        "mlx-omni-server, which serves an OpenAI-style API, the MLX model it runs, and the data sources. The panel asks the server, "
        "gets a tool call back, runs the tool, and shows the result.", architecture)
    svg("social-preview", 640, "Local LLM control panel", "Icon, name, a tool call and its result.", social, 1280)
    (HERE / "social-preview-dark.svg").unlink()  # GitHub takes one PNG: social-preview.png is a 1280 x 640 capture of the light one
