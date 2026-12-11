# Draws when I code as an oscilloscope trace. The commits I authored in my
# public repos over the last 90 days is binned by hour of day in Bengaluru time and drawn as a
# glowing phosphor signal: channel 1 is weekdays, channel 2 is weekends. A beam
# sweeps the trace and a marker shows the time the picture was drawn.
# Standard library only. Output: scope-{wide,mobile}-dark.svg
import json, os, math, datetime, urllib.request

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
OUT = os.environ.get('OUT_DIR', 'out')
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
get = lambda path: json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com' + path,
      headers={'Authorization': 'Bearer ' + os.environ.get('GH_TOKEN', ''), 'Accept': 'application/vnd.github+json'}), timeout=20))
now_utc = datetime.datetime.now(datetime.timezone.utc)
since = (now_utc - datetime.timedelta(days=90)).strftime('%Y-%m-%dT%H:%M:%SZ')
if os.environ.get('COMMITS_FILE'):
    data = json.load(open(os.environ['COMMITS_FILE'])); repos, commits = data['repos'], data['commits']
else:
    try:
        repos = get(f'/users/{LOGIN}/repos?per_page=100&type=owner')
    except Exception as err:
        print('repos not read:', err); repos = []
    commits = {}
    for r in repos:
        if r.get('fork') or r['name'].lower() == LOGIN.lower() or (r.get('pushed_at') or '') < since: continue
        for page in (1, 2, 3, 4, 5):
            try:
                chunk = get(f'/repos/{LOGIN}/{r["name"]}/commits?author={LOGIN}&since={since}&per_page=100&page={page}')
            except Exception as err:
                print('commits not read for', r['name'], err); break
            commits.setdefault(r['name'], []).extend(c['commit']['author']['date'] for c in chunk)
            if len(chunk) < 100: break
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
P = dict(bg0='#0E1220', bg1='#07080D', line='#1E2533', ink='#F2F4F8', ink2='#A9B2C3', ink3='#6B7588', acc='#FF6A2B', acc2='#FFB347',
         cyan='#4FD1C5', vio='#7C5CFF', green='#3DDC97')
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
now = datetime.datetime.now(IST)
wk, we, dow = [0.0] * 24, [0.0] * 24, [0] * 7
for d in (d for v in commits.values() for d in v):
    t = datetime.datetime.fromisoformat(d.replace('Z', '+00:00')).astimezone(IST)
    (we if t.weekday() >= 5 else wk)[t.hour] += 1
    dow[t.weekday()] += 1
n_ev = int(sum(wk) + sum(we))
# smooth around the clock so the trace reads as a signal, not bars
sm = lambda b: [sum(b[(h + k) % 24] * math.exp(-k * k / 2.2) for k in range(-3, 4)) for h in range(24)]
s1, s2 = sm(wk), sm(we)
both = [a + b for a, b in zip(wk, we)]
peak = max(range(24), key=lambda h: s1[h] + s2[h]) if n_ev else 21
night = round(100 * sum(both[h] for h in (22, 23, 0, 1, 2, 3, 4)) / n_ev) if n_ev else 0
DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
bday = DAYS[max(range(7), key=lambda d: dow[d])] if n_ev else '-'
hr = lambda h: f'{(h % 12) or 12} {"AM" if h < 12 else "PM"}'
mood = 'night owl' if night >= 30 else 'early bird' if sum(both[5:10]) > .3 * max(1, n_ev) else 'day shift'
fmt = lambda v: f'{v:.1f}'
SW = 7.0

for layout in ('wide', 'mobile'):
    W = 880 if layout == 'wide' else 480
    if layout == 'wide':
        H, sx, sy, sw, sh = 440, 330, 40, 510, 330
    else:
        H, sx, sy, sw, sh = 640, 20, 270, 440, 300
    o, texts = [], []
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    # instrument bezel and screen
    o.append(f'<rect x="{sx - 12}" y="{sy - 12}" width="{sw + 24}" height="{sh + 44}" rx="18" fill="#161B27" stroke="{P["line"]}"/>')
    o.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="10" fill="url(#crt)" stroke="#0A0D14" stroke-width="2"/>')
    gx0, gy0, gw, gh = sx + 18, sy + 34, sw - 36, sh - 66
    for k in range(9):
        x = gx0 + gw * k / 8
        o.append(f'<line x1="{fmt(x)}" y1="{gy0}" x2="{fmt(x)}" y2="{gy0 + gh}" stroke="{P["green"]}" stroke-opacity="{.22 if k in (0, 4, 8) else .1}"/>')
    for k in range(7):
        y = gy0 + gh * k / 6
        o.append(f'<line x1="{gx0}" y1="{fmt(y)}" x2="{gx0 + gw}" y2="{fmt(y)}" stroke="{P["green"]}" stroke-opacity="{.22 if k in (0, 3, 6) else .1}"/>')
    for k in range(41):  # minor ticks on the centre lines
        x = gx0 + gw * k / 40; y = gy0 + gh / 2
        o.append(f'<line x1="{fmt(x)}" y1="{fmt(y - 2.5)}" x2="{fmt(x)}" y2="{fmt(y + 2.5)}" stroke="{P["green"]}" stroke-opacity=".25"/>')
    top = max(max(s1), max(s2), 1e-6)
    pts = lambda s: [(gx0 + gw * h / 24, gy0 + gh - 8 - (gh - 24) * v / top) for h, v in enumerate(s + s[:1])]
    path = lambda p: f'M{fmt(p[0][0])} {fmt(p[0][1])} ' + ' '.join(
        f'C{fmt(p[i][0] + (p[i + 1][0] - p[max(0, i - 1)][0]) / 6)} {fmt(p[i][1] + (p[i + 1][1] - p[max(0, i - 1)][1]) / 6)} '
        f'{fmt(p[i + 1][0] - (p[min(len(p) - 1, i + 2)][0] - p[i][0]) / 6)} {fmt(p[i + 1][1] - (p[min(len(p) - 1, i + 2)][1] - p[i][1]) / 6)} '
        f'{fmt(p[i + 1][0])} {fmt(p[i + 1][1])}' for i in range(len(p) - 1))
    d1, d2 = path(pts(s1)), path(pts(s2))
    o.append(f'<g clip-path="url(#scr{layout})">')
    o.append(f'<path d="{d2}" fill="none" stroke="{P["acc2"]}" stroke-width="5" opacity=".18" filter="url(#ph)"/><path d="{d2}" fill="none" stroke="{P["acc2"]}" stroke-width="1.3" opacity=".8"/>')
    o.append(f'<path d="{d1}" fill="none" stroke="{P["cyan"]}" stroke-width="7" opacity=".25" filter="url(#ph)"/><path d="{d1}" fill="none" stroke="#B9FFF4" stroke-width="1.8"/>')
    # sweep: a soft band and a bright spot that rides channel 1
    o.append(f'<rect x="{gx0 - 60}" y="{gy0}" width="60" height="{gh}" fill="url(#band)"><animate attributeName="x" values="{gx0 - 60};{gx0 + gw - 60}" dur="{SW}s" repeatCount="indefinite"/></rect>')
    o.append(f'<circle r="4" fill="#E9FFFC" filter="url(#ph)"><animateMotion dur="{SW}s" repeatCount="indefinite" path="{d1}"/></circle>')
    # now marker
    nx = gx0 + gw * (now.hour + now.minute / 60) / 24
    o.append(f'<line x1="{fmt(nx)}" y1="{gy0}" x2="{fmt(nx)}" y2="{gy0 + gh}" stroke="{P["acc"]}" stroke-width="1.2" stroke-dasharray="3 3"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></line>')
    o.append('</g>')
    # peak marker
    px, py = pts(s1 if s1[peak] >= s2[peak] else s2)[peak]
    o.append(f'<circle cx="{fmt(px)}" cy="{fmt(py)}" r="6" fill="none" stroke="{P["acc2"]}" stroke-width="1.2"/>')
    texts.append((f'peak {hr(peak)}', 'mono', 9.5, px, py - 12, 'acc2', 'middle', .02))
    texts.append((f'now {now:%H:%M}', 'monob', 9.5, nx + (6 if nx < gx0 + gw - 70 else -6), gy0 + 12, 'acc', 'start' if nx < gx0 + gw - 70 else 'end', .02))
    # screen readouts
    texts += [('CH1 weekdays', 'monob', 9.5, gx0, sy + 22, 'cyan', 'start', .04), ('CH2 weekends', 'monob', 9.5, gx0 + 110, sy + 22, 'acc2', 'start', .04),
              ('3 h/div · IST', 'mono', 9.5, gx0 + gw, sy + 22, 'ink3', 'end', .04)]
    for k in range(9):
        texts.append((f'{3 * k:02d}', 'mono', 9, gx0 + gw * k / 8, gy0 + gh + 16, 'ink3', 'middle', .02))
    # knobs under the screen
    ky = sy + sh + 17
    for k, lab in enumerate(('TIME', 'VOLTS', 'TRIG')):
        kx = sx + sw - 30 - 54 * (2 - k)
        o.append(f'<circle cx="{kx}" cy="{ky}" r="8" fill="#0F131C" stroke="{P["line"]}"/><line x1="{kx}" y1="{ky}" x2="{kx + 4}" y2="{ky - 6}" stroke="{P["ink2"]}" stroke-width="1.4"/>')
        texts.append((lab, 'mono', 8, kx - 12, ky + 3, 'ink3', 'end', .06))
    o.append(f'<circle cx="{sx + 10}" cy="{ky}" r="3.5" fill="{P["green"]}" filter="url(#ph)"><animate attributeName="opacity" values="1;.4;1" dur="2s" repeatCount="indefinite"/></circle>')
    texts.append(('LIVE', 'monob', 8.5, sx + 20, ky + 3, 'green', 'start', .1))
    stats = ((hr(peak), 'peak hour', 'acc2'), (f'{night}%', 'after 10 PM', 'cyan'), (bday, 'busiest day', 'ink'), (f'{n_ev}', 'commits, 90 days', 'ink'))
    if layout == 'wide':
        texts += [('SIGNAL · WHEN I CODE', 'monob', 11, 56, 48, 'acc', 'start', .14),
                  ('My hours, on', 'disp', 27, 40, 90, 'ink', 'start', -.01),
                  ('an oscilloscope.', 'disp', 27, 40, 122, 'ink', 'start', -.01),
                  ('The trace is my commits by hour of day', 'sans', 12.5, 40, 152, 'ink2', 'start', 0),
                  ('in Bengaluru time, over the last 90 days', 'sans', 12.5, 40, 170, 'ink2', 'start', 0),
                  (f'of my public repos. Verdict: {mood}.', 'sans', 12.5, 40, 188, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 40 + (k % 2) * 130; y = 258 + (k // 2) * 66
            texts += [(num, 'disp', 30, x, y, col, 'start', -.02), (lab, 'mono', 10, x, y + 18, 'ink3', 'start', .04)]
        texts.append(('live from my public repos', 'mono', 9.5, 40, 416, 'ink3', 'start', .02))
    else:
        texts += [('SIGNAL · WHEN I CODE', 'monob', 11, 40, 40, 'acc', 'start', .14),
                  ('My hours, on an oscilloscope.', 'disp', 24, 24, 80, 'ink', 'start', -.01),
                  ('My commits by hour of day in Bengaluru time,', 'sans', 13.5, 24, 110, 'ink2', 'start', 0),
                  (f'last 90 days, public repos. Verdict: {mood}.', 'sans', 13.5, 24, 129, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 24 + (k % 2) * 220; y = 180 + (k // 2) * 46
            texts += [(num, 'disp', 22, x, y, col, 'start', -.02), (lab, 'mono', 9.5, x, y + 15, 'ink3', 'start', .04)]
        texts.append(('live from my public repos', 'mono', 9.5, 24, H - 16, 'ink3', 'start', .02))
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
            f'<radialGradient id="crt" cx=".5" cy=".5" r=".75"><stop offset="0" stop-color="#0B1A1A"/><stop offset="1" stop-color="#05080B"/></radialGradient>'
            f'<linearGradient id="band" x1="0" x2="1"><stop offset="0" stop-color="{P["cyan"]}" stop-opacity="0"/><stop offset="1" stop-color="{P["cyan"]}" stop-opacity=".14"/></linearGradient>'
            f'<clipPath id="scr{layout}"><rect x="{gx0}" y="{gy0}" width="{gw}" height="{gh}"/></clipPath>'
            '<filter id="ph" x="-.2" y="-.5" width="1.4" height="2"><feGaussianBlur stdDeviation="3"/></filter>'
            f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-label="When I code, drawn as an oscilloscope trace of my commits in public repos by hour of day in Bengaluru time over the last 90 days: peak at {hr(peak)}, {night}% after 10 PM, busiest day {bday}, {n_ev} commits.">'
           f'<defs>{defs}</defs><g clip-path="url(#card)">' + ''.join(o) + ''.join(tsvg) +
           f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{P["line"]}"/></svg>')
    open(os.path.join(OUT, f'scope-{layout}-dark.svg'), 'w').write(svg)
    print(layout, len(svg) // 1024, 'KB', 'events', n_ev, 'peak', peak, 'night', night, bday, mood)
