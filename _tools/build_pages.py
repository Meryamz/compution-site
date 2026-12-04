#!/usr/bin/env python3
"""Builds the static inner pages of compution.co.uk.

Run from anywhere:  python3 _tools/build_pages.py
It writes product pages, service pages and 404.html, refreshes the shared
footer on the homepage, and regenerates sitemap.xml. Edit the PAGES data
below and re-run; the HTML it writes is plain and can also be hand-edited.

(Folders starting with "_" are not published by GitHub Pages.)
"""
import json, os, re, datetime, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://compution.co.uk'
TODAY = datetime.date.today().isoformat()
ORG_ID = SITE + '/#org'

APPLE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.05 20.28c-.98.95-2.05.8-3.08.35-1.09-.46-2.09-.48-3.24 0-1.44.62-2.2.44-3.06-.35C2.79 14.25 3.51 5.44 9.05 5.16c1.35.07 2.29.74 3.08.8 1.18-.24 2.31-.93 3.57-.84 1.51.12 2.65.72 3.4 1.8-3.12 1.87-2.38 5.98.48 7.13-.57 1.5-1.31 2.99-2.54 4.24l.01-.01zM12.03 5.1c-.15-2.23 1.66-4.07 3.74-4.25.29 2.58-2.34 4.5-3.74 4.25z"/></svg>'
PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.018 13.298l-3.919 2.218-3.515-3.493 3.543-3.521 3.891 2.202a1.49 1.49 0 0 1 0 2.594zM1.337.924a1.486 1.486 0 0 0-.155.667v20.82c0 .253.056.485.155.667l11.02-10.937L1.337.924zm12.207 10.125l3.258-3.238L3.45.514a1.503 1.503 0 0 0-.155-.089l10.25 10.624zm0 1.902L3.297 23.575c.052-.026.104-.056.154-.084l13.353-7.298-3.26-3.242z"/></svg>'
ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
OUT_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17L17 7M8 7h9v9"/></svg>'
MARK = ('<svg class="brand-mark" viewBox="0 0 64 64" fill="none" aria-hidden="true"><defs><linearGradient id="bmG" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#34d399"/><stop offset=".52" stop-color="#3b82f6"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs>'
        '<path d="M47 13.5H26L13.5 26v12L26 50.5h21" stroke="url(#bmG)" stroke-width="9" stroke-linejoin="miter"/>'
        '<circle cx="47" cy="13.5" r="4.5" fill="#34d399"/><circle cx="47" cy="50.5" r="4.5" fill="#8b5cf6"/></svg>')

STORE = {
    'replate': {'ios': 'https://apps.apple.com/gb/app/replate/id6813649865', 'android': 'https://play.google.com/store/apps/details?id=uk.co.compution.replate'},
    'umpteen': {'ios': 'https://apps.apple.com/gb/app/umpteen-fun-games/id6806872151', 'android': 'https://play.google.com/store/apps/details?id=com.compution.pocketgames.pocket_games'},
    'storytime': {'ios': 'https://apps.apple.com/gb/app/storytime-quran-stories/id6793950097', 'android': 'https://play.google.com/store/apps/details?id=uk.co.compution.storytime'},
}

e = html.escape


def stores(key, cursor='Open'):
    s = STORE[key]
    return ('<div class="stores">'
            f'<a class="store" data-store="ios" href="{s["ios"]}" target="_blank" rel="noopener" data-magnet data-cursor="{cursor}">{APPLE}<span><small>Download on the</small><b>App Store</b></span></a>'
            f'<a class="store" data-store="android" href="{s["android"]}" target="_blank" rel="noopener" data-magnet data-cursor="{cursor}">{PLAY}<span><small>Get it on</small><b>Google Play</b></span></a>'
            '</div>')


def faq_html(items):
    out = ['<div class="faq">']
    for q, a in items:
        out.append(f'<details><summary>{e(q)}</summary><div class="ans"><p>{a}</p></div></details>')
    out.append('</div>')
    return ''.join(out)


def strip_tags(s):
    return re.sub(r'<[^>]+>', '', s)


def faq_ld(items):
    return {'@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in items]}


def crumbs_ld(trail):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(trail)]}


def crumbs_html(trail):
    li = []
    for i, (n, u) in enumerate(trail):
        li.append(f'<li><a href="{u}">{e(n)}</a></li>' if i < len(trail) - 1 else f'<li aria-current="page">{e(n)}</li>')
    return '<nav aria-label="Breadcrumb"><ol class="crumbs">' + ''.join(li) + '</ol></nav>'


ORG_REF = {'@id': ORG_ID}


def head(p):
    url = SITE + p['path']
    og = SITE + p['og']
    extra = p.get('head_extra', '')
    ld = {'@context': 'https://schema.org', '@graph': p['ld']}
    robots = 'noindex, follow' if p.get('noindex') else 'index, follow, max-image-preview:large'
    canon = '' if p.get('noindex') else f'<link rel="canonical" href="{url}">\n'
    return f'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{e(p["title"])}</title>
<meta name="description" content="{e(p["desc"])}">
<meta name="robots" content="{robots}">
{canon}<meta name="theme-color" content="#07080c">
<meta name="color-scheme" content="dark">
<meta property="og:type" content="{p.get("og_type", "website")}">
<meta property="og:site_name" content="Compution">
<meta property="og:locale" content="en_GB">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(p.get("og_title", p["title"]))}">
<meta property="og:description" content="{e(p["desc"])}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(p.get("og_alt", p["title"]))}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(p.get("og_title", p["title"]))}">
<meta name="twitter:description" content="{e(p["desc"])}">
<meta name="twitter:image" content="{og}">
{extra}<link rel="icon" href="/assets/logo/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/logo/icon-512.png" type="image/png" sizes="512x512">
<link rel="apple-touch-icon" href="/assets/logo/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:ital,wght@0,400..800;1,400..800&family=Inter:opsz,wght@14..32,300..700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/page.css">
<script>document.documentElement.classList.add('js');</script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="pg" style="--acc:{p.get("acc", "#34d399")}{';--acc2:' + p['acc2'] if p.get('acc2') else ''}">
<a class="skip" href="#main">Skip to content</a>
'''


NAV = f'''<header class="nav is-solid" id="nav">
    <div class="nav-inner">
        <a href="/" class="brand" aria-label="Compution home">{MARK}<span>compution<i>.</i></span></a>
        <nav class="nav-menu" aria-label="Main">
            <a class="nav-link" href="/#products"><span>Products</span></a>
            <a class="nav-link" href="/#services"><span>Services</span></a>
            <a class="nav-link" href="/#clients"><span>Clients</span></a>
            <a class="nav-link" href="/about/"><span>About</span></a>
            <a class="nav-link" href="/#faq"><span>FAQ</span></a>
        </nav>
        <div class="nav-right">
            <a href="/#contact" class="btn btn-light btn-sm"><span class="btn-roll">Start a project</span></a>
            <button class="burger" id="burger" aria-label="Open menu" aria-expanded="false" aria-controls="drawer"><i></i><i></i></button>
        </div>
    </div>
</header>
<div class="drawer" id="drawer" inert>
    <nav class="drawer-links" aria-label="Mobile">
        <a href="/#products"><sup>01</sup>Products</a>
        <a href="/#services"><sup>02</sup>Services</a>
        <a href="/#clients"><sup>03</sup>Clients</a>
        <a href="/about/"><sup>04</sup>About</a>
        <a href="/#faq"><sup>05</sup>FAQ</a>
        <a href="/#contact"><sup>06</sup>Contact</a>
    </nav>
    <div class="drawer-foot"><a href="mailto:hello@compution.co.uk">hello@compution.co.uk</a><span>United Kingdom</span></div>
</div>
'''

FOOTER = f'''<footer class="footer">
    <div class="shell">
        <div class="footer-grid">
            <div class="f-about">
                <a href="/" class="brand">{MARK.replace('<defs><linearGradient id="bmG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34d399"/><stop offset=".52" stop-color="#3b82f6"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs>', '')}<span>compution<i>.</i></span></a>
                <p>A UK software studio building mobile apps, games and websites — for our clients, and for ourselves.</p>
                <a class="f-mail" href="mailto:hello@compution.co.uk">hello@compution.co.uk</a>
            </div>
            <div class="f-col">
                <h5>Products</h5>
                <a href="/replate/">REPLATE</a>
                <a href="/umpteen/">Umpteen</a>
                <a href="/battled/">Battled</a>
                <a href="/storytime/">Storytime</a>
            </div>
            <div class="f-col">
                <h5>Studio</h5>
                <a href="/about/">About us</a>
                <a href="/services/app-development/">App development</a>
                <a href="/services/game-development/">Game development</a>
                <a href="/services/web-development/">Web development</a>
                <a href="/#contact">Start a project</a>
            </div>
            <div class="f-col">
                <h5>Support &amp; privacy</h5>
                <a href="/replate/support/">REPLATE support</a>
                <a href="/replate/privacy/">REPLATE privacy</a>
                <a href="/minigames/support/">Umpteen support</a>
                <a href="/minigames/privacy/">Umpteen privacy</a>
                <a href="/storytime/support/">Storytime support</a>
                <a href="/storytime/privacy/">Storytime privacy</a>
                <a href="/apexrevise/support/">Apex Revise support</a>
                <a href="/apexrevise/privacy/">Apex Revise privacy</a>
            </div>
        </div>
        <div class="f-bottom">
            <span>© <span id="year">2026</span> Compution Ltd · Registered in England &amp; Wales</span>
            <span>Designed &amp; built in the UK</span>
        </div>
    </div>
</footer>'''

TAIL = '\n<script src="/assets/site.js" defer></script>\n</body>\n</html>\n'


def final_cta(heading, body):
    return (f'<div class="shell"><aside class="pg-final"><div><h2>{heading}</h2><p>{body}</p></div>'
            f'<a href="/#contact" class="btn btn-grad btn-lg" data-magnet><span class="btn-roll">Start a project</span>{ARROW}</a></aside></div>')


def page(p, body):
    return head(p) + NAV + '<main id="main">\n' + body + '\n</main>\n' + FOOTER + TAIL.replace('</body>', p.get('script', '') + '</body>')


def write(path, content):
    full = os.path.join(ROOT, path.strip('/'), 'index.html') if not path.endswith('.html') else os.path.join(ROOT, path.strip('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w') as f:
        f.write(content)
    print('wrote', os.path.relpath(full, ROOT))


def app_ld(name, path, desc, category, key, icon, shots, extra=None):
    d = {'@type': 'MobileApplication', '@id': SITE + path + '#app', 'name': name, 'url': SITE + path, 'description': desc,
         'applicationCategory': category, 'operatingSystem': 'iOS, Android', 'image': SITE + icon,
         'screenshot': [SITE + s for s in shots], 'publisher': ORG_REF, 'author': ORG_REF,
         'installUrl': [STORE[key]['ios'], STORE[key]['android']], 'sameAs': [STORE[key]['ios'], STORE[key]['android']],
         'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'GBP'}}
    if extra:
        d.update(extra)
    return d


def webpage_ld(p, main_id=None):
    d = {'@type': 'WebPage', '@id': SITE + p['path'] + '#page', 'url': SITE + p['path'], 'name': p['title'],
         'description': p['desc'], 'isPartOf': {'@id': SITE + '/#website'}, 'inLanguage': 'en-GB',
         'primaryImageOfPage': SITE + p['og'], 'dateModified': TODAY}
    if main_id:
        d['mainEntity'] = {'@id': main_id}
    return d


# =====================================================================
# REPLATE
# =====================================================================
def build_replate():
    trail = [('Home', '/'), ('Products', '/#products'), ('REPLATE', '/replate/')]
    faq = [
        ('Is REPLATE free?', 'Yes. Planning, logging, rest timer, streaks, progress and backups are free, forever. REPLATE Pro is an optional one-time purchase that adds deeper charts and tools — and nothing you log is ever locked behind it.'),
        ('Is REPLATE Pro a subscription?', 'No. REPLATE Pro is one purchase, yours for good. There is no subscription and nothing renews.'),
        ('Do I need an account?', 'No. There is no sign-up and no login. Your training lives in one file on your phone and never leaves it.'),
        ('Does REPLATE work offline?', 'Yes. REPLATE does not need a network connection to plan or log a workout. The only connection it makes is to confirm REPLATE Pro purchases, and that never includes your workouts.'),
        ('Can I use kilograms or pounds?', 'Both. Choose kilograms or pounds in settings, along with light, dark or system appearance.'),
        ('Can I back up or export my workouts?', 'Backup and restore as a file is free. REPLATE Pro adds CSV and PDF export of your log.'),
        ('Does the rest timer keep running if I leave the app?', 'Yes. The rest timer counts against the wall clock, so it stays correct if you background the app, take a call or lock your phone, and a notification tells you when rest is over.'),
    ]
    p = dict(path='/replate/', og='/assets/og/replate.jpg', acc='#4f7bff',
             title='REPLATE — Workout Planner & Gym Log App (No Account, No Ads)',
             og_title='REPLATE — the workout planner and gym log that leaves you alone',
             desc='REPLATE is a free workout planner and gym log for iPhone and Android. No account, no ads, no tracking. Plan your week, log sets in one press, track progress.',
             head_extra='<meta name="apple-itunes-app" content="app-id=6813649865">\n')
    shots = ['/assets/products/replate-4.webp', '/assets/products/replate-5.webp', '/assets/products/replate-1.webp', '/assets/products/replate-2.webp', '/assets/products/replate-3.webp']
    app = app_ld('REPLATE', '/replate/', p['desc'], 'HealthApplication', 'replate', '/assets/products/replate-icon.png', shots,
                 {'applicationSubCategory': 'Fitness', 'featureList': ['Weekly workout planner', 'One-press set logging', 'Wall-clock rest timer', 'Day streaks', 'Volume, records and bodyweight progress', 'Backup and restore', 'No account, no ads, no tracking']})
    p['ld'] = [webpage_ld(p, app['@id']), app, crumbs_ld(trail), faq_ld(faq)]
    shot_alts = ['Home: the week on one card with today\'s workout', 'Session: logging sets of barbell bench press', 'Progress: volume, bodyweight and muscle balance', 'Building a workout from the exercise library', 'REPLATE Pro: one purchase, no subscription']
    shots_html = ''.join(f'<figure><img src="{s}" alt="REPLATE — {e(a)}" width="600" height="1298" loading="lazy"><figcaption>{e(a)}</figcaption></figure>' for s, a in zip(shots, shot_alts))
    cta = final_cta('Designed and built by Compution.', 'REPLATE is one of our own products. Want an app made with the same care? We build iOS and Android apps for brands and founders across the UK.')
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid">
        <div>
            {crumbs_html(trail)}
            <div class="pg-kicker"><img src="/assets/products/replate-icon.png" alt="REPLATE app icon" width="60" height="60"><span class="p-live"><i></i>Free on iPhone &amp; Android</span></div>
            <h1>The workout planner &amp; gym log that <em class="serif">leaves you alone.</em></h1>
            <p class="pg-lede">REPLATE plans your training week and logs every set in a single press. No accounts, no ads, no tracking — your training lives in one file on your phone, and an update can never eat a workout you already did.</p>
            {stores("replate")}
            <p class="pg-links"><a href="/replate/support/">Support</a> · <a href="/replate/privacy/">Privacy policy</a> · <a href="/replate/terms/">Terms</a></p>
        </div>
        <div class="pg-media phones">
            <img src="{shots[0]}" alt="REPLATE home screen showing the training week and today's Pull workout" width="600" height="1298" fetchpriority="high">
            <img src="{shots[1]}" alt="REPLATE logging a set of barbell bench press with weight and reps" width="600" height="1298">
        </div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="feat-h">
    <span class="eyebrow">Features</span>
    <h2 class="h2" id="feat-h">Everything you need on the <em class="serif">gym floor.</em></h2>
    <div class="feat-grid">
        <article class="feat"><h3>Plan the week</h3><p>Your week, Monday to Sunday, on one card. Build workouts from a library of exercises or add your own, assign them to days, and today is always one press from training.</p></article>
        <article class="feat"><h3>Log in one press</h3><p>One press per set, always under your thumb — even while the rest timer runs. Warm-up sets, rep ranges, RPE and notes when you want them, out of the way when you don't.</p></article>
        <article class="feat"><h3>Targets vs. reality</h3><p>Every set records what you were asked for beside what you actually did, so falling short of a target is kept, not overwritten.</p></article>
        <article class="feat"><h3>Rest that survives anything</h3><p>The rest timer counts against the wall clock. Background the app, take a call, lock the phone — it's still right, and a notification tells you when rest is over.</p></article>
        <article class="feat"><h3>Keep the streak</h3><p>A day-streak flame that burns harder the longer you hold it: new tiers every five days, a new colour every month.</p></article>
        <article class="feat"><h3>See your progress</h3><p>Volume for the last four weeks, your records for every exercise, and a bodyweight log showing your latest reading and how it has moved.</p></article>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="shots-h">
    <span class="eyebrow">Screenshots</span>
    <h2 class="h2" id="shots-h">Calm, fast and <em class="serif">drawn from code.</em></h2>
    <p class="lead">Every glyph, chart and flame in REPLATE is drawn from code — no stock assets, no icon packs, no ads.</p>
    <div class="shots">{shots_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="pro-h">
    <div class="pg-grid">
        <div>
            <span class="eyebrow">REPLATE Pro</span>
            <h2 class="h2" id="pro-h">One purchase. <em class="serif">Yours for good.</em></h2>
            <p class="lead">No subscription. Pro adds the deeper tools — and nothing you log is ever locked behind it.</p>
        </div>
        <ul class="ticks">
            <li>Every week you've trained: 12 weeks, 6 months or all of it</li>
            <li>Muscle balance over 28 days</li>
            <li>Rep targets: aimed for vs. achieved</li>
            <li>Bodyweight trend line</li>
            <li>Exercise charts with estimated one-rep max</li>
            <li>Plate calculator inside a workout</li>
            <li>Warm-up ramp to your working weight</li>
            <li>CSV and PDF export</li>
            <li>Training-day reminders</li>
            <li>Voices that talk to you as you train</li>
        </ul>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">REPLATE questions, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
    <div style="margin-top:40px">{stores("replate")}</div>
</section>
{cta}
'''
    write('/replate/', page(p, body))


# =====================================================================
# BATTLED
# =====================================================================
def build_battled():
    trail = [('Home', '/'), ('Products', '/#products'), ('Battled', '/battled/')]
    faq = [
        ('Is Battled free to play?', 'Yes. Battled is free to play in your browser at <a href="https://battled.io">battled.io</a>, with no purchase needed.'),
        ('Do I need to download anything?', 'No. Battled runs in your web browser — open battled.io and press Play. There is nothing to install.'),
        ('Do I need an account?', 'No. You play as a guest, straight away.'),
        ('What game modes does Battled have?', 'Three: Free-for-all, Team Deathmatch and Conquest, where two teams fight over capture points to drain each other\'s tickets. Every mode plays on Kestrel Basin, Ember Yard, Frostline or Sunken Grove.'),
        ('How many players are in a match?', 'Up to ten players per match, with optional bots to fill the lobby.'),
        ('Can I play with friends?', 'Yes. Create a private room and share its invite link or code, or use Quick Play and the lobby browser to join a public match.'),
        ('Can I play Battled on my phone?', 'Yes. Battled works in desktop and mobile browsers, with on-screen touch controls on phones and tablets.'),
        ('What age is Battled for?', 'Battled has stylised shooting and combat, and is for players aged 16 and over.'),
    ]
    p = dict(path='/battled/', og='/assets/og/battled.jpg', acc='#f5b301', acc2='#ef4444',
             title='Battled — Free Multiplayer Browser Shooter | battled.io',
             og_title='Battled — free multiplayer arena combat in your browser',
             desc='Battled is a free multiplayer shooter in your browser: free-for-all, team deathmatch and conquest for up to ten players. No download, no account.')
    shots = [('gameplay', 'A firefight on the hills of Kestrel Basin'), ('drop', 'Every match starts with a parachute drop'),
             ('airstrike', 'Call in an airstrike over Ember Yard'), ('rockets', 'Fighting through the Ember Yard quarry'),
             ('zipline', 'Ziplines and river ferries on Sunken Grove'), ('cablecar', 'Ride the cable car across Frostline'),
             ('operator', 'Pick your operator and loadout')]
    game = {'@type': 'VideoGame', '@id': SITE + '/battled/#game', 'name': 'Battled', 'url': 'https://battled.io',
            'description': p['desc'], 'gamePlatform': ['Web browser', 'Desktop', 'Mobile'], 'applicationCategory': 'Game',
            'operatingSystem': 'Any (web browser)', 'genre': ['Shooter', 'Arena', 'Multiplayer'],
            'playMode': ['MultiPlayer'], 'numberOfPlayers': {'@type': 'QuantitativeValue', 'minValue': 1, 'maxValue': 10},
            'contentRating': '16+', 'image': SITE + '/assets/products/battled-key.webp',
            'screenshot': [SITE + f'/assets/products/battled-{n}.webp' for n, _ in shots],
            'trailer': {'@type': 'VideoObject', 'name': 'Battled gameplay trailer', 'description': 'Gameplay from Battled across Kestrel Basin, Ember Yard, Sunken Grove and Frostline.',
                        'thumbnailUrl': SITE + '/assets/products/battled-drop.webp', 'contentUrl': SITE + '/assets/products/battled-trailer.mp4',
                        'uploadDate': '2026-11-30', 'duration': 'PT29S'},
            'publisher': ORG_REF, 'author': ORG_REF, 'sameAs': ['https://battled.io'],
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'GBP', 'url': 'https://battled.io'}}
    p['ld'] = [webpage_ld(p, game['@id']), game, crumbs_ld(trail), faq_ld(faq)]
    cta = final_cta('Want a multiplayer game built?', 'Battled is our own real-time multiplayer game, built with TypeScript, Three.js and an authoritative game server. We build games for the browser and for mobile.')
    shots_html = ''.join(f'<figure><img src="/assets/products/battled-{n}.webp" alt="Battled — {e(c)}" width="1600" height="900" loading="lazy"><figcaption>{e(c)}</figcaption></figure>' for n, c in shots)
    maps = [('valley', 'Kestrel Basin', 'Open hills, riverside villages and a contested summit.'),
            ('ember-yard', 'Ember Yard', 'A dry terraced quarry, with haul ramps linking the pit and the high rim.'),
            ('frostline', 'Frostline', 'Two alpine ridges over a deep pass and a meltwater crossing.'),
            ('sunken-grove', 'Sunken Grove', 'Five forest islands joined by bridges and a ferry over flooded ravines.')]
    maps_html = ''.join(f'<article class="mode"><img src="/assets/products/map-{i}.webp" alt="{n} map in Battled" width="960" height="540" loading="lazy"><div><h3>{n}</h3><p>{d}</p></div></article>' for i, n, d in maps)
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid">
        <div>
            {crumbs_html(trail)}
            <div class="pg-kicker"><img src="/assets/products/battled-icon.svg" alt="Battled icon" width="60" height="60"><span class="p-live"><i></i>Live at battled.io</span></div>
            <h1>Free multiplayer arena combat, <em class="serif">straight in your browser.</em></h1>
            <p class="pg-lede">Battled is a fast online shooter for up to ten players. Parachute in, pick your loadout and fight it out in free-for-all, team deathmatch or conquest across four hand-built maps — on desktop or phone, with no download and no account.</p>
            <div class="pg-cta-row"><a href="https://battled.io" class="btn btn-amber btn-lg" target="_blank" rel="noopener" data-magnet><span class="btn-roll">Play free at battled.io</span>{OUT_ARROW}</a></div>
        </div>
        <div class="pg-media wide"><img src="/assets/products/battled-key.webp" alt="Battled key art: three operators standing on a floating island of battle maps" width="1672" height="941" fetchpriority="high"></div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="trailer-h">
    <span class="eyebrow">Gameplay</span>
    <h2 class="h2" id="trailer-h">Drop in. <em class="serif">Take the fight.</em></h2>
    <div class="pg-video"><video src="/assets/products/battled-trailer.mp4" poster="/assets/products/battled-drop.webp" width="1280" height="720" muted loop playsinline preload="none" data-autoplay aria-label="Battled gameplay trailer"></video></div>
</section>

<section class="pg-sec shell" aria-labelledby="modes-h">
    <span class="eyebrow">Game modes</span>
    <h2 class="h2" id="modes-h">Three ways to play. <em class="serif">One more round.</em></h2>
    <div class="modes modes-3">
        <article class="mode"><img src="/assets/products/battled-gameplay.webp" alt="Free-for-all firefight on Kestrel Basin" width="1600" height="900" loading="lazy"><div><h3>Free-for-all</h3><p>Every player for themselves. Top the scoreboard before the clock runs out.</p></div></article>
        <article class="mode"><img src="/assets/products/battled-rockets.webp" alt="Team Deathmatch in the Ember Yard quarry" width="1600" height="900" loading="lazy"><div><h3>Team Deathmatch</h3><p>Two teams, one scoreboard. Stick together, trade fire and out-frag the other side.</p></div></article>
        <article class="mode"><img src="/assets/products/battled-cablecar.webp" alt="Conquest on Frostline" width="1600" height="900" loading="lazy"><div><h3>Conquest</h3><p>Two teams fight over capture points. Hold more of the map to drain the enemy's tickets to zero.</p></div></article>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="maps-h">
    <span class="eyebrow">Maps</span>
    <h2 class="h2" id="maps-h">Four maps, <em class="serif">every mode.</em></h2>
    <div class="modes">{maps_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="why-h">
    <span class="eyebrow">Why Battled</span>
    <h2 class="h2" id="why-h">Press play. <em class="serif">That's it.</em></h2>
    <div class="feat-grid">
        <article class="feat"><h3>No download, no account</h3><p>Battled runs in the browser you already have, and you play as a guest straight away — no sign-up, no email, no password.</p></article>
        <article class="feat"><h3>Up to ten players</h3><p>Quick Play into a public match, browse open lobbies, or create a private room and send friends the invite link. Add bots to keep every match busy.</p></article>
        <article class="feat"><h3>Build your loadout</h3><p>Eleven weapons, from SMGs and shotguns to marksman and sniper rifles, with attachments to tune each one in the gunsmith.</p></article>
        <article class="feat"><h3>Game-changing perks</h3><p>Call in airstrikes, mortar barrages and attack drones, deploy sentry turrets and mines, or go invisible.</p></article>
        <article class="feat"><h3>Maps that move</h3><p>Parachute into every match, then ride ziplines, cable cars and river boats to flank the other side.</p></article>
        <article class="feat"><h3>Desktop or phone</h3><p>Keyboard and mouse on desktop; on-screen touch controls on phones and tablets. A practice range lets you warm up first.</p></article>
    </div>
    <div class="shots land">{shots_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">Battled questions, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
    <div class="pg-cta-row" style="margin-top:40px"><a href="https://battled.io" class="btn btn-amber btn-lg" target="_blank" rel="noopener"><span class="btn-roll">Play free at battled.io</span>{OUT_ARROW}</a></div>
</section>
{cta}
'''
    write('/battled/', page(p, body))


# =====================================================================
# STORYTIME
# =====================================================================
def build_storytime():
    trail = [('Home', '/'), ('Products', '/#products'), ('Storytime', '/storytime/')]
    faq = [
        ('Is Storytime free?', 'Storytime is free to download on the App Store and Google Play.'),
        ('Who is Storytime for?', 'Storytime is made for children and families. Stories use simple language, narration and colourful illustrations, so it works for bedtime stories and for daily Islamic learning.'),
        ('Which stories are included?', 'Stories inspired by the Holy Quran, including stories of the Prophets — such as Prophet Nuh (Noah). More Quran stories and stories from Islamic history are added regularly.'),
        ('Does Storytime need an account?', 'No. There is no sign-up. See the <a href="/storytime/privacy/">Storytime privacy policy</a> for exactly how the app handles data.'),
        ('Which devices does Storytime work on?', 'iPhone, iPad and Android.'),
    ]
    p = dict(path='/storytime/', og='/assets/og/storytime.jpg', acc='#e9c46a', acc2='#3b4a9c',
             title='Storytime — Quran Stories for Kids, Narrated & Illustrated',
             og_title='Storytime — Quran stories for children, narrated and illustrated',
             desc='Storytime brings Quran stories and the stories of the Prophets to life for children, with narration and colourful illustrations. Free on iPhone, iPad and Android.',
             head_extra='<meta name="apple-itunes-app" content="app-id=6793950097">\n')
    shots = [f'/assets/products/storytime-{i}.webp' for i in range(1, 6)]
    app = app_ld('Storytime — Quran Stories', '/storytime/', p['desc'], 'EducationalApplication', 'storytime', '/assets/products/storytime-icon.png', shots,
                 {'audience': {'@type': 'PeopleAudience', 'audienceType': 'Children and families'}, 'inLanguage': 'en'})
    p['ld'] = [webpage_ld(p, app['@id']), app, crumbs_ld(trail), faq_ld(faq)]
    caps = ['Choose a story from the library', 'Long ago, Allah sent Prophet Nuh to guide people', 'Illustrated, narrated pages', 'Stories with lessons about faith and good character', 'Simple words for young readers']
    shots_html = ''.join(f'<figure><img src="{s}" alt="Storytime — {e(c)}" width="1400" height="647" loading="lazy"><figcaption>{e(c)}</figcaption></figure>' for s, c in zip(shots, caps))
    cta = final_cta('Made with care by Compution.', 'Storytime is one of our own apps. We design and build iOS and Android apps — including apps for children and education.')
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid">
        <div>
            {crumbs_html(trail)}
            <div class="pg-kicker"><img src="/assets/products/storytime-icon.png" alt="Storytime app icon" width="60" height="60"><span class="p-live"><i></i>Free on iPhone, iPad &amp; Android</span></div>
            <h1>Quran stories for children, <em class="serif">narrated and illustrated.</em></h1>
            <p class="pg-lede">Storytime brings the timeless stories of the Quran to life. Each story combines engaging narration, colourful illustrations and simple language to help children learn about the Prophets and the lessons in the Quran — perfect for bedtime.</p>
            {stores("storytime")}
            <p class="pg-links"><a href="/storytime/support/">Support</a> · <a href="/storytime/privacy/">Privacy policy</a></p>
        </div>
        <div class="pg-media wide"><img src="{shots[1]}" alt="Storytime illustration: a village in the desert as Prophet Nuh's story begins" width="1400" height="647" fetchpriority="high"></div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="feat-h">
    <span class="eyebrow">Features</span>
    <h2 class="h2" id="feat-h">A calm way to <em class="serif">share the stories.</em></h2>
    <div class="feat-grid">
        <article class="feat"><h3>Authentic stories</h3><p>Stories inspired by the Holy Quran, including the stories of the Prophets.</p></article>
        <article class="feat"><h3>Professional narration</h3><p>Every story is narrated, so children can listen along or read together with you.</p></article>
        <article class="feat"><h3>Beautiful illustrations</h3><p>Beautiful, colourful illustrations on every page.</p></article>
        <article class="feat"><h3>Distraction-free</h3><p>A simple, quiet reading experience made for bedtime — no clutter, no noise.</p></article>
        <article class="feat"><h3>Values through stories</h3><p>Learn about faith, good character and Islamic values through storytelling.</p></article>
        <article class="feat"><h3>New stories regularly</h3><p>More Quran stories and inspiring events from Islamic history are added over time.</p></article>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="shots-h">
    <span class="eyebrow">Screenshots</span>
    <h2 class="h2" id="shots-h">Every page, <em class="serif">illustrated.</em></h2>
    <div class="shots land">{shots_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">Storytime questions, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
    <div style="margin-top:40px">{stores("storytime")}</div>
</section>
{cta}
'''
    write('/storytime/', page(p, body))


# =====================================================================
# UMPTEEN
# =====================================================================
# Ads link to /umpteen/ (and /umpteen/install/), so the page keeps the
# utm_ → Play install-referrer pass-through, and on a phone shows only
# the matching store.
UMPTEEN_SCRIPT = '''<script>
(function () {
    var utm = location.search.slice(1).split('&').filter(function (p) { return /^utm_/.test(p); }).join('&');
    var ua = navigator.userAgent || '';
    // iPadOS reports itself as a Mac; a touch screen gives it away.
    var ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    var android = /Android/i.test(ua);
    document.querySelectorAll('.store[data-store]').forEach(function (a) {
        if (utm && a.dataset.store === 'android') a.href += '&referrer=' + encodeURIComponent(utm);
        if ((ios && a.dataset.store === 'android') || (android && a.dataset.store === 'ios')) a.hidden = true;
    });
})();
</script>
'''


def build_umpteen():
    trail = [('Home', '/'), ('Products', '/#products'), ('Umpteen', '/umpteen/')]
    faq = [
        ('Is Umpteen free?', 'Yes. Umpteen is free to download and play on the App Store and Google Play.'),
        ('Do I need Wi-Fi to play?', 'No. Most games play fully offline, so Umpteen is perfect for flights, trains and road trips. Online games with friends need a connection.'),
        ('Do I need an account?', 'No. There is no sign-up — download Umpteen and start playing.'),
        ('Can two people play on one phone?', 'Yes. Many games support pass-the-phone two-player battles on a single device, and Play Together links two phones for one game.'),
        ('Can I play friends online?', 'Yes. Add friends with a friend code and play them online, then climb the ranks and leaderboards.'),
        ('Which devices does Umpteen run on?', 'iPhone, iPad and Android phones and tablets.'),
    ]
    p = dict(path='/umpteen/', og='/assets/og/umpteen.jpg', acc='#e879f9', acc2='#7c3aed', script=UMPTEEN_SCRIPT,
             title='Umpteen — 100+ Games in One App (Offline, Free)',
             og_title='Umpteen — 100+ games in one app',
             desc='100+ games in one small app: Ludo, chess, pool, solitaire, puzzles and more. Play offline, pass the phone or play friends online. Free on iPhone and Android.',
             head_extra='<meta name="apple-itunes-app" content="app-id=6806872151">\n')
    shots = [f'/assets/products/umpteen-{i}.webp' for i in range(1, 7)]
    app = app_ld('Umpteen', '/umpteen/', p['desc'], 'GameApplication', 'umpteen', '/assets/products/umpteen-icon.png', shots,
                 {'alternateName': 'Umpteen: Fun Games'})
    p['ld'] = [webpage_ld(p, app['@id']), app, crumbs_ld(trail), faq_ld(faq)]
    caps = ['100+ games in one app', 'Premium golf', 'Online chess with friends', 'Ranks, points and leaderboards', 'Offline artillery', 'Two-player air hockey']
    shots_html = ''.join(f'<figure><img src="{s}" alt="Umpteen — {e(c)}" width="600" height="1300" loading="lazy"><figcaption>{e(c)}</figcaption></figure>' for s, c in zip(shots, caps))
    games = ['Ludo', 'Chess', 'Solitaire', 'Mahjong', 'Air Hockey', 'Pool Hall', 'Mini Golf', 'Gin Rummy', 'Backgammon', 'Dominoes', 'Snooker', 'Block Puzzle']
    games_html = ''.join(f'\n            <li>{g}</li>' for g in games)
    cta = final_cta('Designed and built by Compution.', 'Umpteen is one of our own games. Want a game or app made with the same care? We build for iOS, Android and the web.')
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid">
        <div>
            {crumbs_html(trail)}
            <div class="pg-kicker"><img src="/assets/products/umpteen-icon.png" alt="Umpteen app icon" width="60" height="60"><span class="p-live"><i></i>Free on iPhone, iPad &amp; Android</span></div>
            <h1>100+ games. <em class="serif">One small app.</em></h1>
            <p class="pg-lede">Delete your other games. Umpteen packs board, card, puzzle, word, arcade and sports games into one download — play offline on the train, pass the phone for two-player battles, or take on friends online. No sign-up.</p>
            {stores("umpteen", "Play")}
            <p class="pg-links"><a href="/minigames/support/">Support</a> · <a href="/minigames/privacy/">Privacy policy</a> · <a href="/minigames/terms/">Terms</a></p>
        </div>
        <div class="pg-media phones">
            <img src="{shots[0]}" alt="Umpteen home screen: 100+ games in one app" width="600" height="1300" fetchpriority="high">
            <img src="{shots[2]}" alt="Umpteen online chess with friends" width="600" height="1300">
        </div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="feat-h">
    <span class="eyebrow">Features</span>
    <h2 class="h2" id="feat-h">Every kind of game, <em class="serif">in your pocket.</em></h2>
    <div class="feat-grid">
        <article class="feat"><h3>100+ games, one download</h3><p>Ludo, chess, pool, tanks, solitaire, word games, block puzzles and lots more — without filling your phone with apps.</p></article>
        <article class="feat"><h3>No Wi-Fi? No problem</h3><p>Most games play fully offline. Perfect for flights, trains and road trips.</p></article>
        <article class="feat"><h3>Pass the phone</h3><p>Two players, one device. Hand it across the table for head-to-head battles.</p></article>
        <article class="feat"><h3>Play Together</h3><p>Link two phones for one game, side by side.</p></article>
        <article class="feat"><h3>Play friends online</h3><p>Add friends with a friend code and take them on wherever they are.</p></article>
        <article class="feat"><h3>Climb the ranks</h3><p>Earn points as you play and work your way up the leaderboards.</p></article>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="shots-h">
    <span class="eyebrow">Screenshots</span>
    <h2 class="h2" id="shots-h">Quick to open, <em class="serif">hard to put down.</em></h2>
    <div class="shots">{shots_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="games-h">
    <div class="pg-grid">
        <div>
            <span class="eyebrow">The games</span>
            <h2 class="h2" id="games-h">Classics, arcade, puzzles <em class="serif">and more.</em></h2>
            <p class="lead">A taste of what's inside — with new games added over time.</p>
        </div>
        <ul class="ticks">{games_html}
        </ul>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">Umpteen questions, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
    <div style="margin-top:40px">{stores("umpteen", "Play")}</div>
</section>
{cta}
'''
    write('/umpteen/', page(p, body))


# =====================================================================
# SERVICES
# =====================================================================
CLIENTS = [('Sky', 'sky.svg'), ('Just Eat', 'justeat.png'), ('PayPoint', 'paypoint.svg'), ('Talabat', 'talabat.svg'), ('Motorway', 'motorway.png'), ('First Direct', 'firstdirect.svg')]
CLIENTS_HTML = '<div class="clients-inline">' + ''.join(f'<span><img src="/assets/clients/{f}" alt="" width="28" height="28">{n}</span>' for n, f in CLIENTS) + '</div>'
STEPS = '''<ol class="steps">
    <li><h3>Discover</h3><p>We learn your business, users and goals, then agree the scope that actually delivers them.</p></li>
    <li><h3>Design</h3><p>Wireframes and clickable prototypes, iterated together until the experience feels right.</p></li>
    <li><h3>Build</h3><p>Clean, tested code shipped in short cycles, with a working demo at the end of each one.</p></li>
    <li><h3>Launch</h3><p>Release, go-live support and a long-term partnership after launch.</p></li>
</ol>'''
COMMON_FAQ = {
    'cost': ('How much does it cost?', 'Every project is different, so we don\'t publish a price list. After a short call we send a clear written proposal with the scope, timeline and cost — no surprises. <a href="/#contact">Tell us about your project</a> and we\'ll reply within one working day.'),
    'where': ('Where are you based?', 'Compution is a UK studio, registered in England &amp; Wales. We work with founders, teams and household-name brands in the UK and worldwide.'),
    'after': ('Do you support the product after launch?', 'Yes. We don\'t disappear the week after go-live — we handle releases, monitoring and improvements for as long as you need us.'),
    'talk': ('Who will I work with?', 'The people actually designing and building your product. You get honest updates directly from them — no account-manager telephone game.'),
}


def service_page(slug, name, acc, title, desc, h1, lede, offer_h, offers, proof_h, proof_items, proof_note, tech, faq, cta):
    path = f'/services/{slug}/'
    trail = [('Home', '/'), ('Services', '/#services'), (name, path)]
    p = dict(path=path, og='/assets/og/services.jpg', acc=acc, title=title, desc=desc)
    svc = {'@type': 'Service', '@id': SITE + path + '#service', 'name': name, 'serviceType': name, 'description': desc,
           'provider': ORG_REF, 'areaServed': [{'@type': 'Country', 'name': 'United Kingdom'}, 'Worldwide'], 'url': SITE + path,
           'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': name, 'itemListElement': [
               {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': strip_tags(h), 'description': strip_tags(d)}} for h, d in offers]}}
    p['ld'] = [webpage_ld(p, svc['@id']), svc, crumbs_ld(trail), faq_ld(faq)]
    ext = ' target="_blank" rel="noopener"'
    proof = ''.join(f'<a href="{u}"{ext if u.startswith("http") else ""}>{ico}<b>{e(n)}</b><span>{d}</span></a>' for n, u, ico, d in proof_items)
    offers_html = ''.join(f'<article class="feat"><h3>{h}</h3><p>{d}</p></article>' for h, d in offers)
    tech_html = ''.join(f'<span>{t}</span>' for t in tech)
    cta_html = final_cta(cta[0], cta[1])
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid solo">
        <div>
            {crumbs_html(trail)}
            <h1>{h1}</h1>
            <p class="pg-lede">{lede}</p>
            <div class="pg-cta-row">
                <a href="/#contact" class="btn btn-grad btn-lg" data-magnet><span class="btn-roll">Start a project</span>{ARROW}</a>
                <a href="mailto:hello@compution.co.uk" class="btn btn-ghost btn-lg"><span class="btn-roll">hello@compution.co.uk</span></a>
            </div>
        </div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="offer-h">
    <span class="eyebrow">What we do</span>
    <h2 class="h2" id="offer-h">{offer_h}</h2>
    <div class="feat-grid">{offers_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="proof-h">
    <span class="eyebrow">Proof, not promises</span>
    <h2 class="h2" id="proof-h">{proof_h}</h2>
    <div class="proof">{proof}</div>
    <p class="lead">{proof_note}</p>
    {CLIENTS_HTML}
</section>

<section class="pg-sec shell" aria-labelledby="how-h">
    <span class="eyebrow">How we work</span>
    <h2 class="h2" id="how-h">Four steps. <em class="serif">No mystery.</em></h2>
    {STEPS}
    <div class="tags" style="margin-top:36px">{tech_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">Questions, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
</section>
{cta_html}
'''
    write(path, page(p, body))


def icon(src, alt=''):
    return f'<img src="{src}" alt="{alt}" width="52" height="52" loading="lazy">'


PLUS_ICON = '<span class="chip-ico" aria-hidden="true" style="width:52px;height:52px;border-radius:14px;background:linear-gradient(135deg,#34d399,#8b5cf6);color:#05070d">+</span>'
B_ICON = icon('/assets/products/battled-icon.svg')


def build_services():
    service_page(
        'app-development', 'Mobile app development', '#34d399',
        'Mobile App Development Studio UK — iOS & Android | Compution',
        'UK mobile app development studio. We design, build and launch iOS and Android apps, native or Flutter, and have shipped app work for Sky, Just Eat and PayPoint.',
        'Mobile app development for <em class="serif">iOS and Android.</em>',
        'We\'re a UK studio that designs, builds and launches mobile apps — from the first sketch to the App Store and Google Play listing, and everything after it. The same team has shipped apps used by millions for household-name brands, and launched apps of our own.',
        'Everything from <em class="serif">idea</em> to the App Store.',
        [('Native iOS &amp; Android', 'Swift and Kotlin when the product needs every last bit of platform polish and performance.'),
         ('Cross-platform with Flutter', 'One codebase for iPhone and Android when it makes sense — the way we built REPLATE and Umpteen.'),
         ('UI/UX &amp; prototyping', 'Wireframes, clickable prototypes and design systems — interfaces that make sense the first time you open them.'),
         ('In-app purchases', 'One-time purchases and subscriptions through the App Store and Google Play, set up and tested properly.'),
         ('Store launch &amp; ASO', 'Store submissions, listings, screenshots and App Store optimisation, through review without drama.'),
         ('Support &amp; growth', 'Analytics, crash monitoring, CI/CD and ongoing releases after go-live.')],
        'Apps we\'ve <em class="serif">shipped.</em>',
        [('REPLATE', '/replate/', icon('/assets/products/replate-icon.png'), 'Workout planner and gym log. Flutter, offline-first, one-time in-app purchase.'),
         ('Umpteen', '/umpteen/', icon('/assets/products/umpteen-icon.png'), '100+ games in one app, with online play, friend codes and leaderboards.'),
         ('Storytime', '/storytime/', icon('/assets/products/storytime-icon.png'), 'Narrated, illustrated Quran stories for children on iPhone, iPad and Android.')],
        'Alongside our own apps, we\'ve delivered mobile work for brands including:',
        ['Swift', 'Kotlin', 'Flutter', 'React Native', 'Firebase', 'RevenueCat', 'App Store Connect', 'Google Play Console', 'CI/CD'],
        [COMMON_FAQ['cost'],
         ('Do you build for both iPhone and Android?', 'Yes. We build for iOS and Android, either natively or cross-platform with Flutter or React Native, depending on what\'s right for your product and budget.'),
         ('Native or cross-platform — which should I choose?', 'Cross-platform (we usually use Flutter) means one codebase for both stores and is often faster and more cost-effective. Native Swift and Kotlin can be the better choice for deep platform features. We\'ll recommend one honestly during discovery.'),
         ('Can you publish the app to the App Store and Google Play?', 'Yes. We handle store submission, listings, screenshots, in-app purchase setup and the review process.'),
         COMMON_FAQ['after'], COMMON_FAQ['talk'], COMMON_FAQ['where']],
        ('Got an app idea?', 'Tell us what you\'re thinking — even a rough idea on the back of an envelope. We\'ll tell you honestly what it takes.'))

    service_page(
        'game-development', 'Game development', '#8b5cf6',
        'Game Development Studio UK — Mobile & Browser Games',
        'Compution is a UK game development studio building mobile games and real-time multiplayer browser games. Makers of Umpteen (100+ games) and Battled.',
        'Game development for <em class="serif">mobile and the browser.</em>',
        'From pocket-sized casual games to real-time multiplayer in the browser, we build games that feel great to play — tuned for touch, built to scale, and shipped. We\'ve launched two games of our own: Umpteen and Battled.',
        'Games built for <em class="serif">feel.</em>',
        [('Mobile games', 'Casual, puzzle, board, card and arcade games for iPhone and Android, built for touch from the first prototype.'),
         ('Browser games', '3D and 2D games that run instantly in the browser with Three.js and TypeScript — no download needed.'),
         ('Real-time multiplayer', 'Authoritative game servers, matchmaking, private rooms and join-by-code, as in Battled.'),
         ('Online features', 'Friend codes, leaderboards, points and weekly ranks, as in Umpteen.'),
         ('Monetisation', 'In-app purchases, one-time unlocks and rewarded ads, designed to be fair to players.'),
         ('Launch &amp; live updates', 'Store releases, analytics and ongoing content updates after launch.')],
        'Games we\'ve <em class="serif">launched.</em>',
        [('Umpteen', '/umpteen/', icon('/assets/products/umpteen-icon.png'), '100+ games in one app — board, card, puzzle, word and arcade — with offline, pass-the-phone and online play.'),
         ('Battled', '/battled/', B_ICON, 'Free multiplayer shooter in the browser: free-for-all, team deathmatch and conquest for up to ten players.'),
         ('Your game', '/#contact', PLUS_ICON, 'Have a game idea? Tell us about it.')],
        'We also bring big-company mobile experience from work with brands including:',
        ['Flutter', 'Three.js', 'TypeScript', 'WebGL', 'Unity', 'Colyseus', 'Firebase', 'Multiplayer', 'Shaders'],
        [COMMON_FAQ['cost'],
         ('Can you build multiplayer games?', 'Yes. Battled is our own real-time multiplayer game with an authoritative server, private matches and up to ten players per match.'),
         ('Do you make mobile games or browser games?', 'Both. Umpteen is a mobile game app on iPhone and Android; Battled runs in any modern browser on desktop and phone.'),
         ('Which engines and technologies do you use?', 'Flutter for mobile games like Umpteen, Three.js and TypeScript for browser games like Battled, and Unity where it\'s the right fit.'),
         COMMON_FAQ['after'], COMMON_FAQ['where']],
        ('Let\'s make your game.', 'From a single casual game to a real-time multiplayer world — tell us the idea and we\'ll tell you honestly what it takes.'))

    service_page(
        'web-development', 'Web development', '#3b82f6',
        'Web Development Studio UK — Websites & Web Apps | Compution',
        'UK web development studio building fast, accessible, search-friendly websites and web apps, from marketing sites to product dashboards and browser games.',
        'Websites and web apps that are <em class="serif">fast and built to rank.</em>',
        'We build marketing websites, product sites and full web apps that load quickly, work for everyone and are easy for search engines to understand — with the motion and polish that make people stay.',
        'Sites people <em class="serif">remember.</em>',
        [('Marketing &amp; product websites', 'Fast, distinctive sites with motion and interaction that sell your product — like the one you\'re on.'),
         ('Web apps &amp; dashboards', 'Full product web apps in TypeScript and React, with Node on the back end.'),
         ('3D &amp; interactive', 'WebGL, Three.js and scroll-driven animation when you want people to stop and look.'),
         ('SEO built in', 'Semantic HTML, structured data, sitemaps, share images and Core Web Vitals handled from day one.'),
         ('Accessibility', 'Keyboard navigation, readable contrast and reduced-motion support, so the site works for everyone.'),
         ('Hosting &amp; deployment', 'Reliable deployments with a pipeline that runs the same way every time.')],
        'Built for the <em class="serif">web.</em>',
        [('Battled', '/battled/', B_ICON, 'A real-time multiplayer game that runs entirely in the browser — TypeScript, React and Three.js.'),
         ('compution.co.uk', '/', icon('/assets/logo/icon-512.png'), 'This site: WebGL hero, smooth scroll-driven animation and structured data throughout.'),
         ('Umpteen product page', '/umpteen/', icon('/assets/products/umpteen-icon.png'), 'A product page that sends each phone straight to the right store, passing ad campaign tags through to Google Play.')],
        'We also bring experience from digital products for brands including:',
        ['TypeScript', 'React', 'Node', 'Three.js', 'WebGL', 'GSAP', 'HTML &amp; CSS', 'Structured data', 'Core Web Vitals'],
        [COMMON_FAQ['cost'],
         ('Will my website be good for SEO?', 'Yes. We build with semantic HTML, fast loading, structured data (schema.org), XML sitemaps, canonical URLs and social share images as standard.'),
         ('Can you build a web app, not just a website?', 'Yes. We build full web apps and dashboards with TypeScript, React and Node — and even real-time multiplayer games like Battled.'),
         ('Can you add animation without slowing the site down?', 'Yes. We use GPU-friendly animation, lazy-load what isn\'t needed and respect reduced-motion settings, so the site stays fast.'),
         COMMON_FAQ['after'], COMMON_FAQ['where']],
        ('Need a website that works harder?', 'Tell us what your site needs to do. We\'ll come back with an honest plan, timeline and cost.'))


# =====================================================================
# ABOUT
# =====================================================================
STACK = [
    ('Mobile', ['Swift', 'SwiftUI', 'Kotlin', 'Java', 'Jetpack Compose', 'Dart', 'Flutter', 'React Native']),
    ('Web', ['TypeScript', 'JavaScript', 'React', 'Node.js', 'HTML &amp; CSS', 'Accessibility', 'Technical SEO']),
    ('Games &amp; 3D', ['Three.js', 'WebGL', 'Shaders', 'Unity', 'C#', 'Real-time multiplayer']),
    ('Back-end &amp; delivery', ['Python', 'SQL', 'Firebase', 'REST APIs', 'WebSockets', 'Git', 'CI/CD', 'App Store Connect', 'Google Play Console']),
]


def build_about():
    trail = [('Home', '/'), ('About', '/about/')]
    faq = [
        ('What kind of software does Compution build?', 'If it runs on a phone, in a browser or on a server, we build it: iPhone and Android apps, games, marketing websites, web apps and dashboards, and the back-ends, APIs and integrations that power them.'),
        ('Which programming languages do you work in?', 'Swift and Kotlin (and Java) for native iOS and Android, Dart and Flutter for cross-platform apps, TypeScript and JavaScript for the web, C# for Unity, and Python and SQL on the server. We pick the language that suits the product, not the other way round.'),
        ('Do you only build apps?', 'No. Mobile apps are a big part of what we do, but we also build <a href="/services/game-development/">games</a>, <a href="/services/web-development/">websites and web apps</a>, and the server-side software behind them.'),
        ('Can you work on an existing app or website?', 'Yes. We can review an existing codebase, fix what\'s broken and carry on building it, as well as start new products from scratch.'),
        COMMON_FAQ['talk'], COMMON_FAQ['cost'], COMMON_FAQ['where'],
    ]
    p = dict(path='/about/', og='/assets/og/home.jpg', acc='#34d399', acc2='#8b5cf6',
             title='About Compution — UK Software Development Studio',
             desc='Compution is a UK software studio. We build mobile apps, games, websites, web apps and back-ends in Swift, Kotlin, Java, Flutter, TypeScript and more.')
    page_ld = webpage_ld(p, ORG_ID)
    page_ld['@type'] = 'AboutPage'
    p['ld'] = [page_ld, crumbs_ld(trail), faq_ld(faq)]

    build = [
        ('Mobile apps', 'iPhone and Android apps, native in Swift and Kotlin or cross-platform with Flutter — designed, built and taken all the way through the stores.', '/services/app-development/'),
        ('Games', 'Casual mobile games and real-time multiplayer games that run straight in the browser.', '/services/game-development/'),
        ('Websites', 'Fast, accessible marketing sites that are built to rank and easy to keep up to date.', '/services/web-development/'),
        ('Web apps &amp; dashboards', 'Browser-based products, customer portals and admin tools — the software your team uses every day.', '/services/web-development/'),
        ('Back-ends &amp; APIs', 'The servers, databases, sign-in, payments and real-time sync that sit behind an app or site.', None),
        ('Integrations &amp; automation', 'Connecting the systems you already use, and small tools and scripts that take repetitive work off your plate.', None),
    ]
    build_html = ''.join(
        f'<article class="feat"><h3>{h}</h3><p>{d}</p>' + (f'<p class="feat-more"><a href="{u}">More about {strip_tags(h).lower()}</a></p>' if u else '') + '</article>'
        for h, d, u in build)
    stack_html = ''.join(
        f'<div class="stack-col"><h3>{g}</h3><div class="tags">' + ''.join(f'<span>{t}</span>' for t in ts) + '</div></div>'
        for g, ts in STACK)
    proof = [('REPLATE', '/replate/', icon('/assets/products/replate-icon.png'), 'Workout planner and gym log for iPhone and Android.'),
             ('Umpteen', '/umpteen/', icon('/assets/products/umpteen-icon.png'), '100+ games in one app, with offline and online play.'),
             ('Battled', '/battled/', B_ICON, 'Real-time multiplayer shooter that runs in the browser.'),
             ('Storytime', '/storytime/', icon('/assets/products/storytime-icon.png'), 'Narrated, illustrated Quran stories for children.')]
    proof_html = ''.join(f'<a href="{u}">{ico}<b>{e(n)}</b><span>{d}</span></a>' for n, u, ico, d in proof)
    values = [
        ('Talk to the builders', 'You work directly with the people designing and writing your software — no account managers, no telephone game.'),
        ('Honest from day one', 'A clear written proposal with scope, timeline and cost. If something isn\'t worth building, we\'ll say so.'),
        ('We run our own products', 'REPLATE, Umpteen, Battled and Storytime are ours. We deal with app reviews, updates, store policies and support emails ourselves, so we know what launching is really like.'),
        ('Software that respects people', 'Fast, accessible and no more data-hungry than it needs to be. REPLATE has no account, no ads and no tracking — by choice.'),
        ('Small team, big-company experience', 'We\'ve shipped mobile work used by millions for Sky, Just Eat and PayPoint, with the care of a studio small enough to answer its own email.'),
        ('Here after launch', 'Releases, monitoring and improvements for as long as you need them. Software is never really finished.'),
    ]
    values_html = ''.join(f'<article class="feat"><h3>{h}</h3><p>{d}</p></article>' for h, d in values)
    cta = final_cta('Got something to build?', 'An app, a game, a website or something that doesn\'t fit a box — tell us about it and we\'ll reply within one working day.')
    body = f'''
<section class="pg-hero">
    <div class="shell pg-grid solo">
        <div>
            {crumbs_html(trail)}
            <h1>We build software. <em class="serif">Whatever it runs on.</em></h1>
            <p class="pg-lede">Compution is a small UK software studio. If it&#x27;s software, we build it — iPhone and Android apps, games, websites and web apps, and the servers, APIs and tools behind them. We&#x27;ve shipped mobile work used by millions for Sky, Just Eat and PayPoint, and we build and run products of our own.</p>
            <div class="pg-cta-row">
                <a href="/#contact" class="btn btn-grad btn-lg" data-magnet><span class="btn-roll">Start a project</span>{ARROW}</a>
                <a href="/#products" class="btn btn-ghost btn-lg"><span class="btn-roll">See our work</span></a>
            </div>
        </div>
    </div>
</section>

<section class="pg-sec shell" aria-labelledby="build-h">
    <span class="eyebrow">What we build</span>
    <h2 class="h2" id="build-h">If it&#x27;s software, <em class="serif">we build it.</em></h2>
    <p class="lead">One team for design, build and launch — whether that&#x27;s a phone app, a browser game or the system quietly running behind both.</p>
    <div class="feat-grid">{build_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="stack-h">
    <span class="eyebrow">Languages &amp; tools</span>
    <h2 class="h2" id="stack-h">The right tool <em class="serif">for the job.</em></h2>
    <p class="lead">We choose technology for what the product needs, not out of habit. A selection of what we work with every day:</p>
    <div class="stack">{stack_html}</div>
</section>

<section class="pg-sec shell" aria-labelledby="proof-h">
    <span class="eyebrow">Proof, not promises</span>
    <h2 class="h2" id="proof-h">Built here. <em class="serif">Used out there.</em></h2>
    <p class="lead">Four products of our own, live today:</p>
    <div class="proof proof-4">{proof_html}</div>
    <p class="lead" style="margin-top:44px">And mobile work for household-name brands, including:</p>
    {CLIENTS_HTML}
</section>

<section class="pg-sec shell" aria-labelledby="values-h">
    <span class="eyebrow">How we work</span>
    <h2 class="h2" id="values-h">What you can <em class="serif">expect from us.</em></h2>
    <div class="feat-grid">{values_html}</div>
    <h3 class="h3-sub">Four steps. No mystery.</h3>
    {STEPS}
</section>

<section class="pg-sec shell" aria-labelledby="faq-h">
    <span class="eyebrow">FAQ</span>
    <h2 class="h2" id="faq-h">About us, <em class="serif">answered.</em></h2>
    {faq_html(faq)}
</section>
{cta}
'''
    write('/about/', page(p, body))


# =====================================================================
# 404
# =====================================================================
def build_404():
    p = dict(path='/404.html', og='/assets/og/home.jpg', title='Page not found — Compution', desc='This page could not be found.', noindex=True, ld=[])
    body = '''<section class="nf"><div><b>404</b><h1 style="margin:20px auto 0;max-width:none">This page has wandered off.</h1>
<p class="pg-lede" style="margin-inline:auto">It may have moved — try one of these instead.</p>
<div class="pg-cta-row" style="justify-content:center"><a href="/" class="btn btn-grad btn-lg"><span class="btn-roll">Go home</span></a><a href="/#products" class="btn btn-ghost btn-lg"><span class="btn-roll">See our products</span></a></div></div></section>'''
    write('/404.html', page(p, body))


# =====================================================================
# homepage footer + sitemap
# =====================================================================
def sync_home_footer():
    f = os.path.join(ROOT, 'index.html')
    s = open(f).read()
    new = re.sub(r'<footer class="footer">.*?</footer>', lambda m: FOOTER, s, flags=re.S)
    if new != s:
        open(f, 'w').write(new)
        print('synced homepage footer')


SITEMAP = ['/', '/about/', '/replate/', '/umpteen/', '/battled/', '/storytime/',
           '/services/app-development/', '/services/game-development/', '/services/web-development/',
           '/replate/support/', '/replate/privacy/', '/replate/terms/',
           '/minigames/support/', '/minigames/privacy/', '/minigames/terms/', '/minigames/delete-data/',
           '/storytime/support/', '/storytime/privacy/',
           '/apexrevise/support/', '/apexrevise/privacy/']


def build_sitemap():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in SITEMAP:
        f = os.path.join(ROOT, u.strip('/'), 'index.html')
        mod = datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat() if os.path.exists(f) else TODAY
        lines.append(f'  <url><loc>{SITE}{u}</loc><lastmod>{mod}</lastmod></url>')
    lines.append('</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('\n'.join(lines) + '\n')
    print('wrote sitemap.xml with', len(SITEMAP), 'urls')


if __name__ == '__main__':
    build_replate()
    build_battled()
    build_storytime()
    build_umpteen()
    build_services()
    build_about()
    build_404()
    sync_home_footer()
    build_sitemap()
