# Autopilot: a rover explores my latest work. Each beacon on the ground is a
# public repo I committed to lately, oldest on the left and newest on the
# right. The rover drives over the terrain to each beacon, scans it and the
# mission log ticks it off, then the loop starts again. Runs on a schedule in
# GitHub Actions, so the beacons change whenever I push.
# Standard library only. Output: autopilot-{wide,mobile}-dark.svg
import json, os, math, random, datetime, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_DIR', 'out')
LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
# Staging copies and automation repos stay off the graph: their commits are
# mostly scripted and would crowd out the robotics work.
HIDE = {n.strip().lower() for n in os.environ.get('HIDE_REPOS', 'coco-labs-staging,ai-ap-employee').split(',') if n.strip()}
os.makedirs(OUT, exist_ok=True)
get = lambda path: json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com' + path,
      headers={'Authorization': 'Bearer ' + os.environ.get('GH_TOKEN', ''), 'Accept': 'application/vnd.github+json'}), timeout=20))
now = datetime.datetime.now(datetime.timezone.utc)
since = (now - datetime.timedelta(days=90)).strftime('%Y-%m-%dT%H:%M:%SZ')
iso = lambda d: datetime.datetime.fromisoformat(d.replace('Z', '+00:00'))

# ---------------- data: my commits per public repo over the last 90 days
if os.environ.get('COMMITS_FILE'):
    data = json.load(open(os.environ['COMMITS_FILE'])); repos, commits = data['repos'], data['commits']; born = data.get('born', '')
else:
    try:
        repos = get(f'/users/{LOGIN}/repos?per_page=100&type=owner')
    except Exception as err:
        print('repos not read:', err); repos = []
    try:
        born = get(f'/users/{LOGIN}')['created_at']
    except Exception as err:
        print('profile not read:', err); born = ''
    commits = {}
    for r in repos:
        if r.get('fork') or r['name'].lower() in HIDE or r['name'].lower() == LOGIN.lower() or (r.get('pushed_at') or '') < since: continue
        for page in (1, 2, 3, 4, 5):
            try:
                chunk = get(f'/repos/{LOGIN}/{r["name"]}/commits?author={LOGIN}&since={since}&per_page=100&page={page}')
            except Exception as err:
                print('commits not read for', r['name'], err); break
            commits.setdefault(r['name'], []).extend(c['commit']['author']['date'] for c in chunk)
            if len(chunk) < 100: break
born = born or min((r.get('created_at') or '' for r in repos if r.get('created_at')), default='')
mday = (now - iso(born)).days if born else 0
names = {r['name'] for r in repos if not r.get('fork') and r['name'].lower() not in HIDE and r['name'].lower() != LOGIN.lower()}
last = {n: max(iso(d) for d in v) for n, v in commits.items() if v and n in names}
count = {n: len(commits[n]) for n in last}
if not last:  # nothing public in 90 days: fall back to the most recently pushed repos
    for r in sorted((r for r in repos if r['name'] in names), key=lambda r: r.get('pushed_at') or '', reverse=True)[:5]:
        last[r['name']] = iso(r.get('pushed_at') or now.isoformat()); count[r['name']] = 0
picks = sorted(sorted(last, key=lambda n: last[n], reverse=True)[:5], key=lambda n: last[n])   # oldest left, newest right
N = len(picks)
odo = sum(len(v) for v in commits.values())
age = (lambda s: 'just now' if s < 120 else f'{s // 60} min ago' if s < 3600 else f'{s // 3600} h ago' if s < 86400 else f'{s // 86400} d ago')(int((now - max(last.values())).total_seconds())) if last else 'n/a'
day = lambda t: t.astimezone(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime('%d %b').lstrip('0')

G = json.load(open(os.path.join(HERE, 'glyphs.json')))
P = dict(bg0='#0E1220', bg1='#07080D', line='#1E2533', ink='#F2F4F8', ink2='#A9B2C3', ink3='#6B7588', acc='#FF6A2B', acc2='#FFB347',
         cyan='#4FD1C5', vio='#7C5CFF', green='#3DDC97', row='#11151F')
f1 = lambda v: f'{v:.1f}'

for layout in ('wide', 'mobile'):
    if layout == 'wide':
        W, H = 880, 440
        sx0, sy0, sx1, sy1 = 316, 24, 856, 416          # scene box
        gy, amp, rs, v = 300, 16, 1.15, 58               # ground line, hill height, rover scale, px per s
    else:
        W = 480
        sx0, sy0, sx1, sy1 = 20, 150, 460, 430
        gy, amp, rs, v = 350, 12, .82, 50
        H = sy1 + 52 + max(N, 1) * 32 + 20
    rnd = random.Random(7 + len(layout))
    sw, sh = sx1 - sx0, sy1 - sy0
    ground = lambda x: gy + amp * math.sin(x / 71) + amp * .35 * math.sin(x / 33 + 1.3)
    scene, panel, texts = [], [], []   # texts: (s, font, size, x, y, colour, anchor, letter-spacing, anim)

    # sky, sun glow, stars, ringed planet
    scene.append(f'<rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" fill="url(#sky)"/>'
                 f'<ellipse cx="{sx0 + sw * .3:.0f}" cy="{gy - 10}" rx="{sw * .55:.0f}" ry="{(gy - sy0) * .55:.0f}" fill="url(#sun)"/>')
    for i in range(int(sw * (gy - sy0) / 1400)):
        x, y = rnd.uniform(sx0, sx1), rnd.uniform(sy0 + 6, gy - 50)
        tw = f'<animate attributeName="opacity" values=".2;.9;.2" dur="{rnd.uniform(2, 5):.1f}s" begin="{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/>' if rnd.random() < .25 else ''
        scene.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([.6, .8, 1, 1.2])}" fill="#DCE3FF" opacity="{rnd.uniform(.2, .7):.2f}">{tw}</circle>')
    px, py, pr = sx1 - sw * .19, sy0 + (gy - sy0) * .3, (gy - sy0) * .15
    scene.append(f'<g transform="rotate(-14 {f1(px)} {f1(py)})"><path d="M{f1(px - pr * 1.9)} {f1(py)}a{f1(pr * 1.9)} {f1(pr * .42)} 0 0 0 {f1(pr * 3.8)} 0" fill="none" stroke="#B9A6FF" stroke-width="1.6" opacity=".55"/>'
                 f'<circle cx="{f1(px)}" cy="{f1(py)}" r="{f1(pr)}" fill="url(#pl)"/>'
                 f'<path d="M{f1(px - pr * 1.9)} {f1(py)}a{f1(pr * 1.9)} {f1(pr * .42)} 0 0 1 {f1(pr * 3.8)} 0" fill="none" stroke="#B9A6FF" stroke-width="1.6" opacity=".75"/></g>')
    # far and middle ridges
    for k, (col, base, a, fq) in enumerate((('#1C1838', gy - 70, 26, 47), ('#15122A', gy - 34, 18, 31))):
        pts = ' '.join(f'{x},{base - a * abs(math.sin(x / fq + k)) - a * .4 * math.sin(x / (fq * .37) + 2 * k):.1f}' for x in range(sx0, sx1 + 8, 8))
        scene.append(f'<polygon points="{sx0},{sy1} {pts} {sx1},{sy1}" fill="{col}"/>')
    # near terrain with a sunset rim light, a few rocks
    xs = list(range(sx0 - 60, sx1 + 64, 3))
    top = ' '.join(f'{x},{ground(x):.1f}' for x in xs)
    scene.append(f'<polygon points="{xs[0]},{sy1} {top} {xs[-1]},{sy1}" fill="url(#gr)"/>'
                 f'<polyline points="{top}" fill="none" stroke="{P["acc"]}" stroke-width="1.4" opacity=".55"/>')
    for i in range(int(sw / 26)):
        x = rnd.uniform(sx0, sx1); y = ground(x) + rnd.uniform(10, sy1 - gy - 30); s = rnd.uniform(1.5, 4.5)
        scene.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{s * 1.6:.1f}" ry="{s * .7:.1f}" fill="#2A2238" opacity=".8"/>')

    # route along the terrain and timing: drive, stop at a beacon, scan, drive on
    pts = [(x, ground(x)) for x in xs]
    cum = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(bx - ax, by - ay))
    L = cum[-1]
    route = 'M' + ' L'.join(f'{x},{y:.1f}' for x, y in pts)
    bxs = [sx0 + sw * (i + .9) / (N + .5) for i in range(N)]
    stopx = [b - 58 * rs for b in bxs]
    frac = lambda x: cum[min(range(len(xs)), key=lambda j: abs(xs[j] - x))] / L
    PAUSE = 2.4
    kp, kt, t, scan = [0.0], [0.0], 0.0, []
    for x in stopx + [xs[-1]]:
        f = frac(x); t += (f - kp[-1]) * L / v; kp.append(f); kt.append(t)
        if x != xs[-1]:
            scan.append((t, t + PAUSE)); t += PAUSE; kp.append(f); kt.append(t)
    t += 1.2; kp.append(1.0); kt.append(t); T = t
    fr = lambda x: f'{min(max(x / T, 0), 1):.4f}'
    vis = lambda a, b, on='1': ('' if a <= 0 and b >= T else
                                f'<animate attributeName="opacity" values="{on};0" keyTimes="0;{fr(b)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>' if a <= 0 else
                                f'<animate attributeName="opacity" values="0;{on}" keyTimes="0;{fr(a)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>' if b >= T else
                                f'<animate attributeName="opacity" values="0;{on};0" keyTimes="0;{fr(a)};{fr(b)}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>')

    # beacons: orange and pulsing until scanned, then green
    for i, (n, bx) in enumerate(zip(picks, bxs)):
        by = ground(bx); hp = 38 * rs; a, b = scan[i]
        scene.append(f'<line x1="{f1(bx)}" y1="{f1(by)}" x2="{f1(bx)}" y2="{f1(by - hp)}" stroke="{P["ink3"]}" stroke-width="1.6"/>'
                     f'<path d="M{f1(bx - 5)} {f1(by + 1)}h10l-2-4h-6z" fill="{P["ink3"]}"/>'
                     f'<g>{vis(0, b)}<circle cx="{f1(bx)}" cy="{f1(by - hp)}" r="4.5" fill="{P["acc2"]}" filter="url(#gl)"/>'
                     f'<circle cx="{f1(bx)}" cy="{f1(by - hp)}" r="11" fill="none" stroke="{P["acc2"]}" stroke-width="1.3" class="rg"/></g>'
                     f'<g opacity="0">{vis(b, T + 1)}<circle cx="{f1(bx)}" cy="{f1(by - hp)}" r="4.5" fill="{P["green"]}" filter="url(#gl)"/></g>')
        texts.append((f'{i + 1:02d}', 'monob', 10 * rs + 1, bx, by - hp - 16, 'ink', 'middle', .1, ''))
        # scan beam from the rover's camera to the beacon while stopped, with a sweeping scan line
        cx_, cy_ = stopx[i] + 17 * rs, ground(stopx[i]) - 56 * rs
        scene.append(f'<g opacity="0">{vis(a, b)}<polygon points="{f1(cx_)},{f1(cy_)} {f1(bx - 4)},{f1(by - hp - 12)} {f1(bx + 4)},{f1(by + 2)}" fill="url(#beam)"/>'
                     f'<line x1="{f1(bx - 9)}" x2="{f1(bx + 9)}" y1="{f1(by - hp - 10)}" y2="{f1(by - hp - 10)}" stroke="{P["cyan"]}" stroke-width="1.5">'
                     f'<animate attributeName="y1" values="{f1(by - hp - 10)};{f1(by)};{f1(by - hp - 10)}" dur="1.2s" repeatCount="indefinite"/>'
                     f'<animate attributeName="y2" values="{f1(by - hp - 10)};{f1(by)};{f1(by - hp - 10)}" dur="1.2s" repeatCount="indefinite"/></line></g>')

    # rover, side view, facing right; origin at the ground under the middle wheel
    wheel = lambda x: (f'<g transform="translate({x} -7)"><circle r="7" fill="#1A1F2B" stroke="{P["ink2"]}" stroke-width="1.6"/>'
                       f'<g><path d="M-5 0h10M0 -5v10" stroke="{P["ink3"]}" stroke-width="1.3"/>'
                       f'<animateTransform attributeName="transform" type="rotate" values="0;360" dur="1.1s" repeatCount="indefinite"/></g>'
                       f'<circle r="1.8" fill="{P["acc2"]}"/></g>')
    rover = (f'<g transform="scale({rs})">'
             f'<ellipse cx="0" cy="1" rx="30" ry="3" fill="#000" opacity=".35"/>'
             f'<path d="M-20 -7L-10 -17L0 -7M-10 -17L9 -19L20 -7" fill="none" stroke="{P["ink3"]}" stroke-width="2.2" stroke-linejoin="round"/>'
             + wheel(-20) + wheel(0) + wheel(20) +
             f'<rect x="-24" y="-31" width="46" height="13" rx="3" fill="{P["ink"]}"/>'
             f'<rect x="-20" y="-26" width="22" height="3" rx="1.5" fill="{P["acc"]}"/>'
             f'<rect x="-28" y="-35" width="38" height="4" rx="1" fill="#3B2F7A" stroke="{P["vio"]}" stroke-width=".8"/>'
             f'<path d="M-24 -33h34M-17 -35v4M-8 -35v4M1 -35v4" stroke="{P["vio"]}" stroke-width=".6" opacity=".8"/>'
             f'<rect x="13" y="-52" width="3" height="21" fill="{P["ink2"]}"/>'
             f'<rect x="8" y="-60" width="15" height="8" rx="2" fill="{P["ink"]}"/>'
             f'<circle cx="19" cy="-56" r="2.2" fill="{P["cyan"]}" class="pu"/>'
             f'<path d="M-18 -35L-23 -52" stroke="{P["ink2"]}" stroke-width="1.4"/>'
             f'<circle cx="-23" cy="-53" r="2.4" fill="{P["acc"]}" class="pu"/>'
             '</g>')
    kps = ';'.join(f'{k:.4f}' for k in kp); kts = ';'.join(fr(k) for k in kt)
    scene.append(f'<g>{rover}<animateMotion path="{route}" rotate="auto" keyPoints="{kps}" keyTimes="{kts}" calcMode="linear" dur="{T:.2f}s" repeatCount="indefinite"/></g>')

    # HUD along the edges of the scene
    hud = [f'MISSION DAY {mday}', f'ODOMETER {odo} COMMITS', f'LAST CONTACT {age.upper()}']
    if layout == 'wide':
        texts += [(hud[0], 'monob', 9.5, sx0 + 18, sy1 - 16, 'cyan', 'start', .12, ''), (hud[1], 'monob', 9.5, (sx0 + sx1) / 2, sy1 - 16, 'ink2', 'middle', .12, ''),
                  (hud[2], 'monob', 9.5, sx1 - 18, sy1 - 16, 'ink2', 'end', .12, '')]
    else:
        texts += [(hud[0], 'monob', 9, sx0 + 14, sy1 - 28, 'cyan', 'start', .1, ''), (hud[1], 'monob', 9, sx1 - 14, sy1 - 28, 'ink2', 'end', .1, ''),
                  (hud[2], 'monob', 9, sx0 + 14, sy1 - 13, 'ink2', 'start', .1, '')]
    texts.append(('● REC', 'monob', 9, sx1 - 16, sy0 + 20, 'acc', 'end', .12, ''))
    texts.append(('CAM 01 · NAV', 'monob', 9, sx0 + 16, sy0 + 20, 'ink2', 'start', .12, ''))

    # text panel and mission log
    if layout == 'wide':
        tx, mx = 40, 288
        texts += [('AUTOPILOT · MISSION LOG', 'monob', 11, tx + 14, 42, 'acc', 'start', .14, ''),
                  ('A rover on my', 'disp', 26, tx, 84, 'ink', 'start', -.02, ''),
                  ('latest repos.', 'disp', 26, tx, 114, 'ink', 'start', -.02, ''),
                  ('It drives to each repo I committed to', 'sans', 12.5, tx, 146, 'ink2', 'start', 0, ''),
                  ('lately, scans it and logs the find. The', 'sans', 12.5, tx, 164, 'ink2', 'start', 0, ''),
                  ('beacons redraw themselves when I push.', 'sans', 12.5, tx, 182, 'ink2', 'start', 0, '')]
        ry0, rh, fs = 236, 30, 10.5
    else:
        tx, mx = 24, W - 24
        texts += [('AUTOPILOT · MISSION LOG', 'monob', 11, tx + 14, 38, 'acc', 'start', .14, ''),
                  ('A rover on my latest repos.', 'disp', 23, tx, 76, 'ink', 'start', -.02, ''),
                  ('It drives to each repo I committed to lately,', 'sans', 13, tx, 104, 'ink2', 'start', 0, ''),
                  ('scans it and logs the find.', 'sans', 13, tx, 122, 'ink2', 'start', 0, '')]
        ry0, rh, fs = sy1 + 52, 32, 11.5
    texts.append(('LOG', 'monob', 9.5, tx, ry0 - 12, 'ink3', 'start', .14, ''))
    for k in range(N + 1):
        texts.append((f'SCANNED {k}/{N}', 'monob', 9.5, mx, ry0 - 12, 'green' if k == N else 'ink3', 'end', .1,
                      vis(-1 if k == 0 else scan[k - 1][1], T + 1 if k == N else scan[k][1])))
    for i, n in enumerate(picks):
        y = ry0 + i * rh; a, b = scan[i]
        panel.append(f'<rect x="{tx - 6}" y="{y}" width="{mx - tx + 12}" height="{rh - 5}" rx="6" fill="{P["row"]}" stroke="{P["line"]}"/>'
                     f'<rect x="{tx - 6}" y="{y}" width="{mx - tx + 12}" height="{rh - 5}" rx="6" fill="{P["cyan"]}" opacity="0">{vis(a, b, ".12")}</rect>'
                     f'<g opacity="0">{vis(b, T + 1)}<path d="M{mx - 12:.1f} {y + rh / 2 - 3:.1f}l3 3 6-6" fill="none" stroke="{P["green"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>')
        nm = n
        while len(nm) > 18 and '-' in nm: nm = nm.rsplit('-', 1)[0]
        ty = y + (rh - 5) / 2 + fs * .36
        texts.append((f'{i + 1:02d}', 'monob', fs - 1, tx + 3, ty, 'acc2', 'start', .05, ''))
        texts.append((nm[:19], 'mono', fs, tx + 26, ty, 'ink', 'start', 0, ''))
        right = (f'{count[n]} commits' if count[n] != 1 else '1 commit') if count[n] else day(last[n])
        texts.append((right, 'mono', fs - 1.5, mx - 22, ty, 'ink3', 'end', 0, ''))

    # glyph text
    used = {}; tsvg = []
    for s_, font, size, x, y, col, anchor, ls, anim in texts:
        gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls * 100 for ch in s_) - ls * 100
        sc = size / 100; x0 = x - (adv * sc if anchor == 'end' else adv * sc / 2 if anchor == 'middle' else 0)
        pen = 0; parts = []
        for ch in s_:
            g = gl.get(ch, gl[' '])
            if g[1]:
                gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
            pen += g[0] + ls * 100
        tsvg.append(f'<g transform="translate({x0:.1f} {y:.1f}) scale({sc:.4f})" fill="{P[col]}"' + (' opacity="0">' + anim if anim else '>') + ''.join(parts) + '</g>')
    defs = (''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items()) +
            f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{P["bg0"]}"/><stop offset="1" stop-color="{P["bg1"]}"/></linearGradient>'
            '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#080B18"/><stop offset=".55" stop-color="#171230"/><stop offset=".8" stop-color="#3A1D35"/><stop offset="1" stop-color="#4A2230"/></linearGradient>'
            '<radialGradient id="sun"><stop offset="0" stop-color="#FF8A3D" stop-opacity=".55"/><stop offset=".5" stop-color="#FF6A2B" stop-opacity=".14"/><stop offset="1" stop-color="#FF6A2B" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="pl" cx=".35" cy=".3"><stop offset="0" stop-color="#9C86FF"/><stop offset=".6" stop-color="#4B3A9E"/><stop offset="1" stop-color="#1C1640"/></radialGradient>'
            '<linearGradient id="gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2B1E2C"/><stop offset=".35" stop-color="#17121D"/><stop offset="1" stop-color="#0B0A10"/></linearGradient>'
            f'<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{P["cyan"]}" stop-opacity=".15"/><stop offset="1" stop-color="{P["cyan"]}" stop-opacity=".6"/></linearGradient>'
            '<filter id="gl" x="-2" y="-2" width="5" height="5"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="sc"><rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" rx="12"/></clipPath>')
    css = ('<style>@keyframes rg{0%{transform:scale(.4);opacity:.9}100%{transform:scale(1.5);opacity:0}}.rg{transform-box:fill-box;transform-origin:center;animation:rg 1.8s ease-out infinite}'
           '@keyframes pu{0%,100%{opacity:1}50%{opacity:.3}}.pu{animation:pu 1.6s ease-in-out infinite}</style>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-label="Autopilot: a rover explores my latest work. It drives over the terrain to a beacon for each repo I committed to lately, scans it and logs it: '
           + ', '.join(f'{n} ({count[n]} commits)' for n in picks) + f'. Mission day {mday}, {odo} commits on the odometer, last contact {age}.">'
           f'{css}<defs>{defs}</defs>'
           f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="url(#bg)" stroke="{P["line"]}"/>'
           f'<circle cx="{tx + 5}" cy="{38 if layout == "wide" else 34}" r="4" fill="{P["acc"]}" class="pu"/>'
           f'<g clip-path="url(#sc)">' + ''.join(scene) + f'</g>'
           f'<rect x="{sx0 + .5}" y="{sy0 + .5}" width="{sw - 1}" height="{sh - 1}" rx="12" fill="none" stroke="{P["line"]}"/>'
           + ''.join(panel) + ''.join(tsvg) + '</svg>')
    open(os.path.join(OUT, f'autopilot-{layout}-dark.svg'), 'w').write(svg)
    print(layout, len(svg) // 1024, 'KB', 'beacons', picks, 'loop', round(T, 1), 's', 'day', mday)
