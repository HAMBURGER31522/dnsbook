#!/usr/bin/env python3
"""Usage: python3 check.py ch8/a.md [more...]  -> checks md_bi/<p> against md_en/<p>"""
import sys, re, os
R = os.path.dirname(os.path.abspath(__file__))

def blocks(text, strip_containers):
    lines = text.split('\n'); out = []; buf = []; code = False; cont = None; opens = 0; zh = 0; notes = 0
    for ln in lines:
        if ln.startswith('```'): code = not code
        if not code and re.match(r'^:::\s*(zh|note)\b', ln):
            if cont: return None, f'nested/unclosed ::: before: {ln[:60]}', 0, 0
            cont = ln.split()[1]; zh += cont == 'zh'; notes += cont == 'note'; continue
        if not code and cont and ln.strip() == ':::': cont = None; continue
        if cont: continue
        if not code and ln.strip() == '':
            if buf: out.append('\n'.join(buf)); buf = []
            continue
        buf.append(ln)
    if buf: out.append('\n'.join(buf))
    if cont: return None, 'unclosed ::: at end', 0, 0
    if code: return None, 'unclosed ``` code fence', 0, 0
    return out, None, zh, notes

ok = True
for p in sys.argv[1:]:
    en = open(os.path.join(R, 'md_en', p)).read(); bi = open(os.path.join(R, 'md_bi', p)).read()
    eb, _, _, _ = blocks(en, False); bb, err, zh, notes = blocks(bi, True)
    if err: print(p, 'ERROR', err); ok = False; continue
    norm = lambda b: re.sub(r'\s+', ' ', re.sub(r'\s*｜.*$', '', b, flags=re.M)).strip()
    ebn = [norm(b) for b in eb[1:]]; bbn = [norm(b) for b in bb[1:]]
    if not bb[0].startswith('# ') or '｜' not in bb[0]: print(p, 'WARN first line should be "# English ｜ 中文"')
    missing = [b for b in ebn if b not in bbn]
    if missing:
        ok = False; print(p, f'ERROR {len(missing)} English blocks missing/altered, first: {missing[0][:120]!r}')
    paras = sum(1 for b in eb[1:] if not b.startswith(('```', '#', '<a id')))
    print(p, f'en_blocks={len(eb)-1} prose_blocks={paras} zh={zh} notes={notes}')
    if zh < paras * 0.9: print(p, 'WARN fewer zh containers than prose blocks')
print('OK' if ok else 'FAIL')
