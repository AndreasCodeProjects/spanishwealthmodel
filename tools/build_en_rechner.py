"""Erzeugt die englischen Rechnerseiten aus den deutschen.

Quelle bleibt immer die deutsche Seite, zum Beispiel beckham-law-rechner/index.html.
Die Uebersetzungen stehen in i18n/<rechner>.en.txt, jeweils Deutsch und darunter
Englisch. Die Rechenlogik (script.js) ist fuer beide Sprachen dieselbe Datei.

Aufruf aus dem Repo-Ordner:
    python tools/build_en_rechner.py

Nach jeder Textaenderung auf einer deutschen Rechnerseite: Skript laufen lassen.
Es bricht ab, wenn ein deutscher Text aus der Uebersetzungsdatei nicht mehr auf
der Seite steht, und listet deutsche Reste auf, die noch keine Uebersetzung haben.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://spanishwealthmodel.com'

RECHNER = ['beckham-law-rechner', 'cashflow-rechner']

NAV_EN = """<a class="brand" href="/en/">Spanish <span>Wealth Model</span></a>
      <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="primary-navigation">
        <span class="nav-toggle-lines" aria-hidden="true"></span>
      </button>
      <nav class="site-nav" id="primary-navigation" aria-label="Main navigation">
        <a href="/en/#guides">Guides</a>
        <a href="/en/#tools">Calculators</a>
        <a href="/en/#about">About</a>
        <a href="/en/#contact">Contact</a>
        <a href="{de_url}" hreflang="de" lang="de" class="btn-nav">Deutsch</a>
      </nav>"""

FOOTER_EN = """<footer class="site-footer">
    <div class="footer-brand">© 2026 Spanish Wealth Model</div>
    <nav class="footer-links" aria-label="Legal links">
      <a href="/en/">Guides</a>
      <a href="/impressum.html" hreflang="de">Legal notice (German)</a>
      <a href="/datenschutz.html" hreflang="de">Privacy policy (German)</a>
      <a href="/rechtlicher-hinweis.html" hreflang="de">Disclaimer (German)</a>
      <a href="/en/#contact">Contact</a>
      <a href="#cookie-einstellungen" data-cookie-settings>Cookie settings</a>
    </nav>
    <div class="footer-copy">spanishwealthmodel.com</div>
  </footer>"""

# Woran deutsche Reste erkannt werden, die noch keine Uebersetzung haben.
DEUTSCH = re.compile(r"[äöüÄÖÜß]|\b(und|der|die|das|mit|ist|nicht|oder|für|vom|bei|Jahr|Wohnung|Rechner|Kaufpreis|Miete)\b")
# Spanische Fachbegriffe und der Buchtitel sind gewollt und kein Rest.
ERLAUBT = re.compile(r"Das Spanische Vermögensmodell|Comunitat Valenciana|Comunidad Valenciana|Valor construcción|Mínimo personal y familiar|Gastos de difícil justificación|prorrateando[^<]*|valor de construcción|Contingencias comunes|Desempleo|Formación|Euríbor|Llei|Gestoría|asesor|Agencia Tributaria|Ley IRPF|Reglamento|Registro|catastral|prorrateo")


def lade_paare(pfad):
    meta, paare, de = {}, [], None
    for nr, zeile in enumerate(open(pfad, encoding='utf-8').read().splitlines(), 1):
        if not zeile.strip() or zeile.startswith('#'):
            continue
        if zeile.startswith('@'):
            k, v = zeile[1:].split(':', 1)
            meta.setdefault(k.strip(), []).append(v.strip())
        elif zeile.startswith('de: '):
            if de is not None:
                sys.exit(f'{pfad}:{nr}: zwei de-Zeilen hintereinander')
            de = (nr, zeile[4:])
        elif zeile.startswith('en: '):
            if de is None:
                sys.exit(f'{pfad}:{nr}: en-Zeile ohne de-Zeile davor')
            paare.append((de[0], de[1], zeile[4:]))
            de = None
        else:
            sys.exit(f'{pfad}:{nr}: Zeile muss mit de:, en:, @ oder # beginnen')
    if de is not None:
        sys.exit(f'{pfad}:{de[0]}: de-Zeile ohne en-Zeile')
    return {k: v[0] if len(v) == 1 else v for k, v in meta.items()}, paare


def muster(text):
    """Deutscher Text als Muster: Leerraum und Zeilenumbrueche sind egal."""
    teile = [re.escape(t) for t in text.split()]
    return r'\s+'.join(teile)


def uebersetze(html, paare, pfad):
    # Laengere Texte zuerst, damit kurze nicht in langen hineintreffen.
    # Steht derselbe deutsche Text mehrfach in der Datei, ersetzt jedes Paar genau
    # eine Stelle, in der Reihenfolge der Seite.
    mehrfach = {de for _, de, _ in paare if sum(1 for _, d, _ in paare if d == de) > 1}
    for nr, de, en in sorted(paare, key=lambda p: -len(p[1])):
        # Nur ganze Textknoten, ganze Attributwerte oder ganze Inhalte zwischen zwei Tags.
        rx = re.compile(r'([>"]\s*)' + muster(de) + r'(\s*[<"])')
        html, n = rx.subn(lambda m: m.group(1) + en + m.group(2), html,
                          count=1 if de in mehrfach else 0)
        if n == 0:
            sys.exit(f'{pfad}:{nr}: deutscher Text steht nicht (mehr) auf der Seite:\n  {de}')
    return html


def json_ld(meta, de_url, en_url):
    features = meta.get('feature', [])
    if isinstance(features, str):
        features = [features]
    daten = {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebApplication',
                '@id': f'{SITE}{en_url}#app',
                'name': meta['name'],
                'url': f'{SITE}{en_url}',
                'applicationCategory': 'FinanceApplication',
                'operatingSystem': 'Browser',
                'browserRequirements': 'Requires JavaScript',
                'inLanguage': 'en',
                'isAccessibleForFree': True,
                'description': meta['description'],
                'featureList': features,
                'author': {'@id': f'{SITE}/#author'},
                'isPartOf': {'@id': f'{SITE}/#website'},
                'translationOfWork': {'@id': f'{SITE}{de_url}#app'},
            },
            {
                '@type': 'BreadcrumbList',
                '@id': f'{SITE}{en_url}#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{SITE}/en/'},
                    {'@type': 'ListItem', 'position': 2, 'name': meta['name'], 'item': f'{SITE}{en_url}'},
                ],
            },
        ],
    }
    return json.dumps(daten, ensure_ascii=False, indent=2)


def ersetze_einmal(html, alt, neu, was):
    if html.count(alt) != 1:
        sys.exit(f'{was}: erwartet genau einmal, gefunden {html.count(alt)}x: {alt[:60]}')
    return html.replace(alt, neu)


def baue(name):
    de_pfad = os.path.join(ROOT, name, 'index.html')
    i18n = os.path.join(ROOT, 'i18n', f'{name}.en.txt')
    meta, paare = lade_paare(i18n)
    de_url = f'/{name}/'
    en_url = meta['slug']

    roh = open(de_pfad, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in roh else '\n'
    html = roh.replace('\r\n', '\n')

    # Kopf: Sprache, Titel, Beschreibung, Adressen, strukturierte Daten
    html = ersetze_einmal(html, '<html lang="de">', '<html lang="en">', 'lang')
    html = re.sub(r'<title>.*?</title>', f'<title>{meta["title"]}</title>', html, count=1)
    for attr, wert in [('name="description"', meta['description']),
                       ('property="og:title"', meta['title']),
                       ('property="og:description"', meta['description']),
                       ('name="twitter:title"', meta['title']),
                       ('name="twitter:description"', meta['description']),
                       ('property="og:locale"', 'en_GB'),
                       ('property="og:site_name"', 'Spanish Wealth Model'),
                       ('property="og:url"', f'{SITE}{en_url}'),
                       ('property="og:image:alt"', 'Spanish Wealth Model')]:
        html = re.sub(r'(<meta ' + re.escape(attr) + r' content=")[^"]*(")',
                      lambda m: m.group(1) + wert + m.group(2), html)
    html = re.sub(r'<link rel="canonical" href="[^"]*">\n(?:\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n)*',
                  f'<link rel="canonical" href="{SITE}{en_url}">\n'
                  f'  <link rel="alternate" hreflang="de" href="{SITE}{de_url}">\n'
                  f'  <link rel="alternate" hreflang="en" href="{SITE}{en_url}">\n', html, count=1)
    html = re.sub(r'(<script type="application/ld\+json">\n).*?(\n\s*</script>)',
                  lambda m: m.group(1) + json_ld(meta, de_url, en_url) + m.group(2),
                  html, count=1, flags=re.S)

    # Navigation und Fusszeile
    html = re.sub(r'<a class="brand".*?</nav>', NAV_EN.format(de_url=de_url), html, count=1, flags=re.S)
    html = re.sub(r'<footer class="site-footer">.*?</footer>', FOOTER_EN, html, count=1, flags=re.S)

    # Texte
    html = uebersetze(html, paare, i18n)

    # Dateien des deutschen Rechners mitbenutzen, uebrige relative Links absolut machen
    html = re.sub(r'(href|src)="(style\.css|script\.js)', rf'\1="/{name}/\2', html)
    html = html.replace('src="../site-consent.js?v=20261102"', 'src="/site-consent.js?v=20261211"')
    html = re.sub(r'(href|src)="\.\./', r'\1="/', html)

    # Reste melden
    ohne_code = re.sub(r'<(script|style)\b.*?</\1>', '', html, flags=re.S)
    reste = []
    for m in re.finditer(r'>([^<>]+)<|(?:content|aria-label|title|alt)="([^"]+)"', ohne_code):
        text = ' '.join((m.group(1) or m.group(2) or '').split())
        if text and DEUTSCH.search(ERLAUBT.sub('', text)):
            reste.append(text)

    ziel = os.path.join(ROOT, en_url.strip('/').replace('/', os.sep), 'index.html')
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    open(ziel, 'w', encoding='utf-8', newline='').write(html.replace('\n', nl))
    print(f'{name} -> {en_url}  ({len(paare)} Texte)')
    for r in reste:
        print(f'  noch Deutsch? {r[:110]}')
    return not reste


if __name__ == '__main__':
    ok = all([baue(n) for n in RECHNER])
    sys.exit(0 if ok else 1)
