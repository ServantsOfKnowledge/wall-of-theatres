"""Build data/world-theatres.json: every theatre, opera house, concert hall, performing arts centre and cinema on Wikidata that has coordinates.

    python3 tools/world_theatres.py [out]

Venues are items that are an instance of one of ROOTS or any of their subclasses. Wikidata is CC0.
Runs weekly in GitHub Actions (.github/workflows/world-theatres.yml), and on every push that changes this file; the sandbox this was written in
could not reach Wikidata, so the first run there is the first real test.
"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

# Closed, or no longer a place you can visit, though Wikidata does not say so yet (Om, 2026-12-10). Same list in all the walls.
CLOSED = {'Q7433553',    # Science Gallery Dublin, closed 2022
          'Q124618436'}  # Science Gallery Atlanta, now pop-ups only, no gallery

UA = {'User-Agent': 'wall-of-theatres-data/1.0 (open data project)', 'Accept': 'application/sparql-results+json'}
# Root class -> the word its English label must contain, so a wrong Q-id never fills the map with something else.
# A root whose label does not match is dropped with a warning (its Q-id is wrong); the run needs at least three good roots.
ROOTS = {'Q57660343': 'performing arts', 'Q24354': 'theat', 'Q153562': 'opera', 'Q1060829': 'concert', 'Q3469910': 'performing arts', 'Q41253': 'movie|cinema'}
# Subclasses that are "theatres" only in name: rooms for surgery, anatomy lessons or lectures, home cinemas, war zones.
NOT_A_STAGE = r'anatom|operating|surgical|lecture|home (theat|cinema)|of war|military|planetarium|television studio|recording studio'
# Order matters: "Chinese opera house" is traditional, "opera house" is opera; "drive-in" is a cinema.
KINDS = [('cinema', r'cinema|movie|film|drive-in|multiplex|imax|picture'),
         ('traditional', r'noh|kabuki|bunraku|puppet|marionette|wayang|chinese opera|xiqu|folk|traditional|zarzuela'),
         ('opera', r'opera'),
         ('concert', r'concert|philharmon|symphon|music hall|recital|music venue'),
         ('openair', r'amphithe|open-air|open air|ancient|roman theat|greek theat|odeon|odeum'),
         ('artscentre', r'performing arts|arts cent|cultural cent|multi')]


def sparql(query, tries=6):
    for attempt in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': query}).encode(), UA), timeout=120).read()
            return json.loads(body)['results']['bindings']
        except urllib.error.HTTPError as error:
            if error.code in (400, 500):  # 500 is usually a query timeout: the caller splits the batch
                raise
            print('retry', error, file=sys.stderr)
        except Exception as error:  # 429s, resets and client timeouts: back off
            print('retry', error, file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise SystemExit('Wikidata did not answer')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def kind_of(label):
    for kind, pattern in KINDS:
        if re.search(pattern, label or '', re.I):
            return kind
    return 'theatre'


def fetch(batch, classes, seen):
    """One query for a batch of classes; on a server timeout, split the batch in two and try each half."""
    try:
        rows = sparql(f'''SELECT ?a ?aLabel ?c ?coord ?countryLabel WHERE {{ VALUES ?c {{ {' '.join('wd:' + c for c in batch)} }}
          ?a wdt:P31 ?c ; wdt:P625 ?coord . FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fr,es,de,it,pt,ru,ja,zh,hi". }} }}''')
    except urllib.error.HTTPError:
        if len(batch) == 1:
            print('gave up on', batch[0], file=sys.stderr); return
        half = len(batch) // 2
        fetch(batch[:half], classes, seen); fetch(batch[half:], classes, seen); return
    for b in rows:
        point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
        key = qid(b['a']['value'])
        name = b.get('aLabel', {}).get('value', key)
        if not point or key in seen or key in CLOSED or re.fullmatch(r'Q\d+', name):
            continue
        # 3 decimals is about 100 m, plenty for a world map, and keeps the file small.
        seen[key] = [name, round(float(point[2]), 3), round(float(point[1]), 3), b.get('countryLabel', {}).get('value', ''), key, kind_of(classes.get(qid(b['c']['value']), ''))]
    time.sleep(0.5)


def main(out):
    roots = {qid(b['r']['value']): b.get('rLabel', {}).get('value', '') for b in sparql(
        f'SELECT ?r ?rLabel WHERE {{ VALUES ?r {{ {" ".join("wd:" + r for r in ROOTS)} }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}')}
    for r, word in list(ROOTS.items()):
        if not re.search(word, roots.get(r, ''), re.I):
            print(f'WARNING: {r} is "{roots.get(r)}", not a {word}: skipped, fix ROOTS', file=sys.stderr); del ROOTS[r]
    assert len(ROOTS) >= 3, f'only {list(ROOTS)} roots are right'
    print('roots:', {r: roots[r] for r in ROOTS})
    # Walk down three subclass levels, one cheap query per level and batch: a single wdt:P279* (or P279?/P279?/P279?) query
    # under these roots ran to tens of megabytes or timed out (first runs, 2026-12-14).
    classes, frontier = {r: roots[r] for r in ROOTS}, list(ROOTS)
    for _ in range(3):
        found = {}
        for i in range(0, len(frontier), 200):
            for b in sparql(f'''SELECT ?c ?cLabel WHERE {{ VALUES ?p {{ {' '.join('wd:' + c for c in frontier[i:i + 200])} }} ?c wdt:P279 ?p .
              SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}'''):
                c = qid(b['c']['value'])
                if c not in classes:
                    found[c] = b.get('cLabel', {}).get('value', '')
        classes.update(found); frontier = list(found)
    classes = {c: label for c, label in classes.items() if not re.search(NOT_A_STAGE, label, re.I)}
    print(len(classes), 'classes')
    assert len(classes) < 5000, 'too many classes: the subclass tree has gone wrong, check the roots'
    seen = {}
    # Specific classes first, so a venue that is both "opera house" and "theatre" gets the more useful kind;
    # the roots hold the most items, so each gets a query of its own at the end.
    rest = [c for c in classes if c not in ROOTS]
    for i in range(0, len(rest), 40):
        fetch(rest[i:i + 40], classes, seen)
    for r in ROOTS:
        fetch([r], classes, seen)
    assert len(seen) > 5000, f'only {len(seen)} venues: refusing to overwrite'
    counts = {}
    for row in seen.values():
        counts[row[5]] = counts.get(row[5], 0) + 1
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'count': len(seen), 'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind'],
               'theatres': sorted(seen.values())}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(seen), 'venues from', len(classes), 'classes', counts)


if __name__ == '__main__':
    assert [kind_of(x) for x in ('movie theater', 'Chinese opera house', 'opera house', 'concert hall', 'Roman theatre', 'performing arts center', 'theatre')] == \
        ['cinema', 'traditional', 'opera', 'concert', 'openair', 'artscentre', 'theatre']
    assert re.search(NOT_A_STAGE, 'anatomical theatre') and not re.search(NOT_A_STAGE, 'opera house')
    main(sys.argv[1] if len(sys.argv) > 1 else 'data/world-theatres.json')
