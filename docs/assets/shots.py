"""Photograph the running panel for the README, in light and dark.  python3 docs/assets/shots.py [name ...]

Needs playwright and pillow, a panel on port 7006 with a model loaded, and a ./chroma_db you don't mind losing: it is cleared and filled again.
Everything on screen is what the model and the tools returned. The script only frames the window.
"""
import io
import pathlib
import sys
import time

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
URL = "http://127.0.0.1:7006/?embed=true&embed_options={}_theme"


def ready(page, limit=180):
    """Streamlit has finished when its running widget and spinners stay away."""
    calm, end = 0, time.time() + limit
    while calm < 5:
        assert time.time() < end, "the panel is still busy"
        busy = page.locator('[data-testid="stStatusWidget"], [data-testid="stSpinner"]').count()
        calm = 0 if busy else calm + 1
        page.wait_for_timeout(300)


def chat(page):
    page.locator("label", has_text="Real-time Finance").click()
    ready(page)
    box = page.locator('[data-testid="stChatInput"] textarea')
    box.fill("Show me the price history of Apple stock over the last 6 months")
    box.press("Enter")
    page.get_by_text("Historical Stock Data - AAPL").wait_for(timeout=90000)  # fails if the price service did not answer
    ready(page)


def documents(page):
    page.locator("label", has_text="RAG").click()
    ready(page)
    page.get_by_role("button", name="Clear All Documents").click()  # so that no file is stored twice
    ready(page)
    page.get_by_role("button", name="Confirm Clear").click()
    ready(page)
    for path in sorted((HERE.parent.parent / "tests/documents").iterdir()):
        page.set_input_files("input[type=file]", path)
        ready(page)
        page.get_by_role("button", name="Ingest File").click()
        page.get_by_text(f"chunks from {path.name}").wait_for()
        ready(page)


def ask(page):
    """At temperature 0, so that both themes show the same answers."""
    page.get_by_role("tab", name="Settings").click()
    slider = page.locator('[role="slider"]').first
    slider.focus()
    for _ in range(20):
        slider.press("ArrowLeft")
    ready(page)
    page.get_by_role("tab", name="Chat").click()
    documents(page)
    for question in ("Which days is the library closed?", "What is the library's Wi-Fi password?"):
        box = page.locator('[data-testid="stChatInput"] textarea')
        box.fill(question)
        box.press("Enter")
        page.locator('[data-testid="stChatMessage"]', has_text="Tokens:").last.wait_for(timeout=90000)
        ready(page)


def tools(page):
    page.get_by_role("tab", name="Tools").click()
    page.get_by_role("button", name="Test Tool Call").click()
    ready(page)


def settings(page):
    page.get_by_role("tab", name="Settings").click()
    ready(page)


# name: (steps, window width, window height, sidebar, scroll to)
SHOTS = {"chat": (chat, 960, 935, False, "Show me the price history"), "documents": (documents, 900, 612, False, "Knowledge Base Management"),
         "ask": (ask, 900, 870, False, "Which days is the library closed?"),
         "tools": (tools, 900, 1075, False, "Function/Tool Calling"), "settings": (settings, 1080, 700, True, None)}


def frame(png, dark):
    """Rounded window, hairline border, soft shadow, transparent margin."""
    shot = Image.open(io.BytesIO(png)).convert("RGBA")
    (w, h), pad, radius = shot.size, 64, 28
    big = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius * 2, fill=255)
    mask = big.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    alpha = Image.new("L", out.size, 0)
    alpha.paste(mask.point(lambda v: v * (150 if dark else 70) // 255), (pad, pad + 16))
    shadow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(26)))
    out = Image.alpha_composite(out, shadow)
    out.paste(shot, (pad, pad), mask)
    line = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(line).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), radius, outline=(255, 255, 255, 46) if dark else (0, 0, 0, 34), width=2)
    return Image.alpha_composite(out, line)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name in sys.argv[1:] or SHOTS:
            steps, width, height, sidebar, target = SHOTS[name]
            for theme in ("light", "dark"):
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2, color_scheme=theme)
                page.goto(URL.format(theme))
                page.get_by_text("Chat with Model").wait_for()
                ready(page)
                if not sidebar:
                    page.locator('[data-testid="stSidebar"]').hover()
                    page.locator('[data-testid="stSidebarCollapseButton"] button').click()
                    page.wait_for_timeout(800)
                steps(page)
                if target:
                    page.get_by_text(target).first.evaluate("e => { e.style.scrollMarginTop = '72px'; e.scrollIntoView({block: 'start'}) }")
                page.mouse.move(2, 2)
                page.wait_for_timeout(1200)
                out = HERE / f"panel-{name}-{theme}.webp"
                frame(page.screenshot(), theme == "dark").save(out, quality=88, method=6)
                print(out.name, out.stat().st_size)
                page.close()
