#!/usr/bin/env python3
"""Build the Premier League form-curves page.

1. Downloads one results CSV per season from football-data.co.uk (cached in
   data/raw/, so a second run is offline and instant).
2. Derives, per club: every match as a date + points won + the club's place in
   the live table after that matchday.
3. Injects the derived JSON into page.template.html and writes index.html.

Standard library only. Run: python3 build.py
"""

import collections
import csv
import datetime
import json
import os
import re
import urllib.request

SEASONS = ['0607', '0708', '0809', '0910', '1011', '1112', '1213', '1314',
           '1415', '1516', '1617', '1718', '1819', '1920', '2021', '2122',
           '2223', '2324', '2425', '2526']
URL = 'https://www.football-data.co.uk/mmz4281/%s/E0.csv'
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'data', 'raw')


def season_label(s):
    return '20%s/%s' % (s[:2], s[2:])


def fetch(s):
    path = os.path.join(RAW, 'E0_%s.csv' % s)
    if not os.path.exists(path):
        os.makedirs(RAW, exist_ok=True)
        print('downloading', season_label(s))
        urllib.request.urlretrieve(URL % s, path)
    return path


def parse_date(d):
    # football-data.co.uk switched from dd/mm/yy to dd/mm/yyyy mid-archive
    fmt = '%d/%m/%Y' if len(d.split('/')[-1]) == 4 else '%d/%m/%y'
    return datetime.datetime.strptime(d, fmt).date()


def collect():
    """team -> [(date, points, season, position after that matchday)]"""
    rows = collections.defaultdict(list)
    season_dates = collections.defaultdict(list)

    for s in SEASONS:
        label = season_label(s)
        fixtures = []
        with open(fetch(s), encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                d = (r.get('Date') or '').strip()
                if not d or r.get('FTR') not in ('H', 'D', 'A'):
                    continue
                fixtures.append((parse_date(d), r['HomeTeam'].strip(), r['AwayTeam'].strip(),
                                 int(r['FTHG']), int(r['FTAG']), r['FTR']))

        by_date = collections.defaultdict(list)
        for f in fixtures:
            by_date[f[0]].append(f)

        table = collections.defaultdict(lambda: [0, 0, 0])   # team -> [points, gd, gf]
        for dt in sorted(by_date):
            played_today = []
            for _, h, a, hg, ag, res in by_date[dt]:
                hp, ap = (3, 0) if res == 'H' else ((0, 3) if res == 'A' else (1, 1))
                table[h][0] += hp; table[h][1] += hg - ag; table[h][2] += hg
                table[a][0] += ap; table[a][1] += ag - hg; table[a][2] += ag
                played_today += [(h, hp), (a, ap)]
            # Premier League tiebreak: points, then goal difference, then goals scored
            order = sorted(table.items(), key=lambda kv: (-kv[1][0], -kv[1][1], -kv[1][2]))
            pos = {t: i + 1 for i, (t, _) in enumerate(order)}
            for t, p in played_today:
                rows[t].append((dt, p, label, pos[t]))
            season_dates[label].append(dt)

    return rows, season_dates


def build_payload(rows, season_dates):
    epoch = min(d for v in rows.values() for d, _, _, _ in v)
    teams = []
    for name, ms in rows.items():
        ms.sort(key=lambda x: x[0])
        teams.append({
            'n': name,
            'd': [(d - epoch).days for d, _, _, _ in ms],   # day offset from epoch
            'p': [p for _, p, _, _ in ms],                  # points won
            'q': [q for _, _, _, q in ms],                  # live table position
            's': sorted({l for _, _, l, _ in ms}),          # seasons in the division
        })
    teams.sort(key=lambda t: -sum(t['p']) / len(t['p']))     # best points-per-game first
    seasons = [{'l': l, 'a': (min(v) - epoch).days, 'b': (max(v) - epoch).days}
               for l, v in sorted(season_dates.items())]
    return {'epoch': epoch.isoformat(), 'teams': teams, 'seasons': seasons}


HEAD_TAGS = re.compile(r'(<title>.*?</title>|<link rel="stylesheet".*?>|<style>.*?</style>)', re.S)


def wrap(page):
    """Wrap the artifact body in a standalone HTML document."""
    head = ''.join(HEAD_TAGS.findall(page))
    body = HEAD_TAGS.sub('', page).strip()
    return ('<!doctype html>\n<html lang="en">\n<head>\n'
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            + head + '\n</head>\n<body>\n' + body + '\n</body>\n</html>\n')


def main():
    rows, season_dates = collect()
    payload = build_payload(rows, season_dates)

    data_path = os.path.join(HERE, 'data', 'pl.json')
    with open(data_path, 'w') as f:
        json.dump(payload, f, separators=(',', ':'))

    with open(os.path.join(HERE, 'page.template.html')) as f:
        template = f.read()
    with open(data_path) as f:
        data = f.read()
    page = template.replace('__DATA__', data)

    # artifact.html is the page as Claude Artifacts want it: no <html>/<head>,
    # those are supplied by the host. index.html is the same page wrapped in a
    # standalone document, for GitHub Pages or opening the file directly.
    with open(os.path.join(HERE, 'artifact.html'), 'w') as f:
        f.write(page)
    with open(os.path.join(HERE, 'index.html'), 'w') as f:
        f.write(wrap(page))

    matches = sum(len(t['p']) for t in payload['teams']) // 2
    print('%d seasons, %d clubs, %d matches -> data/pl.json, index.html, artifact.html'
          % (len(payload['seasons']), len(payload['teams']), matches))


if __name__ == '__main__':
    main()
