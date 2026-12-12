# Draws my GitHub as an rqt_graph. I am the root node, every repo I worked on
# lately is a node I publish to, and each repo publishes on a topic named after
# its main language. Packets run along the edges at the rate I committed in the
# last 90 days, so busy repos stream and quiet ones trickle. Each message is a
# commit I authored in one of my public repos.
# Standard library only. Output: rosgraph-{wide,mobile}-dark.svg
import json, os, math, datetime, urllib.request

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
# Staging copies and automation repos stay off the graph: their commits are
# mostly scripted and would crowd out the robotics work.
HIDE = {n.strip().lower() for n in os.environ.get('HIDE_REPOS', 'coco-labs-staging,ai-ap-employee').split(',') if n.strip()}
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
        if r.get('fork') or r['name'].lower() in HIDE or r['name'].lower() == LOGIN.lower() or (r.get('pushed_at') or '') < since: continue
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
now = datetime.datetime.now(datetime.timezone.utc)
lang = {r['name']: r.get('language') for r in repos if not r.get('fork') and r['name'].lower() not in HIDE}
# messages per repo: my commits in the last 90 days, newest commit as the last message
msgs = {n: len(v) for n, v in commits.items() if v and n in lang}
last = {n: max(datetime.datetime.fromisoformat(d.replace('Z', '+00:00')) for d in commits[n]) for n in msgs}
if not msgs:  # nothing public in 90 days: fall back to the most recently pushed repos
    for r in sorted((r for r in repos if not r.get('fork') and r['name'].lower() not in HIDE and r['name'].lower() != LOGIN.lower()), key=lambda r: r.get('pushed_at') or '', reverse=True)[:5]:
        msgs[r['name']] = 1; last[r['name']] = datetime.datetime.fromisoformat((r.get('pushed_at') or now.isoformat()).replace('Z', '+00:00'))
nodes = sorted(msgs, key=lambda n: -msgs[n])[:6]
TOP = {'Python': '/python', 'Jupyter Notebook': '/python', 'C++': '/cpp', 'C': '/c', 'CMake': '/cpp', 'HTML': '/web', 'CSS': '/web',
       'JavaScript': '/web', 'TypeScript': '/web', 'Shell': '/shell', 'MATLAB': '/matlab'}
topic_of = {n: TOP.get(lang.get(n), '/' + (lang.get(n) or 'docs').lower().replace(' ', '_')) for n in nodes}
topics = sorted(set(topic_of.values()), key=lambda t: -sum(msgs[n] for n in nodes if topic_of[n] == t))
tmsgs = {t: sum(msgs[n] for n in nodes if topic_of[n] == t) for t in topics}
total = sum(msgs[n] for n in nodes)
newest = max(nodes, key=lambda n: last[n]) if nodes else ''
ago = (lambda s: 'just now' if s < 120 else f'{s // 60} min ago' if s < 3600 else f'{s // 3600} h ago' if s < 86400 else f'{s // 86400} d ago')(int((now - last[newest]).total_seconds())) if nodes else 'n/a'
TCOL = [P['acc2'], P['green'], P['vio'], P['cyan'], P['acc']]
fmt = lambda v: f'{v:.1f}'

for layout in ('wide', 'mobile'):
    W = 880 if layout == 'wide' else 480
    if layout == 'wide':
        H, xm, xr, xt, rrx, y0, y1, fs, cut = 440, 360, 560, 778, 82, 70, 410, 10.5, 22
    else:
        H, xm, xr, xt, rrx, y0, y1, fs, cut = 700, 62, 228, 404, 78, 300, 660, 9.5, 19
    n = max(1, len(nodes))
    ny = lambda i: (y0 + y1) / 2 if n == 1 else y0 + (y1 - y0) * (i + .5) / n
    ty = {t: (y0 + y1) / 2 if len(topics) == 1 else y0 + (y1 - y0) * (k + .5) / len(topics) for k, t in enumerate(topics)}
    ym = (y0 + y1) / 2
    o, texts = [], []
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    o.append(f'<circle cx="{xr}" cy="{ym}" r="{(y1 - y0) * .62:.0f}" fill="url(#hz)"/>')
    # dotted canvas grid, like a node editor
    o.append(f'<rect x="{xm - 70 if layout == "wide" else 12}" y="{y0 - 34}" width="{(xt + 70) - (xm - 70) if layout == "wide" else W - 24}" height="{y1 - y0 + 68}" rx="12" fill="url(#dots)" opacity=".5"/>')
    # edges with packets
    edge = lambda x1, y1_, x2, y2: f'M{fmt(x1)} {fmt(y1_)} C{fmt((x1 + x2) / 2)} {fmt(y1_)} {fmt((x1 + x2) / 2)} {fmt(y2)} {fmt(x2)} {fmt(y2)}'
    mw = 46 if layout == 'wide' else 40
    for i, nd in enumerate(nodes):
        y = ny(i); t = topic_of[nd]; col = TCOL[topics.index(t) % len(TCOL)]
        rate = msgs[nd]; dur = max(1.6, 6.5 - 1.6 * math.log1p(rate)); k = 1 + min(3, rate // 6)
        for d, c_, op in ((edge(xm + mw, ym, xr - rrx, y), P['cyan'], .5), (edge(xr + rrx, y, xt - 52, ty[t]), col, .5)):
            o.append(f'<path d="{d}" fill="none" stroke="{c_}" stroke-opacity=".28" stroke-width="1.2"/>')
            for j in range(k):
                o.append(f'<circle r="2.6" fill="{c_}" filter="url(#gl)"><animateMotion dur="{dur:.2f}s" begin="{-dur * j / k:.2f}s" repeatCount="indefinite" path="{d}"/></circle>')
        # arrowhead into the topic
        ax = xt - 52
        o.append(f'<path d="M{ax - 7} {fmt(ty[t] - 4)} L{ax} {fmt(ty[t])} L{ax - 7} {fmt(ty[t] + 4)}" fill="none" stroke="{col}" stroke-width="1.3"/>')
    # root node: me
    o.append(f'<ellipse cx="{xm}" cy="{ym}" rx="{mw}" ry="22" fill="#141A28" stroke="{P["acc"]}" stroke-width="1.6" filter="url(#gl)"/>'
             f'<ellipse cx="{xm}" cy="{ym}" rx="{mw}" ry="22" fill="none" stroke="{P["acc"]}" stroke-width="1"><animate attributeName="rx" values="{mw};{mw + 12}" dur="2.4s" repeatCount="indefinite"/>'
             f'<animate attributeName="ry" values="22;34" dur="2.4s" repeatCount="indefinite"/><animate attributeName="opacity" values=".7;0" dur="2.4s" repeatCount="indefinite"/></ellipse>')
    texts.append(('/gautham', 'monob', fs + 1, xm, ym + 4, 'ink', 'middle', 0))
    # repo nodes
    for i, nd in enumerate(nodes):
        y = ny(i); hot = nd == newest
        o.append(f'<ellipse cx="{xr}" cy="{fmt(y)}" rx="{rrx}" ry="19" fill="#121725" stroke="{P["acc"] if hot else P["cyan"]}" stroke-opacity="{1 if hot else .55}" stroke-width="{1.5 if hot else 1.1}"/>')
        label = '/' + (nd if len(nd) <= cut else nd[:cut - 2] + '..')
        texts.append((label, 'mono', fs, xr, y + 1, 'ink', 'middle', 0))
        texts.append((f'{msgs[nd]} msgs' + (' · latest' if hot else ''), 'mono', fs - 2, xr, y + 12, 'acc' if hot else 'ink3', 'middle', .02))
        if hot:
            o.append(f'<circle cx="{xr - rrx + 10}" cy="{fmt(y - 9)}" r="3" fill="{P["acc"]}"><animate attributeName="opacity" values="1;.2;1" dur="1.2s" repeatCount="indefinite"/></circle>')
    # topic boxes
    for k, t in enumerate(topics):
        col = TCOL[k % len(TCOL)]; y = ty[t]
        o.append(f'<rect x="{xt - 52}" y="{fmt(y - 17)}" width="104" height="34" rx="5" fill="#121725" stroke="{col}" stroke-width="1.2"/>')
        o.append(f'<rect x="{xt - 52}" y="{fmt(y - 17)}" width="104" height="34" rx="5" fill="{col}" opacity=".0"><animate attributeName="opacity" values=".18;0;0" keyTimes="0;.3;1" dur="{max(1.2, 4 - math.log1p(tmsgs[t])):.2f}s" repeatCount="indefinite"/></rect>')
        texts.append((t, 'monob', fs, xt, y + 1, 'ink', 'middle', 0))
        texts.append((f'{tmsgs[t]} msgs', 'mono', fs - 2, xt, y + 12, 'ink3', 'middle', .02))
    # column captions
    for x, cap in ((xm, 'me'), (xr, 'nodes · repos'), (xt, 'topics · languages')):
        texts.append((cap, 'mono', 9, x, y0 - 16, 'ink3', 'middle', .08))
    stats = ((f'{len(nodes)}', 'active nodes', 'ink'), (f'{len(topics)}', 'topics', 'acc2'), (f'{total}', 'commits, 90 days', 'cyan'), (ago, 'last message', 'ink'))
    if layout == 'wide':
        texts += [('ROS GRAPH · MY REPOS', 'monob', 11, 56, 48, 'acc', 'start', .14),
                  ('rqt_graph of', 'disp', 27, 40, 90, 'ink', 'start', -.01),
                  ('my GitHub.', 'disp', 27, 40, 122, 'ink', 'start', -.01),
                  ('Each repo I worked on lately is a node', 'sans', 12.5, 40, 152, 'ink2', 'start', 0),
                  ('that publishes on its language topic.', 'sans', 12.5, 40, 170, 'ink2', 'start', 0),
                  ('Packets flow at the rate I committed', 'sans', 12.5, 40, 188, 'ink2', 'start', 0),
                  ('over the last 90 days.', 'sans', 12.5, 40, 206, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 40 + (k % 2) * 130; y = 268 + (k // 2) * 66
            texts += [(num, 'disp', 30 if len(num) < 6 else 22, x, y, col, 'start', -.02), (lab, 'mono', 10, x, y + 18, 'ink3', 'start', .04)]
        texts.append(('live from my public repos', 'mono', 9.5, 40, 416, 'ink3', 'start', .02))
    else:
        texts += [('ROS GRAPH · MY REPOS', 'monob', 11, 40, 40, 'acc', 'start', .14),
                  ('rqt_graph of my GitHub.', 'disp', 26, 24, 80, 'ink', 'start', -.01),
                  ('Each repo I worked on lately is a node that', 'sans', 13.5, 24, 110, 'ink2', 'start', 0),
                  ('publishes on its language topic. Packets flow', 'sans', 13.5, 24, 129, 'ink2', 'start', 0),
                  ('at the rate I committed over the last 90 days.', 'sans', 13.5, 24, 148, 'ink2', 'start', 0)]
        for k, (num, lab, col) in enumerate(stats):
            x = 24 + (k % 2) * 220; y = 196 + (k // 2) * 50
            texts += [(num, 'disp', 24, x, y, col, 'start', -.02), (lab, 'mono', 9.5, x, y + 16, 'ink3', 'start', .04)]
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
            f'<radialGradient id="hz"><stop offset="0" stop-color="{P["vio"]}" stop-opacity=".18"/><stop offset="1" stop-color="{P["vio"]}" stop-opacity="0"/></radialGradient>'
            f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="{P["ink3"]}" opacity=".35"/></pattern>'
            '<filter id="gl" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>')
    desc = ', '.join(f'{nd} ({msgs[nd]} on {topic_of[nd]})' for nd in nodes)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-label="My GitHub drawn as a ROS rqt_graph: {len(nodes)} repos I worked on in the last 90 days, publishing {total} commits on {len(topics)} language topics. {desc}. Last message {ago}.">'
           f'<defs>{defs}</defs><g clip-path="url(#card)">' + ''.join(o) + ''.join(tsvg) +
           f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{P["line"]}"/></svg>')
    open(os.path.join(OUT, f'rosgraph-{layout}-dark.svg'), 'w').write(svg)
    print(layout, len(svg) // 1024, 'KB', 'nodes', len(nodes), 'topics', topics, 'msgs', total, 'last', ago)
