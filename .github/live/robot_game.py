# "Drive my robot": visitors open an issue titled drive|up, drive|down,
# drive|left, drive|right or drive|auto. GitHub Actions runs this script,
# drives the robot along an aisle (or lets A* drive it to its target), and redraws
# the warehouse SVG shown on the profile README. Standard library only.
import json, os, re, heapq, random, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_DIR', 'out')
os.makedirs(OUT, exist_ok=True)
STATE = os.path.join(OUT, 'robot-state.json')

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
DOCK = [(c, r) for r in range(ROWS) for c in range(COLS) if MAP[r][c] == 'D']
SPOTS = sorted(k for k in FREE if MAP[k[1]][k[0]] == '.' and any((k[0]+a, k[1]+b) not in FREE and 0 <= k[0]+a < COLS and 0 <= k[1]+b < ROWS for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))

st = json.load(open(STATE)) if os.path.exists(STATE) else {
    'robot': [11, 7], 'carrying': False, 'parcel': [6, 3], 'deliveries': 0, 'moves': 0, 'drivers': [], 'last': [[11, 7]], 'note': 'Waiting for its first driver.'}

title = os.environ.get('TITLE', '').strip().lower()
author = os.environ.get('AUTHOR', '')
author = author if re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})', author or '') else 'someone'
m = re.fullmatch(r'drive\|(up|down|left|right|auto)', title)
reply = ''
if m:
    cmd = m.group(1)
    pos = tuple(st['robot']); trail = [list(pos)]
    target = DOCK if st['carrying'] else [tuple(st['parcel'])]
    if cmd == 'auto':
        openq = [(0, 0, pos)]; came = {pos: None}; best = {pos: 0}; reached = None
        while openq:
            f, g, cur = heapq.heappop(openq)
            if cur in target: reached = cur; break
            for nb in ((cur[0]+1, cur[1]), (cur[0]-1, cur[1]), (cur[0], cur[1]+1), (cur[0], cur[1]-1)):
                if nb in FREE and g + 1 < best.get(nb, 1e9):
                    best[nb] = g + 1; came[nb] = cur
                    heapq.heappush(openq, (g + 1 + min(abs(nb[0]-t[0]) + abs(nb[1]-t[1]) for t in target), g + 1, nb))
        steps = []
        k = reached
        while k is not None and k != pos: steps.append(k); k = came[k]
        steps.reverse()
        trail += [list(s) for s in steps]
        pos = steps[-1] if steps else pos
        st['note'] = f'@{author} let A* drive: {len(steps)} cells, straight to the ' + ('dock.' if st['carrying'] else 'parcel.')
    else:
        dc, dr = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[cmd]
        # drive like a warehouse AMR: keep going (up to 4 cells) until the
        # aisle ends or the robot reaches its parcel or the dock
        n = 0
        while n < 4 and (pos[0] + dc, pos[1] + dr) in FREE:
            pos = (pos[0] + dc, pos[1] + dr); trail.append(list(pos)); n += 1
            if pos in target: break
        if n:
            st['note'] = f'@{author} drove {cmd} {n} cell' + ('s.' if n > 1 else '.')
        else:
            st['note'] = f'@{author} tried {cmd}, but the lidar saw a shelf. Safety stop.'
    st['robot'] = list(pos); st['moves'] += 1; st['last'] = trail
    if not st['carrying'] and pos == tuple(st['parcel']):
        st['carrying'] = True; st['note'] += ' Parcel picked up!'
    elif st['carrying'] and pos in DOCK:
        st['carrying'] = False; st['deliveries'] += 1
        rnd = random.Random(st['moves'] * 7919 + st['deliveries'])
        st['parcel'] = list(rnd.choice([s for s in SPOTS if s != pos]))
        st['note'] += f' Delivered! That is delivery #{st["deliveries"]}.'
        st.setdefault('board', {})[author] = st.setdefault('board', {}).get(author, 0) + 1
    st['drivers'] = ([[author, cmd]] + st['drivers'])[:5]
    st['updated'] = datetime.datetime.now(datetime.timezone.utc).strftime('%d %b %Y, %H:%M UTC')
    json.dump(st, open(STATE, 'w'), indent=1)
    reply = st['note'] + ' Thanks for driving! Your move is on the profile now: https://github.com/GauthamCodes'
open(os.environ.get('REPLY_FILE', 'robot-reply.txt'), 'w').write(reply or 'That title is not a move I know. Use the buttons on the profile README.')

# ---------------- render
G = json.load(open(os.path.join(HERE, 'glyphs.json')))
PAL = {
    'dark': dict(bg='#0B0D10', card='#141920', line='#242B35', ink='#EEF1F4', ink2='#A6AFBA', ink3='#848E9A', accent='#FF6A2B', accent2='#FFB347', cyan='#4FD1C5', good='#3DDC97',
                 floor='#151A21', floor2='#12171D', shelf='#2E3640', box='#C4501C', dock='#3DDC97'),
    'light': dict(bg='#F6F5F1', card='#FFFFFF', line='#E0DDD5', ink='#111418', ink2='#4A525C', ink3='#646D77', accent='#E2500F', accent2='#C9780A', cyan='#0E8C80', good='#14915A',
                  floor='#E9E6DF', floor2='#E2DED6', shelf='#B9B3A8', box='#E7713A', dock='#14915A'),
}
for layout in ('wide', 'mobile'):
    if layout == 'wide': W, cw, dx, dy, ox, oy, sh = 880, 32.0, 11.0, 24.0, 374, 104, 32
    else: W, cw, dx, dy, ox, oy, sh = 480, 26.0, 9.0, 19.0, 64, 112, 26
    H = 404 if layout == 'wide' else oy + ROWS*dy + 196
    shapes = []; texts = []
    for r in range(ROWS):
        for c in range(COLS):
            x = ox + c*cw - r*dx; y = oy + r*dy; w = cw - 3; t = dy - 3
            kind = MAP[r][c]
            top = f'M{x:.1f} {y:.1f}h{w:.1f}l{-dx*(t/dy):.1f} {t:.1f}h{-w:.1f}z'
            if kind == 'S':
                h = sh
                shapes.append(f'<path d="M{x-dx*(t/dy):.1f} {y+t-h:.1f}h{w:.1f}v{h:.1f}h{-w:.1f}z" fill="{{shelf}}" filter="url(#dk)"/>')
                shapes.append(f'<path d="M{x+w:.1f} {y-h:.1f}l{-dx*(t/dy):.1f} {t:.1f}v{h:.1f}l{dx*(t/dy):.1f} {-t:.1f}z" fill="{{shelf}}" filter="url(#dk2)"/>')
                shapes.append(f'<path d="M{x:.1f} {y-h:.1f}h{w:.1f}l{-dx*(t/dy):.1f} {t:.1f}h{-w:.1f}z" fill="{{shelf}}"/>')
                bx = x - dx*(t/dy) + 4; by = y + t - h + 5
                shapes.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w*.38:.1f}" height="{h*.32:.1f}" rx="1.5" fill="{{box}}" opacity=".85"/><rect x="{bx + w*.45:.1f}" y="{by + h*.45:.1f}" width="{w*.38:.1f}" height="{h*.32:.1f}" rx="1.5" fill="{{box}}" opacity=".6"/>')
            else:
                fill = '{dock}' if kind == 'D' else '{cyan}' if kind == 'C' else ('{floor}' if (r + c) % 2 else '{floor2}')
                op = ' opacity=".35"' if kind in 'DC' else ''
                shapes.append(f'<path d="{top}" fill="{fill}"{op}/>')
    cx = lambda c, r: ox + c*cw - r*dx + (cw-3)/2 - dx*((dy-3)/dy)/2
    cy = lambda c, r: oy + r*dy + (dy-3)/2
    texts.append(('DOCK', 'monob', 10 if layout == 'wide' else 9, cx(0.5, 7), cy(0.5, 7) + 4, 'good', 'middle', .12))
    texts.append(('CHARGE', 'monob', 9 if layout == 'wide' else 8, cx(12.5, 7), cy(12.5, 7) + 3.5, 'cyan', 'middle', .1))
    # last move trail and parcel
    tr = st['last']
    if len(tr) > 1:
        shapes.append('<path d="M' + 'L'.join(f'{cx(c, r):.1f} {cy(c, r):.1f}' for c, r in tr) + '" fill="none" stroke="{accent}" stroke-width="2.4" stroke-dasharray="2 5" stroke-linecap="round" opacity=".8"/>')
    if not st['carrying']:
        pc, pr = st['parcel']; px, py = cx(pc, pr), cy(pc, pr)
        shapes.append(f'<g transform="translate({px:.1f} {py:.1f})"><path d="M-8 -4l8-4 8 4-8 4z" fill="{{accent2}}"/><path d="M-8 -4l8 4v9l-8-4z" fill="{{accent2}}" filter="url(#dk)"/><path d="M8 -4l-8 4v9l8-4z" fill="{{accent2}}" filter="url(#dk2)"/>'
                      f'<circle r="15" fill="none" stroke="{{accent2}}" stroke-width="1.5" class="rg"/></g>')
    # robot: drawn at its final cell, and replays its last move on every page load
    rc, rr = st['robot']; fx, fy = cx(rc, rr), cy(rc, rr)
    mp = 'M' + 'L'.join(f'{cx(c, r) - fx:.1f} {cy(c, r) - fy:.1f}' for c, r in tr)
    dur = max(0.6, 0.32*(len(tr) - 1))
    s = 1.0 if layout == 'wide' else 0.8
    shapes.append(f'<g transform="translate({fx:.1f} {fy:.1f})"><g><g transform="scale({s})">'
                  '<path d="M0 -6a34 34 0 0 1 30 14L0 0z" fill="{cyan}" class="sw"/>'
                  '<ellipse cx="0" cy="6" rx="15" ry="5" fill="#000" opacity=".25"/>'
                  '<rect x="-13" y="-10" width="26" height="15" rx="5" fill="{ink}"/><rect x="-9.5" y="-6" width="19" height="4" rx="2" fill="{accent}"/>'
                  '<circle cx="0" cy="-10" r="3" fill="{cyan}"/><circle cx="-8" cy="6" r="3" fill="{ink3}"/><circle cx="8" cy="6" r="3" fill="{ink3}"/>'
                  + ('<path d="M-6 -21l6-3 6 3-6 3z" fill="{accent2}"/><path d="M-6 -21l6 3v7l-6-3z" fill="{accent2}" filter="url(#dk)"/><path d="M6 -21l-6 3v7l6-3z" fill="{accent2}" filter="url(#dk2)"/>' if st['carrying'] else '')
                  + f'</g><animateMotion path="{mp}" keyPoints="0;0;1;1" keyTimes="0;.15;.85;1" calcMode="linear" dur="{dur + 1.2:.2f}s" fill="freeze"/></g></g>')
    # text
    if layout == 'wide':
        tx = 40
        texts.append(('DRIVE MY ROBOT', 'monob', 11, tx + 14, 42, 'accent', 'start', .14))
        texts.append(('Your move, on', 'disp', 26, tx, 84, 'ink', 'start', -.02))
        texts.append(('my profile.', 'disp', 26, tx, 114, 'ink', 'start', -.02))
        texts.append(('Pick up the parcel, bring it to', 'sans', 13, tx, 146, 'ink2', 'start', 0))
        texts.append(('the dock. Each button opens an issue;', 'sans', 13, tx, 164, 'ink2', 'start', 0))
        texts.append(('submit it and the robot drives.', 'sans', 13, tx, 182, 'ink2', 'start', 0))
        texts.append((str(st['deliveries']), 'disp', 30, tx, 236, 'accent', 'start', -.02))
        texts.append(('deliveries', 'mono', 10, tx, 254, 'ink3', 'start', .04))
        texts.append((str(st['moves']), 'disp', 30, tx + 120, 236, 'ink', 'start', -.02))
        texts.append(('moves so far', 'mono', 10, tx + 120, 254, 'ink3', 'start', .04))
        texts.append(('carrying the parcel: head to DOCK' if st['carrying'] else 'next: pick up the parcel', 'mono', 10.5, tx, 288, 'good' if st['carrying'] else 'accent2', 'start', .02))
        board = sorted(st.get('board', {}).items(), key=lambda kv: -kv[1])
        if board: texts.append((f'top driver: @{board[0][0][:16]} · {board[0][1]} deliver' + ('ies' if board[0][1] > 1 else 'y'), 'mono', 10.5, tx, 306, 'ink2', 'start', 0))
        dy0 = 334
        texts.append(('LAST DRIVERS', 'monob', 9.5, tx, dy0, 'ink3', 'start', .14))
        for i, (who, mv) in enumerate(st['drivers'][:3]):
            texts.append((f'@{who[:18]}', 'mono', 10.5, tx, dy0 + 20 + i*17, 'ink2', 'start', 0))
            texts.append(({'up': '↑', 'down': '↓', 'left': '←', 'right': '→'}.get(mv, 'A*'), 'monob', 10.5, tx + 190, dy0 + 20 + i*17, 'accent', 'end', 0))
        if not st['drivers']:
            texts.append(('nobody yet. be the first!', 'mono', 10.5, tx, dy0 + 20, 'ink2', 'start', 0))
        texts.append((st['note'][:96], 'mono', 10.5, ox - 7*dx, H - 18, 'ink2', 'start', 0))
    else:
        tx = 24
        texts.append(('DRIVE MY ROBOT', 'monob', 12, tx + 14, 38, 'accent', 'start', .14))
        texts.append(('Your move, on my profile.', 'disp', 24, tx, 76, 'ink', 'start', -.02))
        by = oy + ROWS*dy + 34
        texts.append((str(st['deliveries']), 'disp', 30, tx, by + 30, 'accent', 'start', -.02))
        texts.append(('deliveries', 'mono', 11, tx, by + 48, 'ink3', 'start', .04))
        texts.append((str(st['moves']), 'disp', 30, tx + 140, by + 30, 'ink', 'start', -.02))
        texts.append(('moves so far', 'mono', 11, tx + 140, by + 48, 'ink3', 'start', .04))
        texts.append(('carrying the parcel: head to DOCK' if st['carrying'] else 'next: pick up the parcel', 'mono', 12, tx, by + 82, 'good' if st['carrying'] else 'accent2', 'start', .02))
        texts.append(('last: ' + (f'@{st["drivers"][0][0][:20]}' if st['drivers'] else 'nobody yet'), 'mono', 12, tx, by + 106, 'ink2', 'start', 0))
        texts.append(('Each button opens an issue. Submit it to move.', 'sans', 13.5, tx, by + 140, 'ink2', 'start', 0))
    for theme, pal in PAL.items():
        used = {}; tsvg = []
        for s_, font, size, x, y, col, anchor, ls in texts:
            gl = G[font]; adv = sum(gl.get(ch, gl[' '])[0] + ls*100 for ch in s_) - ls*100
            sc = size/100; x0 = x - (adv*sc if anchor == 'end' else adv*sc/2 if anchor == 'middle' else 0)
            pen = 0; parts = []
            for ch in s_:
                g = gl.get(ch, gl[' '])
                if g[1]:
                    gid = f'{font}{ord(ch)}'; used[gid] = g[1]; parts.append(f'<use href="#{gid}" x="{pen:.1f}"/>')
                pen += g[0] + ls*100
            tsvg.append(f'<g transform="translate({x0:.1f} {y:.1f}) scale({sc:.4f})" fill="{pal[col]}">' + ''.join(parts) + '</g>')
        defs = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in used.items())
        css = ('<style>@keyframes sw{0%,100%{opacity:.08}50%{opacity:.3}}.sw{animation:sw 1.3s ease-in-out infinite}'
               '@keyframes rg{0%{transform:scale(.4);opacity:.9}100%{transform:scale(1.4);opacity:0}}.rg{transform-box:fill-box;transform-origin:center;animation:rg 1.8s ease-out infinite}'
               '@keyframes pu{0%,100%{opacity:1}50%{opacity:.25}}.pu{animation:pu 2s ease-in-out infinite}</style>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" aria-label="A warehouse robot that visitors drive from the README. {st["deliveries"]} deliveries and {st["moves"]} moves so far.">'
               f'{css}<defs>{defs}<filter id="dk"><feColorMatrix values=".78 0 0 0 0 0 .78 0 0 0 0 0 .78 0 0 0 0 0 1 0"/></filter>'
               f'<filter id="dk2"><feColorMatrix values=".6 0 0 0 0 0 .6 0 0 0 0 0 .6 0 0 0 0 0 1 0"/></filter></defs>'
               f'<rect x=".5" y=".5" width="{W-1}" height="{H-1:.0f}" rx="16" fill="{pal["bg"]}" stroke="{pal["line"]}"/>'
               f'<circle cx="{(40 if layout == "wide" else 24) + 5}" cy="{38 if layout == "wide" else 34}" r="4" fill="{pal["accent"]}" class="pu"/>'
               + ''.join(shapes).format(**pal) + ''.join(tsvg) + '</svg>')
        open(os.path.join(OUT, f'robot-{layout}-{theme}.svg'), 'w').write(svg)
print(st['note'])
