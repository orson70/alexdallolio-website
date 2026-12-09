#!/usr/bin/env python3
"""Genera le pagine statiche EN e IT del sito dai template in _src/.

I template contengono i testi nell'oggetto JS `T` (en/it) e gli attributi
data-i18n / data-i18n-html. Qui li "cuociamo" nell'HTML, così Google legge
entrambe le lingue su URL distinti (/ e /it/) con hreflang.

Uso:  python3 _src/build.py   (dalla root del repo)
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
SITE = "https://www.alexdallolio.com"
LANGS = ("en", "it")

# Meta per pagina e lingua: path pubblico, title, description, og
PAGES = {
    "index": {
        "en": {
            "path": "/",
            "title": "Alex Dallolio: Film Director & AI Artist in Milan | Corporate and Brand Films",
            "description": "Film director and AI artist based in Milan. I turn the material you already have: archive, footage, product images, AI: into cinematic corporate and brand films. No traditional production required.",
            "og_title": "Alex Dallolio: Film Director & AI Artist",
            "og_description": "I turn the material you already have into cinematic brand films. No traditional production required.",
        },
        "it": {
            "path": "/it/",
            "title": "Alex Dallolio: Regista a Milano | Video aziendali, brand film e AI",
            "description": "Regista e AI artist a Milano. Trasformo il materiale che la tua azienda ha già (archivio, girato, immagini di prodotto) in video aziendali e brand film cinematografici, anche con l'AI generativa. Senza produzione tradizionale.",
            "og_title": "Alex Dallolio: Regista e AI Artist",
            "og_description": "Trasformo il materiale che hai già in video aziendali e brand film cinematografici. Senza produzione tradizionale.",
        },
    },
    "videos": {
        "en": {
            "path": "/videos.html",
            "title": "All films: Alex Dallolio | Corporate, Fashion and AI Films",
            "description": "30 films directed by Alex Dallolio for Webuild, Prada, FILA, Canali, Luisa Spagnoli and more: corporate, fashion, documentary and AI-driven cinematic work.",
            "og_title": "All films: Alex Dallolio",
            "og_description": "30 brand films directed by Alex Dallolio for Webuild, Prada, FILA, Canali, Luisa Spagnoli and more.",
        },
        "it": {
            "path": "/it/videos.html",
            "title": "Tutti i film: Alex Dallolio | Video aziendali, fashion film e AI",
            "description": "30 film diretti da Alex Dallolio per Webuild, Prada, FILA, Canali, Luisa Spagnoli e altri: video aziendali, fashion film, documentari e lavori AI.",
            "og_title": "Tutti i film: Alex Dallolio",
            "og_description": "30 film diretti da Alex Dallolio per Webuild, Prada, FILA, Canali, Luisa Spagnoli e altri.",
        },
    },
}

JSONLD_DESC = {
    "en": "Film director and AI artist based in Milan who turns existing material into cinematic corporate and brand films.",
    "it": "Regista e AI artist a Milano: trasforma il materiale esistente delle aziende in video aziendali e brand film cinematografici.",
}


def load_translations(src: str) -> dict:
    m = re.search(r"const T = (\{.*?\n\});", src, re.S)
    if not m:
        raise SystemExit("oggetto T non trovato")
    out = subprocess.run(
        ["node", "-e", f"process.stdout.write(JSON.stringify({m.group(1)}))"],
        capture_output=True, text=True, check=True,
    )
    return json.loads(out.stdout)


def bake_i18n(src: str, t: dict) -> str:
    def repl(m, as_html):
        tag, attrs, key = m.group(1), m.group(2), m.group(3)
        if key not in t:
            return m.group(0)
        val = t[key] if as_html else html.escape(t[key], quote=False)
        return f"<{tag}{attrs}>{val}</{tag}>"

    for attr, as_html in (("data-i18n-html", True), ("data-i18n", False)):
        pat = re.compile(
            r'<(\w+)([^>]*\s' + attr + r'="([\w-]+)"[^>]*)>.*?</\1>', re.S)
        src = pat.sub(lambda m: repl(m, as_html), src)
    return src


def head_meta(page: str, lang: str) -> str:
    meta = PAGES[page][lang]
    alts = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE}{PAGES[page][l]["path"]}">'
        for l in LANGS)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}{PAGES[page]["en"]["path"]}">'
    return alts, meta


def render(page: str, lang: str) -> str:
    src = (SRC / f"{page}.template.html").read_text()
    T = load_translations(src)
    t = T[lang]
    meta = PAGES[page][lang]
    other = "it" if lang == "en" else "en"
    prefix = "/it/" if lang == "it" else "/"

    src = bake_i18n(src, t)
    src = src.replace('<html lang="en">', f'<html lang="{lang}">', 1)

    # <head>: title, description, canonical, hreflang, OG/Twitter
    e = lambda s: html.escape(s, quote=True)
    src = re.sub(r"<title>.*?</title>", f"<title>{e(meta['title'])}</title>", src, count=1)
    src = re.sub(r'<meta name="description" content="[^"]*">',
                 f'<meta name="description" content="{e(meta["description"])}">', src, count=1)
    alts, _ = head_meta(page, lang)
    src = re.sub(r'<link rel="canonical" href="[^"]*">',
                 f'<link rel="canonical" href="{SITE}{meta["path"]}">\n{alts}', src, count=1)
    for prop, key in (("og:title", "og_title"), ("og:description", "og_description"),
                      ("twitter:title", "og_title"), ("twitter:description", "og_description")):
        attr = "name" if prop.startswith("twitter") else "property"
        src = re.sub(rf'<meta {attr}="{prop}" content="[^"]*">',
                     f'<meta {attr}="{prop}" content="{e(meta[key])}">', src, count=1)
    src = re.sub(r'<meta property="og:url" content="[^"]*">',
                 f'<meta property="og:url" content="{SITE}{meta["path"]}">', src, count=1)
    loc = {"en": "en_US", "it": "it_IT"}
    src = re.sub(r'<meta property="og:locale" content="[^"]*">',
                 f'<meta property="og:locale" content="{loc[lang]}">', src, count=1)
    src = re.sub(r'<meta property="og:locale:alternate" content="[^"]*">',
                 f'<meta property="og:locale:alternate" content="{loc[other]}">', src, count=1)
    if page == "index":
        src = re.sub(r'("jobTitle": )"[^"]*"',
                     r'\1"' + ("Regista e AI Artist" if lang == "it" else "Film Director & AI Artist") + '"',
                     src, count=1)
        src = re.sub(r'("description": )"[^"]*"', r'\1"' + JSONLD_DESC[lang] + '"', src, count=1)

    # Selettore lingua: link veri tra le due versioni invece dello scambio via JS
    src = re.sub(
        r'<button class="lang-btn[^"]*" onclick="setLang\(\'en\'\)">EN</button>\s*'
        r'<button class="lang-btn[^"]*" onclick="setLang\(\'it\'\)">IT</button>',
        f'<a class="lang-btn{" active" if lang == "en" else ""}" href="{PAGES[page]["en"]["path"]}" hreflang="en">EN</a>\n'
        f'    <a class="lang-btn{" active" if lang == "it" else ""}" href="{PAGES[page]["it"]["path"]}" hreflang="it">IT</a>',
        src, count=1)

    # Percorsi assoluti (le pagine IT stanno in /it/) e link interni nella lingua giusta
    for asset in ("bg-reel.mp4", "ai-reel.mp4"):
        src = src.replace(f'src="{asset}"', f'src="/{asset}"')
    src = src.replace('href="videos.html"', f'href="{PAGES["videos"][lang]["path"]}"')
    # href="@chiave" → pagina servizio/caso nella lingua giusta
    import landing_pages as _LP
    src = re.sub(r'href="@(\w+)"', lambda m: f'href="{_LP.PAGES[m.group(1)][lang]["path"]}"', src)
    src = src.replace('href="index.html#', f'href="{prefix}#')
    src = src.replace('href="index.html"', f'href="{prefix}"')
    src = src.replace('<a href="#" class="logo">', f'<a href="{prefix}" class="logo">')

    # JS: via traduzioni e setLang, non servono più
    src = re.sub(r"// ── TRANSLATIONS ─+\nconst T = \{.*?\n\};\n\nlet currentLang = '\w+';\n\n"
                 r"function setLang\(lang\) \{.*?\n\}\n\n", "", src, count=1, flags=re.S)
    src = re.sub(r"// ── GEO DETECT ─+\n.*?\n\}\n\n", "", src, count=1, flags=re.S)
    src = src.replace("  setLang('en');\n", "").replace("detectLang();\n", "")
    if "setLang" in src or "const T" in src:
        raise SystemExit(f"{page}/{lang}: residui i18n JS nel file generato")
    if lang == "it":
        src = src.replace("&copy; 2026 Alex Dallolio. All rights reserved.",
                          "&copy; 2026 Alex Dallolio. Tutti i diritti riservati.")
        src = src.replace("Milan, Italy &mdash; Working globally", "Milano &mdash; Lavoro in tutto il mondo")
        src = src.replace('class="video-tag">Documentary<', 'class="video-tag">Documentario<')
        src = src.replace('class="video-tag">Concept &amp; Direction<', 'class="video-tag">Concept e regia<')
        for en_t, it_t in [(">Fashion<", ">Moda<"), (">Perfume · Fashion<", ">Profumo · Moda<"), (">Canali · Fashion<", ">Canali · Moda<"),
                           ("Spring Summer · ", "Primavera Estate · ")]:
            src = src.replace('class="video-tag"' + en_t if en_t.startswith(">") else en_t, 'class="video-tag"' + it_t if it_t.startswith(">") else it_t)
    return src


# ── Pagine servizi / casi studio ──────────────────────────────────
import sys
sys.path.insert(0, str(SRC))
import landing_pages as LP  # noqa: E402
import home_texts  # noqa: E402,F401


# Didascalie del Taccuino: vengono da Instagram così come sono; qui si correggono i refusi
# solo sul sito (il sync le riscrive, questa lista le ripulisce a ogni build)
CAPTION_FIX = [
    (r"\bfake borne\b", "fake birth"), (r"\bfake Kick\b", "fake kick"), (r"M, Look like", "M, look like"),
    (r"\bforniture\b", "furniture"), (r"\bcastel\b", "castle"), (r"\bawaking\b", "awakening"),
    (r"video extract Dell ala music video\s*,\s*realized 2024", "from the Dell Ala music video, 2024"),
    (r"\s+,", ","), (r",(?=\S)", ", "), (r",\s*,", ","), (r"\bfake beach fake\b", "fake beach, fake"),
    (r"\bfake studio fake\b", "fake studio, fake"), (r"\bFake Location Fashion series 2\b", "Fake Location. Fashion series 2"),
    # sul sito non si nominano gli strumenti
    (r"\.?\s*Made with Minimax H3 and Anthropic Claude\.?", ""), (r"I told Claude about it\. That conversation", "Telling it"),
]


def fix_caption(t: str) -> str:
    for a, b in CAPTION_FIX:
        t = re.sub(a, b, t or "")
    return t


def load_reels() -> list:
    db = SRC / "aifilms.json"
    reels = json.loads(db.read_text()) if db.exists() else []
    for r in reels:
        r["caption"] = fix_caption(r.get("caption", ""))
    return [r for r in reels if not r.get("hide")]


YT_DATES = dict((m[1], m[0]) for m in re.findall(
    r'"uploadDate": "([^"]+)", "embedUrl": "https://www.youtube.com/embed/([^"]+)"', (SRC / "videos.template.html").read_text()))


def film_html(f: dict) -> str:
    cap = f'<div class="cap"><strong>{f["t"]}</strong><span>{f["s"]}</span></div>'
    if "ig" in f:
        return (f'<div class="film film-ig"><iframe src="https://www.instagram.com/reel/{f["ig"]}/embed/" '
                f'title="{html.escape(f["t"])}" loading="lazy" scrolling="no" allowtransparency="true"></iframe>{cap}</div>')
    if "src" in f:
        return (f'<div class="film"><video src="{f["src"]}" poster="/og-image.jpg" controls playsinline preload="none" '
                f'style="width:100%;aspect-ratio:16/9;display:block;background:#111"></video>{cap}</div>')
    yt = f["yt"]
    return (f'<div class="film"><button type="button" data-yt="{yt}" aria-label="{html.escape(f["t"])}" '
            f'style="background-image:url(https://i.ytimg.com/vi/{yt}/hqdefault.jpg)"></button>{cap}</div>')


def case_html(case: dict, number: int, lang="it") -> str:
    """Caso verticale della selezione AI; usa lo stesso player YouTube delle landing."""
    title = html.escape(case["titolo"])
    sub = html.escape(case["sotto"])
    if case.get("file"):  # film ospitato sul sito
        video = (f'<video controls playsinline preload="none" poster="{case["poster"]}" src="{case["file"]}" '
                 f'aria-label="{title}" style="width:100%;height:auto;display:block;background:#000"></video>')
    elif case["yt"]:
        video = (f'<div class="film"><button type="button" data-yt="{case["yt"]}" aria-label="{title}" '
                 f'style="background-image:url(https://i.ytimg.com/vi/{case["yt"]}/hqdefault.jpg)"></button></div>')
    elif case.get("vimeo"):
        video = (f'<div class="film"><iframe src="https://player.vimeo.com/video/{case["vimeo"]}?dnt=1&title=0&byline=0&portrait=0" '
                 f'title="{title}" loading="lazy" allow="fullscreen; picture-in-picture" allowfullscreen '
                 f'style="width:100%;aspect-ratio:16/9;display:block;border:0;background:#111"></iframe></div>')
    elif case.get("ig"):
        codes = case["ig"] if isinstance(case["ig"], list) else [case["ig"]]
        video = '<div style="display:flex;flex-wrap:wrap;gap:1.2rem">' + "".join(
            f'<div class="film film-ig" style="flex:1 1 300px;max-width:400px"><iframe src="https://www.instagram.com/reel/{c}/embed/" '
            f'title="{title}" loading="lazy" scrolling="no" allowtransparency="true"></iframe></div>' for c in codes) + '</div>'
    else:
        video = '<div class="case-placeholder">Video da inserire</div>'
    if case.get("testo"):  # "A modo mio": un solo racconto, senza etichette
        return (f'<article class="case" id="{case_id(case["titolo"])}"><header class="case-head"><span class="case-number">{number:02d}</span>'
                f'<h2>{title}</h2><p class="case-sub">{sub}</p></header>'
                f'<div class="case-video">{video}</div><div class="case-copy" style="display:block;max-width:46rem">'
                f'<p style="font-size:1.12rem;line-height:1.75">{html.escape(case["testo"])}</p>'
                + (f'<p style="font-size:1.02rem;line-height:1.75;margin-top:1rem;opacity:.75">{html.escape(case["come"])}</p>' if case.get("come") else "")
                + '</div></article>')
    blocks = "".join(
        f'<div><h3>{label}</h3><p>{html.escape(case[key])}</p></div>'
        for label, key in [((("The brief", "The problem", "The solution") if lang == "en" else ("Il brief", "Il problema", "La soluzione"))[i], k) for i, k in enumerate(("brief", "problema", "soluzione"))])
    agency = (f'<p style="margin-top:2rem;padding-top:1.4rem;border-top:1px solid var(--line);font-size:1.05rem">'
              f'<strong style="color:var(--accent)">{"What you can pitch." if lang == "en" else "Cosa puoi proporre tu."}</strong> {html.escape(case["agenzia"])}</p>'
              if case.get("agenzia") else "")
    return (f'<article class="case" id="{case_id(case["titolo"])}"><header class="case-head"><span class="case-number">{number:02d}</span>'
            f'<h2>{title}</h2><p class="case-sub">{sub}</p></header>'
            f'<div class="case-video">{video}</div><div class="case-copy">{blocks}</div>{agency}</article>')


def case_id(title: str) -> str:
    return "f-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def home_amodo(lang: str) -> str:
    """Il menu grande di "A modo mio" in home: stessi film e stesse domande della pagina."""
    page = LP.PAGES["a_modo_mio"][lang]
    cases = next(s for s in page["sections"] if s[0] == "cases")[2]
    tiles = []
    for n, c in enumerate(cases[:4], 1):
        img = c.get("poster") or (f'https://i.ytimg.com/vi/{c["yt"]}/hqdefault.jpg' if c.get("yt") else "/girato/a1.jpg")
        tiles.append(f'<li><a href="{page["path"]}#{case_id(c["titolo"])}"><img src="{img}" alt="" loading="lazy">'
                     f'<span class="am-n">{n:02d}</span><b>{html.escape(c["titolo"])}</b>'
                     f'<span class="am-q">{html.escape(c["testo"])}</span></a></li>')
    sub, vai = (("Cercare il peso.", "Tutti i film") if lang == "it" else ("Looking for weight.", "All films"))
    return (f'<section class="amodo" id="a-modo-mio"><h2>{MODO[lang]}.</h2><p class="am-s">{sub}</p>'
            f'<ol>{"".join(tiles)}</ol><p class="am-all"><a href="{page["path"]}">{vai} →</a></p></section>')


def page_og_image(d: dict) -> str:
    """Anteprima social: il primo film della pagina (YouTube) o il primo reel del Taccuino."""
    for sec in d["sections"]:
        if sec[0] == "films":
            for f in sec[2]:
                if "yt" in f:
                    return f"https://i.ytimg.com/vi/{f['yt']}/maxresdefault.jpg"
        if sec[0] == "reels":
            r = load_reels()
            if r:
                return f"{SITE}/aifilms/{r[0].get('poster', r[0].get('file', r[0]['code']))}.jpg"
    return SITE + "/og-" + d.get("_lang", "en") + ".jpg"


def render_landing(key: str, lang: str) -> str:
    d = dict(LP.PAGES[key][lang], _lang=lang)
    single_language = d.get("single_language", False)
    ui = LP.UI[lang]
    home = "/it/" if lang == "it" else "/"
    url = SITE + d["path"]
    e = lambda s: html.escape(s, quote=True)

    secs, faq_items, videos = [], [], []
    for sec in d["sections"]:
        kind, h2 = sec[0], sec[1]
        h2 = f"<h2>{h2}</h2>" if h2 else ""
        if kind == "prose":
            secs.append(f'<section><div class="prose">{h2}{sec[2]}</div></section>')
        elif kind == "films":
            secs.append(f'<section>{'<div class="prose">' + h2 + '</div>' if h2 else ''}<div class="films">'
                        + "".join(film_html(f) for f in sec[2]) + "</div></section>")
            for f in sec[2]:
                if "yt" in f:
                    videos.append({"@type": "VideoObject", "name": f["t"], "description": f'{f["t"]}, {f["s"]}. Alex Dallolio.',
                                   "thumbnailUrl": f'https://i.ytimg.com/vi/{f["yt"]}/hqdefault.jpg',
                                   "embedUrl": f'https://www.youtube.com/embed/{f["yt"]}',
                                   "uploadDate": YT_DATES.get(f["yt"], "2026-04-29T12:00:00Z")})
        elif kind == "cases":
            secs.append('<section><div class="case-list">' + "".join(
                case_html(case, number, lang) for number, case in enumerate(sec[2], 1)) + "</div></section>")
        elif kind == "reels":
            tiles = []
            for r in load_reels():
                cap = html.escape(r["caption"] or "AI film")
                short = cap if len(cap) < 90 else cap[:88].rsplit(" ", 1)[0] + "…"
                tiles.append(
                    f'<figure class="reel"><button type="button" data-ig="{r["code"]}" aria-label="{short}" '
                    f'style="aspect-ratio:{r["w"]}/{r["h"]}"><video src="/aifilms/{r.get("file", r["code"])}.mp4" '
                    f'poster="/aifilms/{r.get("poster", r.get("file", r["code"]))}.jpg" muted loop playsinline preload="none"></video></button>'
                    f'<figcaption>{short}<time datetime="{r["date"]}">{r["date"][8:10]}.{r["date"][5:7]}.{r["date"][:4]}</time></figcaption></figure>')
                videos.append({"@type": "VideoObject", "name": short, "description": cap + ". Alex Dallolio, AI film.",
                               "thumbnailUrl": f'{SITE}/aifilms/{r.get("poster", r.get("file", r["code"]))}.jpg', "contentUrl": f'{SITE}/aifilms/{r.get("file", r["code"])}.mp4',
                               "uploadDate": r["date"] + "T12:00:00Z", "duration": f'PT{int(round(r["duration"]))}S'})
            secs.append(f'<section><div class="prose">{h2}</div><div class="reels">' + "".join(tiles) + "</div></section>")
        elif kind == "faq":
            items = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in sec[2])
            secs.append(f'<section class="faq"><div class="prose"><h2>{h2}</h2></div>{items}</section>')
            faq_items += [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                          for q, a in sec[2]]

    if not single_language:
        rel = "".join(
            f'<a href="{LP.PAGES[k][lang]["path"]}"><strong>{LP.SHORT[k][lang][0]}</strong><span>{LP.SHORT[k][lang][1]}</span></a>'
            for k in LP.PAGES if k != key and lang in LP.PAGES[k] and not LP.PAGES[k][lang].get("single_language"))
        secs.append(f'<section><div class="prose"><h2>{ui["related"]}</h2></div><div class="related">{rel}</div></section>')
    secs.append(f'''<section class="cta" id="contact"><h2>{ui["cta_h2"]}</h2><p>{ui["cta_p"]}</p>
<div class="cta-links"><a class="primary" href="https://calendly.com/alexdallolio" target="_blank" rel="noopener">{ui["cta_book"]}</a>
<a href="mailto:alexdallolio@alexdallolio.com">{ui["cta_email"]}</a></div></section>''')

    graph = [
        {"@type": "WebPage", "@id": url, "url": url, "name": d["title"], "description": d["description"],
         "inLanguage": lang, "author": {"@id": SITE + "/#person"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Alex Dallolio", "item": SITE + home},
            {"@type": "ListItem", "position": 2, "name": d["crumb"], "item": url}]},
    ]
    if key in ("archive", "ai", "fashion"):
        graph.append({"@type": "Service", "name": d["crumb"], "description": d["description"],
                      "provider": {"@id": SITE + "/#person"},
                      "areaServed": "Worldwide", "url": url})
    if faq_items:
        graph.append({"@type": "FAQPage", "mainEntity": faq_items})
    graph += videos
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)

    alts = "" if single_language else "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE}{LP.PAGES[key][l]["path"]}">' for l in LANGS)
    if not single_language:
        alts += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}{LP.PAGES[key]["en"]["path"]}">'
    lang_links = "" if (single_language and not d.get("lang_switch")) else "".join(
        f'<a class="lang-btn{" active" if l == lang else ""}" href="{LP.PAGES[key][l]["path"]}" hreflang="{l}">{l.upper()}</a>'
        for l in LANGS)
    footer_links = "" if single_language else " &middot; ".join(
        f'<a href="{LP.PAGES[k][lang]["path"]}">{LP.SHORT[k][lang][1]}</a>'
        for k in LP.PAGES if lang in LP.PAGES[k] and not LP.PAGES[k][lang].get("single_language"))

    vals = {
        "lang": lang, "robots": '<meta name="robots" content="noindex,nofollow">' if d.get("noindex") else "", "title": e(d["title"]), "description": e(d["description"]), "canonical": url,
        "hreflang": alts, "og_image": page_og_image(d), "og_locale": "it_IT" if lang == "it" else "en_US",
        "jsonld": jsonld, "home": home, "videos": PAGES["videos"][lang]["path"],
        "nav_work": ui["nav_work"], "nav_all": ui["nav_all"], "nav_contact": ui["nav_contact"],
        "lang_links": lang_links, "crumb": d["crumb"], "label": d["label"], "h1": d["h1"], "lede": d["lede"],
        "sections": "\n".join(secs), "footer_city": ui["footer_city"], "footer_links": footer_links,
    }
    out = (SRC / "landing.template.html").read_text()
    for k, v in vals.items():
        out = out.replace("{{" + k + "}}", v)
    if "{{" in out:
        raise SystemExit(f"{key}/{lang}: segnaposto non sostituiti")
    return out


def write_sitemap(groups):
    today = __import__("datetime").date.today().isoformat()

    def lastmod(path):
        f = str(ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else "")))
        dirty = subprocess.run(["git", "status", "--porcelain", "--", f], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if dirty:
            return today
        d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", f], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return d or today
    rows = []
    for paths in groups:
        alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{paths[l]}"/>' for l in LANGS)
        alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{paths["en"]}"/>'
        for l in LANGS:
            rows.append(f"  <url>\n    <loc>{SITE}{paths[l]}</loc>\n    <lastmod>{lastmod(paths[l])}</lastmod>{alts}\n  </url>")
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    print("scritto sitemap.xml")


# ── Stanza di luce, analytics, corridoio delle stanze (09/10/2026) ──
# Stanno QUI e non a mano nelle pagine: il sync dei reel rigenera tutto (il 10/10 le aveva cancellate).
VIVO_HEAD = "<script>(function(){var L=['rosso','blu','giallo','arancio'],p=null;try{p=localStorage.getItem('luce')}catch(e){}var c=L.filter(function(x){return x!==p});var s=c[Math.floor(Math.random()*c.length)];document.documentElement.setAttribute('data-luce',s);try{localStorage.setItem('luce',s)}catch(e){}})();</script>" + '\n<link rel="stylesheet" href="/assets/vivo.css">'
VIVO_BODY = '<!-- Cloudflare Web Analytics --><script defer src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "58b944eb6fc94ecb8296d9cb5182b782"}\'></script><!-- End Cloudflare Web Analytics -->' + '\n<script src="/assets/vivo.js" defer></script>'
CORRIDOIO = {"it": '<section class="corr" id="film" aria-label="il lavoro"><h2 class="corr-h">Il lavoro.</h2><div class="rl-g"><button class="rl" type="button" data-src="/il-peso-webuild-it.mp4"><video muted loop playsinline preload="none" poster="/il-peso-webuild.jpg"></video><span class="rl-t"><b>Il peso</b><i>Webuild · film</i></span></button><button class="rl" type="button" data-src="/il-peso-moda-it.mp4"><video muted loop playsinline preload="none" poster="/il-peso-moda.jpg"></video><span class="rl-t"><b>Il peso</b><i>moda · fashion film</i></span></button><button class="rl" type="button" data-src="/ai-reel-2026.mp4" poster="/ai-reel-2026.jpg"><video muted loop playsinline preload="none"></video><span class="rl-t"><b>A modo mio</b><i>film AI</i></span></button><button class="rl" type="button" data-src="/showreel-2026.mp4"><video muted loop playsinline preload="none" poster="/showreel-2026.jpg"></video><span class="rl-t"><b>Il mio mondo</b><i>spot e brand film</i></span></button></div><p class="am-all"><a href="/it/videos.html">Tutti i film →</a></p></section>',
             "en": '<section class="corr" id="film" aria-label="the work"><h2 class="corr-h">The work.</h2><div class="rl-g"><button class="rl" type="button" data-src="/il-peso-webuild-en.mp4"><video muted loop playsinline preload="none" poster="/il-peso-webuild.jpg"></video><span class="rl-t"><b>The weight</b><i>Webuild · film</i></span></button><button class="rl" type="button" data-src="/il-peso-moda-en.mp4"><video muted loop playsinline preload="none" poster="/il-peso-moda.jpg"></video><span class="rl-t"><b>The weight</b><i>fashion film</i></span></button><button class="rl" type="button" data-src="/ai-reel-2026.mp4" poster="/ai-reel-2026.jpg"><video muted loop playsinline preload="none"></video><span class="rl-t"><b>My way</b><i>AI films</i></span></button><button class="rl" type="button" data-src="/showreel-2026.mp4"><video muted loop playsinline preload="none" poster="/showreel-2026.jpg"></video><span class="rl-t"><b>My world</b><i>spots and brand films</i></span></button></div><p class="am-all"><a href="/videos.html">All films →</a></p></section>'}
EMOTIONAL = {"it": "/it/mestiere.html"}


# Reel di stanza sulle pagine generate (stesso componente .sr di Mestiere)
def reel_sr(nome, durata, src, poster, lang, ratio="1920/804"):
    play = "▶ guarda con l'audio" if lang == "it" else "▶ watch with sound"
    return (f'<section class="sr" aria-label="{nome}, 2026"><div class="sr-in">\n'
            f'  <div class="sr-head mono"><span><b>{nome}</b> · 2026 · {durata}</span><span>alex dallolio</span></div>\n'
            f'  <div class="sr-box" style="aspect-ratio:{ratio}"><video src="{src}" poster="{poster}" preload="metadata" playsinline></video>'
            f'<button type="button" class="sr-play" aria-label="{play[2:]}"><span>{play}</span></button>\n'
            f'    <div class="sr-angolo" aria-hidden="true"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 100 H100 V0"/></svg></div></div>\n'
            f'</div></section>\n')


REEL_STANZA = {"webuild": lambda lang: reel_sr("Il peso" if lang == "it" else "The weight", "60 s",
                                               f"/il-peso-webuild-{lang}.mp4", "/il-peso-webuild.jpg", lang),
               "fashion": lambda lang: reel_sr("Leggero" if lang == "it" else "Light", "57 s",
                                               f"/il-peso-moda-{lang}.mp4", "/il-peso-moda.jpg", lang)}


def vivo(content: str) -> str:
    if "/assets/vivo.css" not in content:
        content = content.replace("</head>", VIVO_HEAD + "\n</head>", 1)
    if "/assets/vivo.js" not in content:
        content = content.replace("</body>", VIVO_BODY + "\n</body>", 1)
    return content


def write(path: str, content: str):
    lang = "it" if path.startswith("/it/") or path == "/stanza/" else "en"
    for tag in ('property="og:image" content="', 'name="twitter:image" content="'):
        content = content.replace(tag + SITE + "/og-image.jpg", tag + SITE + f"/og-{lang}.jpg")
    content = vivo(content)
    out = ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content)
    print("scritto", out.relative_to(ROOT))


# ── Home: "nuovo" (Non giro, dal 24/09/2026) oppure "classico" (Didot/oro) ──
# Per tornare al vecchio sito: HOME_STYLE = "classico", poi python3 _src/build.py e push.
# L'altra versione resta visibile (noindex) su /<nome>/ e /it/<nome>/.
HOME_STYLE = "nuovo"
ALT_HOME = {"nuovo": "classico", "classico": "nuovo"}[HOME_STYLE]


def render_home_new(lang: str, base: str, robots: str) -> str:
    import home_texts as H
    t = H.T[lang]
    other = "it" if lang == "en" else "en"
    e = lambda x: html.escape(x, quote=True)
    url = SITE + base
    frames = []
    for i, (yt, title, c_it, c_en, year) in enumerate(H.WORKS):
        sub = (c_it if lang == "it" else c_en) + (f" · {year}" if year else "")
        frames.append(
            f'      <div class="frame" data-yt="{yt}" data-t="{e(title)}"><button type="button" aria-label="{e(title)}">'
            f'<img src="https://i.ytimg.com/vi_webp/{yt}/maxresdefault.webp" width="1280" height="720" draggable="false" alt="{e(title)}, {e(sub)}" loading="{"eager" if i < 3 else "lazy"}">'
            f'<span class="grain"></span><span class="lines"></span><span class="tag">{i + 1:02d} / {len(H.WORKS):02d}</span>'
            f'<span class="play">{t["film"]}</span></button><div class="cap"><b>{e(title)}</b><span class="mono">{e(sub)}</span></div></div>')
    facts = "\n".join(f"  <p>{a} <span>{b}</span></p>" for a, b in t["facts"])
    links = "\n".join(f'    <a href="{h}">{txt}</a>' for txt, h in t["links"])
    alt = {l: SITE + ("/it/" if l == "it" else "/") for l in LANGS}
    hreflang = "" if robots else "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{alt[l]}">' for l in LANGS) + f'\n<link rel="alternate" hreflang="x-default" href="{alt["en"]}">'
    person = {
        "@type": "Person", "@id": SITE + "/#person", "name": "Alex Dallolio", "alternateName": "Alessandro Dallolio",
        "jobTitle": "Regista e AI Artist" if lang == "it" else "Film Director & AI Artist",
        "description": t["description"], "url": SITE + "/", "image": SITE + "/og-image.jpg",
        "address": {"@type": "PostalAddress", "addressLocality": "Milano" if lang == "it" else "Milan", "addressCountry": "IT"},
        "sameAs": ["https://www.youtube.com/@alchemistfilm-d4k", "https://www.instagram.com/alexdallolio_aifilms/",
                   "https://vimeo.com/alexdallolio", "https://www.linkedin.com/in/alexdallolio/"],
        "knowsAbout": ["corporate video", "brand film", "fashion film", "documentary", "generative AI"]}
    city = "Milano" if lang == "it" else "Milan"
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": [
        person,
        {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "Alex Dallolio",
         "inLanguage": ["en", "it"], "publisher": {"@id": SITE + "/#person"}},
        {"@type": "ProfessionalService", "@id": SITE + "/#studio", "name": "Alex Dallolio, " + ("regista" if lang == "it" else "film director"),
         "url": SITE + "/", "image": SITE + "/og-image.jpg", "email": "alexdallolio@alexdallolio.com",
         "address": {"@type": "PostalAddress", "addressLocality": city, "addressCountry": "IT"},
         "areaServed": [city, "Italia" if lang == "it" else "Italy", "Europe"], "founder": {"@id": SITE + "/#person"},
         "description": t["description"]}]},
        ensure_ascii=False, indent=1)
    other_href = ("/" if lang == "it" else "/it/") + (ALT_HOME + "/" if robots else "")
    vals = {
        "lang": lang, "title": e(t["title"]), "description": e(t["description"]), "robots": robots,
        "canonical": url, "hreflang": hreflang, "og_title": e(t["og_title"]), "og_description": e(t["og_description"]),
        "og_locale": "it_IT" if lang == "it" else "en_US", "jsonld": jsonld,
        "nav1": t["nav"][0], "nav_emotional": f'<a href="{LP.PAGES["a_modo_mio"][lang]["path"]}">{MODO[lang]}</a>', "corridoio": CORRIDOIO[lang], "amodo": home_amodo(lang), "nav2": t["nav"][1], "nav3": t["nav"][2],
        "nav_all": "Tutti i film" if lang == "it" else "All films", "nav_all_href": PAGES["videos"][lang]["path"],
        "nav_room": "Stanza" if lang == "it" else "Room", "home_href": "/it/" if lang == "it" else "/", "room_href": "/stanza/" if lang == "it" else "/room/",
        "h1": t["h1"], "sub": t["sub"], "role": t["role"], "scroll": t["scroll"],
        "nworks": f"{len(H.WORKS):02d}", "frames": "\n".join(frames), "prev": t["prev"], "next": t["next"], "cta_h": t["cta_h"], "cta_mail": t["cta_mail"],
        "facts": facts, "links": links, "tac_h": t["tac_h"], "tac_href": t["tac_all"][1], "tac_all": t["tac_all"][0], "tac_room": t["tac_room"], "st_h": t["st_h"], "st_p": t["st_p"], "st_p2": t["st_p2"], "st_p3": t["st_p3"], "st_cta": t["st_cta"],
        "who_h": t["who_h"], "bio": t["bio"], "clients_label": t["clients_label"], "brands": H.BRANDS, "agencies": t["agencies"],
        "book": t["book"], "ask": t["ask"],
        "nav_gioco": '<a href="/it/girato-o-no.html">Gioca</a>' if lang == "it" else "",
        "gioco": ('<a class="gioco" href="/it/girato-o-no.html"><span class="gq">Girato <em>o no?</em></span>'
                  '<p class="gt">Sei immagini. Alcune le ho girate, altre non sono mai esistite. Indovina.</p>'
                  '<span class="gv mono">gioca</span></a>') if lang == "it" else "", "other_lang": t["other_lang"][0], "other_href": other_href, "other_code": other, "other_short": other.upper(), "close": t["close"],
    }
    out = (SRC / "home.template.html").read_text()
    for k, v in vals.items():
        out = out.replace("{{" + k + "}}", v)
    if "{{" in out:
        raise SystemExit(f"home/{lang}: segnaposto non sostituiti: {re.findall(r'{{(\\w+)}}', out)}")
    return out


def noindex(src: str, lang: str, base: str) -> str:
    """Versione alternativa della home: visibile ma fuori da Google."""
    src = src.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<meta name="robots" content="noindex, follow">', 1)
    src = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]*">\n?', "", src)
    src = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{SITE}{base}">', src, count=1)
    src = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE}{base}">', src, count=1)
    # selettore lingua: resta dentro la versione alternativa
    other_base = ("/" if lang == "it" else "/it/") + ALT_HOME + "/"
    src = re.sub(r'(<a class="lang-btn[^"]*" href=")/(?:it/)?(" hreflang="(?:en|it)">)',
                 lambda m: m.group(1) + (("/it/" if "it" in m.group(2) else "/") + ALT_HOME + "/") + m.group(2), src)
    return src


NUOVO_FONTS = '<link rel="preload" href="/assets/fonts/montserrat-300.woff2" as="font" type="font/woff2" crossorigin>\n<style>@font-face{font-family:\'Montserrat\';font-style:normal;font-weight:300;font-display:swap;src:url(/assets/fonts/montserrat-300.woff2) format(\'woff2\')}@font-face{font-family:\'Montserrat\';font-style:normal;font-weight:400;font-display:swap;src:url(/assets/fonts/montserrat-400.woff2) format(\'woff2\')}@font-face{font-family:\'Montserrat\';font-style:normal;font-weight:500;font-display:swap;src:url(/assets/fonts/montserrat-500.woff2) format(\'woff2\')}@font-face{font-family:\'Inter Tight\';font-style:normal;font-weight:900;font-display:swap;src:url(/assets/fonts/inter-tight-900.woff2) format(\'woff2\')}</style>'
MODO = {"it": "A modo mio", "en": "My way"}
NAV_NUOVO = {"it": ("Film", "Tutti i film", "Taccuino", "Stanza", "Contatti"), "en": ("Films", "All films", "Notebook", "Room", "Contact")}


BRAND = '<span class="brand" aria-label="Alex Dallolio"><svg viewBox="0 0 764 124" aria-hidden="true"><path d="M2 122 H762 V2" fill="none" stroke="currentColor" stroke-width="4"/></svg><span class="brand-n">alexdallolio</span></span>'


# Ogni pagina ha la sua luce, dentro lo stesso mondo: notte (inchiostro) o carta
THEME = {"videos": "notte", "aifilms": "notte", "ai": "notte", "webuild": "notte",
         "archive": "carta", "fashion": "carta", "fila": "carta", "selezione_ai": "carta", "a_modo_mio": "notte", "produzioni_ai": "notte"}


def restyle(src: str, lang: str, key: str = "") -> str:
    """Pagine interne nello stile della home nuova (solo con HOME_STYLE = "nuovo")."""
    if HOME_STYLE != "nuovo":
        return src
    home = "/it/" if lang == "it" else "/"
    a, b, c, r, d = NAV_NUOVO[lang]
    room = "/stanza/" if lang == "it" else "/room/"
    nav_ul = (f'<ul>\n    <li><a href="{PAGES["videos"][lang]["path"]}">{a}</a></li>\n'
              f'    <li><a href="{LP.PAGES["a_modo_mio"][lang]["path"]}">{MODO[lang]}</a></li>\n'
              f'    <li><a href="{LP.PAGES["aifilms"][lang]["path"]}">{c}</a></li>\n'
              f'    <li><a href="{room}">{r}</a></li>\n'
              f'    <li><a href="{home}#contatti">{d}</a></li>\n  </ul>')
    src = re.sub(r"(<nav>\s*<a [^>]*class=\"logo\"[^>]*>[^<]*</a>\s*)<ul>.*?</ul>", lambda m: m.group(1) + nav_ul, src, count=1, flags=re.S)
    src = re.sub(r'<link href="https://fonts.googleapis.com/css2\?family=Bodoni[^>]*>\n?', "", src)
    src = re.sub(r'<link rel="preconnect" href="https://fonts.(googleapis|gstatic).com"[^>]*>\n?', "", src)
    src = re.sub(r'(<a href="[^"]*" class="logo")>Alex Dallolio</a>', lambda m: m.group(1) + ' aria-label="Alex Dallolio">' + BRAND + '</a>', src, count=1)
    src = src.replace("<body>", f'<body class="{THEME.get(key, "notte")}">', 1)
    src = src.replace("200,184,154", "213,184,147").replace("#c8b89a", "#D5B893")
    src = src.replace('<meta name="theme-color" content="#0d0c0b">', '<meta name="theme-color" content="#1B2632">')
    css = (SRC / "nuovo.css").read_text()
    src = src.replace("</body>", '<script src="/assets/scrivimi.js" defer></script>\n</body>', 1)
    return src.replace("</head>", f"{NUOVO_FONTS}\n<style>\n{css}</style>\n</head>", 1)


def main():
    groups = []
    for lang in LANGS:
        base = "/it/" if lang == "it" else "/"
        alt_base = base + ALT_HOME + "/"
        classic = render("index", lang)
        new = render_home_new(lang, base if HOME_STYLE == "nuovo" else alt_base,
                              "" if HOME_STYLE == "nuovo" else '<meta name="robots" content="noindex, follow">\n')
        if HOME_STYLE == "nuovo":
            write(base, new)
            write(alt_base, noindex(classic, lang, alt_base))
        else:
            write(base, classic)
            write(alt_base, new)
    groups.append({l: PAGES["index"][l]["path"] for l in LANGS})
    for page in PAGES:
        if page == "index":
            continue
        for lang in LANGS:
            write(PAGES[page][lang]["path"], restyle(render(page, lang), lang, page))
        groups.append({l: PAGES[page][l]["path"] for l in LANGS})
    for key in LP.PAGES:
        for lang in LP.PAGES[key]:
            page = render_landing(key, lang)
            if key in REEL_STANZA:
                page = page.replace("</header>\n", "</header>\n\n" + REEL_STANZA[key](lang), 1)
            write(LP.PAGES[key][lang]["path"], restyle(page, lang, key))
        if not LP.PAGES[key].get("it", {}).get("noindex"):
            groups.append({l: LP.PAGES[key][l]["path"] for l in LANGS})
    # la stanza in inglese, generata dalla versione italiana
    import room_en
    room = (ROOT / "stanza" / "index.html").read_text()
    for it_txt, en_txt in room_en.PAIRS:
        if it_txt not in room:
            raise SystemExit(f"room_en: testo non trovato nella stanza: {it_txt[:80]}")
        room = room.replace(it_txt, en_txt)
    write("/room/", room)
    groups.append({"it": "/stanza/", "en": "/room/"})
    groups.append({"it": EMOTIONAL["it"], "en": "/emotional-films.html"})  # pagine scritte a mano, non generate
    write_sitemap(groups)
    # Copia pubblica dei reel per le altre pagine (es. la home): /aifilms/reels.json
    db = SRC / "aifilms.json"
    if db.exists():
        (ROOT / "aifilms").mkdir(exist_ok=True)
        (ROOT / "aifilms" / "reels.json").write_text(json.dumps(load_reels(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
