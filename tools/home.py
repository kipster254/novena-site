#!/usr/bin/env python3
"""The seven home pages: hero, a walkthrough of the app, and what to expect.

    python3 tools/home.py                 # rewrite the seven home pages and the sitemap entries
    SHOTS=/path/to/l10n python3 tools/home.py   # also rebuild the walkthrough images first

English, Spanish and Portuguese (Brazil) have a whole site; Italian, Filipino,
Thai and Kiswahili have this page only, and their navigation points at the
English pages and says so.

SHOTS is a folder of 1080x1920 PNG captures of the app, one folder per language
(en, es, pt-BR, it, fil, th, sw), one file per frame in home_strings.FRAMES.
They are converted to 540px-wide WebP under assets/img/walkthrough/<lang>/.
Needs Pillow for that step only.

build.py calls render() for the home pages, so a full build keeps these.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).parent))
from home_strings import ENDONYM, FRAMES, HOME  # noqa: E402
from strings import STRINGS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("BASE_URL", "https://getnovena.app/")
BUILD_DATE = os.environ.get("BUILD_DATE", date.today().isoformat())
PACKAGE = "com.arapleting.novena"

LANGS = ["en", "es", "pt-BR", "it", "fil", "th", "sw"]
PREFIX = {"en": "", "es": "es/", "pt-BR": "pt-br/", "it": "it/", "fil": "fil/", "th": "th/", "sw": "sw/"}
# Languages with their own novena, support, press and guide pages.
FULL_SITE = ("en", "es", "pt-BR")
SHOT_W, SHOT_H = 540, 960

# Icons are Simple Icons 13.21.0 (CC0 1.0), as in build.py; read from there so there is one copy.


def _social():
    from build import SOCIAL
    return SOCIAL


def e(text: str) -> str:
    return html.escape(text, quote=True)


def strings(lang: str) -> dict:
    """Header, footer and hero strings come from strings.py where that language has them."""
    s = dict(STRINGS.get(lang, {}))
    s.update(HOME[lang])
    if lang in FULL_SITE:
        s.setdefault("hl", {"en": "en", "es": "es", "pt-BR": "pt-BR"}[lang])
        s.setdefault("badge", (lang, "padded" if lang == "en" else "bare"))
    return s


def short(label: str) -> str:
    """A header label without its "(in English)" note: the header has no room for it, and the
    footer carries the full label and the line saying the other pages are in English."""
    return re.sub(r"\s*\([^)]*\)$", "", label)


def play_url(lang: str, content: str) -> str:
    """Same shape as build.play_url: only the page type goes in the referrer."""
    ref = f"utm_source=getnovena.app&utm_medium=website&utm_campaign=site&utm_content={content}"
    return (f"https://play.google.com/store/apps/details?id={PACKAGE}&hl={strings(lang)['hl']}"
            f"&referrer={quote(ref, safe='')}")


def store(lang: str, r: str, content: str, heading: str | None = None, body: str | None = None) -> str:
    s = strings(lang)
    badge_lang, badge_class = s["badge"]
    head = f"<h2>{e(heading)}</h2>" if heading else ""
    lead = f"<p>{e(body)}</p>" if body else ""
    return (f'<div class="store">{head}{lead}<a class="play-badge" href="{e(play_url(lang, content))}" rel="noopener">'
            f'<img class="{badge_class}" src="{r}assets/img/google-play-badge-{badge_lang}.png" '
            f'alt="{e(s["get_it"])}" width="646" height="250"></a></div>')


def switcher(lang: str, r: str, label: str) -> str:
    links = []
    for l in LANGS:
        if l == lang:
            links.append(f'<span aria-current="page" lang="{l}">{e(ENDONYM[l])}</span>')
        else:
            links.append(f'<a href="{r}{PREFIX[l]}" hreflang="{l}" lang="{l}">{e(ENDONYM[l])}</a>')
    return f'<nav class="lang-switch" aria-label="{e(label)}">' + " · ".join(links) + "</nav>"


def walkthrough(lang: str, r: str) -> str:
    s = strings(lang)
    items = []
    for i, (frame, (title, body, alt)) in enumerate(zip(FRAMES, s["steps"])):
        lazy = "" if i == 0 else ' loading="lazy"'
        items.append(
            f'<li><figure><img src="{r}assets/img/walkthrough/{lang}/{frame}.webp" alt="{e(alt)}" '
            f'width="{SHOT_W}" height="{SHOT_H}"{lazy}></figure>'
            f'<div class="walk-text"><h3>{e(title)}</h3><p>{e(body)}</p></div></li>')
    return (f'<section class="wrap" id="walkthrough">\n  <h2>{e(s["walk_heading"])}</h2>\n'
            f'  <p class="walk-intro">{e(s["walk_intro"])}</p>\n  <ol class="walk">' + "".join(items) + "</ol>\n</section>")


def render(lang: str) -> str:
    s = strings(lang)
    full = lang in FULL_SITE
    r = "../" if PREFIX[lang] else "./"
    home = r + PREFIX[lang]
    # A home-only language reads the rest of the site in English.
    sub = home if full else r
    en_attr = "" if full else ' hreflang="en"'
    canonical = BASE_URL + PREFIX[lang]
    alternates = "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE_URL}{PREFIX[l]}">\n' for l in LANGS)
    alternates += f'<link rel="alternate" hreflang="x-default" href="{BASE_URL}">\n'
    description = s["home_description"]
    jsonld = {
        "@context": "https://schema.org", "@type": "MobileApplication", "name": "Novena",
        "operatingSystem": "Android", "inLanguage": LANGS,
        "description": s.get("press_one_sentence", description), "url": BASE_URL,
        "image": BASE_URL + "assets/img/icon-512.png",
        "installUrl": f"https://play.google.com/store/apps/details?id={PACKAGE}",
        "sameAs": [f"https://play.google.com/store/apps/details?id={PACKAGE}"],
    }
    ld = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")
    social = _social()
    icons = "".join(
        f'<a href="{e(url)}" rel="me noopener" aria-label="{e(name)}" title="{e(name)}">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{d}"/></svg></a>'
        for name, url, d in social)
    follow = " · ".join(f'<a href="{e(url)}" rel="me noopener">{e(name)}</a>' for name, url, _ in social)
    try_jude = ""
    if full:
        try_jude = (f'<p class="hero-try"><a class="button" href="{home}novenas/st-jude/#day-1">{e(s["hero_try"])}</a>'
                    f'<span class="muted">{e(s["hero_try_sub"])}</span></p>')
    what = "".join(f"<p>{e(p)}</p>" for p in s["what_body"])
    expect = "".join(f"<li><h3>{e(h)}</h3><p>{e(b)}</p></li>" for h, b in s["expect"])
    rest = "" if full else f'<p>{e(s["rest_in_english"])}</p>'
    footer_novenas = s.get("footer_novenas", s["nav_novenas"])
    footer_support = s.get("footer_support", s["nav_support"])
    footer_press = s.get("footer_press", s["nav_press"])
    return f"""<!doctype html>
<html lang="{s['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(s['home_title'])}</title>
<meta name="description" content="{e(description)}">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; font-src 'self'; img-src 'self'; script-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#101426">
<link rel="canonical" href="{canonical}">
{alternates}<link rel="icon" href="{r}assets/img/icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="{r}assets/img/icon-192.png">
<link rel="preload" href="{r}assets/fonts/newsreader-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Novena">
<meta property="og:title" content="{e(s['home_title'])}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE_URL}assets/img/og-default.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{s['og_locale']}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<a class="skip" href="#main">{e(s['skip'])}</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="wordmark" href="{home}">Novena</a>
    <nav aria-label="Site">
      <a href="{sub}novenas/"{en_attr}>{e(short(s['nav_novenas']))}</a>
      <a href="{sub}support/"{en_attr}>{e(short(s['nav_support']))}</a>
      <a href="{sub}press/"{en_attr}>{e(short(s['nav_press']))}</a>
    </nav>
    <nav class="social-icons" aria-label="{e(s['social_label'])}">{icons}</nav>
  </div>
</header>
<main id="main">

<section class="hero">
  <div class="wrap">
    <p class="kicker">{e(s['hero_kicker'])}</p>
    <h1>{s['hero_line']}</h1>
    <p class="promise">{e(s['promise_line'])}</p>
    {try_jude}
    {store(lang, r, 'home_hero')}
    {switcher(lang, r, s['switch_label'])}
  </div>
</section>
{walkthrough(lang, r)}
<section class="wrap prose">
  <h2>{e(s['what_heading'])}</h2>
  {what}
  <p><a href="{sub}what-is-a-novena/"{en_attr}>{e(s['nav_guide'])} →</a></p>
</section>
<section class="wrap">
  <h2>{e(s['expect_heading'])}</h2>
  <ul class="promises">{expect}</ul>
</section>
<section class="wrap prose">
  <h2>{e(s['langs_heading'])}</h2>
  <p>{e(s['langs_body'])}</p>
  <h2>{e(s['tradeoff_heading'])}</h2>
  <p>{e(s['tradeoff_body'])}</p>
</section>
<section class="wrap">
  {store(lang, r, 'home_footer', s['cta_heading'], s['cta_body'])}
</section>

</main>
<footer class="site-footer">
  <div class="wrap">
    <nav aria-label="Footer">
      <a href="{sub}novenas/"{en_attr}>{e(footer_novenas)}</a>
      <a href="{sub}what-is-a-novena/"{en_attr}>{e(s['nav_guide'])}</a>
      <a href="{sub}support/"{en_attr}>{e(footer_support)}</a>
      <a href="{sub}press/"{en_attr}>{e(footer_press)}</a>
      <a href="{r}privacy.html"{en_attr}>{e(s['footer_privacy'])}</a>
    </nav>
    <p class="social">{e(s['footer_follow'])} {follow}</p>
    <p class="langs">{" · ".join(f'<a href="{r}{PREFIX[l]}" hreflang="{l}" lang="{l}">{e(ENDONYM[l])}</a>' for l in LANGS if l != lang)}</p>
    {rest}
    <p>{e(s['not_affiliated'])}</p>
    <p>{e(s['play_trademark'])}</p>
    <p>{e(s['footer_no_tracking'])}</p>
  </div>
</footer>
</body>
</html>
"""


def build_images(shots: Path) -> None:
    from PIL import Image
    for lang in LANGS:
        out = ROOT / "assets/img/walkthrough" / lang
        out.mkdir(parents=True, exist_ok=True)
        for frame in FRAMES:
            src = shots / lang / f"{frame}.png"
            if not src.exists():
                sys.exit(f"Missing capture: {src}")
            Image.open(src).convert("RGB").resize((SHOT_W, SHOT_H), Image.LANCZOS).save(
                out / f"{frame}.webp", "WEBP", quality=80, method=6)


def update_sitemap() -> None:
    """Adds the home pages the sitemap lacks, after the last home page it has. Never removes a line."""
    path = ROOT / "sitemap.xml"
    text = path.read_text("utf-8")
    for lang in LANGS:
        loc = f"<loc>{BASE_URL}{PREFIX[lang]}</loc>"
        if loc in text:
            text = re.sub(re.escape(loc) + r"<lastmod>[^<]*</lastmod>", f"{loc}<lastmod>{BUILD_DATE}</lastmod>", text)
        else:
            text = text.replace("</urlset>", f"  <url>{loc}<lastmod>{BUILD_DATE}</lastmod></url>\n</urlset>")
    path.write_text(text, "utf-8")


def main() -> None:
    if os.environ.get("SHOTS"):
        build_images(Path(os.environ["SHOTS"]))
    for lang in LANGS:
        for frame in FRAMES:
            if not (ROOT / "assets/img/walkthrough" / lang / f"{frame}.webp").exists():
                sys.exit(f"Missing walkthrough image for {lang}/{frame}. Run with SHOTS=<captures folder>.")
        out = ROOT / PREFIX[lang] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(lang), "utf-8")
    update_sitemap()
    print(f"Wrote {len(LANGS)} home pages ({', '.join(LANGS)}).")


if __name__ == "__main__":
    main()
