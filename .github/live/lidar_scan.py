# Draws my real contribution year as a lidar scan. A small robot sits in the
# middle and its lidar sweeps the room: each ray is one day of the past year,
# and the farther the return, the more I contributed that day. Days with no
# contributions return from the far wall. The sweep lights each return as it
# passes, the current streak glows on the outer ring, and today's ray pulses.
# Standard library only. Output: scan-{wide,mobile}-dark.svg
import json, os, math, datetime, urllib.request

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
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
P = dict(bg0='#0E1220', bg1='#07080D', line='#1E2533', ink='#F2F4F8', ink2='#A9B2C3', ink3='#6B7588', acc='#FF6A2B', acc2='#FFB347',
         cyan='#4FD1C5', vio='#7C5CFF', green='#3DDC97')
days = [d for w in cal['weeks'] for d in w['contributionDays']]
N = len(days)
cnt = [d['contributionCount'] for d in days]
total = cal.get('totalContributions', sum(cnt))
today_n = cnt[-1]
streak = 0
for c in cnt[::-1][(1 if today_n == 0 else 0):]:
    if c == 0: break
    streak += 1
active = sum(1 for c in cnt if c)
cmax = max(cnt) or 1
bi = max(range(N), key=lambda i: cnt[i])
best_date = datetime.date.fromisoformat(days[bi]['date'])
MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
nz = sorted(c for c in cnt if c)
cuts = [nz[int(len(nz) * f)] if nz else 1 for f in (0.5, 0.8, 0.95)]
COL = [P['cyan'], P['green'], P['acc2'], P['acc']]
SWEEP = 9.0
GAP = 6.0                     # degrees left open at the top, where today meets a year ago
ang = lambda i: -90 + GAP / 2 + (360 - GAP) * i / max(1, N - 1)
fmt = lambda v: f'{v:.1f}'

for layout in ('wide', 'mobile'):
    W = 880 if layout == 'wide' else 480
    if layout == 'wide':
        H, cx, cy, R = 470, 630, 240, 176
    else:
        H, cx, cy, R = 760, 240, 478, 176
    r0 = 34
    rad = lambda c: r0 + 10 + (R - r0 - 10) * math.sqrt(c / cmax) if c else R
    pt = lambda a, r: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    o = []
    # sky and haze
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/><circle cx="{cx}" cy="{cy}" r="{R + 60}" fill="url(#hz)"/>')
    # range rings with counts
    rings = sorted({max(1, round(cmax * f * f)) for f in (0.35, 0.65, 1.0)})
    for c in rings:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{fmt(rad(c))}" fill="none" stroke="{P["vio"]}" stroke-opacity=".28" stroke-dasharray="2 4"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{P["line"]}" stroke-width="1.2"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R + 14}" fill="none" stroke="{P["line"]}" stroke-opacity=".7"/>')
    # month ticks and labels
    texts = []
    lastm = None
    for i, d in enumerate(days):
        m = int(d['date'][5:7])
        if m != lastm and 0 < i < N - 8:
            a = ang(i)
            x1, y1 = pt(a, R + 4); x2, y2 = pt(a, R + 14)
            o.append(f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" stroke="{P["ink3"]}" stroke-opacity=".7"/>')
            lx, ly = pt(a + 4, R + 28)
            texts.append((MON[m - 1], 'mono', 9.5, lx, ly + 3.5, 'ink3', 'middle', .06))
        lastm = m
    # occupancy outline: where the walls are, day by day
    shape = [pt(ang(i), rad(c) if c else r0 + 6) for i, c in enumerate(cnt)]
    o.append(f'<path d="M{fmt(cx)} {fmt(cy)} L' + ' L'.join(f'{fmt(x)} {fmt(y)}' for x, y in shape) +
             f' Z" fill="url(#occ)" stroke="{P["cyan"]}" stroke-opacity=".35" stroke-width="1" stroke-linejoin="round"/>')
    # streak on the outer ring
    if streak:
        a1, a2 = ang(N - streak - (0 if today_n else 1)), ang(N - 1 - (0 if today_n else 1))
        x1, y1 = pt(a1, R + 7); x2, y2 = pt(a2, R + 7)
        o.append(f'<path d="M{fmt(x1)} {fmt(y1)} A{R + 7} {R + 7} 0 {1 if a2 - a1 > 180 else 0} 1 {fmt(x2)} {fmt(y2)}" fill="none" stroke="{P["acc"]}" stroke-width="3" stroke-linecap="round" filter="url(#gl)"/>')
    # sweep beam: stacked wedges fading behind the leading edge, rotating
    wedge = lambda a, b, op: (lambda p1, p2: f'<path d="M{cx} {cy} L{fmt(p1[0])} {fmt(p1[1])} A{R} {R} 0 0 1 {fmt(p2[0])} {fmt(p2[1])} Z" fill="{P["cyan"]}" opacity="{op}"/>')(pt(a, R), pt(b, R))
    beam = ''.join(wedge(-90 - 6 * (k + 1), -90 - 6 * k, f'{.16 * (1 - k / 7):.3f}') for k in range(7))
    lead = pt(-90, R)
    o.append(f'<g>{beam}<line x1="{cx}" y1="{cy}" x2="{fmt(lead[0])}" y2="{fmt(lead[1])}" stroke="{P["cyan"]}" stroke-width="1.4" opacity=".85"/>'
             f'<animateTransform attributeName="transform" type="rotate" values="0 {cx} {cy};360 {cx} {cy}" dur="{SWEEP}s" repeatCount="indefinite"/></g>')
    # returns: each lights up as the beam passes it, then fades
    for i, c in enumerate(cnt):
        a = ang(i); x, y = pt(a, rad(c))
        ph = ((a + 90) % 360) / 360 * SWEEP
        if c:
            lv = sum(c > k for k in cuts)
            rr = 1.9 + 1.5 * lv / 3
            o.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{rr:.1f}" fill="{COL[lv]}" opacity=".45">'
                     f'<animate attributeName="opacity" values="1;.45;.45" keyTimes="0;.45;1" dur="{SWEEP}s" begin="{ph:.2f}s" repeatCount="indefinite"/></circle>')
        else:
            o.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="1" fill="{P["ink3"]}" opacity=".35"/>')
    # today's ray, pulsing
    ta = ang(N - 1); tx, ty = pt(ta, rad(today_n))
    o.append(f'<line x1="{cx}" y1="{cy}" x2="{fmt(tx)}" y2="{fmt(ty)}" stroke="{P["acc"]}" stroke-width="1.6" stroke-dasharray="3 3">'
             f'<animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></line>'
             f'<circle cx="{fmt(tx)}" cy="{fmt(ty)}" r="4" fill="{P["acc"]}" filter="url(#gl)"/>'
             f'<circle cx="{fmt(tx)}" cy="{fmt(ty)}" r="4" fill="none" stroke="{P["acc"]}"><animate attributeName="r" values="4;14" dur="1.6s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values=".9;0" dur="1.6s" repeatCount="indefinite"/></circle>')
    # peak day marker
    px, py = pt(ang(bi), rad(cmax))
    o.append(f'<circle cx="{fmt(px)}" cy="{fmt(py)}" r="7" fill="none" stroke="{P["acc2"]}" stroke-width="1.2"/>')
    # robot seen from above, lidar puck spinning
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r0}" fill="#0B0F18" stroke="{P["line"]}"/>'
             f'<g transform="translate({cx} {cy})"><rect x="-17" y="-13" width="34" height="26" rx="7" fill="#2B3242" stroke="{P["cyan"]}" stroke-opacity=".5"/>'
             f'<rect x="-21" y="-11" width="5" height="8" rx="2" fill="#11151E"/><rect x="16" y="-11" width="5" height="8" rx="2" fill="#11151E"/>'
             f'<rect x="-21" y="3" width="5" height="8" rx="2" fill="#11151E"/><rect x="16" y="3" width="5" height="8" rx="2" fill="#11151E"/>'
             f'<circle r="7.5" fill="#11151E" stroke="{P["cyan"]}" stroke-opacity=".7"/>'
             f'<g><rect x="-1.2" y="-7" width="2.4" height="5" rx="1" fill="{P["cyan"]}"/>'
             f'<animateTransform attributeName="transform" type="rotate" values="0;360" dur="{SWEEP}s" repeatCount="indefinite"/></g>'
             f'<circle cx="0" cy="9" r="1.8" fill="{P["acc"]}"><animate attributeName="opacity" values="1;.3;1" dur="1.2s" repeatCount="indefinite"/></circle></g>')
    # labels on the scan: try spots around each marker and keep the first that clears
    # the month labels, the markers and the earlier labels, inside the scan area
    bw = lambda t, f, z, ls: (sum(G[f].get(ch, G[f][' '])[0] + ls * 100 for ch in t) - ls * 100) * z / 100
    box = lambda t, f, z, x, y, an, ls: (lambda w: (x - (w if an == 'end' else w / 2 if an == 'middle' else 0), y - z * .8,
                                                    x - (w if an == 'end' else w / 2 if an == 'middle' else 0) + w, y + z * .3))(bw(t, f, z, ls))
    hit = lambda p_, q: p_[0] < q[2] + 4 and q[0] < p_[2] + 4 and p_[1] < q[3] + 3 and q[1] < p_[3] + 3
    xmin, ymin = (cx - R - 70, 10) if layout == 'wide' else (10, 262)
    months = [t for t in texts]
    marks = [(tx - 7, ty - 7, tx + 7, ty + 7), (px - 8, py - 8, px + 8, py + 8)]
    want = [(f'today {today_n} · best day yet' if bi == N - 1 else f'today {today_n}', 'monob', 10.5, tx, ty, 'acc', .04)]
    if bi != N - 1:
        want.append((f'peak {cmax} · {best_date.day} {MON[best_date.month - 1].title()}', 'mono', 10, px, py, 'acc2', .02))
    placed = []
    for t, f, z, mx, my, col, ls in want:
        pref = 'start' if mx >= cx else 'end'
        cands = [(an, dx, dy) for an in (pref, 'end' if pref == 'start' else 'start')
                 for dx, dy in ((10, -16), (12, 4), (10, 24), (10, -30), (16, 38), (16, -44))]
        spots = [(an, mx + (dx if an == 'start' else -dx), my + dy) for an, dx, dy in cands]
        inb = [sp for sp in spots if (lambda bx: bx[0] >= xmin and bx[2] <= W - 10 and bx[1] >= ymin and bx[3] <= H - 10)(box(t, f, z, sp[1], sp[2], sp[0], ls))]
        free = [sp for sp in inb if not any(hit(box(t, f, z, sp[1], sp[2], sp[0], ls), o_) for o_ in
                [box(m[0], m[1], m[2], m[3], m[4], m[6], m[7]) for m in months] + marks + [box(*q) for q in placed])]
        an, x, y = (free or inb or spots)[0]
        placed.append((t, f, z, x, y, an, ls))
        texts.append((t, f, z, x, y, col, an, ls))
    # a month label that still touches a scan label gives way to it
    texts = [t for t in texts if t not in months or not any(hit(box(t[0], t[1], t[2], t[3], t[4], t[6], t[7]), box(*q)) for q in placed)]
    # left column or top block
    stats = ((f'{total:,}', 'this year', 'ink'), (f'{streak}', 'day streak', 'acc'), (f'{today_n}', 'today', 'cyan'), (f'{active}', 'active days', 'ink'))
    if layout == 'wide':
        texts += [('LIDAR · CONTRIBUTIONS', 'monob', 11, 56, 48, 'acc', 'start', .14),
                  ('My year, scanned', 'disp', 27, 40, 90, 'ink', 'start', -.01),
                  ('like a room.', 'disp', 27, 40, 122, 'ink', 'start', -.01),
                  ('Every ray is one day. The farther the', 'sans', 12.5, 40, 152, 'ink2', 'start', 0),
                  ('return, the more I shipped that day.', 'sans', 12.5, 40, 170, 'ink2', 'start', 0),
                  ('It starts a year ago at the top and', 'sans', 12.5, 40, 188, 'ink2', 'start', 0),
                  ('sweeps clockwise to today.', 'sans', 12.5, 40, 206, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 40 + (k % 2) * 150; y = 268 + (k // 2) * 66
            texts += [(num, 'disp', 30, x, y, col, 'start', -.02), (lab, 'mono', 10, x, y + 18, 'ink3', 'start', .04)]
        ly = 410
        texts += [('rescanned every 5 minutes from my real GitHub data', 'mono', 9.5, 40, ly + 26, 'ink3', 'start', .02)]
        leg_x = 40
    else:
        texts += [('LIDAR · CONTRIBUTIONS', 'monob', 11, 40, 40, 'acc', 'start', .14),
                  ('My year, scanned like', 'disp', 26, 24, 80, 'ink', 'start', -.01),
                  ('a room.', 'disp', 26, 24, 110, 'ink', 'start', -.01),
                  ('Every ray is one day. The farther the return,', 'sans', 13.5, 24, 140, 'ink2', 'start', 0),
                  ('the more I shipped. A year ago is at the top,', 'sans', 13.5, 24, 159, 'ink2', 'start', 0),
                  ('and the sweep runs clockwise to today.', 'sans', 13.5, 24, 178, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 24 + k * 112
            texts += [(num, 'disp', 24, x, 226, col, 'start', -.02), (lab, 'mono', 9.5, x, 243, 'ink3', 'start', .04)]
        ly = H - 52
        leg_x = 24
    # legend
    legend = ''
    labs = [f'1+', f'{cuts[0] + 1}+', f'{cuts[1] + 1}+', f'{cuts[2] + 1}+']
    lx = leg_x
    for k in range(4):
        legend += f'<circle cx="{lx + 4}" cy="{ly}" r="{1.9 + 1.5 * k / 3:.1f}" fill="{COL[k]}"/>'
        texts.append((labs[k], 'mono', 9.5, lx + 12, ly + 3.5, 'ink3', 'start', 0))
        lx += 22 + len(labs[k]) * 6
    legend += f'<circle cx="{lx + 4}" cy="{ly}" r="1" fill="{P["ink3"]}"/>'
    texts.append(('none', 'mono', 9.5, lx + 12, ly + 3.5, 'ink3', 'start', 0))
    used = {}; tsvg = []
    for s_, font, size, x, y, col, anchor, ls in texts:
        gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls * 100 for ch in s_) - ls * 100
        sc = size / 100; xx = x - (adv * sc if anchor == 'end' else adv * sc / 2 if anchor == 'middle' else 0)
        pen = 0; parts = []
        for ch in s_:
            g = gl.get(ch, gl[' '])
            if g[1]:
                gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
            pen += g[0] + ls * 100
        tsvg.append(f'<g transform="translate({xx:.1f} {y:.1f}) scale({sc:.4f})" fill="{P[col]}">' + ''.join(parts) + '</g>')
    defs = (''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items()) +
            f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{P["bg0"]}"/><stop offset="1" stop-color="{P["bg1"]}"/></linearGradient>'
            f'<radialGradient id="hz"><stop offset="0" stop-color="{P["vio"]}" stop-opacity=".22"/><stop offset="1" stop-color="{P["vio"]}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="occ" cx="{cx}" cy="{cy}" r="{R}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{P["cyan"]}" stop-opacity=".02"/><stop offset="1" stop-color="{P["cyan"]}" stop-opacity=".16"/></radialGradient>'
            '<filter id="gl" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-label="My contribution year as a lidar scan: {total} contributions in the last year, a {streak}-day streak, {today_n} today, {active} active days, peak {cmax} on {best_date.isoformat()}. A robot in the middle sweeps its lidar and every ray is one day; the farther the return, the more I contributed.">'
           f'<defs>{defs}</defs><g clip-path="url(#card)">' + ''.join(o) + legend + ''.join(tsvg) +
           f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{P["line"]}"/></svg>')
    open(os.path.join(OUT, f'scan-{layout}-dark.svg'), 'w').write(svg)
    print(layout, len(svg) // 1024, 'KB', 'total', total, 'streak', streak, 'today', today_n, 'peak', cmax)
