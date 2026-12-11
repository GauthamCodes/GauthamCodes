# Draws my real GitHub contribution graph, with a small warehouse robot that
# drives a nearest-neighbour tour over every green day and clears it, then
# drives home while the graph grows back. Runs daily in GitHub Actions.
# Standard library only. Output: grid-{wide,mobile}-{dark,light}.svg
import json, os, datetime, urllib.request

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
OUT = os.environ.get('OUT_DIR', 'out')
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

if os.environ.get('DATA_FILE'):
    cal = json.load(open(os.environ['DATA_FILE']))
else:
    q = {'query': 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}',
         'variables': {'l': LOGIN}}
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps(q).encode(),
                                 headers={'Authorization': 'bearer ' + os.environ['GH_TOKEN'], 'Content-Type': 'application/json'})
    cal = json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']
weeks_all = cal['weeks']
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
PAL = {
    'dark': dict(bg='#0B0D10', line='#242B35', ink='#EEF1F4', ink2='#A6AFBA', ink3='#848E9A', accent='#FF6A2B', cyan='#4FD1C5', body='#E6E9ED',
                 lv=['#161B22', '#0E4429', '#006D32', '#26A641', '#39D353']),
    'light': dict(bg='#F6F5F1', line='#E0DDD5', ink='#111418', ink2='#4A525C', ink3='#646D77', accent='#E2500F', cyan='#0E8C80', body='#2A2F36',
                  lv=['#EBEDF0', '#9BE9A8', '#40C463', '#30A14E', '#216E39'])}
alld = [d for w in weeks_all for d in w['contributionDays']]
today_n = alld[-1]['contributionCount'] if alld else 0
streak = 0
for d in alld[::-1][(1 if today_n == 0 else 0):]:
    if d['contributionCount'] == 0: break
    streak += 1
run = best_run = 0
for d in alld:
    run = run + 1 if d['contributionCount'] else 0; best_run = max(best_run, run)
year_total = cal.get('totalContributions', sum(d['contributionCount'] for d in alld))
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']

for layout in ('wide', 'mobile'):
    weeks = weeks_all if layout == 'wide' else weeks_all[-26:]
    days = [d for w in weeks for d in w['contributionDays']]
    total = sum(d['contributionCount'] for d in days)
    nz = sorted(d['contributionCount'] for d in days if d['contributionCount'] > 0)
    cuts = [nz[int(len(nz) * f)] if nz else 1 for f in (0.25, 0.5, 0.75)]
    W = 880 if layout == 'wide' else 480
    pitch, cs = (14.2, 11.2) if layout == 'wide' else (15.3, 12.3)
    x0, y0 = (96, 150) if layout == 'wide' else (56, 172)
    C = lambda c, r: (x0 + c*pitch + cs/2, y0 + r*pitch + cs/2)
    cells = []
    for ci, w in enumerate(weeks):
        for d in w['contributionDays']:
            n = d['contributionCount']
            cells.append((ci, d['weekday'], n, 0 if n == 0 else 1 + sum(n > c for c in cuts), d['date']))
    green = [k for k in cells if k[2] > 0]
    dock = (40 if layout == 'wide' else 29, y0 + 3*pitch + cs/2)
    # nearest-neighbour tour, Manhattan moves (x first, then y)
    pos = dock; left = list(green); tour = []; pts = [dock]; dist = 0.0; eat = []
    while left:
        k = min(left, key=lambda k: abs(C(k[0], k[1])[0] - pos[0]) + abs(C(k[0], k[1])[1] - pos[1]))
        left.remove(k); tx, ty = C(k[0], k[1])
        if tx != pos[0]: pts.append((tx, pos[1]))
        if ty != pos[1]: pts.append((tx, ty))
        dist += abs(tx - pos[0]) + abs(ty - pos[1]); eat.append((k, dist)); pos = (tx, ty)
    tour_len = dist
    ret_len = abs(pos[0] - dock[0]) + abs(pos[1] - dock[1])
    pts += [(dock[0], pos[1]), dock] if pos[1] != dock[1] else [dock]
    E = max(12.0, min(30.0 if layout == 'wide' else 20.0, tour_len / 26)); R = 3.2; T = E + R + 1.6
    a = tour_len / (tour_len + ret_len) if tour_len + ret_len else 1
    f = lambda t: f'{t / T:.4f}'
    mp = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
    texts = []
    if layout == 'wide':
        texts += [('CONTRIBUTION GRAPH', 'monob', 11, 54, 34, 'accent', 'start', .14),
                  ('My real contribution graph, cleared by a robot.', 'disp', 21, 40, 68, 'ink', 'start', -.01),
                  (f'Every green square is a real day. It visits all {len(green)} of them,', 'sans', 12.5, 40, 92, 'ink2', 'start', 0),
                  ('then the graph grows back. Refreshed every 5 minutes.', 'sans', 12.5, 40, 110, 'ink2', 'start', 0)]
        for i, (num, lab, col) in enumerate(((f'{year_total:,}', 'past year', 'ink'), (f'{streak}', 'day streak', 'accent'), (f'{today_n}', 'today', 'cyan'))):
            texts += [(num, 'disp', 24, 840 - i*96, 90, col, 'end', -.02), (lab, 'mono', 10, 840 - i*96, 108, 'ink3', 'end', .04)]
    else:
        texts += [('CONTRIBUTION GRAPH', 'monob', 12, 38, 34, 'accent', 'start', .14),
                  ('My real graph, cleared', 'disp', 23, 24, 70, 'ink', 'start', -.01),
                  ('by a robot.', 'disp', 23, 24, 98, 'ink', 'start', -.01),
                  (f'Last 6 months. It visits all {len(green)} green days.', 'sans', 14.5, 24, 126, 'ink2', 'start', 0)]
    # month labels
    last = None
    for ci, w in enumerate(weeks):
        m = int(w['contributionDays'][0]['date'][5:7])
        if m != last and ci < len(weeks) - 2:
            texts.append((MONTHS[m - 1], 'mono', 10 if layout == 'wide' else 11, x0 + ci*pitch, y0 - 10, 'ink3', 'start', .04))
        last = m
    for r, lab in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')) if layout == 'wide' else ():
        texts.append((lab, 'mono', 10 if layout == 'wide' else 11, x0 - 8, y0 + r*pitch + cs*.8, 'ink3', 'end', 0))
    gy = y0 + 7*pitch + 26
    bar_x, bar_w = (40, 520) if layout == 'wide' else (24, W - 48)
    by = gy + (6 if layout == 'wide' else 6)
    if layout == 'wide':
        texts += [('collected', 'mono', 10.5, bar_x, by + 26, 'ink3', 'start', .04),
                  (f'{total:,} contributions  ·  {len(green)} days', 'mono', 10.5, bar_x + bar_w, by + 26, 'ink2', 'end', 0),
                  ('Less', 'mono', 10, W - 40 - 5*15 - 8, by + 9, 'ink3', 'end', 0), ('More', 'mono', 10, W - 32, by + 9, 'ink3', 'start', 0)]
        H = by + 52
    else:
        texts += [('collected', 'mono', 12, bar_x, by + 28, 'ink3', 'start', .04),
                  (f'{total:,} in 6 months', 'mono', 12, bar_x + bar_w, by + 28, 'ink2', 'end', 0)]
        sy = by + 76
        for i, (num, lab, col) in enumerate(((f'{year_total:,}', 'past year', 'ink'), (f'{streak}', 'day streak', 'accent'), (f'{today_n}', 'today', 'cyan'))):
            texts += [(num, 'disp', 26, bar_x + i*(bar_w / 3), sy, col, 'start', -.02), (lab, 'mono', 11, bar_x + i*(bar_w / 3), sy + 20, 'ink3', 'start', .04)]
        H = sy + 44
    # progress samples
    acc = 0; samp = [(0.0, 0.0)]
    for i, (k, dd) in enumerate(eat):
        acc += k[2]
        if i % max(1, len(eat) // 40) == 0 or i == len(eat) - 1: samp.append((dd / tour_len * E if tour_len else 0, acc / max(total, 1)))
    for theme, pal in PAL.items():
        o = []
        for (c, r, n, lv, date) in cells:
            x, y = x0 + c*pitch, y0 + r*pitch
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="2.5" fill="{pal["lv"][lv]}"')
            if n:
                t = next(dd for kk, dd in eat if kk[:2] == (c, r)) / tour_len * E
                rg = E + 0.25 + c / max(1, len(weeks)) * (R - 0.4)
                o.append(f'><animate attributeName="fill" values="{pal["lv"][lv]};{pal["lv"][lv]};{pal["cyan"]};{pal["lv"][0]};{pal["lv"][0]};{pal["lv"][lv]};{pal["lv"][lv]}" '
                         f'keyTimes="0;{f(t)};{f(t + .1)};{f(t + .45)};{f(rg)};{f(rg + .3)};1" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')
            else:
                o.append('/>')
        grid_svg = ''.join(o)
        L = tour_len + ret_len
        trail = (f'<path d="{mp}" fill="none" stroke="{pal["cyan"]}" stroke-width="1.6" stroke-linejoin="round" stroke-dasharray="{L:.0f} {L:.0f}" opacity=".55">'
                 f'<animate attributeName="stroke-dashoffset" values="{L:.0f};{L * (1 - a):.0f};0;0" keyTimes="0;{f(E)};{f(E + R)};1" dur="{T:.2f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values=".55;.55;0;0" keyTimes="0;{f(E)};{f(E + R)};1" dur="{T:.2f}s" repeatCount="indefinite"/></path>')
        s = 1.0 if layout == 'wide' else 1.1
        robot = (f'<g><g transform="scale({s})">'
                 f'<path d="M7 0L30 -9A31 31 0 0 1 30 9Z" fill="{pal["cyan"]}" class="sw"/>'
                 f'<rect x="-9" y="-9.5" width="5" height="3.5" rx="1.2" fill="#111"/><rect x="3" y="-9.5" width="5" height="3.5" rx="1.2" fill="#111"/>'
                 f'<rect x="-9" y="6" width="5" height="3.5" rx="1.2" fill="#111"/><rect x="3" y="6" width="5" height="3.5" rx="1.2" fill="#111"/>'
                 f'<rect x="-10" y="-7.5" width="20" height="15" rx="4" fill="{pal["body"]}" stroke="{pal["bg"]}" stroke-width="1.2"/>'
                 f'<rect x="-6" y="-4.5" width="9" height="9" rx="1.5" fill="{pal["accent"]}"/><circle cx="6" cy="0" r="2.3" fill="{pal["cyan"]}"/></g>'
                 f'<animateMotion path="{mp}" keyPoints="0;{a:.4f};1;1" keyTimes="0;{f(E)};{f(E + R)};1" calcMode="linear" rotate="auto" dur="{T:.2f}s" repeatCount="indefinite"/></g>')
        dockp = f'<rect x="{dock[0] - 13:.1f}" y="{dock[1] - 13:.1f}" width="26" height="26" rx="6" fill="none" stroke="{pal["accent"]}" stroke-width="1.5" stroke-dasharray="3 3" opacity=".8"/>'
        vals = ';'.join(f'{bar_w * p:.1f}' for _, p in samp) + f';{bar_w:.1f};{bar_w:.1f}'
        kts = ';'.join(f(t) for t, _ in samp) + f';{f(E + R)};1'
        bar = (f'<rect x="{bar_x}" y="{by}" width="{bar_w}" height="8" rx="4" fill="{pal["lv"][0]}"/>'
               f'<rect x="{bar_x}" y="{by}" width="0" height="8" rx="4" fill="{pal["lv"][3]}"><animate attributeName="width" values="{vals}" keyTimes="{kts}" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')
        if layout == 'wide':
            bar += ''.join(f'<rect x="{W - 40 - (5 - i)*15:.0f}" y="{by:.0f}" width="11" height="11" rx="2.5" fill="{pal["lv"][i]}"/>' for i in range(5))
        used = {}; tsvg = []
        for s_, font, size, x, y, col, anchor, ls in texts:
            gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls*100 for ch in s_) - ls*100
            sc = size/100; xx = x - (adv*sc if anchor == 'end' else adv*sc/2 if anchor == 'middle' else 0)
            pen = 0; parts = []
            for ch in s_:
                g = gl.get(ch, gl[' '])
                if g[1]:
                    gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
                pen += g[0] + ls*100
            tsvg.append(f'<g transform="translate({xx:.1f} {y:.1f}) scale({sc:.4f})" fill="{pal[col]}">' + ''.join(parts) + '</g>')
        defs = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items())
        css = ('<style>@keyframes sw{0%,100%{opacity:.08}50%{opacity:.3}}.sw{animation:sw 1.1s ease-in-out infinite}'
               '@keyframes pu{0%,100%{opacity:1}50%{opacity:.25}}.pu{animation:pu 2s ease-in-out infinite}</style>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" '
               f'aria-label="My real GitHub contribution graph: {year_total} contributions in the last year, a {streak}-day streak, {today_n} today. A small robot drives a nearest-neighbour tour over every green day, clears it, and the graph grows back as it returns to its dock.">'
               f'{css}<defs>{defs}</defs>'
               f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1:.0f}" rx="16" fill="{pal["bg"]}" stroke="{pal["line"]}"/>'
               f'<circle cx="{45 if layout == "wide" else 29}" cy="{30 if layout == "wide" else 29.5}" r="4" fill="{pal["accent"]}" class="pu"/>'
               + dockp + grid_svg + trail + robot + bar + ''.join(tsvg) + '</svg>')
        open(os.path.join(OUT, f'grid-{layout}-{theme}.svg'), 'w').write(svg)
    print(layout, 'green', len(green), 'tour', round(tour_len), 'E', round(E, 1), 'T', round(T, 1))
