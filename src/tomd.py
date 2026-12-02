import os, re, sys
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

SRC = 'site'; OUT = 'md_en'

class C(MarkdownConverter):
    def convert_pre(self, el, text, *a, **k):
        code = el.get_text()
        code = code.strip('\n')
        return '\n\n```\n' + code + '\n```\n\n'

def fix_link(href, cur):
    if not href: return href
    if href.startswith('javascript'): return None
    m = re.match(r'https?://(www\.)?zytrax\.com/books/dns/(.*)', href)
    if m:
        href = os.path.relpath('/' + (m.group(2) or 'index.html'), '/' + os.path.dirname(cur)) if True else href
    if re.match(r'^(https?:|mailto:|#)', href): return href
    path, _, frag = href.partition('#')
    if path == '' : return href
    if path.endswith('/'): path += 'index.html'
    elif '.' not in os.path.basename(path): path += '/index.html'
    path = re.sub(r'\.html?$', '.md', path)
    return path + ('#' + frag if frag else '')

def conv(rel):
    s = BeautifulSoup(open(os.path.join(SRC, rel), errors='ignore').read(), 'html.parser')
    c = s.find('div', class_='l-c') or s.body
    for x in c.select('p.adv, script, style'): x.decompose()
    for p in c.find_all('p', class_='p-m-n'): p.decompose()
    for a in c.find_all('a'):
        # keep anchor targets
        if a.get('name') and not a.get('href'):
            a.replace_with(BeautifulSoup(f'<span id="{a["name"]}"></span>' + a.decode_contents(), 'html.parser'))
            continue
        h = fix_link(a.get('href'), rel)
        if h is None: a.unwrap()
        else: a['href'] = h
    for img in c.find_all('img'):
        src = img.get('src', '')
        if 'zytrax.com/images' in src: img.decompose()
    md = C(heading_style='ATX', bullets='-', keep_inline_images_in=['td','li','p']).convert_soup(c)
    md = re.sub(r'<span id="([^"]+)"></span>', r'<a id="\1"></a>', md)
    md = re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'
    title = (s.find('h1').get_text(strip=True) if s.find('h1') else (s.title.get_text(strip=True) if s.title else rel))
    return title, md

if __name__ == '__main__':
    import json
    idx = {}
    for root, _, files in os.walk(SRC):
        for f in files:
            if not f.endswith(('.html', '.htm')): continue
            rel = os.path.relpath(os.path.join(root, f), SRC)
            t, md = conv(rel)
            o = os.path.join(OUT, re.sub(r'\.html?$', '.md', rel))
            os.makedirs(os.path.dirname(o) or OUT, exist_ok=True)
            open(o, 'w').write(md)
            idx[o[len(OUT)+1:]] = {'title': t, 'words': len(md.split())}
    json.dump(idx, open('pages.json', 'w'), ensure_ascii=False, indent=1)
    print(len(idx))
