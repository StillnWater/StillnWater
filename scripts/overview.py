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


# Seven rows per glyph, five bits per row. Paths work without external fonts.
GLYPHS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", """
0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e 1f10101e10101f
1f10101e101010 0f10101711110f 1111111f111111 1f04040404041f 0702020212120c
11121418141211 1010101010101f 111b1515111111 11191513111111 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404
1111111111110e 11111111110a04 1111111515150a 11110a040a1111 11110a04040404
1f01020408101f 
0e1b1b1b1b1b0e 040c1c0404041f 1e03030e18181f 1e03030e03031e 060e16161f0606
1f18181e03031e 0e18181e1b1b0e 1f0303060c0c0c 0e1b1b0e1b1b0e 0e1b1b0f03030e
""".split()))
GLYPHS["+"] = "0004041f040400"
GLYPHS.update({"%": "19190204081313", ".": "00000000000606", ",": "00000000060604",
               "·": "00000606000000", "/": "01010204081010", "&": "0c12140c15120d",
               "—": "0000001f000000", "-": "0000000e000000", "¹": "040c040e000000"})


def pixel_label(x, y, value, size, color, anchor, key):
    text = str(value).upper()
    cursor, parts = 0, []
    for char in text:
        if char == ' ':
            cursor += 3
            continue
        rows = bytes.fromhex(GLYPHS[char])
        for row, bits in enumerate(rows):
            for col in range(5):
                if bits & (16 >> col):
                    parts.append(f'M{cursor+col} {row}h1v1h-1Z')
        cursor += 6
    width = max(cursor-1, 1)
    height = {32: 28, 23: 18, 18: 15, 16: 14, 14: 11, 13: 10, 12: 10, 10: 8}[size]
    limit = {32: 187, 23: 68 if x == 549 else 440, 18: 137, 13: 300 if anchor == 'end' else 191}.get(size, 500)
    scale = min(height/7, limit/width)
    left = x - width * scale * {'start': 0, 'middle': .5, 'end': 1}[anchor]
    attr = f' data-testid="{key}"' if key else ''
    return (f'<path fill="{color}" transform="translate({left:.2f} {y-height}) scale({scale:.4f} {height/7:.4f})"'
            f' aria-label="{escape(str(value))}"{attr} d="{"".join(parts)}"/>')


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
        add(pixel_label(x, y, value, size, color, anchor, key))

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
    label(935, 343, 'Over 365 days', 12, muted, 'end')
    add('</g></svg>')
    svg = '\n'.join(out) + '\n'
    ET.fromstring(svg)
    return svg

