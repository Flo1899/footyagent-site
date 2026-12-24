#!/usr/bin/env python3
"""footyagent.app – statischer Seitengenerator (nur Python-Standardbibliothek).

Warum es ihn gibt: Die Website bleibt reines HTML auf GitHub Pages (kein Framework, kein
JavaScript für Inhalte – Crawler wie OAI-SearchBot führen kein JS aus). Damit Fakten trotzdem
nur an EINER Stelle stehen, erzeugt dieses Skript alle Seiten aus
    _src/data/product.json   Produktfakten, App-Store-Kampagnen, Analytics-Konfiguration
    _src/data/faq.json       FAQ (sichtbar + FAQPage-JSON-LD)
    _src/data/releases.json  Versionshistorie (/updates/)
    _src/texte/<sprache>.json Oberfläche + Texte der Startseite und der iPhone-Seite je Sprache
    _src/vorlagen/*.html     Aufbau dieser beiden Seiten – einmal für alle Sprachen
    _src/pages/<lang>/*.html Seitentexte der übrigen Seiten mit Kopfblock (Titel, Beschreibung, Pfad …)
    _src/site-base.css + _src/site-extra.css  Design (wird in jede Seite eingebettet)

Aufruf:
    python3 _src/build.py          # baut alles ins Repo-Wurzelverzeichnis
    python3 _src/build.py --check  # baut nichts, meldet nur Abweichungen (Exit 1 = veraltet)

Jekyll (GitHub Pages) ignoriert _src/ (Unterstrich) – die Quellen werden nicht veröffentlicht.
"""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
DATA = json.loads((SRC / "data/product.json").read_text("utf-8"))
FAQ = json.loads((SRC / "data/faq.json").read_text("utf-8"))   # en/de; weitere Sprachen: »faq« in _src/texte/<code>.json
RELEASES = json.loads((SRC / "data/releases.json").read_text("utf-8"))["releases"]
SITE, APP, N, TERMS = DATA["site"], DATA["app"], DATA["app"]["numbers"], DATA["terms"]
ORIGIN = SITE["origin"]

# ------------------------------------------------------------------ Texte je Sprache
# Reihenfolge wie in der App (product.json). Eine Sprache erscheint auf der Website, sobald es _src/texte/<code>.json gibt.
TEXTE = {l["code"]: json.loads((SRC / f'texte/{l["code"]}.json').read_text("utf-8"))
         for l in APP["languages"] if (SRC / f'texte/{l["code"]}.json').exists()}
LANGS = list(TEXTE)
for _code, _t in TEXTE.items():
    FAQ.setdefault(_code, _t.get("faq", []))
UI = {code: t["ui"] for code, t in TEXTE.items()}

APPLE_SVG = ('<svg viewBox="0 0 384 512" aria-hidden="true"><path d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47.2-41.7-84.7-44.6-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76.4-19.7C63.3 141.2 4 184.8 4 273.5q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9zm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z"/></svg>')
GLOBUS_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 5.5 5 12.5 0 18M12 3c-5 5.5-5 12.5 0 18"/></svg>')
MENUE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'

esc = lambda s: html.escape(str(s), quote=True)
MACROS = {"steckbrief", "faq", "releases", "weiter", "storeurl", "storecanonical", "qr", "vergleich"}


# ------------------------------------------------------------------ Hilfen
def store_url(channel: str = "default") -> str:
    a = DATA["appStore"]
    ct = a["campaigns"].get(channel) or a["campaigns"]["default"]
    return f'{a["baseUrl"]}?pt={a["providerToken"]}&ct={ct}&mt=8'


def store_canonical() -> str:
    """Neutraler Store-Link ohne Kampagne – für alles, was Maschinen oder Dritte weiterverwenden
    (JSON-LD, llms.txt, Pressemappe). Mit Kampagne zählte Apple z. B. einen Klick direkt aus einer
    ChatGPT-Antwort als Website-Besuch. Kampagnen-Links gibt es nur an echten Knöpfen der Website."""
    return f'https://apps.apple.com/app/id{APP["appStoreId"]}'


def lang_list(lang: str) -> str:
    names = [UI[lang]["sprachen"][l["code"]] for l in APP["languages"]]
    return ", ".join(names[:-1]) + f' {UI[lang]["und"]} ' + names[-1]


def fmt_date(iso: str, lang: str) -> str:
    d, u = datetime.date.fromisoformat(iso), UI[lang]
    return u["datum"].format(tag=d.day, monat=u["monate"][d.month - 1], jahr=d.year)


def lookup(path: str, lang: str):
    """{{a.b.c}} – Punktpfad in einen Kontext; Sonderfälle siehe unten."""
    ctx = {"n": N, "app": APP, "site": SITE, "t": TERMS}
    if path == "langlist":
        return lang_list(lang)
    if path == "langcount":
        return str(len(APP["languages"]))
    if path == "version":
        return APP["currentVersion"]
    if path == "versionDate":
        return fmt_date(APP["currentVersionDate"], lang)
    if path == "releaseDate":
        return fmt_date(APP["releaseDate"], lang)
    cur = ctx
    for part in path.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


def fill(text: str, lang: str) -> str:
    """Ersetzt {{pfad}} durch (escapten) Wert aus den Daten. Unbekannt = Abbruch (kein stiller Fehler)."""
    def rep(m):
        if m.group(1).strip() in MACROS:          # Bausteine erledigt macros()
            return m.group(0)
        val = lookup(m.group(1).strip(), lang)
        if isinstance(val, (dict, list)):
            raise SystemExit(f"Platzhalter {{{{{m.group(1)}}}}} zeigt auf keinen Einzelwert")
        return esc(val)
    return re.sub(r"\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}", rep, text)


def cta(pos: str, lang: str, note: bool = True, cls: str = "") -> str:
    """App-Store-Knopf. »mini« = Kopfleiste: ein kurzes Wort, dahinter der volle Name für Screenreader."""
    u = UI[lang]
    klein, gross = u["store"]
    if cls == "mini":
        text = f'{esc(u["store_mini"])}<span class="nur-sr"> – {esc(klein)} {esc(gross)}</span>'
    else:
        text = f'<span><span class="klein">{esc(klein)}</span> <span class="gross">{esc(gross)}</span></span>'
    btn = f'<a class="knopf{(" " + cls) if cls else ""}" data-cta="{esc(pos)}" href="{esc(store_url())}">{APPLE_SVG}{text}</a>'
    if not note:
        return btn
    return f'<div class="cta-reihe">{btn}<span class="cta-notiz">{esc(fill(u["store_note"], lang))}</span></div>'


def steckbrief(lang: str) -> str:
    """Faktentabelle – Beschriftungen und Sätze aus _src/texte/<sprache>.json (ui.steckbrief), Werte aus product.json."""
    inner = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(html.unescape(fill(v, lang)))}</dd></div>" for k, v in UI[lang]["steckbrief"])
    return f'<dl class="steckbrief">{inner}</dl>'


def geraet(arg: str) -> str:
    """{{geraet:datei.webp|Alt-Text}} – großes Gerät im ersten Bildschirm (lädt sofort, nicht verzögert)."""
    src, alt = [p.strip() for p in arg.split("|", 1)]
    if not (ROOT / "assets" / src).exists():
        raise SystemExit(f"Bild fehlt: assets/{src}")
    return (f'<div class="phone"><img src="/assets/{esc(src)}" width="660" height="1434" fetchpriority="high" '
            f'alt="{esc(alt)}"></div>')


def bild(arg: str) -> str:
    """{{bild:datei.webp|Breite|Höhe|Alt-Text}} – freistehendes Bild ohne Gerät."""
    src, b, h, alt = [p.strip() for p in arg.split("|", 3)]
    if not (ROOT / "assets" / src).exists():
        raise SystemExit(f"Bild fehlt: assets/{src}")
    return (f'<img class="frei" loading="lazy" decoding="async" src="/assets/{esc(src)}" width="{int(b)}" '
            f'height="{int(h)}" alt="{esc(alt)}">')


def qr(lang: str) -> str:
    """QR-Code neben dem Knopf, nur am Rechner sichtbar: dort kann man die App nicht laden, am Handy schon.
    _src/qr.svg trägt in Zeile 1 die Adresse, für die er erzeugt wurde – weicht sie ab, bricht der Bau ab."""
    kopf, svg = (SRC / "qr.svg").read_text("utf-8").split("\n", 1)
    if html.unescape(kopf[5:-4]) != store_url():
        raise SystemExit("_src/qr.svg passt nicht mehr zum App-Store-Link (product.json → appStore) – neu erzeugen")
    return f'<div class="qr">{svg.strip()}<span>{esc(UI[lang]["qr"])}</span></div>'


def schnitt(arg: str) -> str:
    """{{schnitt:datei.webp|links-rechts x oben-unten|Alt-Text}} – Ausschnitt eines Screenshots, in Bildpunkten des
    660 × 1434 großen Bildes, z. B. 24-636x717-1165. Zeigt nur einen Teil des echten Bildes, verändert daran nichts."""
    src, feld, alt = [p.strip() for p in arg.split("|", 2)]
    if not (ROOT / "assets" / src).exists():
        raise SystemExit(f"Bild fehlt: assets/{src}")
    m = re.fullmatch(r"(\d+)-(\d+)x(\d+)-(\d+)", feld)
    if not m:
        raise SystemExit(f"Ausschnitt »{feld}« bei {src}: erwartet z. B. 24-636x717-1165")
    l, r, o, u = map(int, m.groups())
    b, h = r - l, u - o
    stil = f"aspect-ratio:{b}/{h};--b:{66000 / b:.2f}%;--x:{-100 * l / b:.2f}%;--y:{-100 * o / h:.2f}%"
    return (f'<div class="schnitt{" hoch" if h > b else ""}" style="{stil}"><img loading="lazy" decoding="async" '
            f'src="/assets/{esc(src)}" width="660" height="1434" alt="{esc(alt)}"></div>')


def faq_html(lang: str, only: list[str] | None = None) -> str:
    fehlt = set(only or []) - {f["id"] for f in FAQ[lang]}
    if fehlt:
        raise SystemExit(f"Unbekannte FAQ-id ({lang}): {', '.join(sorted(fehlt))}")
    items = []
    for f in FAQ[lang]:
        if only and f["id"] not in only:
            continue
        a = fill(f["a"], lang)
        items.append(f'<details data-faq="{esc(f["id"])}" id="{esc(f["id"])}"><summary>{esc(f["q"])}</summary>'
                     f"<p>{a}</p></details>")
    return '<div class="faq">' + "\n".join(items) + "</div>"


def vergleich(page: dict) -> str:
    """Manager/Berater-Tabelle aus den Texten; am Handy wird jede Zeile ein kleiner Block (data-k = Spaltenname)."""
    v = page["texte"]["vergleich"]
    zeilen = "\n".join(f'<tr><th scope="row">{fill(a, page["lang"])}</th><td data-k="{esc(v["manager"])}">{fill(b, page["lang"])}</td>'
                       f'<td data-k="{esc(APP["name"])}">{fill(c, page["lang"])}</td></tr>' for a, b, c in v["zeilen"])
    return (f'<div class="tabelle-rahmen vergleich"><table><thead><tr><td></td><th scope="col">{esc(v["manager"])}</th>'
            f'<th scope="col">{esc(APP["name"])}</th></tr></thead><tbody>\n{zeilen}\n</tbody></table></div>')


def releases_html(lang: str) -> str:
    out = []
    for r in RELEASES:
        t = r.get(lang) or r.get("en")
        notes = "".join(f"<li>{esc(n)}</li>" for n in t["notes"])
        title = f'<p class="titel">{esc(t["title"])}</p>' if t.get("title") else ""
        out.append(f'<li id="v{esc(r["version"].replace(".", "-"))}"><h2>Version {esc(r["version"])}'
                   f'<time datetime="{r["date"]}">{esc(fmt_date(r["date"], lang))}</time></h2>{title}'
                   f"<ul>{notes}</ul></li>")
    return '<ol class="versionen">' + "\n".join(out) + "</ol>"


def weiter(page: dict) -> str:
    """»Weiterlesen«: höchstens drei passende Seiten (Kopfblock »weiter: id, id, id«) statt immer aller Seiten."""
    items = []
    for pid in [i.strip() for i in page.get("weiter", "").split(",") if i.strip()]:
        z = BY_ID[pid]
        items.append(f'<li><a href="{esc(z["path"])}"><b>{esc(z["crumb"])}</b><span>{esc(z["teaser"])}</span></a></li>')
    return '<ul class="weiter-grid">' + "".join(items) + "</ul>" if items else ""


def macros(text: str, page: dict) -> str:
    lang = page["lang"]
    if page.get("texte"):                            # Vorlage: {{s.abschnitt.feld}} aus _src/texte/<sprache>.json
        def text_rep(m):
            cur = page["texte"]
            for part in m.group(1).split("."):
                if part not in cur:
                    raise SystemExit(f'{page["src"]}: Text »{m.group(1)}« fehlt')
                cur = cur[part]
            return cur                               # Seitentext ist vertrauenswürdiges HTML
        text = re.sub(r"\{\{s\.([a-z0-9_.]+)\}\}", text_rep, text)
    text = fill(text, lang)                          # Daten-Platzhalter (auch in Bausteinen)
    text = re.sub(r"\{\{cta:([a-z_]+)\}\}", lambda m: cta(m.group(1), lang), text)
    text = re.sub(r"\{\{schnitt:([^}]+)\}\}", lambda m: schnitt(m.group(1)), text)
    text = re.sub(r"\{\{geraet:([^}]+)\}\}", lambda m: geraet(m.group(1)), text)
    text = re.sub(r"\{\{bild:([^}]+)\}\}", lambda m: bild(m.group(1)), text)
    text = re.sub(r"\{\{faq:([^}]+)\}\}", lambda m: faq_html(lang, [i.strip() for i in m.group(1).split(",")]), text)
    text = text.replace("{{steckbrief}}", steckbrief(lang))
    text = text.replace("{{faq}}", faq_html(lang))
    text = text.replace("{{releases}}", releases_html(lang))
    text = text.replace("{{weiter}}", weiter(page))
    text = text.replace("{{qr}}", qr(lang) if "{{qr}}" in text else "")
    text = text.replace("{{vergleich}}", vergleich(page) if "{{vergleich}}" in text else "")
    text = text.replace("{{storeurl}}", esc(store_url()))
    text = text.replace("{{storecanonical}}", esc(store_canonical()))
    return text


# Aufgelöste Adressen → id der Seite, die den Inhalt übernommen hat
REDIRECTS = {"/football-agent-game-ios/": "game-en"}


# ------------------------------------------------------------------ Seiten einlesen
def read_pages() -> list[dict]:
    pages = []
    for f in sorted((SRC / "pages").rglob("*.html")):
        raw = f.read_text("utf-8")
        m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
        if not m:
            raise SystemExit(f"{f}: Kopfblock fehlt")
        meta = {}
        for line in m.group(1).splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        meta["body"] = raw[m.end():]
        meta["src"] = str(f.relative_to(SRC))
        for req in ("id", "lang", "path", "title", "description", "type"):
            if not meta.get(req):
                raise SystemExit(f"{f}: Feld '{req}' fehlt")
        for k in ("title", "description"):          # Zahlen/Version auch in Titel + Beschreibung aus den Daten
            meta[k] = html.unescape(fill(meta[k], meta["lang"]))
        meta["schema"] = [s.strip() for s in meta.get("schema", "").split(",") if s.strip()]
        pages.append(meta)
    for lang, t in TEXTE.items():                   # Startseite + iPhone-Seite: eine Vorlage, Texte je Sprache
        for name, seite in t["seiten"].items():
            meta = {k: v for k, v in seite.items() if isinstance(v, str)}
            meta |= {"lang": lang, "pair": name, "texte": seite, "src": f"texte/{lang}.json",
                     "body": (SRC / f"vorlagen/{name}.html").read_text("utf-8")}
            for k in ("title", "description"):
                meta[k] = html.unescape(fill(meta[k], lang))
            meta["schema"] = ["app"]
            pages.append(meta)
    return pages


PAGES = read_pages()
BY_ID = {p["id"]: p for p in PAGES}
for _feld in ("id", "path"):
    _werte = [p[_feld] for p in PAGES]
    if len(set(_werte)) < len(_werte):
        raise SystemExit(f"{_feld} doppelt vergeben: {sorted({w for w in _werte if _werte.count(w) > 1})}")


def alternates(page: dict) -> dict:
    """Sprachfassungen derselben Seite (gleicher Wert bei »pair«), in der Reihenfolge der App-Sprachen."""
    if not page.get("pair"):
        return {}
    found = {p["lang"]: p["path"] for p in PAGES if p.get("pair") == page["pair"]}
    return {l: found[l] for l in LANGS if l in found}


def home_path(lang: str) -> str:
    return "/" if lang == "en" else f"/{lang.lower()}/"


def lang_switch_targets(page: dict) -> dict:
    """Ziel je Sprache: dieselbe Seite, sonst die Startseite dieser Sprache."""
    alt = alternates(page)
    return {l: alt.get(l) or home_path(l) for l in LANGS}


# ------------------------------------------------------------------ JSON-LD
def jsonld(page: dict) -> str:
    lang = page["lang"]
    graph = []
    dev = {"@type": "Person", "@id": f"{ORIGIN}/#developer", "name": APP["developer"],
           "url": f"{ORIGIN}/about/"}
    shots = (["footyagent-de-transferentscheidung.webp", "footyagent-de-beratervertrag.webp"] if lang == "de" else
             ["footyagent-inbox-transfer-offers.webp", "footyagent-transfer-decision.webp",
              "footyagent-agent-contract-negotiation.webp", "footyagent-agency-promotion.webp"])
    app = {
        "@type": ["VideoGame", "MobileApplication"], "@id": f"{ORIGIN}/#app",
        "name": APP["name"], "url": f"{ORIGIN}/",
        "description": UI[lang]["app_beschreibung"],
        "applicationCategory": "GameApplication",
        "genre": APP["genres"]["en"], "gamePlatform": APP["devices"],
        "operatingSystem": f'iOS {APP["minimumOs"]} or later, iPadOS {APP["minimumOs"]} or later',
        "playMode": "SinglePlayer", "numberOfPlayers": {"@type": "QuantitativeValue", "value": 1},
        "inLanguage": [l["code"] for l in APP["languages"]],
        "contentRating": APP["ageRating"], "datePublished": APP["releaseDate"],
        "softwareVersion": APP["currentVersion"], "dateModified": APP["currentVersionDate"],
        "fileSize": f'{APP["downloadSizeMB"]} MB', "isAccessibleForFree": True,
        "image": f"{ORIGIN}/assets/footyagent-app-icon-1024.png",
        "screenshot": [f"{ORIGIN}/assets/{s}" for s in shots],
        "author": {"@id": dev["@id"]}, "publisher": {"@id": dev["@id"]},
        "installUrl": store_canonical(), "downloadUrl": store_canonical(),
        "offers": {"@type": "Offer", "price": APP["price"], "priceCurrency": APP["priceCurrency"],
                   "availability": "https://schema.org/InStock", "url": store_canonical()},
        "sameAs": [store_canonical()] + [s["url"] for s in DATA["social"]],
    }
    website = {"@type": "WebSite", "@id": f"{ORIGIN}/#website", "url": f"{ORIGIN}/", "name": SITE["name"],
               "inLanguage": LANGS, "publisher": {"@id": dev["@id"]}}
    webpage = {"@type": {"faq": "FAQPage", "about": "AboutPage"}.get(page["type"], "WebPage"),
               "@id": f'{ORIGIN}{page["path"]}#webpage', "url": f'{ORIGIN}{page["path"]}',
               "name": page["title"], "description": page["description"], "inLanguage": lang,
               "isPartOf": {"@id": website["@id"]}, "about": {"@id": app["@id"]}}
    if page["path"] in LASTMOD:
        webpage["dateModified"] = LASTMOD[page["path"]]["datum"]
    if page["type"] == "faq":
        webpage["mainEntity"] = [{"@type": "Question", "name": f["q"],
                                  "acceptedAnswer": {"@type": "Answer", "text": fill(f["a"], lang).replace('href="/', f'href="{ORIGIN}/')}}
                                 for f in FAQ[lang]]
    graph += [webpage, website, dev]
    if "app" in page["schema"]:
        graph.append(app)
    crumbs = breadcrumb_items(page)
    if len(crumbs) > 1:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": f"{ORIGIN}{href}"}
            for i, (href, name) in enumerate(crumbs)]})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return data.replace("</", "<\\/")


def breadcrumb_items(page: dict) -> list[tuple[str, str]]:
    if page["type"] in ("home", "error"):
        return []
    items = [(home_path(page["lang"]), UI[page["lang"]]["home"])]
    parent = page.get("parent")
    if parent:
        par = BY_ID[parent]
        items.append((par["path"], par.get("crumb") or par["title"]))
    items.append((page["path"], page.get("crumb") or page["title"]))
    return items


# ------------------------------------------------------------------ Seite zusammensetzen
CSS_RAW = (SRC / "site-base.css").read_text("utf-8") + "\n" + (SRC / "site-extra.css").read_text("utf-8")


def mini_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};])\s*", r"\1", css)
    return css.strip()


CSS = mini_css(CSS_RAW)
SEITE_JS = re.sub(r"\s*\n\s*", "", re.sub(r"(?m)^\s*//.*$", "", (SRC / "seite.js").read_text("utf-8"))).strip()
# Kennung des Stands (steht in jeder Seite): ändert sich mit jeder Quelle, damit die Prüfung nach dem Deploy greift
BUILD_ID = hashlib.sha1((json.dumps([DATA, RELEASES, FAQ, TEXTE], sort_keys=True) + CSS + SEITE_JS + "".join(p["body"] for p in PAGES) +
                         (ROOT / "assets/site.js").read_text("utf-8")).encode()).hexdigest()[:10]


def head(page: dict) -> str:
    lang, u = page["lang"], UI[page["lang"]]
    canon = f'{ORIGIN}{page["path"]}'
    out = ['<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
           f'<title>{esc(page["title"])}</title>',
           f'<meta name="description" content="{esc(page["description"])}">']
    if page["type"] == "error":
        out.append('<meta name="robots" content="noindex">')
    else:
        out.append(f'<link rel="canonical" href="{esc(canon)}">')
        alt = alternates(page)
        if len(alt) > 1:
            for l, p in alt.items():
                out.append(f'<link rel="alternate" hreflang="{l}" href="{ORIGIN}{p}">')
            out.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN}{alt.get("en", page["path"])}">')
    out += [f'<meta name="theme-color" content="{SITE["themeColor"]}">',
            '<link rel="icon" href="/assets/favicon.png" sizes="64x64">',
            '<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">',
            '<meta property="og:type" content="website">',
            f'<meta property="og:site_name" content="{esc(SITE["name"])}">',
            f'<meta property="og:title" content="{esc(page.get("og_title") or page["title"])}">',
            f'<meta property="og:description" content="{esc(page["description"])}">',
            f'<meta property="og:url" content="{esc(canon)}">',
            f'<meta property="og:image" content="{ORIGIN}{u.get("og_bild") or SITE["ogImage"]}">',
            '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{esc("FootyAgent – " + u["tagline"])}">',
            f'<meta property="og:locale" content="{u["og_locale"]}">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:site" content="{esc(SITE["xHandle"])}">']
    v = DATA["verification"]
    if v.get("google"):
        out.append(f'<meta name="google-site-verification" content="{esc(v["google"])}">')
    if v.get("bing"):
        out.append(f'<meta name="msvalidate.01" content="{esc(v["bing"])}">')
    out.append(f"<style>{CSS}</style>")
    if page["type"] != "error":
        out.append(f'<script type="application/ld+json">\n{jsonld(page)}\n</script>')
    a = DATA["analytics"]
    cfg = {"build": BUILD_ID,
           "page": {"lang": lang, "type": page["type"], "path": page["path"], "alternates": alternates(page)},
           "appStore": DATA["appStore"] | {"_hinweis": None},
           "analytics": {"key": a["posthogKey"], "host": a["posthogHost"], "uiHost": a["posthogUiHost"],
                         "defaults": a["posthogDefaults"], "cookieless": a["cookielessMode"]}}
    cfg["appStore"].pop("_hinweis", None)
    out.append('<script id="fa-config" type="application/json">' +
               json.dumps(cfg, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    return "\n".join(out)


def header(page: dict) -> str:
    lang, u = page["lang"], UI[page["lang"]]
    cur = lambda h: ' aria-current="page"' if h == page["path"] else ""
    nav = "".join(f'<a href="{esc(h)}"{cur(h)}>{esc(t)}</a>' for h, t in u["nav"])
    langs = "".join(f'<a href="{esc(h)}" hreflang="{l}" lang="{l}" data-setlang="{l}"'
                    f'{" aria-current=" + chr(34) + "true" + chr(34) if l == lang else ""}>{esc(UI[l]["name"])}</a>'
                    for l, h in lang_switch_targets(page).items())
    alt = {l: p for l, p in alternates(page).items() if l != lang}
    # Sprachangebot: unsichtbar, bis das Skript unten eine passende Browsersprache findet (_src/seite.js)
    angebot = "".join(f'<aside class="angebot" lang="{l}" aria-label="{esc(UI[l]["sprache"])}" data-sprache="{l}" hidden><div class="seite">'
                      f'<a href="{esc(p)}" data-setlang="{l}">{esc(UI[l]["angebot"])} →</a>'
                      f'<button type="button" aria-label="{esc(UI[l]["schliessen"])}">×</button></div></aside>'
                      for l, p in alt.items())
    return (f'<a class="skip" href="#inhalt">{esc(u["skip"])}</a>\n{angebot}'
            f'<header class="top"><div class="top-in"><a class="marke" href="{home_path(lang)}">'
            '<img src="/assets/footyagent-icon-96.webp" alt="" width="32" height="32">'
            '<span>Footy<span class="gruen">Agent</span></span></a>'
            f'<nav class="nav" aria-label="{esc(u["nav_label"])}">{nav}</nav>'
            f'<div class="top-rechts"><details class="menue"><summary aria-label="{lang[:2].upper()} – {esc(u["menue"])}">'
            f'<span class="strich">{MENUE_SVG}</span><span class="sprachkuerzel">{GLOBUS_SVG}{lang[:2].upper()}</span></summary>'
            f'<div class="menue-feld"><nav class="menue-seiten" aria-label="{esc(u["nav_label"])}">{nav}</nav>'
            f'<div><p>{esc(u["sprache"])}</p><div class="sprachen">{langs}</div></div></div></details>'
            f'{cta("header", lang, note=False, cls="mini")}</div></div></header>')


def crumbs_html(page: dict) -> str:
    items = breadcrumb_items(page)
    if len(items) < 2:
        return ""
    lis = []
    for i, (href, name) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li><span aria-current="page">{esc(name)}</span></li>')
        else:
            lis.append(f'<li><a href="{esc(href)}">{esc(name)}</a></li>')
    return (f'<div class="seite"><nav class="krumen" aria-label="{esc(UI[page["lang"]]["crumbs"])}">'
            f'<ol>{"".join(lis)}</ol></nav></div>')


def footer(page: dict) -> str:
    lang, u = page["lang"], UI[page["lang"]]
    col = lambda title, links: (f'<nav aria-label="{esc(title)}"><b>{esc(title)}</b>' +
                                "".join(f'<a href="{esc(h)}">{esc(t)}</a>' for h, t in links) + "</nav>")
    spalten = "".join(col(sp["titel"], sp["links"]) for sp in u["fuss"])
    social = "".join(f'<a href="{esc(s["url"])}" rel="me noopener">{esc(s["name"])}</a>' for s in DATA["social"])
    langs = "".join(f'<a href="{esc(h)}" hreflang="{l}" lang="{l}" data-setlang="{l}">{esc(UI[l]["name"])}</a>'
                    for l, h in lang_switch_targets(page).items() if l != lang)
    return (f'<footer><div class="seite"><div class="foot-spalten"><div><span class="marke">'
            f'<img src="/assets/footyagent-icon-96.webp" alt="" width="32" height="32" loading="lazy">'
            f'<span>Footy<span class="gruen">Agent</span></span></span><p>{esc(u["tagline"])}</p></div>{spalten}'
            f'<nav aria-label="{esc(u["folgen"])}"><b>{esc(u["folgen"])}</b>{social}</nav></div>'
            f'<nav class="foot-sprachen" aria-label="{esc(u["sprache"])}">{langs}</nav>'
            f'<div class="foot-ende"><span>© {SITE["copyrightYear"]} {esc(APP["developer"])}</span>'
            f'<a href="/datenschutz/">{esc(u["datenschutz"])}</a>'
            f'<a href="mailto:{esc(SITE["supportEmail"])}">{esc(u["support"])}</a></div></div></footer>')


def pl_umbruch(body: str) -> str:
    """Polnisch: einzelne Buchstaben (w, z, i, o, u, a) stehen nie am Zeilenende – geschütztes Leerzeichen dahinter."""
    einzeln = lambda m: re.sub(r"(?<![\w’&;])([aiouwzAIOUWZ]) (?=\S)", "\\1\u00a0", m.group(0))
    return re.sub(r">[^<]+<", einzeln, body)


def render(page: dict) -> str:
    body = macros(page["body"], page)
    if "{{" in body:                                # vertippter Baustein: lieber abbrechen als Rohtext veröffentlichen
        raise SystemExit(f'{page["src"]}: unbekannter Baustein {re.search(r"{{[^}]*}*", body).group(0)}')
    if page["lang"] == "pl":
        body = pl_umbruch(body)
    return (f'<!DOCTYPE html>\n<html lang="{page["lang"]}">\n<head>\n{head(page)}\n</head>\n<body>\n'
            f'{header(page)}\n<main id="inhalt">\n{crumbs_html(page)}\n{body}\n</main>\n{footer(page)}\n'
            f'<script>{SEITE_JS}</script>\n<script src="/assets/site.js" defer></script>\n</body>\n</html>\n')


def redirect_page(ziel: dict) -> str:
    """Aufgelöste Seite: sofortige Weiterleitung (GitHub Pages kann kein 301; Google wertet refresh=0 als dauerhaft).
    Das Skript nimmt Herkunft (utm_…) und Sprungmarke mit, sonst ginge die Kampagne des App-Store-Knopfs verloren."""
    return (f'<!DOCTYPE html>\n<html lang="{ziel["lang"]}">\n<head>\n<meta charset="utf-8">\n<title>{esc(ziel["title"])}</title>\n'
            f'<link rel="canonical" href="{ORIGIN}{ziel["path"]}">\n<script>location.replace("{ziel["path"]}"+location.search+location.hash)</script>\n'
            f'<noscript><meta http-equiv="refresh" content="0; url={ziel["path"]}"></noscript>\n'
            f'</head>\n<body><p><a href="{ziel["path"]}">{esc(ziel["title"])}</a></p></body>\n</html>\n')


def out_path(page: dict) -> pathlib.Path:
    if page["type"] == "error":
        return ROOT / "404.html"
    p = page["path"].strip("/")
    return ROOT / (p + "/index.html" if p else "index.html")


# ------------------------------------------------------------------ Begleitdateien
LASTMOD_FILE = SRC / "data/lastmod.json"
LASTMOD = json.loads(LASTMOD_FILE.read_text("utf-8")) if LASTMOD_FILE.exists() else {}


def lastmod_aktualisieren(schreiben: bool) -> bool:
    """Änderungsdatum je Seite: springt nur, wenn sich der sichtbare Inhalt (Titel, Beschreibung, Text) ändert.
    Google beachtet lastmod nur, wenn es verlässlich ist. Gibt True zurück, wenn etwas veraltet ist."""
    inhalte = {p["path"]: p["title"] + p["description"] + macros(p["body"], p) for p in PAGES if p["type"] != "error"}
    inhalte["/datenschutz/"] = (ROOT / "datenschutz/index.html").read_text("utf-8")
    heute, veraltet = datetime.date.today().isoformat(), False
    for path, text in inhalte.items():
        kennung = hashlib.sha1(text.encode()).hexdigest()[:12]
        if LASTMOD.get(path, {}).get("kennung") != kennung:
            veraltet = True
            if schreiben:
                LASTMOD[path] = {"datum": heute, "kennung": kennung}
    for path in [k for k in LASTMOD if k not in inhalte]:
        veraltet = True
        if schreiben:
            del LASTMOD[path]
    if schreiben and veraltet:
        LASTMOD_FILE.write_text(json.dumps(LASTMOD, indent=1, sort_keys=True) + "\n", "utf-8")
    return veraltet


def sitemap() -> str:
    urls = [f"  <url><loc>{ORIGIN}{path}</loc><lastmod>{e['datum']}</lastmod></url>" for path, e in sorted(LASTMOD.items())]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            "\n".join(urls) + "\n</urlset>\n")


def robots() -> str:
    return f"""# footyagent.app – robots.txt
# Alle öffentlichen Seiten dürfen gecrawlt werden – auch von KI-Suchsystemen.
# OAI-SearchBot = ChatGPT-Suche, ChatGPT-User = Abruf auf Nutzerwunsch, GPTBot = OpenAI-Training.
# GPTBot bewusst erlaubt (Bekanntheit des Spiels in Modellen). Zum Sperren: »Allow« → »Disallow«.

User-agent: *
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: GPTBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

Sitemap: {ORIGIN}/sitemap.xml
"""


def llms_txt() -> str:
    lines = [f"# {APP['name']}", "",
             f"> {APP['name']} is a single-player football agent management game for iPhone and iPad "
             f"(iOS/iPadOS {APP['minimumOs']} or later). You play as a players' agent, not a coach: scout talents, "
             "negotiate agent contracts, wages, playing time and transfers, and grow your agency. "
             f"Free, no ads, playable offline, no account needed. Developer: {APP['developer']} ({APP['developerCountry']['en']}). "
             f"Current version {APP['currentVersion']}.", "",
             "## Official pages", ""]
    for p in sorted(PAGES, key=lambda p: p.get("pair") != "game"):       # Hauptseite zuerst
        if p["lang"] == "en" and p.get("teaser"):
            lines.append(f'- [{p["crumb"]}]({ORIGIN}{p["path"]}): {html.unescape(p["teaser"])}')
    lines += [f'- [{UI[l]["name"]}]({ORIGIN}{home_path(l)}): homepage' for l in LANGS if l != "en"]
    lines += [f"- [App Store]({store_canonical()}): Download", "",
              "## Facts", "",
              f"- Platforms: {', '.join(APP['devices'])}", f"- Price: free (optional one-time Pro Pack, no gameplay advantage)",
              f"- Languages: {lang_list('en')}",
              f"- World: {N['nations']} nations, {N['leagues']} leagues, {N['clubs']} clubs (fictional players, clubs named after cities)",
              f"- Released: {APP['releaseDate']}", ""]
    return "\n".join(lines)


# ------------------------------------------------------------------ Ausgabe
def outputs() -> dict[pathlib.Path, str]:
    files = {out_path(p): render(p) for p in PAGES}
    for alt_pfad, pid in REDIRECTS.items():
        files[ROOT / alt_pfad.strip("/") / "index.html"] = redirect_page(BY_ID[pid])
    files[ROOT / "sitemap.xml"] = sitemap()
    files[ROOT / "robots.txt"] = robots()
    files[ROOT / "llms.txt"] = llms_txt()
    if SITE.get("indexNowKey"):                       # Besitznachweis für IndexNow (_src/indexnow.py)
        files[ROOT / f'{SITE["indexNowKey"]}.txt'] = SITE["indexNowKey"]
    return files


def main() -> int:
    check = "--check" in sys.argv
    stale = [LASTMOD_FILE.relative_to(ROOT)] if lastmod_aktualisieren(schreiben=not check) else []
    files = outputs()
    for path, content in files.items():
        old = path.read_text("utf-8") if path.exists() else None
        if old != content:
            stale.append(path.relative_to(ROOT))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, "utf-8")
    if check:
        if stale:
            print("VERALTET – bitte python3 _src/build.py ausführen:", *stale, sep="\n  ")
            return 1
        print(f"OK – {len(files)} Dateien aktuell")
        return 0
    print(f"{len(files)} Dateien, {len(stale)} geändert:", *stale, sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
