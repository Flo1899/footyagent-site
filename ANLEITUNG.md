# FootyAgent-Website (footyagent.app) – Aufbau und Pflege

Spielregeln für alle, die hier arbeiten: [`UEBERGABE.md`](UEBERGABE.md). Analytics: [`docs/analytics.md`](docs/analytics.md).
KI-Sichtbarkeit messen: [`docs/geo-benchmark.md`](docs/geo-benchmark.md).

## Aufbau

Statisches HTML, erzeugt von einem kleinen Generator (nur Python-Standardbibliothek, kein npm, kein Framework).
Die **erzeugten** Dateien liegen im Repo und werden von GitHub Pages direkt ausgeliefert.

| Pfad | Inhalt |
|---|---|
| `_src/data/product.json` | **Einzige Quelle für Produktfakten** (Version, Zahlen, Preise, Sprachen, Store-Link, Analytics-Konfiguration) |
| `_src/texte/<sprache>.json` | **Texte je Sprache:** Kopf- und Fußzeile (`ui`), Startseite (`seiten.home`), Spielseite (`seiten.game`), bei den sechs weiteren Sprachen auch die FAQ |
| `_src/vorlagen/home.html`, `game.html` | Aufbau von Startseite und Spielseite – einmal für alle Sprachen |
| `_src/pages/<sprache>/*.html` | alle übrigen Seiten (nur en/de) mit Kopfblock (Titel, Beschreibung, Pfad …) |
| `_src/data/faq.json` | FAQ (en/de), erscheint auf `/faq/`, `/de/faq/`, in Auszügen auf den Startseiten und als FAQPage-JSON-LD |
| `_src/data/releases.json` | Versionshistorie für `/updates/` und `/de/updates/` |
| `_src/data/lastmod.json` | Änderungsdatum je Seite für die Sitemap – pflegt `build.py` selbst, nicht von Hand ändern |
| `_src/site-base.css`, `_src/site-extra.css` | Gestaltung (Grundlagen und Startseite / Bausteine der Unterseiten) – wird in jede Seite eingebettet |
| `_src/seite.js` | Menü schließen, Sprachangebot; wird eingebettet, misst nichts |
| `_src/qr.svg` | QR-Code zum App Store (nur am Rechner sichtbar). Passt er nicht mehr zum Store-Link, bricht `build.py` ab |
| `_src/build.py` | Generator: Seiten, `sitemap.xml`, `robots.txt`, `llms.txt`, IndexNow-Schlüsseldatei |
| `_src/tests/` | Prüfungen (siehe unten) |
| `_src/sync_appstore.py` | Fakten mit dem App Store abgleichen |
| `_src/indexnow.py` | geänderte Seiten an Bing & Co. melden |
| `_src/og/` | Vorlage + Skript für das Link-Vorschaubild |
| `assets/site.js` | Kanal-Erkennung, App-Store-Kampagnen, Ereignisse, PostHog-Laden, Sprachhinweis |
| `assets/` | Bilder (WebP), Icon, OG-Bild |
| `datenschutz/index.html` | **von Hand gepflegt** (nicht generiert) – Datenschutz-URL im App Store |
| `CNAME` | `footyagent.app` – nie ändern |
| `_config.yml` | sagt Jekyll (GitHub Pages), welche Dateien nicht veröffentlicht werden |
| `.github/workflows/` | Prüfung bei jedem Push, wöchentlicher App-Store-Abgleich |

Ordner mit `_` am Anfang veröffentlicht GitHub Pages nicht; `docs/`, `ANLEITUNG.md`, `UEBERGABE.md`
schließt `_config.yml` aus.

### Seiten

| URL | Quelle | Zweck |
|---|---|---|
| `/` · `/de/` | `texte/en.json` · `texte/de.json`, Vorlage `home.html` | Startseiten; `/` ist die **Support-URL im App Store** (`#support` nicht entfernen) |
| `/football-agent-game/` · `/de/fussball-berater-spiel/` | dieselben Textdateien, Vorlage `game.html` | Was für ein Spiel ist das, Unterschied zum Manager, Preis, Geräte |
| `/es/`, `/pt-br/`, `/fr/`, `/it/`, `/tr/`, `/pl/` und je eine Spielseite | `texte/<sprache>.json` | die sechs weiteren App-Sprachen: Startseite + Spielseite |
| `/offline-football-game/` · `/de/fussballmanager-offline/` | `en/offline-football-game.html` · `de/fussballmanager-offline.html` | was offline geht und was nicht |
| `/how-it-works/` · `/de/so-funktionierts/` | `en/how-it-works.html` · `de/so-funktionierts.html` | die erste Saison Schritt für Schritt |
| `/features/scouting/` … `/features/agency-management/` | `en/features-*.html` | vier Mechanik-Seiten (deutsch: Abschnitte auf `/de/so-funktionierts/`) |
| `/faq/` · `/de/faq/` | `en/faq.html` · `de/faq.html` (+ `faq.json`) | FAQ |
| `/updates/` · `/de/updates/` | `en/updates.html` · `de/updates.html` (+ `releases.json`) | Versionen |
| `/press/` | `en/press.html` | Pressemappe |
| `/about/` | `en/about.html` | Über das Spiel und den Entwickler |
| `/404.html` | `en/404.html` | Fehlerseite (noindex) |
| `/datenschutz/` | von Hand | **Datenschutz-URL im App Store** |
| `/football-agent-game-ios/` | `REDIRECTS` in `build.py` | aufgelöst (Dezember 2026), leitet auf `/football-agent-game/` weiter |

Sprachfassungen (hreflang) entstehen aus gleichem `pair:` im Kopfblock, bei Startseite und Spielseite automatisch.
Alte Links `/?lang=de` leiten auf `/de/` weiter (UTM bleibt erhalten).

## Ändern – immer so

```bash
cd footyagent-site
# 1. Quelle in _src/ bearbeiten (nie die erzeugten HTML-Dateien – die überschreibt der nächste Lauf)
python3 _src/build.py                 # 2. erzeugen
python3 _src/tests/test_site.py       # 3. SEO/Struktur prüfen
node _src/tests/test_channel.mjs      #    Analytics-Logik prüfen
python3 -m http.server 8899           # 4. ansehen: http://localhost:8899  (Debug: ?fa_debug=1)
```

Dann auf einem Branch committen, Pull Request öffnen, die GitHub-Prüfung abwarten (grüner Haken).
**Merge nach `main` = Veröffentlichung** (GitHub Pages, ~1 Minute).

### Kopfblock einer Seite

```
---
id: scouting-en            # eindeutig
lang: en
pair: how                  # optional: gleicher Wert = dieselbe Seite in anderer Sprache (hreflang)
path: /features/scouting/
type: feature              # home | intent | feature | faq | updates | press | about | error
weiter: game-en, how-en    # optional: ids für {{weiter}}, höchstens drei
teaser: …                  # ein Satz über diese Seite, erscheint auf den »Weiterlesen«-Karten anderer Seiten
schema: app                # optional: VideoGame/MobileApplication-JSON-LD (FAQPage/AboutPage folgen aus type)
parent: game-en            # optional: Brotkrumen-Elternseite
crumb: Scouting
title: …                   # ≤ 60 Zeichen
description: …             # ≤ 160 Zeichen
---
```

### Platzhalter und Bausteine (auch in Titel/Beschreibung)

| Schreibweise | Ergebnis |
|---|---|
| `{{n.nations}}`, `{{n.clubs}}`, `{{app.minimumOs}}`, `{{site.supportEmail}}` | Wert aus `product.json` (unbekannter Pfad = Abbruch, kein stiller Fehler) |
| `{{version}}`, `{{versionDate}}`, `{{releaseDate}}`, `{{langlist}}`, `{{langcount}}`, `{{releasecount}}` | abgeleitete Werte |
| `{{cta:hero}}` | Download-Knopf mit Hinweiszeile; Wort nach `:` = `cta_position` |
| `{{schnitt:datei.webp\|24-636x717-1165\|Alt-Text}}` | Ausschnitt eines Bildschirmfotos: links-rechts x oben-unten in Bildpunkten des 660 × 1434 großen Bildes |
| `{{geraet:datei.webp\|Alt-Text}}` | ganzes Bildschirmfoto im Handyrahmen (nur im ersten Bildschirm, lädt sofort) |
| `{{bild:datei.webp\|880\|655\|Alt-Text}}` | freistehendes Bild mit Breite und Höhe |
| `{{steckbrief}}`, `{{vergleich}}`, `{{releases}}`, `{{qr}}` | Faktentabelle, Tabelle Manager/Berater, Versionsliste, QR-Code |
| `{{faq}}` / `{{faq:free,offline}}` | alle Fragen / nur diese (ids aus `faq.json`) |
| `{{weiter}}` | »Weiterlesen«-Karten zu den Seiten aus `weiter:` |
| `{{s.abschnitt.feld}}` | nur in `vorlagen/`: Text aus `texte/<sprache>.json` |
| `{{storeurl}}` / `{{storecanonical}}` | Store-Link mit Kampagne (nur für Knöpfe) / neutral (für Texte zum Kopieren) |

**Neue Seite (en/de):** Datei in `pages/` anlegen, von mindestens einer passenden Seite aus verlinken (`weiter:`, Fußzeile
in `texte/<sprache>.json`), bauen, prüfen.

**Text der Startseite ändern:** `texte/en.json` und `texte/de.json` gemeinsam, danach die sechs anderen Sprachen nachziehen
(am besten von jemandem gegenlesen lassen, der die Sprache spricht). Eine neue Sprache erscheint, sobald es ihre
Textdatei gibt und sie in `product.json` unter `languages` steht.

**Seite auflösen:** Datei löschen und die alte Adresse in `REDIRECTS` (`build.py`) auf die Nachfolgeseite zeigen lassen.

## Fakten ändern

Nur in `_src/data/product.json`. **Nur Fakten, die die herunterladbare Store-Version wirklich hat** –
keine angekündigten Funktionen, keine Bewertungen, keine Download-Zahlen.

### Nach jedem App-Release

```bash
python3 _src/sync_appstore.py            # zeigt, was sich im Store geändert hat
python3 _src/sync_appstore.py --write    # Version, Datum, Größe, Mindest-iOS + neuer Eintrag für /updates/
python3 _src/build.py && python3 _src/tests/test_site.py
```

Die neuen »Was ist neu«-Texte auf `/updates/` kurz lesen, committen, mergen. Danach
`python3 _src/indexnow.py --send /updates/ /` (meldet die geänderten Seiten).
Vergisst man es, schlägt montags der GitHub-Workflow »App-Store-Abgleich« fehl (E-Mail von GitHub).

## Bilder

**Screenshots** (Simulator 1320×2868) → 660 breit, WebP, sprechender Name:

```bash
sips -Z 1434 quelle.png --out /tmp/klein.png
cwebp -q 80 /tmp/klein.png -o assets/footyagent-<inhalt>.webp      # z. B. footyagent-transfer-decision.webp
```

Immer 660 × 1434: Die Ausschnitte rechnen damit, und kleinere Bilder sind auf dem iPhone unscharf. Ersetzt man ein Bild
unter gleichem Namen, die Ausschnitte (`{{schnitt:…}}`) kurz ansehen. Der Alt-Text beschreibt **das tatsächliche Bild**
(was steht drauf?), nicht Werbung. Auf der Startseite keine Bilder mit Namen zeigen, die an echte Spieler erinnern.

**Link-Vorschaubilder** (`assets/footyagent-og.jpg`, deutsch `footyagent-og-de.jpg`, 1200×630) – Vorlage `_src/og/og.html`
anpassen, dann (für Deutsch `og.html?de` und den anderen Dateinamen):

```bash
python3 -m http.server 8765 &                                       # im Repo-Ordner
swift _src/og/render.swift http://127.0.0.1:8765/_src/og/og.html /tmp/og.png   # WebKit, 2400×1260
sips -s format jpeg -s formatOptions 84 --resampleWidth 1200 /tmp/og.png --out assets/footyagent-og.jpg
```

**Wappen-Bild** – die App hat eine Debug-Ansicht:

```bash
xcrun simctl launch <UDID> com.florianschlauf.FootballAgent -wappenWeb
xcrun simctl io <UDID> screenshot /tmp/w.png
sips -c 930 1250 --cropOffset 1050 35 /tmp/w.png --out /tmp/wc.png
cwebp -q 78 -resize 880 655 /tmp/wc.png -o assets/wappen-880.webp
```

## Prüfungen

| Befehl | prüft |
|---|---|
| `python3 _src/build.py --check` | erzeugte Dateien passen zu den Quellen (jemand hat HTML direkt bearbeitet?), ändert nichts |
| `python3 _src/tests/test_site.py` | Titel, Beschreibung, genau eine H1, Canonical, hreflang (gegenseitig + x-default), JSON-LD (gültig, keine Bewertungen, Preis/Version), interne Links + Anker, Bilder + Alt-Texte, App-Store-Knöpfe mit Kampagne, Sitemap ↔ Seiten, robots.txt (OAI-SearchBot), llms.txt, OG-Bild 1200×630 |
| `python3 _src/tests/test_site.py --live https://footyagent.app` | zusätzlich live: HTTP 200 für alle Seiten (als OAI-SearchBot), echte 404, Canonical, footyagent.de-Weiterleitung |
| `node _src/tests/test_channel.mjs` | `site.js`: 39 Kanal-Fälle, Kampagnen je Kanal, `app_store_click` genau einmal, Pflichtfelder, Erstkontakt über Folgeseiten (`fa_src`), Altlinks |
| `swift _src/tests/webkit_smoke.swift http://127.0.0.1:8765` | nur macOS: alle Seiten in der Safari-Engine + echte Reise ChatGPT → Unterseite → Knopf |

Alle außer `--live` laufen bei jedem Push automatisch (`.github/workflows/site-check.yml`).

## Hosting (steht)

Öffentliches Repo `Flo1899/footyagent-site`, GitHub Pages aus `main` (Root), Jekyll an.

**DNS (IONOS):** `footyagent.app` → A-Records `185.199.108–111.153`; `footyagent.de` → Weiterleitung auf
`https://footyagent.app` (IONOS-Weiterleitung antwortet immer mit 302 – ein 301 bietet IONOS dort nicht an;
für eine kaum verlinkte Zweitdomain unkritisch); `support@footyagent.de` → IONOS-Postfach.

**Suchmaschinen (eingerichtet 06.10.2026):** Google Search Console = Domain-Property `footyagent.app`, bestätigt
über den TXT-Eintrag `google-site-verification=…` im DNS von footyagent.app – **diesen Eintrag nie löschen**, sonst
geht der Zugang verloren. Sitemap dort eingereicht. Alle Seiten per IndexNow gemeldet (`_src/indexnow.py`).
Bing Webmaster Tools: per »Import aus Search Console« anlegen (Anmeldung macht Florian selbst).

⚠️ **Zertifikat-Falle:** Bleibt HTTPS nach dem Setzen der Domain hängen (`cert_state=none`): Domain lösen
(`CNAME` löschen **und** `gh api --method PUT repos/Flo1899/footyagent-site/pages -f cname=""`), ~80 s warten,
Domain neu setzen, dann `-F https_enforced=true`.

⚠️ **Pages-Build hängt in »queued«:** `gh run rerun` hilft nicht – stattdessen
`gh api -X POST repos/Flo1899/footyagent-site/pages/builds`.

**Nach dem Deploy prüfen** (CDN-Cache mit `cb` umgehen): die Build-Kennung live = lokal?

```bash
curl -s "https://footyagent.app/?cb=$RANDOM" | grep -o '"build":"[0-9a-f]*"'
grep -o '"build":"[0-9a-f]*"' index.html
```
