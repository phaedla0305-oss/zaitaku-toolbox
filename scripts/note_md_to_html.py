"""noteの下書き（docs/note/drafts/*.md）を、noteのエディタに貼るHTMLにする。
コメント・H1を除き、表は箇条書きに、[文言](URL) はリンクにする。使い方：python scripts/note_md_to_html.py <md> <out.html>"""
import html, re, sys

def inl(t):
    t = html.escape(t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)

s = re.sub(r'<!--.*?-->\n?', '', open(sys.argv[1], encoding='utf-8').read(), flags=re.S)
out, lst, tbl = [], None, []
def close():
    global lst
    if lst: out.append(f'</{lst}>'); lst = None
for l in s.strip().split('\n'):
    if l.startswith('# '): continue
    if l.startswith('|'):
        if not re.match(r'^\|[-| ]+\|$', l): tbl.append([c.strip() for c in l.strip('|').split('|')])
        continue
    if tbl:
        close(); out.append('<ul>' + ''.join(f'<li>{inl(r[0])}：{inl(r[1])}</li>' for r in tbl[1:]) + '</ul>'); tbl = []
    m = re.match(r'^(\d+)\. (.*)', l)
    if l.startswith('## '): close(); out.append(f'<h2>{inl(l[3:])}</h2>')
    elif l.startswith('- ') or m:
        kind = 'ol' if m else 'ul'
        if lst != kind: close(); out.append(f'<{kind}>'); lst = kind
        out.append(f'<li>{inl(m.group(2) if m else l[2:])}</li>')
    elif l.strip() == '---': close(); out.append('<hr>')
    elif not l.strip(): close()
    else: close(); out.append(f'<p>{inl(l)}</p>')
close()
open(sys.argv[2], 'w', encoding='utf-8').write(''.join(out))
