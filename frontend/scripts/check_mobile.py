"""Contrôle visuel automatique : débordements d'écran et captures, sur téléphone et ordinateur.

Installation (une fois, dans un terminal) :
    pip install playwright
    python -m playwright install chromium

Usage (le site doit être accessible, en ligne ou en local) :
    python scripts/check_mobile.py https://talentconnect-bm.vercel.app

Résultat : un dossier captures/ avec une image par page et par taille,
et un rapport des éléments qui dépassent la largeur de l'écran.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173").rstrip("/")
PAGES = ["/", "/login", "/offers", "/companies", "/confidentialite", "/conditions", "/page-qui-nexiste-pas"]
SIZES = {"telephone": (375, 812), "ordinateur": (1280, 800)}
LANGS = ["fr", "ar"]
OUT = Path("captures")
OUT.mkdir(exist_ok=True)

OVERFLOW_JS = """() => {
  const w = window.innerWidth;
  const bad = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > w + 2 || r.left < -2)) {
      bad.push((el.tagName + '.' + (el.className || '')).toString().slice(0, 60) + ' (gauche ' + Math.round(r.left) + 'px, droite ' + Math.round(r.right) + 'px)');
    }
  });
  return { page: document.documentElement.scrollWidth > w + 2, elements: bad.slice(0, 8) };
}"""

problems = 0
with sync_playwright() as p:
    browser = p.chromium.launch()
    for lang in LANGS:
        for size_name, (w, h) in SIZES.items():
            ctx = browser.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script(f"localStorage.setItem('lang', '{lang}');")
            page = ctx.new_page()
            for path in PAGES:
                page.goto(BASE + path, wait_until="networkidle", timeout=90000)
                page.wait_for_timeout(800)
                result = page.evaluate(OVERFLOW_JS)
                name = f"{lang}_{size_name}_{path.strip('/') or 'accueil'}".replace("/", "_")
                page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
                if result["page"] or result["elements"]:
                    problems += 1
                    print(f"[DÉBORDEMENT] {lang} {size_name} {path} :")
                    for e in result["elements"]:
                        print("    -", e)
                else:
                    print(f"[OK] {lang} {size_name} {path}")
            ctx.close()
    browser.close()

print(f"\nTerminé : {problems} page(s) avec débordement. Captures dans le dossier 'captures'.")
