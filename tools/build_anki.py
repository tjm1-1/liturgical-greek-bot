"""Build the optional Anki decks in docs/anki/ from data.json.

The cards match the study page's Flashcards: one row per card, Greek on the
front; the parish book's transliteration, the word-for-word gloss and the
English on the back. Text is copied from data.json exactly as it is there.

    pip install genanki
    python3 tools/build_anki.py

Note and deck ids are fixed, so a re-downloaded deck updates the cards
already in Anki and keeps their review history.
"""
import html
import json
import os
import re

import genanki

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'anki')

# Same sets as the study page (docs/study/index.html, FC.SETS): the lessons from one number to another,
# with the feast add-ons where the last field says so. The last set has no lesson numbers: it takes the
# hymns of the weeks after Week 24, the pages whose ids begin with one of HYMN_PAGES.
SETS = [
    ('alpha', 'Alphabet and sounds', 1, 3, False),
    ('resp', "People's responses", 4, 7, False),
    ('dl1', 'Divine Liturgy, Part 1', 8, 10, False),
    ('dl2', 'Divine Liturgy, Part 2', 11, 14, False),
    ('dl3', 'Divine Liturgy, Part 3', 15, 17, False),
    ('vo', 'Vespers and Orthros', 18, 21, False),
    ('var', 'What changes', 22, 24, True),
    ('hymns', 'Sunday and feast hymns', None, None, False),
]
HYMN_PAGES = ('tone-', 'feast-', 'sunday-')
MODEL_ID = 1733010001
DECK_BASE = 1733010100

CSS = """
.card{font-family:"Noto Serif",Georgia,serif;background:#fbfaf7;color:#1d1b1a;text-align:center;padding:18px 14px;font-size:18px;line-height:1.45}
.tag{font-family:system-ui,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#a3201b;font-weight:700}
.g{font-family:"GFS Didot","Noto Serif",Georgia,serif;font-size:34px;line-height:1.3;margin:22px 0 10px}
hr#answer{border:0;border-top:1px solid #e3ddd5;margin:16px 0}
.tl{color:#a3201b;font-weight:600;font-size:22px}
.gl{font-style:italic;margin-top:4px}
.f{background:#f3efe8;border-radius:10px;padding:8px 12px;margin:8px auto;max-width:520px;text-align:left}
.lb{display:block;font-family:system-ui,sans-serif;font-size:10px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#625c57}
.en{max-width:520px;margin:18px auto 0;text-align:left;border-top:1px solid #e3ddd5;padding-top:10px;font-size:15px}
.cap{font-family:system-ui,sans-serif;font-weight:600;font-size:13px}
.bn{font-family:system-ui,sans-serif;font-size:12px;color:#625c57;margin-top:4px}
.nightMode .card,.night_mode .card{background:#171514;color:#ece7e1}
.nightMode .tag,.nightMode .tl,.night_mode .tag,.night_mode .tl{color:#e0675c}
.nightMode .f,.night_mode .f{background:#211e1c}
.nightMode .lb,.nightMode .bn,.night_mode .lb,.night_mode .bn{color:#a69e96}
.nightMode .en,.nightMode hr#answer,.night_mode .en,.night_mode hr#answer{border-color:#33302c}
"""

MODEL = genanki.Model(
    MODEL_ID, 'Liturgical Greek row',
    fields=[{'name': n} for n in ['Greek', 'Transliteration', 'Gloss', 'Details', 'Lesson',
                                  'Source', 'EnglishLabel', 'English', 'BookNote']],
    templates=[{
        'name': 'Read and understand',
        'qfmt': '<div class="tag">{{Lesson}}</div><div class="g">{{Greek}}</div>',
        'afmt': '{{FrontSide}}<hr id="answer">'
                '{{#Transliteration}}<div class="tl">{{Transliteration}}</div>{{/Transliteration}}'
                '{{#Gloss}}<div class="gl">{{Gloss}}</div>{{/Gloss}}'
                '{{Details}}'
                '<div class="en">{{#Source}}<div class="cap">{{Source}}</div>{{/Source}}'
                '{{#English}}<span class="lb">{{EnglishLabel}}</span>{{English}}{{/English}}'
                '{{#BookNote}}<div class="bn">{{BookNote}}</div>{{/BookNote}}</div>',
    }],
    css=CSS)

e = html.escape


def build_cards(pages):
    cards, by_lesson = {}, {}
    for p in pages:
        key = p.get('num') or (p['id'] if p['id'].startswith(('addon-',) + HYMN_PAGES) else None)
        if not key:
            continue
        lab = 'Lesson %d' % p['num'] if p.get('num') else (p.get('kicker') or p['title'])
        ids = []
        for b in p['blocks']:
            if b['t'] == 'table' and p.get('num', 99) <= 2 and b['head'][0] in ('Letter', 'Pair'):
                for r in b['rows']:
                    cid = 'a:' + r[0]
                    if cid not in cards:
                        det = ''.join('<div class="f"><span class="lb">%s</span>%s</div>' % (e(h), e(v))
                                      for h, v in zip(b['head'][1:], r[1:]) if v)
                        cards[cid] = dict(Greek=e(r[0]), Transliteration='', Gloss='', Details=det,
                                          Lesson=e(lab), Source=e(b.get('cap') or ''), EnglishLabel='',
                                          English='', BookNote='')
                    ids.append(cid)
            if b['t'] == 'greek':
                for r in b['rows']:
                    if not r[0]:
                        continue
                    cid = 'g:' + r[0]
                    if cid not in cards:
                        en = b.get('book') or b.get('tr') or ''
                        cards[cid] = dict(Greek=e(r[0]), Transliteration=e(r[1]), Gloss=e(r[2]), Details='',
                                          Lesson=e(lab), Source=e(b.get('cap') or ''),
                                          EnglishLabel='The book’s English' if b.get('book') else 'Translation',
                                          English=e(en), BookNote=e(b.get('bnote') or ''))
                    ids.append(cid)
        by_lesson[key] = ids
    return cards, by_lesson


def set_ids(by_lesson, a, z, addons):
    if a is None:  # the hymns of the weeks after Week 24, in the order data.json has them
        keys = [k for k in by_lesson if isinstance(k, str) and k.startswith(HYMN_PAGES)]
    else:
        keys = list(range(a, z + 1)) + (['addon-a', 'addon-b', 'addon-c'] if addons else [])
    out = []
    for k in keys:
        for cid in by_lesson.get(k, []):
            if cid not in out:
                out.append(cid)
    return out


def note(cards, cid):
    c = cards[cid]
    return genanki.Note(model=MODEL, fields=[c[f['name']] for f in MODEL.fields],
                        guid=genanki.guid_for('liturgical-greek', cid), sort_field=cid)


def main():
    pages = json.load(open(os.path.join(ROOT, 'data.json'), encoding='utf-8'))
    cards, by_lesson = build_cards(pages)
    os.makedirs(OUT, exist_ok=True)
    all_decks, placed, sizes = [], set(), []
    for i, (sid, name, a, z, addons) in enumerate(SETS, 1):
        deck_name = 'Liturgical Greek::%d %s' % (i, name)
        ids = set_ids(by_lesson, a, z, addons)
        d = genanki.Deck(DECK_BASE + i, deck_name)
        for cid in ids:
            d.add_note(note(cards, cid))
        fn = 'Liturgical-Greek-%d-%s.apkg' % (i, re.sub(r'[^A-Za-z0-9]+', '-', name.replace("'", '')).strip('-'))
        genanki.Package(d).write_to_file(os.path.join(OUT, fn))
        sizes.append((fn, len(ids)))
        d2 = genanki.Deck(DECK_BASE + i, deck_name)
        for cid in ids:
            if cid not in placed:
                placed.add(cid)
                d2.add_note(note(cards, cid))
        all_decks.append(d2)
    genanki.Package(all_decks).write_to_file(os.path.join(OUT, 'Liturgical-Greek-All-sets.apkg'))
    sizes.append(('Liturgical-Greek-All-sets.apkg', len(placed)))
    for fn, n in sizes:
        print('%-50s %4d cards' % (fn, n))


if __name__ == '__main__':
    main()
