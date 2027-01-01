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
    badges = [(s['commits'] >= 100, '100 COMMITS'), (s['prs'] >= 100, '100 PRS'),
              (n >= 50, '50 MERGES'), (s['contribs'] >= 10, '10 OTHER REPOS')]
    for index, (earned, text) in enumerate(badges):
        x = 42 + 233*index
        color = GOLD if earned else '#807299'
        out += [f'<path transform="translate({x} 300)" fill="{color}" d="M8 0h18v5h6v18h-6v5h-5v7h-8v-7H8v-5H2V5h6z"/>',
                f'<path transform="translate({x} 300)" d="M9 14l6 6L26 8" fill="none" stroke="#251c4b" stroke-width="4"/>' if earned else '',
                caption(x+44,323,text,14,color,'start')]
    return panel('Player profile. One level per ten public merges, starting at level one.', 354, out)


def update(s, login, api):
    (ROOT/'player.svg').write_text(profile(s))
    scene = 'day' if 6 <= datetime.now(IST).hour < 18 else 'night'
    (ROOT/'scene.jpg').write_bytes((ROOT/(scene+'.jpg')).read_bytes())
    repos = api(f"users/{login}/repos?per_page=100&type=owner", "--paginate", "--slurp")
    events = api(f"users/{login}/events/public?per_page=100")
    (ROOT/"analytics.svg").write_text(analytics(s, [r for page in repos for r in page], events))
    today = datetime.now(IST).date()
    response = api('search/issues', '--method', 'GET', '-f',
                   f'q=author:{login} is:pr is:merged is:public',
                   '-f', 'sort=updated', '-f', 'order=desc', '-F', 'per_page=50')
    if not response.get('incomplete_results', True):
        (ROOT/'journal.svg').write_text(journal(events, response['items'], today))
    (ROOT/'save.svg').write_text(footer(events, today))


def snake_frames(days):
    """Sweep the seven rows from the bottom, ending on the newest day."""
    from collections import deque
    body = deque([(-3, 6), (-2, 6), (-1, 6)])
    route = [(x, y) for y in range(6, -1, -1)
             for x in (range(52) if y % 2 == 0 else reversed(range(52)))]
    route.append((52, 0))
    for x, y in route:
        if not days[x*7+y]:
            body.popleft()
        body.append((x, y))
        yield tuple(body)


def snake_map(days, palette):
    # Each square has one continuous visit. Record its entry and exit so
    # the SVG needs only one short animation per cell, regardless of length.
    frames = list(snake_frames(days))
    visits, heads, angles = {}, [], []
    previous = (-1, 6)
    for tick, body in enumerate(frames, 1):
        for cell in body:
            visits.setdefault(cell, [tick, tick])[1] = tick
        x, y = body[-1]
        heads.append(f'{37+17*x} {712+17*y}')
        angles.append('-90' if y != previous[1] else '180' if x < previous[0] else '0')
        previous = x, y
    # Hold the completed board briefly, clear the tail, then restart.
    hold, pause = 10, 12
    total = len(frames) + hold + pause
    end = len(frames) + hold + 1
    timing = f'dur="{total*0.09:.2f}s" calcMode="discrete" repeatCount="indefinite"'
    out = ['<g id="contribution-snake">']
    for (x, y), (start, last) in visits.items():
        if x < 0:
            continue
        base = palette[min(4, days[x*7+y].bit_length())]
        stop = end if last == len(frames) else last + 1
        empty = palette[0]
        out.append(f'<rect x="{30+17*x}" y="{705+17*y}" width="14" height="14" fill="{base}">'
                   f'<animate attributeName="fill" {timing} keyTimes="0;{start/total:.7f};{stop/total:.7f}" '
                   f'values="{base};#ffbf40;{empty}"/></rect>')
    heads = ['20 814'] + heads + [heads[-1]]*hold + ['-50 -50']*pause
    angles = ['0'] + angles + [angles[-1]]*(hold+pause)
    out.append(f'<g transform="translate(20 814)"><animateTransform attributeName="transform" type="translate" {timing} values="{";".join(heads)}"/>'
               f'<g><animateTransform attributeName="transform" type="rotate" {timing} values="{";".join(angles)}"/>'
               '<path fill="#fff082" d="M-8 -8h14v2h2v12h-2v2h-14Z"/>'
               '<path fill="#251c4b" d="M1 -6h4v4H1zM1 2h4v4H1z"/>'
               '<path fill="#ff719f" d="M8 -1h4v-2h2v3h-2v2H8Z"/></g></g></g>')
    return ''.join(out)


def analytics(s, repos, events):
    from collections import Counter
    n, days = s['merged'], s['days']
    goals = [100, 250, 500, 1000]
    if n >= 1000:
        goals += [(n//500+1)*500]
    target = next(g for g in goals if g > n)
    out = [caption(480, 41, 'OPEN SOURCE MILESTONES', 23),
           caption(480, 78, f'{n} MERGED / NEXT GOAL {target}', 16, GOLD)]
    track = 844
    out += [box(58, 133, track, 10, '#534786'),
            box(58, 133, round(track*n/goals[-1]), 10, GOLD)]
    for g in goals:
        x = 58+round(track*g/goals[-1])
        out += [box(x, 101, 4, 42, CREAM), box(x+4, 101, 22, 14, BLUE if g > n else GOLD),
                caption(x, 172, str(g), 16)]
    x = 58+round(track*n/goals[-1])
    out.append(f'<path fill="#ff83a6" d="M{x-10} 127h20v20h-20z" stroke="#130f2d" stroke-width="3"/>')
    out += [box(18, 194, 454, 208), box(488, 194, 454, 208),
            caption(245, 228, 'PRIMARY LANGUAGES', 16, BLUE),
            caption(715, 228, 'CONTRIBUTIONS', 16, PINK)]
    langs = Counter(r['language'] for r in repos if not r['private'] and not r['fork'] and r.get('language'))
    for k,(name, count) in enumerate(langs.most_common(4)):
        y = 262+30*k
        name = ''.join(c for c in name.upper() if c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 +.-')[:14]
        out += [caption(36, y, name, 14, CREAM, 'start'), box(202, y-11, 189, 12, '#473579'),
                box(202, y-11, round(189*count/sum(langs.values())), 12, [GOLD,BLUE,PINK,'#74e8bd'][k]),
                caption(450, y, str(count), 14, CREAM, 'end')]
    out.append(caption(245, 386, 'PUBLIC NON-FORK REPO COUNTS', 12))
    totals = [sum(days[-7:]),sum(days[-14:-7])]
    for k,label in enumerate(['LAST 7 DAYS', 'PRIOR 7 DAYS']):
        y = 268+67*k
        out += [caption(515,y,label,16,CREAM,'start'),caption(910,y,str(totals[k]),16,GOLD,'end'),
                box(515,y+13,395,15,'#473579'),box(515,y+13,round(395*totals[k]/max(1,*totals)),15,[BLUE,PINK][k])]
    hours = Counter()
    for event in events:
        dt = datetime.fromisoformat(event['created_at'].replace('Z','+00:00')).astimezone(IST)
        hours[dt.weekday(),dt.hour] += 1
    out.append(caption(480, 446, f'PUBLIC ACTIVITY / LAST {len(events)} EVENTS / IST',16))
    palette = ['#302758','#614599','#995dd2','#ec729f','#ffce66']
    for j,day in enumerate('MON TUE WED THU FRI SAT SUN'.split()):
        out.append(caption(61,480+j*20,day,12))
        for h in range(24):
            out.append(box(98+h*35,467+j*20,31,16,palette[min(4,hours[j,h].bit_length())]))
    for h in range(0,24,3):
        out.append(caption(114+35*h,630,f'{h:02}H',12))
    out.append(caption(480,679,'CONTRIBUTION MAP / 365 DAYS',16,BLUE))
    out.append(snake_map(days, palette))
    return panel('Merged PRs, repository languages, weekly contributions and public event hours in IST',850,out)


def journal(events, items, today):
    """Use public event timestamps, not inferred hours or private activity."""
    out = [caption(250, 46, 'DAILY QUESTS / IST', 16, GOLD),
           caption(716, 46, 'BOSS BATTLE', 16, PINK),
           picture('dragon', 505, 63, 419, 137),
           caption(716, 226, 'NEXT CHALLENGE / INTEGRATION TESTS', 12)]
    times = [(datetime.fromisoformat(e['created_at'].replace('Z','+00:00')).astimezone(IST).date(), e) for e in events]
    tasks = [('PushEvent','PUSH CODE'), ('PullRequestEvent','OPEN A PR'),
             ('PullRequestReviewEvent','REVIEW A PR'), ('IssuesEvent','OPEN AN ISSUE')]
    for j,(kind,label) in enumerate(tasks):
        done = any(d == today and e['type']==kind and
                   (kind not in ('PullRequestEvent','IssuesEvent') or e['payload'].get('action')=='opened')
                   for d,e in times)
        y = 70+j*40
        out += [box(36,y,425,34),box(49,y+7,20,20,BLUE if done else '#67568a'),
                caption(88,y+24,label,16,CREAM,'start')]
        if done:
            out.append(f'<path d="M52 {y+16}l5 5 10-11" stroke="#130f2d" stroke-width="4" fill="none"/>')
    out += [caption(480,266,'BASED ON THE LAST 100 PUBLIC EVENTS',12,BLUE),
            caption(480,316,'RECENT MERGES',23,GOLD)]
    merged = sorted([it for it in items if it.get('pull_request',{}).get('merged_at')],
                    key=lambda it: it['pull_request']['merged_at'], reverse=True)
    for j,it in enumerate(merged[:3]):
        y = 338+48*j
        repo = it['html_url'].split('/')[3:5]
        slug = '/'.join(repo).upper().replace('_','-')
        slug = ''.join(c for c in slug if c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789./-')[:43]
        stamp = datetime.fromisoformat(it['pull_request']['merged_at'].replace('Z','+00:00')).astimezone(IST)
        out += [box(30,y,900,41),caption(48,y+27,slug,16,BLUE,'start'),
                caption(691,y+27,'PR '+str(int(it['number'])),16),
                caption(910,y+27,stamp.strftime('%d %b'),16,PINK,'end')]
    return panel('Daily quests and recent public merges',499,out)


def footer(events, today):
    last = max((datetime.fromisoformat(e['created_at'].replace('Z','+00:00')).astimezone(IST).date()
                for e in events), default=None)
    stamp = 'TODAY' if last == today else last.strftime('%d %b %Y') if last else 'UNKNOWN'
    return panel('Game saved',222,[picture('walk',10,10,455,202),
                 caption(710,94,'GAME SAVED',23,GOLD),
                 caption(710,142,'LAST PUBLIC EVENT / '+stamp,16,BLUE)])
