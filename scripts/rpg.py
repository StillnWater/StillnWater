"""Profile game panels. Only public GitHub totals determine rank."""
import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
from overview import pixel_label

ROOT = Path(__file__).resolve().parents[1] / 'assets' / 'rpg'
IST = timezone(timedelta(hours=5, minutes=30))
CREAM, GOLD, BLUE, PINK = '#fff0cc', '#ffca57', '#83deff', '#ff83a6'


def caption(x, y, text, size=16, color=CREAM, align='middle'):
    return pixel_label(x, y, text, size, color, align, '')


def box(x, y, w, h, c='#251c4b'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'


def picture(name, x, y, w, h):
    encoded = base64.b64encode((ROOT / (name + '.jpg')).read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/jpeg;base64,{encoded}"/>'


def panel(title, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="{height}" viewBox="0 0 960 {height}" role="img">'
            f'<title>{title}</title>' + box(0, 0, 960, height, '#130f2d') +
            f'<rect x="3" y="3" width="954" height="{height-6}" rx="12" stroke="#9472db" stroke-width="4" fill="none"/>' + ''.join(body) + '</svg>\n')


def profile(s):
    n = s['merged']
    levels = [(0,'D'), (10,'C'), (25,'B'), (50,'A'), (100,'S'), (200,'S+'), (500,'SS'), (1000,'LEGENDARY')]
    rank = max(item for item in levels if item[0] <= n)[1]
    goal = next((k for k, _ in levels if k > n), (n//500+1)*500)
    out = [picture('player', 15, 15, 184, 188),
           caption(330, 58, f'LEVEL {1+n//10}', 23, GOLD),
           caption(330, 110, 'RANK '+rank, 23, PINK),
           caption(330, 155, 'CUSTOM RANK', 14, BLUE),
           caption(699, 59, f'{n} / {goal} MERGES', 23),
           caption(699, 155, f'{goal-n} TO NEXT MILESTONE', 16, GOLD)]
    for j in range(30):
        out.append(box(461+16*j, 86, 13, 27, GOLD if j < int(30*n/goal) else '#443472'))
    for j, (key, label) in enumerate([('commits','COMMITS'), ('prs','PULL REQUESTS'), ('repos','REPOS'), ('contribs','OTHER REPOS')]):
        x = 130+233*j
        out += [box(x-109, 212, 218, 62), caption(x, 239, str(s[key]), 16, BLUE), caption(x, 261, label, 12)]
    return panel('Player profile. One level per ten public merges, starting at level one.', 292, out)


def update(s):
    (ROOT/'player.svg').write_text(profile(s))
    scene = 'day' if 6 <= datetime.now(IST).hour < 18 else 'night'
    (ROOT/'scene.jpg').write_bytes((ROOT/(scene+'.jpg')).read_bytes())
