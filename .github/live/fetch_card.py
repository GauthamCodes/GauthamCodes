# A neofetch-style card about me with live GitHub numbers, after the
# terminal-card profiles (Andrew6rant and others). The lines type in one by
# one. Standard library only. Output: fetch-{wide,mobile}-{dark,light}.svg
import json, os, datetime, urllib.request, urllib.parse

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
OUT = os.environ.get('OUT_DIR', 'out')
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
HDR = {'Authorization': 'bearer ' + os.environ.get('GH_TOKEN', ''), 'Content-Type': 'application/json', 'Accept': 'application/vnd.github+json'}

if os.environ.get('FETCH_FILE'):
    d = json.load(open(os.environ['FETCH_FILE']))
else:
    q = {'query': 'query($l:String!){user(login:$l){followers{totalCount} '
                  'repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount nodes{name stargazerCount languages(first:12){edges{size node{name color}}}}} '
                  'contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}',
         'variables': {'l': LOGIN}}
    u = json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/graphql', data=json.dumps(q).encode(), headers=HDR), timeout=30))['data']['user']
    s = json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/search/issues?' + urllib.parse.urlencode({'q': f'author:{LOGIN} type:pr is:merged', 'per_page': 1}), headers=HDR), timeout=30))
    cc = u['contributionsCollection']
    d = {'repos': [{'name': n['name'], 'stars': n['stargazerCount'], 'langs': {e['node']['name']: [e['size'], e['node']['color'] or '#8b949e'] for e in n['languages']['edges']}} for n in u['repositories']['nodes']],
         'repo_count': u['repositories']['totalCount'], 'followers': u['followers']['totalCount'], 'merged': s['total_count'],
         'commits': cc['totalCommitContributions'], 'total': cc['contributionCalendar']['totalContributions'],
         'days': [x['contributionCount'] for w in cc['contributionCalendar']['weeks'] for x in w['contributionDays']]}

repos = [r for r in d['repos'] if r['name'].lower() != LOGIN.lower()]
stars = sum(r['stars'] for r in repos)
days = d['days']; today_n = days[-1] if days else 0
streak = 0
for n in days[::-1][(1 if today_n == 0 else 0):]:
    if n == 0: break
    streak += 1
# language share: each repo counts once, split by how much of it is each language
share = {}; colour = {}
for r in repos:
    tot = sum(v[0] for v in r['langs'].values())
    for k, (b, c) in r['langs'].items():
        share[k] = share.get(k, 0) + b / tot; colour[k] = c
top = sorted(share.items(), key=lambda kv: -kv[1])[:5]
ssum = sum(v for _, v in top) or 1
now = datetime.date.today(); m = (now.year - 2025) * 12 + now.month - 1
uptime = f'{m // 12} year{"s" if m // 12 != 1 else ""}, {m % 12} month{"s" if m % 12 != 1 else ""} on robots'

PAL = {
    'dark': dict(bg='#0B0D10', line='#242B35', ink='#EEF1F4', ink2='#A6AFBA', ink3='#5C6672', accent='#FF6A2B', cyan='#4FD1C5', green='#39D353', track='#161B22'),
    'light': dict(bg='#F6F5F1', line='#E0DDD5', ink='#111418', ink2='#4A525C', ink3='#A3A9B0', accent='#E2500F', cyan='#0E8C80', green='#216E39', track='#EBEDF0')}
ART = ['                  ___________',
       '                 /   (O)     \\====[]>',
       '                /  _______   /',
       '               /  /       \\_/',
       '              /  /',
       '             /  /',
       '       .----\'  \'----.',
       '      (     (O)      )',
       '       \'----.  .----\'',
       '            |  |',
       '         ___|  |___',
       '        |  ______  |',
       '        | |      | |',
       '     ___| |______| |___',
       '    |__________________|']

for layout in ('wide', 'mobile'):
    wide = layout == 'wide'
    W = 880 if wide else 480
    fs = 13 if wide else 11.4
    lh = 20 if wide else 17.5
    cw = fs * 0.6
    kw = 14 if wide else 13
    rows = [('head', f'gautham@agile-robots'), ('rule', '-' * 20)]
    info = [('Role', 'Robotics software engineer'), ('Host', 'Agile Robots, Bengaluru'), ('Now', 'Franka FR3 · Humanoid Cell'),
            ('Kernel', 'ROS 2 Jazzy · ros2_control · Nav2'), ('Uptime', uptime), ('Shell', 'C++ · Python · Embedded C'),
            ('Sim', 'Gazebo Harmonic · Isaac Sim'), ('Papers', '3 IEEE ICRM, 2 for 2026'), ('Built', '13+ robots · 5 internships' if wide else '13+ robots, 5 internships')]
    if not wide:
        info = [(k, v.replace(' · ros2_control', '')) for k, v in info]
    rows += [('kv', k, v) for k, v in info]
    rows += [('blank',), ('sect', 'GitHub'),
             ('kv', 'Contributions', f'{d["total"]:,} past year'), ('kv', 'Streak', f'{streak} day{"s" if streak != 1 else ""}  ·  {today_n} today'),
             ('kv', 'Repos', f'{len(repos)} public  ·  {stars} stars'), ('kv', 'PRs merged', f'{d["merged"]:,}  ·  {d["commits"]:,} commits'),
             ('langs',), ('blank',), ('sect', 'Contact'),
             ('kv', 'Portfolio', 'gauthamcodes.github.io'), ('kv', 'LinkedIn', 'in/gautham-anil21')]
    ax, ay, afs = (34, 0, 12.2) if wide else (40, 58, 10.4)
    tx = 352 if wide else 24
    ty = 56 if wide else ay + len(ART) * afs * 1.25 + 34
    H = ty + len(rows) * lh + 24
    if wide: ay = (H - len(ART) * afs * 1.25) / 2 + afs
    # build text items: (string, font, size, x, y, colour, row index)
    items = []
    for i, line in enumerate(ART):
        items.append((line, 'mono', afs, ax, ay + i * afs * 1.25, 'ink3', -1, 'art'))
    for i, r in enumerate(rows):
        y = ty + i * lh
        if r[0] == 'head':
            items += [('gautham', 'monob', fs, tx, y, 'accent', i, ''), ('@', 'monob', fs, tx + 7 * cw, y, 'ink2', i, ''), ('agile-robots', 'monob', fs, tx + 8 * cw, y, 'accent', i, '')]
        elif r[0] == 'rule':
            items.append((r[1], 'mono', fs, tx, y, 'ink3', i, ''))
        elif r[0] == 'sect':
            items.append((f'- {r[1]} ' + '-' * ((46 if wide else 38) - len(r[1])), 'mono', fs, tx, y, 'ink3', i, ''))
            items.append((r[1], 'monob', fs, tx + 2 * cw, y, 'ink2', i, ''))
        elif r[0] == 'kv':
            k, v = r[1], r[2]
            items.append((k, 'monob', fs, tx, y, 'accent', i, ''))
            items.append((' ' + '.' * max(1, kw - len(k)) + ' ', 'mono', fs, tx + len(k) * cw, y, 'ink3', i, ''))
            items.append((v, 'mono', fs, tx + (kw + 2) * cw, y, 'ink', i, ''))
    for theme, pal in PAL.items():
        used = {}; tsvg = []
        for s_, font, size, x, y, col, ri, tag in items:
            gl = G[font]; sc = size / 100; pen = 0; parts = []
            # monospace: put every character on the grid so dots and values line up
            step = 60
            for ch in s_:
                g = gl.get(ch, gl[' '])
                if g[1]:
                    gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen + (step - g[0]) / 2:.1f}"/>')
                pen += step
            hl = ri >= 0 and tag != 'art'
            fill = pal[col]
            if tag == 'art' and ('(O)' in s_ or '[]>' in s_):
                # joints and the gripper in the accent colour
                parts2 = []; pen = 0
                for ci, ch in enumerate(s_):
                    g = gl.get(ch, gl[' '])
                    hot = s_[max(0, ci - 1):ci + 2] == '(O)' or s_[ci - 1:ci + 1] == '(O' or ch == 'O' or (ch in '[]>' and '[]>' in s_[max(0, ci - 2):ci + 3])
                    if g[1]: parts2.append(f'<use href="#{font}{ord(ch)}" x="{pen + (step - g[0]) / 2:.1f}"' + (f' fill="{pal["accent"]}"' if hot else '') + '/>')
                    pen += step
                parts = parts2
            tsvg.append((ri, f'<g transform="translate({x:.1f} {y:.1f}) scale({sc:.4f})" fill="{fill}">' + ''.join(parts) + '</g>'))
        # language bar row
        li = next(i for i, r in enumerate(rows) if r[0] == 'langs')
        ly = ty + li * lh - fs * 0.75
        bx = tx; bw = (W - 40 - tx) if wide else (W - 48)
        segs = []; acc = 0
        for k, v in top:
            w = bw * v / ssum; segs.append(f'<rect x="{bx + acc:.1f}" y="{ly:.1f}" width="{max(w - 2, 1):.1f}" height="6" rx="3" fill="{colour[k]}"/>'); acc += w
        leg = []; lx = bx
        for k, v in top:
            lab = f'{k} {round(v / ssum * 100)}%'
            gl = G['mono']; sc = (fs - 2) / 100; parts = []; pen = 0
            for ch in lab:
                g = gl.get(ch, gl[' '])
                if g[1]: used[f'mono{ord(ch)}'] = g[1]; parts.append(f'<use href="#mono{ord(ch)}" x="{pen + (60 - g[0]) / 2:.1f}"/>')
                pen += 60
            leg.append(f'<circle cx="{lx + 4:.1f}" cy="{ly + 17:.1f}" r="3.5" fill="{colour[k]}"/><g transform="translate({lx + 12:.1f} {ly + 21:.1f}) scale({sc:.4f})" fill="{pal["ink2"]}">' + ''.join(parts) + '</g>')
            lx += 12 + len(lab) * 0.6 * (fs - 2) + (14 if wide else 9)
        lang_svg = ''.join(segs) + ''.join(leg)
        # typing reveal: each row is uncovered left to right, one after another
        clips = []; body = []
        nrow = len(rows)
        for i in range(nrow):
            y = ty + i * lh
            b = 0.4 + i * 0.16
            clips.append(f'<clipPath id="r{i}"><rect x="{tx - 4}" y="{y - lh + 4:.1f}" width="0" height="{lh + (14 if rows[i][0] == "langs" else 2)}">'
                         f'<animate attributeName="width" from="0" to="{W - tx}" begin="{b:.2f}s" dur="0.45s" fill="freeze"/></rect></clipPath>')
            inner = ''.join(t for ri, t in tsvg if ri == i) + (lang_svg if rows[i][0] == 'langs' else '')
            if inner: body.append(f'<g clip-path="url(#r{i})">{inner}</g>')
        art = ''.join(t for ri, t in tsvg if ri == -1)
        end = 0.4 + nrow * 0.16 + 0.45
        cy = ty + (nrow - 1) * lh
        cur = (f'<rect x="{tx}" y="{cy + lh - fs * 0.8:.1f}" width="{cw:.1f}" height="{fs * 0.95:.1f}" fill="{pal["accent"]}" opacity="0">'
               f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.01;0.5;0.51;1" begin="{end:.2f}s" dur="1.1s" repeatCount="indefinite"/></rect>')
        defs = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items()) + ''.join(clips)
        sep = (f'<line x1="{tx - 26}" y1="40" x2="{tx - 26}" y2="{H - 30:.0f}" stroke="{pal["line"]}"/>' if wide else
               f'<line x1="24" y1="{ty - 28:.0f}" x2="{W - 24}" y2="{ty - 28:.0f}" stroke="{pal["line"]}"/>')
        dots = ''.join(f'<circle cx="{(26 if wide else 24) + i * 14}" cy="{24 if wide else 22}" r="4" fill="{c}"/>' for i, c in enumerate(('#FF5F57', '#FEBC2E', '#28C840')))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" '
               f'aria-label="A neofetch-style card about me. Robotics software engineer at Agile Robots, Bengaluru, working with Franka FR3 arms and builder of the Humanoid Cell. Three IEEE ICRM papers: one published in 2025, two accepted for 2026. '
               f'GitHub: {d["total"]:,} contributions in the past year, a {streak}-day streak, {len(repos)} public repos, {d["merged"]:,} pull requests merged. '
               f'Top languages: {", ".join(k for k, _ in top)}.">'
               f'<defs>{defs}</defs>'
               f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1:.0f}" rx="16" fill="{pal["bg"]}" stroke="{pal["line"]}"/>'
               + dots + sep + art + ''.join(body) + cur + '</svg>')
        open(os.path.join(OUT, f'fetch-{layout}-{theme}.svg'), 'w').write(svg)
    print(layout, 'H', round(H), 'total', d['total'], 'streak', streak, 'repos', len(repos), 'merged', d['merged'], 'top', [(k, round(v / ssum * 100)) for k, v in top])
