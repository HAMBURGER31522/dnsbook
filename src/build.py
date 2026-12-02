#!/usr/bin/env python3
"""Build dnsbook static site from md_bi/ (fallback md_en/) into out/."""
import os, re, json, html, shutil
import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
BI = os.path.join(ROOT, 'md_bi'); EN = os.path.join(ROOT, 'md_en')
OUT = os.path.join(ROOT, 'out'); WEB = os.path.join(ROOT, 'web')
BASE = '/dnsbook'

def md2html(t):
    return markdown.markdown(t, extensions=['fenced_code', 'tables', 'sane_lists'], output_format='html5')

def fix_links(h):
    # .md links -> .html ; index.html -> directory
    def r(m):
        u = m.group(1)
        if re.match(r'^(https?:|mailto:|#)', u): return m.group(0)
        path, sep, frag = u.partition('#')
        path = re.sub(r'\.md$', '.html', path).replace('-', '_')
        u = path + sep + frag
        return '%s="%s"' % (m.group(0).split('=')[0], u)
    return re.sub(r'(?:href|src)="([^"]+)"', r, h)

def parse(text):
    """Split into units: each unit = source blocks (en + zh) + notes."""
    lines = text.split('\n')
    title = ''
    if lines and lines[0].startswith('# '):
        title = lines[0][2:].strip(); lines = lines[1:]
    units = []; cur = {'en': [], 'zh': [], 'notes': []}
    buf = []; mode = None; note_title = ''; in_code = False
    def flush_en():
        nonlocal buf
        t = '\n'.join(buf).strip()
        if t and re.match(r'^#{2,6} ', t) and '\n' not in t:
            if cur['en'] or cur['zh'] or cur['notes']:
                units.append(dict(cur))
            units.append({'en': [t], 'zh': [], 'notes': []})
            cur.update({'en': [], 'zh': [], 'notes': []})
        elif t:
            # a new english block starts a new unit if current already has zh or notes
            if cur['zh'] or cur['notes']:
                units.append(dict(cur)); cur.update({'en': [], 'zh': [], 'notes': []})
            cur['en'].append(t)
        buf = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('```'):
            in_code = not in_code
            buf.append(ln); i += 1; continue
        if not in_code and mode is None and re.match(r'^:::\s*zh\s*$', ln):
            flush_en(); mode = 'zh'; i += 1; continue
        if not in_code and mode is None and re.match(r'^:::\s*note\b', ln):
            flush_en(); mode = 'note'; note_title = ln.split('note', 1)[1].strip(); i += 1; continue
        if not in_code and mode and ln.strip() == ':::':
            t = '\n'.join(buf).strip(); buf = []
            if mode == 'zh': cur['zh'].append(t)
            else: cur['notes'].append((note_title, t))
            mode = None; i += 1; continue
        if mode is None and not in_code and ln.strip() == '' :
            flush_en(); i += 1; continue
        buf.append(ln); i += 1
    flush_en()
    if cur['en'] or cur['zh'] or cur['notes']: units.append(cur)
    return title, units

note_counter = 0
def render_units(units):
    global note_counter
    out = []
    for u in units:
        en_html = ''.join(md2html(e) for e in u['en'])
        is_head = all(re.match(r'^#{2,6} ', e) for e in u['en']) and u['en']
        if is_head:
            parts = []
            for e in u['en']:
                lvl = len(e.split(' ')[0]); txt = e[lvl+1:].strip()
                en_t, _, zh_t = txt.partition('｜')
                anchor = re.sub(r'[^a-z0-9]+', '-', en_t.lower()).strip('-')
                inner = '<span class="l-en">%s</span>' % md_inline(en_t.strip())
                if zh_t.strip(): inner += '<span class="l-zh">%s</span>' % md_inline(zh_t.strip())
                parts.append('<h%d id="%s" class="reveal">%s</h%d>' % (lvl, anchor, inner, lvl))
            out.append(''.join(parts)); 
            if not u['notes']: continue
            en_html = ''
        zh_html = ''.join(md2html(z) for z in u['zh'])
        notes_html = ''
        marks = ''
        for (nt, nb) in u['notes']:
            note_counter += 1
            nid = 'n%d' % note_counter
            body = nb
            src = ''
            m = re.search(r'\n来源[:：](.*)$', body, re.S)
            if m: src = m.group(1).strip(); body = body[:m.start()]
            notes_html += ('<aside class="note" id="%s" data-note><button class="note-head" aria-expanded="false" aria-controls="%s-b">'
                           '<span class="note-dot"></span><span class="note-t">%s</span></button>'
                           '<div class="note-b" id="%s-b"><div class="note-in">%s%s</div></div></aside>') % (
                nid, nid, html.escape(nt or '批注'), nid, md2html(body),
                ('<p class="note-src">来源：%s</p>' % md_inline(src)) if src else '')
        cls = 'unit reveal' + (' has-note' if notes_html else '')
        block = '<div class="%s"><div class="src">' % cls
        if en_html: block += '<div class="l-en">%s</div>' % en_html
        if zh_html: block += '<div class="l-zh">%s</div>' % zh_html
        block += '</div>'
        if notes_html: block += '<div class="notes">%s</div>' % notes_html
        block += '</div>'
        out.append(block)
    return fix_links('\n'.join(out))

def md_inline(t):
    h = md2html(t).strip()
    return re.sub(r'^<p>|</p>$', '', h)

def order_pages():
    idx = open(os.path.join(EN, 'index.md')).read()
    seen = []
    for m in re.finditer(r'\]\(([^)#\s]+)', idx):
        p = m.group(1)
        if p.startswith('http'): continue
        p = os.path.normpath(p)
        if p not in seen and os.path.exists(os.path.join(EN, p)): seen.append(p)
    # sub pages: in order linked from chapter index pages
    final = ['index.md']
    for p in seen:
        if p in final: continue
        final.append(p)
        if p.endswith('index.md'):
            txt = open(os.path.join(EN, p)).read(); d = os.path.dirname(p)
            for m in re.finditer(r'\]\(([^)#\s]+)', txt):
                q = os.path.normpath(os.path.join(d, m.group(1)))
                if q.startswith(d + '/') and q not in final and q not in seen and os.path.exists(os.path.join(EN, q)):
                    final.append(q)
    for r, _, fs in os.walk(EN):
        for f in sorted(fs):
            q = os.path.relpath(os.path.join(r, f), EN)
            if q.endswith('.md') and q not in final: final.append(q)
    return final

def get_title(p):
    src = os.path.join(BI, p) if os.path.exists(os.path.join(BI, p)) else os.path.join(EN, p)
    first = open(src).readline().strip()
    return first[2:] if first.startswith('# ') else p

def chapter_of(p):
    return p.split('/')[0] if '/' in p else ''

def toc_html(pages, cur, rel):
    items = []
    for p in pages:
        t = get_title(p); en_t, _, zh_t = t.partition('｜')
        href = os.path.relpath(p[:-3].replace('-', '_') + '.html', os.path.dirname(cur)) if True else ''
        depth = 1 if ('/' in p and not p.endswith('index.md')) else 0
        a = ' aria-current="page"' if p == cur else ''
        lab = '<span class="l-en">%s</span>' % html.escape(en_t.strip())
        if zh_t.strip(): lab += '<span class="l-zh">%s</span>' % html.escape(zh_t.strip())
        items.append('<li class="d%d"><a href="%s"%s>%s</a></li>' % (depth, href, a, lab))
    return '<ol class="toc">%s</ol>' % ''.join(items)

TPL = open(os.path.join(WEB, 'page.html')).read()

def build():
    global note_counter
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    for f in ['style.css', 'app.js']: shutil.copy(os.path.join(WEB, f), OUT)
    shutil.copytree(os.path.join(WEB, 'fonts'), os.path.join(OUT, 'fonts'))
    pages = order_pages()
    for i, p in enumerate(pages):
        note_counter = 0
        src = os.path.join(BI, p) if os.path.exists(os.path.join(BI, p)) else os.path.join(EN, p)
        title, units = parse(open(src).read())
        en_t, _, zh_t = title.partition('｜')
        body = render_units(units)
        rel = os.path.relpath('.', os.path.dirname(p)) if os.path.dirname(p) else '.'
        prev = pages[i-1] if i > 0 else None; nxt = pages[i+1] if i + 1 < len(pages) else None
        def nav(q, cls, lab):
            if not q: return '<span></span>'
            t = get_title(q); e, _, z = t.partition('｜')
            return '<a class="%s" href="%s"><small>%s</small><span class="l-en">%s</span><span class="l-zh">%s</span></a>' % (
                cls, os.path.relpath(q[:-3].replace('-', '_') + '.html', os.path.dirname(p)), lab, html.escape(e.strip()), html.escape((z or e).strip()))
        bilingual = os.path.exists(os.path.join(BI, p))
        out = (TPL.replace('{{TITLE}}', html.escape(en_t.strip() + (' · ' + zh_t.strip() if zh_t.strip() else '')))
               .replace('{{REL}}', rel)
               .replace('{{H1}}', '<span class="l-en">%s</span>%s' % (md_inline(en_t.strip()), ('<span class="l-zh">%s</span>' % md_inline(zh_t.strip())) if zh_t.strip() else ''))
               .replace('{{BODY}}', body)
               .replace('{{TOC}}', toc_html(pages, p, rel))
               .replace('{{PREV}}', nav(prev, 'prev', '上一篇 Previous'))
               .replace('{{NEXT}}', nav(nxt, 'next', '下一篇 Next'))
               .replace('{{BI}}', 'bi' if bilingual else 'en-only'))
        o = os.path.join(OUT, p[:-3].replace('-', '_') + '.html')
        os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o, 'w').write(out)
    # copy images referenced
    for r, _, fs in os.walk(os.path.join(ROOT, 'site')):
        for f in fs:
            if f.lower().endswith(('.png', '.gif', '.jpg', '.jpeg', '.svg')):
                rel = os.path.relpath(os.path.join(r, f), os.path.join(ROOT, 'site'))
                os.makedirs(os.path.dirname(os.path.join(OUT, rel)) or OUT, exist_ok=True)
                shutil.copy(os.path.join(r, f), os.path.join(OUT, rel.replace('-', '_')))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    print('built', len(pages))

if __name__ == '__main__':
    build()
