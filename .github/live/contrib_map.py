# Draws the "live map" on the profile README: the last year of GitHub
# contributions as a warehouse floor, with A* planning a route across it.
# Runs daily in GitHub Actions. Standard library only.
import json, os, heapq, datetime, urllib.request

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
OUT = os.environ.get('OUT_DIR', 'out')
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

# ---------- contribution data
if os.environ.get('DATA_FILE'):
    cal = json.load(open(os.environ['DATA_FILE']))
else:
    q = {'query': 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}',
         'variables': {'l': LOGIN}}
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps(q).encode(),
                                 headers={'Authorization': 'bearer ' + os.environ['GH_TOKEN'], 'Content-Type': 'application/json'})
    cal = json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']
weeks = cal['weeks']
days = [d for w in weeks for d in w['contributionDays']]
total = cal.get('totalContributions', sum(d['contributionCount'] for d in days))
nz = sorted(d['contributionCount'] for d in days if d['contributionCount'] > 0)
cuts = [nz[int(len(nz) * f)] if nz else 1 for f in (0.25, 0.5, 0.75)]
grid = {}
for ci, w in enumerate(weeks):
    for d in w['contributionDays']:
        n = d['contributionCount']
        grid[(ci, d['weekday'])] = (d['date'], n, 0 if n == 0 else 1 + sum(n > c for c in cuts))
busiest = max(days, key=lambda d: d['contributionCount'])
streak = 0
for d in reversed(days):
    if d['contributionCount'] > 0: streak += 1
    elif streak == 0 and d is days[-1]: continue
    else: break
longest = run = 0
for d in days:
    run = run + 1 if d['contributionCount'] > 0 else 0
    longest = max(longest, run)
today = days[-1]['date']
stamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime('%d %b %Y, %H:%M IST')

G = json.load(open(os.path.join(HERE, 'glyphs.json')))
PAL = {
    'dark': dict(bg='#0B0D10', card='#141920', line='#242B35', ink='#EEF1F4', ink2='#A6AFBA', ink3='#848E9A', accent='#FF6A2B', cyan='#4FD1C5', good='#3DDC97',
                 floor='#151A21', floor_s='#10141A', lv=['#151A21', '#4A2614', '#8A3A14', '#D2561E', '#FF7A3D']),
    'light': dict(bg='#F6F5F1', card='#FFFFFF', line='#E0DDD5', ink='#111418', ink2='#4A525C', ink3='#646D77', accent='#E2500F', cyan='#0E8C80', good='#14915A',
                  floor='#E9E6DF', floor_s='#DAD6CD', lv=['#E9E6DF', '#F5CDB5', '#EF9F72', '#E7713A', '#D9480A']),
}
D = 16.0  # seconds per animation cycle

for layout in ('wide', 'mobile'):
    cols = sorted({c for c, r in grid})
    if layout == 'mobile': cols = cols[-26:]
    c0 = cols[0]
    W, cw, dx, dy, hs = (880, 14.2, 5.2, 10.5, 5.2) if layout == 'wide' else (480, 15.4, 5.4, 11.5, 6.0)
    ox = 44 + 6*dx; oy = 232 if layout == 'wide' else 236
    H = oy + 7*dy + 92
    cells = [(c, r) for c in cols for r in range(7) if (c, r) in grid]
    # ---------- A*: start at the oldest day, goal is today. Tall towers (level 3-4) are shelves to route around.
    start = min(cells); goal = max(cells, key=lambda k: grid[k][0])
    for blocked in (3, 99):
        openq = [(0, 0, start)]; came = {start: None}; gcost = {start: 0}; order = []; seen = set()
        while openq:
            f, g, cur = heapq.heappop(openq)
            if cur in seen: continue
            seen.add(cur); order.append(cur)
            if cur == goal: break
            for nb in ((cur[0]+1, cur[1]), (cur[0]-1, cur[1]), (cur[0], cur[1]+1), (cur[0], cur[1]-1)):
                if nb not in grid or nb[0] < c0 or (grid[nb][2] >= blocked and nb != goal): continue
                ng = g + 1 + grid[nb][2]
                if ng < gcost.get(nb, 1e9):
                    gcost[nb] = ng; came[nb] = cur
                    heapq.heappush(openq, (ng + abs(goal[0]-nb[0]) + abs(goal[1]-nb[1]), ng, nb))
        if goal in seen: break
    path = []
    k = goal
    while k is not None: path.append(k); k = came[k]
    path.reverse()
    # ---------- geometry (theme independent; colours are keys into PAL)
    shapes = []   # (svg element with {key} colour placeholders)
    texts = []    # (string, font, size, x, y, colour key, anchor, letter spacing em)
    P = lambda c, r: (ox + (c - c0)*cw - r*dx, oy + r*dy)
    for r in range(7):
        for c in cols:
            if (c, r) not in grid: continue
            x, y = P(c, r); lv = grid[(c, r)][2]; h = lv*hs
            w = cw - 2.2
            top = f'M{x:.1f} {y-h:.1f}h{w:.1f}l{-dx:.1f} {dy-1.6:.1f}h{-w:.1f}z'
            if lv == 0:
                shapes.append(f'<path d="{top}" fill="{{floor}}"/>')
            else:
                shapes.append(f'<path d="M{x-dx:.1f} {y+dy-1.6-h:.1f}h{w:.1f}v{h:.1f}h{-w:.1f}z" fill="{{lv{lv}}}" filter="url(#dk)"/>')
                shapes.append(f'<path d="M{x+w:.1f} {y-h:.1f}l{-dx:.1f} {dy-1.6:.1f}v{h:.1f}l{dx:.1f} {-dy+1.6:.1f}z" fill="{{lv{lv}}}" filter="url(#dk2)"/>')
                shapes.append(f'<path d="{top}" fill="{{lv{lv}}}"/>')
    # wavefront overlay: expanded cells light up in the order A* visited them
    n = len(order)
    for i, (c, r) in enumerate(order):
        x, y = P(c, r); h = grid[(c, r)][2]*hs; w = cw - 2.2
        shapes.append(f'<path class="e" style="animation-delay:{0.4 + 3.2*i/max(1, n):.2f}s" d="M{x:.1f} {y-h:.1f}h{w:.1f}l{-dx:.1f} {dy-1.6:.1f}h{-w:.1f}z" fill="{{cyan}}"/>')
    pts = [P(c, r) for c, r in path]
    pts = [(x + (cw-2.2)/2 - dx/2, y + (dy-1.6)/2 - grid[k][2]*hs) for (x, y), k in zip(pts, path)]
    pd = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
    plen = sum(((a[0]-b[0])**2 + (a[1]-b[1])**2) ** .5 for a, b in zip(pts, pts[1:])) + 1
    shapes.append(f'<path class="pth" d="{pd}" fill="none" stroke="{{bg}}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" opacity=".55" style="stroke-dasharray:{plen:.0f};--l:{plen:.0f}"/>'
                  f'<path class="pth" d="{pd}" fill="none" stroke="{{cyan}}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:{plen:.0f};--l:{plen:.0f}"/>')
    # start / goal pins
    for (c, r), lab in ((start, 'START'), (goal, 'TODAY')):
        x, y = P(c, r); x += (cw-2.2)/2 - dx/2; y += (dy-1.6)/2 - grid[(c, r)][2]*hs
        shapes.append(f'<path d="M{x:.1f} {y:.1f}V{y-46:.1f}" stroke="{{ink3}}" stroke-width="1.2" stroke-dasharray="2 3"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{{ink}}"/>')
        texts.append((lab, 'monob', 10.5, min(x, W-30), y-52, 'ink2' if lab == 'START' else 'good', 'middle' if x < W-30 else 'end', .12))
    # robot (drives along the path once the plan is drawn)
    shapes.append('<g><g transform="translate(-9 -11)">'
                  '<path d="M9 0a26 26 0 0 1 22 13L9 7z" fill="{cyan}" opacity=".22" class="sw"/>'
                  '<rect x="0" y="2" width="18" height="11" rx="3.5" fill="{ink}"/><rect x="2.5" y="5" width="13" height="3" rx="1.5" fill="{accent}"/>'
                  '<circle cx="9" cy="2.4" r="2" fill="{cyan}"/><circle cx="3.5" cy="13.5" r="2" fill="{ink3}"/><circle cx="14.5" cy="13.5" r="2" fill="{ink3}"/></g>'
                  f'<animateMotion path="{pd}" keyPoints="0;0;1;1" keyTimes="0;.32;.8;1" calcMode="linear" dur="{D}s" repeatCount="indefinite"/></g>')
    # month labels along the front edge
    last = None
    for c in cols:
        if (c, 0) not in grid: continue
        m = datetime.date.fromisoformat(grid[(c, 0)][0]).strftime('%b').upper()
        if m != last and c != cols[-1]:
            x, y = P(c, 6); texts.append((m, 'mono', 9.5, x, y + dy + 16, 'ink3', 'start', .08))
        last = m
    # header + stats
    texts.append(('LIVE MAP', 'monob', 11, 40+14, 34, 'accent', 'start', .14))
    texts.append(('updated ' + stamp, 'mono', 10.5 if layout == 'wide' else 12, W-40, 34, 'ink3', 'end', .02))
    texts.append(('My last year on GitHub, as a warehouse floor.' if layout == 'wide' else 'My last 6 months, as a warehouse floor.', 'disp', 21 if layout == 'wide' else 20, 40, 66, 'ink', 'start', -.01))
    texts.append(('Each tower is a day of commits. Every morning A* plans a fresh route from the oldest day to today.' if layout == 'wide' else 'Towers are days of commits. A* replans daily.',
                  'sans', 12.5 if layout == 'wide' else 15, 40, 90 if layout == 'mobile' else 88, 'ink2', 'start', 0))
    stats = [(f'{total:,}', 'contributions'), (f'{streak} d', 'current streak'), (f'{longest} d', 'longest streak'), (f'{len(order)}', 'nodes A* expanded'), (f'{len(path)}', 'cells on the route')]
    if layout == 'mobile': stats = [(stats[0][0], 'this year'), stats[1], (stats[4][0], 'route cells')]
    sw = (W - 80) / len(stats)
    for i, (v, lab) in enumerate(stats):
        texts.append((v, 'disp', 22 if layout == 'wide' else 26, 40 + i*sw, 126 if layout == 'wide' else 128, 'accent' if i >= len(stats)-2 else 'ink', 'start', -.02))
        texts.append((lab, 'mono', 9.5 if layout == 'wide' else 12.5, 40 + i*sw, 142 if layout == 'wide' else 147, 'ink3', 'start', .04))
    legend_y = H - 26
    texts.append(('A* wavefront', 'mono', 10, 58, legend_y + 4, 'ink2', 'start', 0))
    texts.append(('planned route', 'mono', 10, 178, legend_y + 4, 'ink2', 'start', 0))
    texts.append(('busy day', 'mono', 10, 306, legend_y + 4, 'ink2', 'start', 0))
    if layout == 'wide':
        texts.append((f'busiest: {busiest["contributionCount"]} on ' + datetime.date.fromisoformat(busiest['date']).strftime('%d %b %Y'), 'mono', 10, W-40, legend_y + 4, 'ink3', 'end', 0))
    legend = (f'<rect x="40" y="{legend_y-5}" width="11" height="9" rx="2" fill="{{cyan}}" opacity=".4"/>'
              f'<path d="M160 {legend_y}h12" stroke="{{cyan}}" stroke-width="2.6" stroke-linecap="round"/>'
              f'<rect x="288" y="{legend_y-5}" width="11" height="9" rx="2" fill="{{lv4}}"/>')
    # ---------- emit one file per theme
    for theme, pal in PAL.items():
        keys = dict(pal); keys.update({f'lv{i}': pal['lv'][i] for i in range(5)})
        used = {}; tsvg = []
        for s, font, size, x, y, col, anchor, ls in texts:
            gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls*100 for ch in s) - ls*100
            sc = size/100; x0 = x - (adv*sc if anchor == 'end' else adv*sc/2 if anchor == 'middle' else 0)
            pen = 0; parts = []
            for ch in s:
                g = gl.get(ch, gl[' '])
                if g[1]:
                    gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
                pen += g[0] + ls*100
            tsvg.append(f'<g transform="translate({x0:.1f} {y:.1f}) scale({sc:.4f})" fill="{keys[col]}">' + ''.join(parts) + '</g>')
        defs = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items())
        body = ''.join(shapes).format(**keys)
        css = ('<style>@keyframes ex{0%{opacity:0}3%{opacity:.85}22%{opacity:.22}86%{opacity:.22}92%{opacity:0}100%{opacity:0}}'
               f'.e{{opacity:0;animation:ex {D}s linear infinite}}'
               '@keyframes dr{0%,24%{stroke-dashoffset:var(--l);opacity:1}34%{stroke-dashoffset:0}88%{stroke-dashoffset:0;opacity:1}93%,100%{stroke-dashoffset:0;opacity:0}}'
               f'.pth{{animation:dr {D}s linear infinite}}'
               '@keyframes sw{0%,100%{opacity:.1}50%{opacity:.35}}.sw{animation:sw 1.4s ease-in-out infinite}'
               '@keyframes pu{0%,100%{opacity:1}50%{opacity:.25}}.pu{animation:pu 2s ease-in-out infinite}</style>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" '
               f'aria-label="Live map of my GitHub contributions over the last year, drawn as warehouse towers, with an A* route planned from the oldest day to today. {total} contributions, current streak {streak} days.">'
               f'{css}<defs>{defs}<filter id="dk"><feColorMatrix values=".78 0 0 0 0 0 .78 0 0 0 0 0 .78 0 0 0 0 0 1 0"/></filter>'
               f'<filter id="dk2"><feColorMatrix values=".6 0 0 0 0 0 .6 0 0 0 0 0 .6 0 0 0 0 0 1 0"/></filter></defs>'
               f'<rect x=".5" y=".5" width="{W-1}" height="{H-1:.0f}" rx="16" fill="{pal["bg"]}" stroke="{pal["line"]}"/>'
               f'<circle cx="45" cy="30" r="4" fill="{pal["accent"]}" class="pu"/>'
               f'<path d="M40 104H{W-40}" stroke="{pal["line"]}"/>'
               + body + legend.format(**keys) + ''.join(tsvg) + '</svg>')
        open(os.path.join(OUT, f'live-map-{layout}-{theme}.svg'), 'w').write(svg)
    print(layout, 'expanded', len(order), 'path', len(path))
