# Rewrites the text blocks in README.md that change on their own:
#   <!-- lately:start -->  ... <!-- lately:end -->   pull requests I merged lately
# Uses the search API, which only sees public repos. Standard library only.
# Keeps a block as it is if its data can't be read.
import json, os, re, html, datetime, urllib.request, urllib.parse

LOGIN = os.environ.get('LOGIN', 'GauthamCodes')
README = os.environ.get('README', 'README.md')
md = open(README).read()
put = lambda md, name, body: re.sub(rf'(<!-- {name}:start -->)(.*?)(<!-- {name}:end -->)', lambda m: m.group(1) + '\n' + body + '\n' + m.group(3), md, flags=re.S)

try:
    if os.environ.get('LATELY_FILE'):
        items = json.load(open(os.environ['LATELY_FILE']))['items']
    else:
        url = 'https://api.github.com/search/issues?' + urllib.parse.urlencode({'q': f'author:{LOGIN} type:pr is:merged is:public -repo:{LOGIN}/{LOGIN}', 'sort': 'updated', 'order': 'desc', 'per_page': 50})
        req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + os.environ.get('GH_TOKEN', ''), 'Accept': 'application/vnd.github+json'})
        items = json.load(urllib.request.urlopen(req, timeout=20))['items']
    seen = {}; rows = []
    for it in sorted(items, key=lambda it: it.get('closed_at') or '', reverse=True):
        repo = it['repository_url'].split('/repos/')[1]
        title = re.sub(r'^(\[[^\]]*\]\s*)+', '', it['title']).strip()
        if repo in seen or not title or re.search(r'do not merge|wip', it['title'], re.I): continue
        seen[repo] = 1
        day = datetime.datetime.strptime(it['closed_at'][:10], '%Y-%m-%d').strftime('%d %b').lstrip('0')
        name = repo.split('/')[1]
        while len(name) > 24 and '-' in name: name = name.rsplit('-', 1)[0]
        rows.append(f'<tr><td><sub><code>{day}</code></sub></td><td><sub><a href="https://github.com/{repo}"><b>{name}</b></a></sub></td>'
                    f'<td><sub><a href="{it["html_url"]}">{html.escape(title)}</a></sub></td></tr>')
        if len(rows) == 5: break
    if rows: md = put(md, 'lately', '<table>\n<tr><th><sub>merged</sub></th><th><sub>repo</sub></th><th><sub>what changed</sub></th></tr>\n' + '\n'.join(rows) + '\n</table>')
except Exception as err:
    print('lately block kept:', err)
open(README, 'w').write(md)
