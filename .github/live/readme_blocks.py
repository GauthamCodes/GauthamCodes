# Rewrites the text blocks in README.md that change on their own:
#   <!-- drivers:start --> ... <!-- drivers:end -->  last moves in the robot game
#   <!-- lately:start -->  ... <!-- lately:end -->   my latest public activity
# Standard library only. Keeps a block as it is if its data can't be read.
import json, os, re, datetime, urllib.request

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
STATE = os.environ.get('STATE', 'out/robot-state.json')
README = os.environ.get('README', 'README.md')
md = open(README).read()
put = lambda md, name, body: re.sub(rf'(<!-- {name}:start -->)(.*?)(<!-- {name}:end -->)', lambda m: m.group(1) + '\n' + body + '\n' + m.group(3), md, flags=re.S)
ARROW = {'up': '↑', 'down': '↓', 'left': '←', 'right': '→', 'auto': 'A*'}

if os.path.exists(STATE):
    st = json.load(open(STATE))
    board = sorted(st.get('board', {}).items(), key=lambda kv: -kv[1])[:3]
    moves = ' &nbsp;·&nbsp; '.join(f'<a href="https://github.com/{w}">@{w}</a> {ARROW.get(m, m)}' for w, m in st.get('drivers', [])[:5]) or 'nobody yet, so the first move is yours'
    lines = [f'<sub><b>Last moves:</b> {moves}</sub>']
    if board:
        lines.append('<br><sub><b>Most deliveries:</b> ' + ' &nbsp;·&nbsp; '.join(f'<a href="https://github.com/{w}">@{w}</a> {n}' for w, n in board) + f' &nbsp;|&nbsp; <b>{st.get("deliveries", 0)}</b> parcels delivered in <b>{st.get("moves", 0)}</b> moves</sub>')
    md = put(md, 'drivers', '\n'.join(lines))

try:
    req = urllib.request.Request(f'https://api.github.com/users/{LOGIN}/events/public?per_page=100',
                                 headers={'Authorization': 'Bearer ' + os.environ.get('GH_TOKEN', ''), 'Accept': 'application/vnd.github+json'})
    ev = json.load(urllib.request.urlopen(req, timeout=20))
    seen = {}; rows = []
    for e in ev:
        repo = e['repo']['name']
        if repo.lower() == f'{LOGIN}/{LOGIN}'.lower() or repo in seen: continue
        kind = {'PushEvent': 'pushed to', 'CreateEvent': 'created', 'ReleaseEvent': 'released', 'PullRequestEvent': 'opened a pull request in', 'IssuesEvent': 'opened an issue in'}.get(e['type'])
        if not kind or (e['type'] == 'CreateEvent' and e['payload'].get('ref_type') != 'repository'): continue
        if e['type'] in ('PullRequestEvent', 'IssuesEvent') and e['payload'].get('action') != 'opened': continue
        seen[repo] = 1
        day = datetime.datetime.strptime(e['created_at'][:10], '%Y-%m-%d').strftime('%d %b').lstrip('0')
        n = len(e['payload'].get('commits', [])) if e['type'] == 'PushEvent' else 0
        rows.append(f'<sub><code>{day}</code> &nbsp;{kind} <a href="https://github.com/{repo}"><b>{repo.split("/")[1]}</b></a>' + (f' &nbsp;·&nbsp; {n} commit' + ('s' if n != 1 else '') if n else '') + '</sub>')
        if len(rows) == 5: break
    if rows: md = put(md, 'lately', '<br>\n'.join(rows))
except Exception as err:
    print('lately block kept:', err)
open(README, 'w').write(md)
