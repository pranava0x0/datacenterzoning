"""Resident view of existing data-center evidence. Never promote a draft or count a linked rule as a pause."""
import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from pipeline.ordinance_depth import TRACKER_LINK

ROOT = Path(__file__).resolve().parents[2]
REVIEW = json.loads((ROOT / 'data/ordinance/siting_review.json').read_text())
PUBLISHED = ('snapshot_match', 'visual_source_check')
COVERAGE = {
    'blocked': 'Source access blocked',
    'not_reviewed': 'Review pending',
    'no_dc_provision_found': 'No specific provision found in the reviewed material',
    'no_zoning_authority': 'Check which government has zoning authority',
    'pending_only': 'Pending material only',
    'partial': 'Partial ordinance coverage',
    'pathway_table': 'Zoning approval process reviewed'
}


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def register_status(measure):
    """Compare only verified dates with a fixed review day. Never infer continuing legal effect."""
    if not measure['verified_actions']:
        return 'Action evidence held'
    if measure['held_actions']:
        return 'Some actions unverified'
    end = measure['end']
    if end == 'unknown':
        return 'End unconfirmed'
    if end.startswith('open'):
        return 'No fixed end recorded'
    if end < REVIEW['reviewed']:
        return 'Stated end passed · check for later action'
    return 'Recorded end ' + end


def measure_key(measure, rules_by_id):
    keys = {rules_by_id[r]['map_geoid'] for r in measure['rule_ids']}
    if len(keys) != 1 or not all(keys):
        raise ValueError('Ambiguous jurisdiction for ' + measure['measure_id'])
    return keys.pop()


def history(actions):
    rows = []
    labels = {'adopt': 'Adoption', 'extend': 'Extension', 'amend': 'Amendment',
              'expire': 'Expiry', 'repeal': 'Repeal', 'replace': 'Replacement'}
    for a in actions:
        if a['check'] == 'source_match':
            heading = f"{labels[a['action']]} · {a['date']} · effective {a['effective']} · end {a['ends']}"
            body = f"<p>{escape(a['pauses'])}</p><p>Exceptions · {escape(a['exemptions'])}</p>"
        else:
            heading = a['check'].capitalize()
            body = ' · '
        rows.append(f"<li><strong>{escape(heading)}</strong>{body}"
                    f"{link(a['url'], a['instrument'])} · {escape(a['locator'])}</li>")
    return '<details><summary>Action dates, exceptions and sources</summary><ol>' + ''.join(rows) + '</ol></details>'


def card_notes(rules):
    """Keep dated follow-ups alongside the original pinned card and its source."""
    notes = {}
    for r in rules:
        note = REVIEW['places'].get(r['id'])
        if not note or r['check'] not in PUBLISHED:
            continue
        label, source = note['sources'][0]
        if source == r['id']:
            source = r['url']
        if not source.startswith('https://'):
            raise ValueError('Missing primary review source for ' + r['id'])
        notes[r['id']] = dict(status=note['status'], source=source, label=label)
    return notes


def guide(reg, rules_by_id, targets):
    with (ROOT / 'output/ordinance/target_coverage.csv').open(newline='') as f:
        roster = {t['target_id']: t for t in csv.DictReader(f)}
    pending = {p['id']: p for p in json.loads((ROOT / 'data/ordinance/pending.json').read_text())}
    places = {t['geoid']: dict(name=t['name'], state=t['state'], coverage=COVERAGE[t['status']])
              for t in roster.values()}
    for r in rules_by_id.values():
        if r['check'] in PUBLISHED and r['scope_class'] in ('data_center_specific', 'high_energy_facility') and r['map_geoid']:
            place = places.setdefault(r['map_geoid'], dict(name=r['jurisdiction'], state=r['state']))
            place['atlas'] = True
    actions = defaultdict(list)
    for action in reg['actions']:
        actions[action['measure_id']].append(action)
    for m in reg['measures']:
        place = places.setdefault(measure_key(m, rules_by_id), {})
        if 'measure' in place:
            raise ValueError('Group additional measures explicitly for ' + m['jurisdiction'])
        place.update(name=m['jurisdiction'], state=m['state'], measure=m)

    for rid, note in REVIEW['places'].items():
        if rid in pending:
            item = pending[rid]
            if item['stage'] != 'agenda item' or rid in rules_by_id:
                raise ValueError('Recheck proposal ' + rid)
            key = roster[item['target_id']]['geoid']
        else:
            key = rules_by_id[rid]['map_geoid']
        place = places[key]
        if 'note' in place:
            raise ValueError('Duplicate siting review for ' + key)
        citations = []
        for label, ref in note['sources']:
            if not ref.startswith('https://'):
                rule = rules_by_id[ref]
                if rule['check'] not in PUBLISHED or rule['map_geoid'] != key:
                    raise ValueError('Recheck siting source ' + ref)
                ref = rule['url']
            citations.append(link(ref, label))
        place.update(note=note, sources=' · '.join(citations))

    # Baltimore city appears as both a place and a county equivalent in the target frame.
    if '24510' in places and places['24510'] == places.get('2404000'):
        places['2404000']['alias'] = '24510'
        del places['24510']

    def sort_key(pair):
        p = pair[1]
        return ('note' not in p, 'measure' not in p, p['name'], p['state'])

    cards = []
    for key, p in sorted(places.items(), key=sort_key):
        m, note = p.get('measure'), p.get('note')
        state = p['state']
        name = p['name'] + (', ' + state if len(key) != 2 else ' · State')
        status = p.get('coverage', 'Data center records')
        body = ''
        if note:
            status = note['status']
            body = f"<p>{escape(note['summary'])}</p><p>{escape(note['question'])}</p><p>{p['sources']}</p>"
            if note.get('tools'):
                body += '<details><summary>Policy tools and limits</summary><p>' + escape(note['tools']) + '</p></details>'
        elif m:
            status = register_status(m)
            verified = [a for a in actions[m['measure_id']] if a['check'] == 'source_match']
            if verified:
                body = f"<p>Recorded scope · {escape(verified[0]['pauses'])}</p>"
                latest = verified[-1]
                if latest['action'] == 'amend':
                    body += f"<p>Update · {escape(latest['pauses'])}</p>"
                body += link(latest['url'], 'Latest matched source')
            else:
                body = '<p>The action record cannot confirm dates. Check the issuer’s final text and later votes.</p>'
        else:
            body = '<p>No pause entry here. Check the local code and latest agenda for the parcel’s jurisdiction.</p>'
        if note and note.get('tracker_id'):
            body += link(TRACKER_LINK.format(id=note['tracker_id']), 'Policy tracker reference')
        if m:
            body += history(actions[m['measure_id']])
            body += ' · '.join(link(url, 'Policy tracker reference') for url in m['tracker_links'])
        if state == 'VA' and key != '51':
            body += '<p><a href="#id=51">Virginia sound and water assessment law</a></p>'
        if state == 'NY' and key != '36':
            body += '<p><a href="#id=36">New York state agency review</a></p>'
        if state == 'TX' and key != '48':
            body += '<p><a href="#id=48">Texas agency permit pause</a></p>'
        if p.get('atlas'):
            url = 'index.html#' + urlencode(dict(state=state, id=key, scope='dc'))
            body += '<p>' + link(url, 'Data center records in the atlas') + '</p>'
        alias = escape(p.get('alias', ''))
        cards.append(f'<details class="place" data-key="{escape(key)}" data-alias="{alias}" data-state="{escape(state)}">'
                     f'<summary><strong>{escape(name)}</strong><span>{escape(status)}</span></summary>{body}</details>')

    template = (ROOT / 'templates/siting.html').read_text()
    return (template.replace('{{cards}}', ''.join(cards))
            .replace('{{reviewed}}', REVIEW['reviewed'])
            .replace('{{measures}}', str(len(reg['measures']))).replace('{{reviews}}', str(len(REVIEW['places'])))
            .replace('{{coverage}}', f"{targets['numerator']} of {targets['denominator']}"))
