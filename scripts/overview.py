"""Render public account totals and the last 365 GitHub calendar days."""
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET


def streaks(days):
    if len(days) != 365 or any(type(n) is not int or n < 0 for n in days):
        raise ValueError("Invalid calendar")
    best = run = 0
    for n in days[:-1]:
        run = run + 1 if n else 0
        best = max(best, run)
    # Today can still receive contributions.
    run += int(days[-1] > 0)
    return max(best, run), run


def render(name, stats):
    s = stats
    days = s['days']
    best, current = streaks(days)
    if any(type(n) is not int or n < 0 for k, n in s.items() if k != 'days'):
        raise ValueError("Invalid counts")
    p, m, o = s['prs'], s['merged'], s['open_prs']
    i, active = s['issues'], s['open_issues']
    closed = p - m - o
    if closed < 0 or i < active:
        raise ValueError("Inconsistent search counts")
    rate = f'{m/p:.0%}' if p else '—'
    cyan, pink, mint, gold = '#83deff', '#ff83a6', '#74e8bd', '#ffc36e'
    white, muted, line = '#fff0cc', '#d6c6ff', '#685597'
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="356" viewBox="0 0 960 356" role="img" aria-labelledby="title desc">',
           f'<title id="title">{escape(name)}\'s GitHub Stats</title>',
           f'<desc id="desc">Public activity. {p} pull requests, {m} merged. Streaks, peak and average use the last 365 calendar days.</desc>',
           '<defs><linearGradient id="ring" x2="1" y2="1"><stop stop-color="#ffc36e"/><stop offset="1" stop-color="#ff83a6"/></linearGradient></defs>',
           '<g font-family="Segoe UI, Liberation Sans, sans-serif">']
    add = out.append

    def rect(x, y, w, h, fill, r=0, stroke='none'):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="0" fill="{fill}" stroke="{stroke}"/>')

    def label(x, y, value, size=12, color=muted, anchor='start', key=''):
        family = "DejaVu Sans Mono, monospace" if size >= 16 else "Liberation Sans, sans-serif"
        attr = f' data-testid="{key}"' if key else ''
        add(f'<text x="{x}" y="{y}" font-size="{size}" font-family="{family}" fill="{color}" font-weight="600" text-anchor="{anchor}"{attr}>{escape(str(value))}</text>')

    rect(1, 1, 958, 354, '#130f2d', 16, line)
    add('<path fill="#ff83a6" d="M20 24h3v-3h6v3h3v-3h6v3h3v6h-3v3h-3v3h-3v3h-3v-3h-3v-3h-3v-3h-3z"/>')
    label(52, 34, 'GITHUB  /  OVERVIEW', 16, white)
    rect(741, 16, 194, 26, '#251c4b', 13, '#74e8bd')
    label(838, 33, 'PUBLIC REPOSITORIES', 12, mint, 'middle')
    rect(24, 54, 912, 1, line)
    cards = [
        ('COMMITS', 'commits', 'Public commit search', cyan, 'M0 8h4m8 0h4M4 8a4 4 0 1 0 8 0 4 4 0 1 0-8 0'),
        ('PULL REQUESTS', 'prs', f'{m:,} merged  ·  {rate} merge rate', pink, 'M3 2v12M8 4h3q3 0 3 3v7M11 1 8 4l3 3'),
        ('REVIEWS & ISSUES', 'combined', f"{s['reviews']:,} PRs reviewed  ·  {i:,} issues", mint, 'M1 8a7 7 0 1 0 14 0 7 7 0 1 0-14 0M7 8h2'),
        ('OWNED REPOS', 'repos', f"{s['stars']:,} stars  ·  {s['contribs']:,} other repos¹", gold, 'M2 13V2h12v12H3a2 2 0 0 1 0-4h11')]
    values = dict(s, combined=s['reviews'] + i)
    for j, (title, key, note, color, icon) in enumerate(cards):
        x = 24 + 231*j
        rect(x, 69, 219, 112, '#251c4b', 12, line)
        rect(x+10, 69, 199, 3, color, 1.5)
        label(x+15, 96, title)
        add(f'<path d="{icon}" transform="translate({x+186} 83)" stroke="{color}" stroke-width="1.7" fill="none" stroke-linecap="round"/>')
        label(x+15, 135, f'{values[key]:,}', 32, white, key=key)
        label(x+15, 161, note, 13, '#dfdcff')

    rect(24, 195, 450, 128, '#251c4b', 12, line)
    rect(486, 195, 450, 128, '#251c4b', 12, line)
    for y, title, counts, colors in [
            (224, 'Pull requests', [(m, 'merged'), (o, 'open'), (closed, 'closed')], [pink, cyan, muted]),
            (281, 'Issues', [(i-active, 'closed'), (active, 'open')], [mint, cyan])]:
        label(42, y, title, 14, white)
        label(455, y, '  ·  '.join(f'{v:,} {k}' for v, k in counts), 13, muted, 'end')
        total = sum(v for v, _ in counts)
        rect(42, y+12, 413, 9, line, 4)
        x = 42
        for (v, _), color in zip(counts, colors):
            if v:
                w = 413*v/total
                rect(x, y+12, w, 9, color, min(3, w/2))
                x += w
        for offset in range(14, 413, 14):
            rect(42+offset, y+12, 2, 9, '#251c4b')

    add(f'<circle cx="549" cy="259" r="43" fill="none" stroke="{line}" stroke-width="8"/>')
    if m:
        add(f'<circle cx="549" cy="259" r="43" fill="none" stroke="url(#ring)" stroke-width="8" stroke-dasharray="{270.177*m/p:.3f} 271" transform="rotate(-90 549 259)"/>')
    label(549, 261, rate, 23, white, 'middle')
    label(549, 279, 'MERGED', 10, muted, 'middle')
    rect(610, 211, 1, 96, line)
    for x, y, title, value, color in [
            (630, 221, 'LONGEST STREAK', best, cyan),
            (784, 221, 'CURRENT STREAK', current, mint),
            (630, 276, 'PEAK DAY', f'{max(days):,}', pink),
            (784, 276, 'DAILY AVERAGE', f'{sum(days)/365:.2f} / day', gold)]:
        label(x, y, title)
        label(x, y+23, f"{value} day{'s' if value != 1 else ''}" if isinstance(value, int) else value, 18, color)
    label(25, 343, '¹ Other repositories contributed to')
    label(935, 343, 'Streaks, peak and average use GitHub contributions over 365 days', 12, muted, 'end')
    add('</g></svg>')
    svg = '\n'.join(out) + '\n'
    ET.fromstring(svg)
    return svg
