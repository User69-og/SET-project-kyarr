"""Write overleaf/references_springer.tex: a natbib `thebibliography` in the Springer author-year style
used in the supervisor's manuscripts, e.g.
    Ashok R, Singh KS (2025) Title. Theor Appl Climatol 156:653. https://doi.org/...
Entries come from overleaf/references.bib (each fetched from its DOI record), with the corrections in
OVERRIDE. Only keys cited in overleaf/main.tex are written.
Run:  python springer_refs.py
"""
import os, re, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
BIB = os.path.join(HERE, 'overleaf', 'references.bib')
TEX = os.path.join(HERE, 'overleaf', 'main.tex')
OUT = os.path.join(HERE, 'overleaf', 'references_springer.tex')

ACCENTS = {"\\'e": 'é', '\\`e': 'è', "\\'o": 'ó', "\\'i": 'í', "\\'c": 'ć', '\\"o': 'ö', '\\o': 'ø'}
def delatex(s):
    for k, v in ACCENTS.items():
        s = s.replace('{' + k + '}', v).replace(k, v)
    s = s.replace('---', '—').replace('--', '–').replace('$\\times$', '×')
    s = re.sub(r'\{([^{}]*)\}', r'\1', s)
    return ' '.join(s.replace('{', '').replace('}', '').split())

def parse_bib(path):
    txt = open(path, encoding='ascii').read()
    out = {}
    for m in re.finditer(r'@(\w+)\{(\w+),(.*?)\}\s*(?=\n@|\Z)', txt, re.S):
        typ, key, body = m.groups()
        f = {k.lower(): v for k, v in re.findall(r'(\w+)\s*=\s*\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}', body)}
        for k, v in re.findall(r'(\w+)\s*=\s*(\d+)\s*[,}]', body):
            f.setdefault(k.lower(), v)
        f['_type'] = typ.lower()
        out[key] = f
    return out

def initials(given):
    parts = []
    for tok in given.replace('.', '. ').split():
        tok = tok.strip('.')
        if tok: parts.append('-'.join(p[0] for p in tok.split('-') if p))
    return ''.join(parts)

def authors_of(f):
    raw = f.get('author', '')
    if raw.startswith('{') and raw.endswith('}') and ' and ' not in raw:
        return [(delatex(raw), '', True)]
    res = []
    for a in raw.split(' and '):
        a = delatex(a.strip())
        if ',' in a: fam, giv = [x.strip() for x in a.split(',', 1)]
        else: bits = a.split(); fam, giv = bits[-1], ' '.join(bits[:-1])
        res.append((fam, giv, False))
    return res

JOURNAL = {
    'Theoretical and Applied Climatology': 'Theor Appl Climatol',
    'Bulletin of the American Meteorological Society': 'Bull Am Meteorol Soc',
    'Information Sciences': 'Inf Sci',
    'Quarterly Journal of the Royal Meteorological Society': 'Q J R Meteorol Soc',
    'Monthly Weather Review': 'Mon Weather Rev', 'Climate Dynamics': 'Clim Dyn',
    'Meteorological Applications': 'Meteorol Appl', 'Weather and Forecasting': 'Weather Forecast',
    'Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences': 'Philos Trans R Soc A',
    'Tellus A: Dynamic Meteorology and Oceanography': 'Tellus A', 'Nature Climate Change': 'Nat Clim Change',
    "Earth's Future": "Earth's Future", 'Nature': 'Nature', 'Environmental Data Science': 'Environ Data Sci',
    'International Journal of Forecasting': 'Int J Forecast', 'Atmósfera': 'Atmósfera',
    'Journal of Applied Meteorology': 'J Appl Meteorol', 'Journal of the Atmospheric Sciences': 'J Atmos Sci',
    'Journal of Geophysical Research: Atmospheres': 'J Geophys Res Atmos',
}
# Corrections to registry metadata, each checked against the publisher or source record.
OVERRIDE = {
    'makar2025da': dict(authors=[('Makar', 'Pragnya'), ('Singh', 'Sanjeev Kumar'), ('Mitra', 'Debashis'), ('Kant', 'Yogesh')]),
    'loshchilov2019adamw': dict(year='2019', source='In: International Conference on Learning Representations (ICLR 2019). arXiv:1711.05101'),
    'gao2022earthformer': dict(year='2022', source='In: Advances in Neural Information Processing Systems (NeurIPS 2022). arXiv:2207.05833'),
    'shi2015convlstm': dict(source='arXiv preprint arXiv:1506.04214'),
    'vaswani2017attention': dict(source='arXiv preprint arXiv:1706.03762'),
    'skamarock2019wrf': dict(source='NCAR Technical Note, National Center for Atmospheric Research, Boulder'),
    'huffman2023imerg': dict(source='NASA Goddard Earth Sciences Data and Information Services Center (GES DISC), Greenbelt, MD'),
    'imd2019kyarr': dict(source='Cyclone Warning Division, India Meteorological Department, New Delhi',
                         url='https://rsmcnewdelhi.imd.gov.in/uploads/report/26/26_0c43dc_kyarr.pdf',
                         title="Super Cyclonic Storm 'KYARR' over the Arabian Sea (24 October–02 November 2019): a report"),
    'ashok2025kyarr': dict(pages='653'), 'sharma2025bias': dict(pages='e41'),
    'wilks2019statistical': dict(source='4th edn. Elsevier'),
    'ronneberger2015unet': dict(source='In: Medical Image Computing and Computer-Assisted Intervention – MICCAI 2015. Springer, Cham, pp 234–241'),
    'wu2018groupnorm': dict(source='In: Computer Vision – ECCV 2018. Springer, Cham, pp 3–19'),
    'ncep2000fnl': dict(source='Research Data Archive, NSF National Center for Atmospheric Research, Boulder',
                        url='https://doi.org/10.5065/D6M043C6'),
}

BIBD = parse_bib(BIB)
def parts(key):
    f, o = BIBD[key], OVERRIDE.get(key, {})
    au = [(a, b, False) for a, b in o['authors']] if 'authors' in o else authors_of(f)
    return f, o, au, o.get('year', f.get('year', ''))

def esc(s):
    for a, b in [('\\', r'\textbackslash{}'), ('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'),
                 ('_', r'\_'), ('~', r'\textasciitilde{}'), ('^', r'\textasciicircum{}')]:
        s = s.replace(a, b)
    return s.replace("'", "'")

def short_label(key):
    _, _, au, year = parts(key)
    if au[0][2] or len(au) == 1: names = esc(au[0][0])
    elif len(au) == 2: names = f'{esc(au[0][0])} and {esc(au[1][0])}'
    else: names = f'{esc(au[0][0])} et~al.'
    return f'{names}({year})'

def reference(key):
    f, o, au, year = parts(key)
    if au[0][2]: who = au[0][0]
    else:
        lst = au if len(au) <= 4 else au[:3]
        who = ', '.join(f'{fam} {initials(giv)}' for fam, giv, _ in lst) + (' et al' if len(au) > 4 else '')
    title = o.get('title', delatex(f.get('title', ''))).rstrip('.')
    end = '' if title.endswith(('?', '!')) else '.'
    if 'source' in o: body = o['source']
    elif f['_type'] == 'article':
        j = delatex(f.get('journal', '')); body = JOURNAL.get(j, j)
        vol, pg = f.get('volume', ''), o.get('pages', f.get('pages', '').replace('--', '–'))
        body += (f' {vol}' if vol else '') + (f':{pg}' if pg else '')
    elif f['_type'] == 'book': body = delatex(f.get('publisher', ''))
    else: body = delatex(f.get('journal', f.get('booktitle', f.get('publisher', ''))))
    doi = f.get('doi', '')
    if doi.upper().startswith('10.48550/ARXIV'): doi = '10.48550/arXiv' + doi[len('10.48550/ARXIV'):]
    elif doi: doi = doi.lower()
    link = o.get('url') or (f'https://doi.org/{doi}' if doi else '')
    return f'{esc(who)} ({year}) {esc(title)}{end} {esc(body)}.' + (f' \\url{{{link}}}' if link else '')

def sort_key(key):
    _, _, au, year = parts(key)
    return (unicodedata.normalize('NFKD', au[0][0]).encode('ascii', 'ignore').decode().lower(), year)

if __name__ == '__main__':
    tex = re.sub(r'(?m)^\s*%.*$', '', open(TEX, encoding='utf-8').read())
    cited = set()
    for mm in re.finditer(r'\\cite[pt]?\*?(?:\[[^\]]*\])*\{([^}]+)\}', tex):
        cited |= {k.strip() for k in mm.group(1).split(',')}
    missing = cited - set(BIBD)
    assert not missing, f'cited but not in references.bib: {missing}'
    lines = ['% Generated by springer_refs.py from references.bib -- edit that file, then rerun.',
             '\\begin{thebibliography}{99}']
    for k in sorted(cited, key=sort_key):
        lines.append(f'\\bibitem[{{{short_label(k)}}}]{{{k}}}\n{reference(k)}\n')
    lines.append('\\end{thebibliography}')
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'wrote {OUT}: {len(cited)} references ({len(BIBD) - len(cited)} bib entries not cited)')
