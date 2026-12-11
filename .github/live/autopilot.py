# Autopilot: a warehouse robot that ships my latest pushes. Each parcel is a
# public repo I pushed to lately. A* plans every trip from the parcel to the
# dock, the manifest ticks off each delivery, and the loop repeats forever.
# Runs on a schedule in GitHub Actions, so it changes whenever I push.
# Standard library only.
import json, os, heapq, hashlib, datetime, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_DIR', 'out')
LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
os.makedirs(OUT, exist_ok=True)

MAP = ['..............',
       '.SS.SS..SS.SS.',
       '.SS.SS..SS.SS.',
       '..............',
       '.SS.SS..SS.SS.',
       '..............',
       '..............',
       'DD..........CC']
ROWS, COLS = len(MAP), len(MAP[0])
FREE = {(c, r) for r in range(ROWS) for c in range(COLS) if MAP[r][c] != 'S'}
DOCK = [(0, 7), (1, 7)]
CHARGE = (12, 7)
SPOTS = sorted(k for k in FREE if MAP[k[1]][k[0]] == '.' and k[1] < 6 and (k[0], k[1] + 1) in FREE and any((k[0]+a, k[1]+b) in {(c, r) for r in range(ROWS) for c in range(COLS) if MAP[r][c] == 'S'} for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))

# ---------------- data: my latest public pushes, one parcel per repo
parcels = []
try:
    req = urllib.request.Request(f'https://api.github.com/users/{LOGIN}/events/public?per_page=100',
                                 headers={'Authorization': 'Bearer ' + os.environ.get('GH_TOKEN', ''), 'Accept': 'application/vnd.github+json'})
    ev = json.load(open(os.environ['EVENTS_FILE'])) if os.environ.get('EVENTS_FILE') else json.load(urllib.request.urlopen(req, timeout=20))
    for e in ev:
        repo = e['repo']['name'].split('/')[-1]
        if e['type'] not in ('PushEvent', 'PullRequestEvent', 'CreateEvent') or repo.lower() == LOGIN.lower(): continue
        hit = next((p for p in parcels if p[0] == repo), None)
        if hit: hit[1] += 1
        elif len(parcels) < 5: parcels.append([repo, 1, e['created_at'][:10]])
except Exception as err:
    print('events not read:', err)
if not parcels:
    parcels = [['coco-labs', 1, ''], ['coco-robot-ros2', 1, ''], ['amr-fleet-nav', 1, '']]
N = len(parcels)

# deterministic parcel spots, spread over the floor
taken = []
for p in parcels:
    h = int(hashlib.sha1(p[0].encode()).hexdigest(), 16)
    free = [s for s in SPOTS if all(abs(s[0]-t[0]) + abs(s[1]-t[1]) > 2 for t in taken)] or [s for s in SPOTS if s not in taken]
    taken.append(free[h % len(free)])

# ---------------- plan: charge -> parcel -> dock -> ... -> charge, with A*
legs = []
pos = CHARGE
for i, goal in enumerate([g for s in taken for g in ([s], DOCK)] + [[CHARGE]]):
    openq = [(0, 0, pos)]; came = {pos: None}; best = {pos: 0}; reached = pos
    while openq:
        f, g, cur = heapq.heappop(openq)
        if cur in goal: reached = cur; break
        for nb in ((cur[0]+1, cur[1]), (cur[0]-1, cur[1]), (cur[0], cur[1]+1), (cur[0], cur[1]-1)):
            if nb in FREE and g + 1 < best.get(nb, 1e9):
                best[nb] = g + 1; came[nb] = cur
                heapq.heappush(openq, (g + 1 + min(abs(nb[0]-t[0]) + abs(nb[1]-t[1]) for t in goal), g + 1, nb))
    path = []; k = reached
    while k is not None: path.append(k); k = came[k]
    legs.append(path[::-1]); pos = reached

STEP, PICK, DROP, REST = 0.30, 0.7, 0.9, 1.6
tl = []; t = 0.0; events = []   # tl: (time, cell)
for i, leg in enumerate(legs):
    t0 = t
    for j, cell in enumerate(leg):
        if j: t += STEP
        tl.append((t, cell))
    pause = REST if i == len(legs) - 1 else PICK if i % 2 == 0 else DROP
    events.append((t0, t, i)); t += pause; tl.append((t, leg[-1]))
T = t
pick = [events[2*i][1] for i in range(N)]
drop = [events[2*i + 1][1] for i in range(N)]
fr = lambda x: f'{min(max(x / T, 0), 1):.4f}'
vis = lambda a, b: ('' if a <= 0 and b >= T else
                    f'<animate attributeName="opacity" values="1;0" keyTimes="0;{fr(b)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>' if a <= 0 else
                    f'<animate attributeName="opacity" values="0;1" keyTimes="0;{fr(a)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>' if b >= T else
                    f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{fr(a)};{fr(b)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>')
day = lambda d: datetime.datetime.strptime(d, '%Y-%m-%d').strftime('%d %b').lstrip('0') if d else ''

# ---------------- render
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
PAL = {
    'dark': dict(bg='#0B0D10', line='#242B35', ink='#EEF1F4', ink2='#A6AFBA', ink3='#848E9A', accent='#FF6A2B', accent2='#FFB347', cyan='#4FD1C5', good='#3DDC97',
                 floor='#151A21', floor2='#12171D', shelf='#2E3640', box='#C4501C', dock='#3DDC97', row='#141920'),
    'light': dict(bg='#F6F5F1', line='#E0DDD5', ink='#111418', ink2='#4A525C', ink3='#646D77', accent='#E2500F', accent2='#C9780A', cyan='#0E8C80', good='#14915A',
                  floor='#E9E6DF', floor2='#E2DED6', shelf='#B9B3A8', box='#E7713A', dock='#14915A', row='#EDEAE3'),
}
for layout in ('wide', 'mobile'):
    if layout == 'wide': W, cw, dx, dy, ox, oy, sh = 880, 32.0, 11.0, 24.0, 404, 120, 32
    else: W, cw, dx, dy, ox, oy, sh = 480, 26.0, 9.0, 19.0, 92, 150, 26
    cx = lambda c, r: ox + c*cw - r*dx + (cw-3)/2 - dx*((dy-3)/dy)/2
    cy = lambda c, r: oy + r*dy + (dy-3)/2
    shapes = []; texts = []   # texts: (s, font, size, x, y, colour, anchor, letter-spacing, anim)
    for r in range(ROWS):
        for c in range(COLS):
            x = ox + c*cw - r*dx; y = oy + r*dy; w = cw - 3; tt = dy - 3; k = dx*(tt/dy)
            kind = MAP[r][c]
            if kind == 'S':
                shapes.append(f'<path d="M{x-k:.1f} {y+tt-sh:.1f}h{w:.1f}v{sh}h{-w:.1f}z" fill="{{shelf}}" filter="url(#dk)"/>'
                              f'<path d="M{x+w:.1f} {y-sh:.1f}l{-k:.1f} {tt:.1f}v{sh}l{k:.1f} {-tt:.1f}z" fill="{{shelf}}" filter="url(#dk2)"/>'
                              f'<path d="M{x:.1f} {y-sh:.1f}h{w:.1f}l{-k:.1f} {tt:.1f}h{-w:.1f}z" fill="{{shelf}}"/>')
                bx = x - k + 4; by = y + tt - sh + 5
                shapes.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w*.38:.1f}" height="{sh*.32:.1f}" rx="1.5" fill="{{box}}" opacity=".85"/><rect x="{bx + w*.45:.1f}" y="{by + sh*.45:.1f}" width="{w*.38:.1f}" height="{sh*.32:.1f}" rx="1.5" fill="{{box}}" opacity=".6"/>')
            else:
                fill = '{dock}' if kind == 'D' else '{cyan}' if kind == 'C' else ('{floor}' if (r + c) % 2 else '{floor2}')
                shapes.append(f'<path d="M{x:.1f} {y:.1f}h{w:.1f}l{-k:.1f} {tt:.1f}h{-w:.1f}z" fill="{fill}"' + (' opacity=".35"' if kind in 'DC' else '') + '/>')
    texts.append(('DOCK', 'monob', 10 if layout == 'wide' else 9, cx(0.5, 7), cy(0.5, 7) + 4, 'good', 'middle', .12, ''))
    texts.append(('CHARGE', 'monob', 9 if layout == 'wide' else 8, cx(12.5, 7), cy(12.5, 7) + 3.5, 'cyan', 'middle', .1, ''))
    # planned A* route of the current trip
    for (a, b, i), leg in zip(events, legs):
        if len(leg) > 1:
            col = '{accent}' if i % 2 == 0 else '{cyan}'
            shapes.append('<path d="M' + 'L'.join(f'{cx(c, r):.1f} {cy(c, r):.1f}' for c, r in leg) + f'" fill="none" stroke="{col}" stroke-width="2.2" stroke-dasharray="2 5" stroke-linecap="round" opacity="0">'
                          + vis(a, b + (PICK if i % 2 == 0 else DROP)).replace('values="0;1;0"', 'values="0;.85;0"').replace('values="0;1"', 'values="0;.85"').replace('values="1;0"', 'values=".85;0"') + '</path>')
    # parcels waiting on the floor, gone once picked up
    for i, (c, r) in enumerate(taken):
        px, py = cx(c, r), cy(c, r)
        shapes.append(f'<g transform="translate({px:.1f} {py:.1f})">{vis(0, pick[i])}<path d="M-8 -4l8-4 8 4-8 4z" fill="{{accent2}}"/><path d="M-8 -4l8 4v9l-8-4z" fill="{{accent2}}" filter="url(#dk)"/><path d="M8 -4l-8 4v9l8-4z" fill="{{accent2}}" filter="url(#dk2)"/>'
                      f'<circle r="15" fill="none" stroke="{{accent2}}" stroke-width="1.5" class="rg"/></g>')
    # robot
    s = 1.0 if layout == 'wide' else 0.8
    box = ''.join(f'<g opacity="0">{vis(pick[i], drop[i])}<path d="M-6 -21l6-3 6 3-6 3z" fill="{{accent2}}"/><path d="M-6 -21l6 3v7l-6-3z" fill="{{accent2}}" filter="url(#dk)"/><path d="M6 -21l-6 3v7l6-3z" fill="{{accent2}}" filter="url(#dk2)"/></g>' for i in range(N))
    vals = ';'.join(f'{cx(*cell):.1f},{cy(*cell):.1f}' for _, cell in tl)
    kts = ';'.join(fr(tt) for tt, _ in tl[:-1]) + ';1'
    shapes.append(f'<g><g transform="scale({s})">'
                  '<path d="M0 -6a34 34 0 0 1 30 14L0 0z" fill="{cyan}" class="sw"/>'
                  '<ellipse cx="0" cy="6" rx="15" ry="5" fill="#000" opacity=".25"/>'
                  '<rect x="-13" y="-10" width="26" height="15" rx="5" fill="{ink}"/><rect x="-9.5" y="-6" width="19" height="4" rx="2" fill="{accent}"/>'
                  '<circle cx="0" cy="-10" r="3" fill="{cyan}"/><circle cx="-8" cy="6" r="3" fill="{ink3}"/><circle cx="8" cy="6" r="3" fill="{ink3}"/>'
                  + box + f'</g><animateMotion values="{vals}" keyTimes="{kts}" calcMode="linear" dur="{T:.2f}s" repeatCount="indefinite"/></g>')
    # text panel
    if layout == 'wide':
        tx = 40; mx = 300
        texts += [('AUTOPILOT', 'monob', 11, tx + 14, 42, 'accent', 'start', .14, ''),
                  ('My latest pushes,', 'disp', 26, tx, 84, 'ink', 'start', -.02, ''),
                  ('shipped by a robot.', 'disp', 26, tx, 114, 'ink', 'start', -.02, ''),
                  ('Every parcel is a repo I pushed to lately.', 'sans', 13, tx, 146, 'ink2', 'start', 0, ''),
                  ('A* plans each trip to the dock, and the', 'sans', 13, tx, 164, 'ink2', 'start', 0, ''),
                  ('list redraws itself when I push.', 'sans', 13, tx, 182, 'ink2', 'start', 0, '')]
        ry0, rh = 236, 26
    else:
        tx = 24; mx = W - 24
        texts += [('AUTOPILOT', 'monob', 12, tx + 14, 38, 'accent', 'start', .14, ''),
                  ('My latest pushes,', 'disp', 24, tx, 76, 'ink', 'start', -.02, ''),
                  ('shipped by a robot.', 'disp', 24, tx, 104, 'ink', 'start', -.02, ''),
                  ('A* plans each trip. Redraws when I push.', 'sans', 14, tx, 130, 'ink2', 'start', 0, '')]
        ry0, rh = oy + ROWS*dy + 70, 30
    fs = 10.5 if layout == 'wide' else 12.5
    texts.append(('MANIFEST', 'monob', 9.5 if layout == 'wide' else 11, tx, ry0 - 12, 'ink3', 'start', .14, ''))
    for k in range(N + 1):
        texts.append((f'SHIPPED {k}/{N}', 'monob', 9.5 if layout == 'wide' else 11, mx, ry0 - 12, 'good' if k == N else 'ink3', 'end', .1,
                      vis(-1 if k == 0 else drop[k - 1], T + 1 if k == N else drop[k])))
    for i, (repo, n, d) in enumerate(parcels):
        y = ry0 + i*rh
        shapes.append(f'<rect x="{tx - 6}" y="{y:.0f}" width="{mx - tx + 12}" height="{rh - 4}" rx="6" fill="{{row}}"/>'
                      f'<rect x="{tx - 6}" y="{y:.0f}" width="3" height="{rh - 4}" rx="1.5" fill="{{accent}}" opacity="0">{vis(pick[i], drop[i])}</rect>'
                      f'<g opacity="0">{vis(drop[i], T + 1)}<path d="M{mx - 11:.1f} {y + rh/2 - 2:.1f}l3 3 6-6" fill="none" stroke="{{good}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>')
        nm = repo
        while len(nm) > (21 if layout == 'wide' else 22) and '-' in nm: nm = nm.rsplit('-', 1)[0]
        texts.append((nm[:22], 'mono', fs, tx + 4, y + rh/2 + fs*.36 - 2, 'ink', 'start', 0, ''))
        right = (f'{n} pushes' if n > 1 else '1 push') + (f' · {day(d)}' if d else '')
        if layout == 'wide' and len(nm) + len(right) > 35: right = right.split(' · ')[0]
        texts.append((right, 'mono', fs - 1, mx - 22, y + rh/2 + fs*.36 - 2, 'ink3', 'end', 0, ''))
    H = (404 if layout == 'wide' else ry0 + N*rh + 20)
    if layout == 'wide': H = max(H, ry0 + N*rh + 24)
    for theme, pal in PAL.items():
        used = {}; tsvg = []
        for s_, font, size, x, y, col, anchor, ls, anim in texts:
            gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls*100 for ch in s_) - ls*100
            sc = size/100; x0 = x - (adv*sc if anchor == 'end' else adv*sc/2 if anchor == 'middle' else 0)
            pen = 0; parts = []
            for ch in s_:
                g = gl.get(ch, gl[' '])
                if g[1]:
                    gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
                pen += g[0] + ls*100
            tsvg.append(f'<g transform="translate({x0:.1f} {y:.1f}) scale({sc:.4f})" fill="{pal[col]}"' + (' opacity="0">' + anim if anim else '>') + ''.join(parts) + '</g>')
        defs = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items())
        css = ('<style>@keyframes sw{0%,100%{opacity:.08}50%{opacity:.3}}.sw{animation:sw 1.3s ease-in-out infinite}'
               '@keyframes rg{0%{transform:scale(.4);opacity:.9}100%{transform:scale(1.4);opacity:0}}.rg{transform-box:fill-box;transform-origin:center;animation:rg 1.8s ease-out infinite}'
               '@keyframes pu{0%,100%{opacity:1}50%{opacity:.25}}.pu{animation:pu 2s ease-in-out infinite}</style>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" aria-label="A warehouse robot ships my latest pushes. Parcels: {", ".join(p[0] for p in parcels)}. A* plans each trip to the dock.">'
               f'{css}<defs>{defs}<filter id="dk"><feColorMatrix values=".78 0 0 0 0 0 .78 0 0 0 0 0 .78 0 0 0 0 0 1 0"/></filter>'
               f'<filter id="dk2"><feColorMatrix values=".6 0 0 0 0 0 .6 0 0 0 0 0 .6 0 0 0 0 0 1 0"/></filter></defs>'
               f'<rect x=".5" y=".5" width="{W-1}" height="{H-1:.0f}" rx="16" fill="{pal["bg"]}" stroke="{pal["line"]}"/>'
               f'<circle cx="{tx + 5}" cy="{38 if layout == "wide" else 34}" r="4" fill="{pal["accent"]}" class="pu"/>'
               + ''.join(shapes).format(**pal) + ''.join(tsvg) + '</svg>')
        open(os.path.join(OUT, f'autopilot-{layout}-{theme}.svg'), 'w').write(svg)
print('parcels', [p[0] for p in parcels], 'loop', round(T, 1), 's')
