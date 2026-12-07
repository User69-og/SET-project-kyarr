"""Build Manuscript.docx and Figures.docx in the supervisor's Word format.

Format copied from the supervisor's template (Manuscript.docx / Figures.docx):
A4, 2.54 cm margins, Times New Roman 12 pt, justified, continuous line numbers, page numbers in
the footer, bold plain-paragraph headings, author-year citations, Springer-style reference list,
native Word equations numbered at the right margin, figures in a separate file with bold "Fig. N"
captions. Tables are placed after the reference list.
Run:  python build_word.py
"""
import os, re, sys, unicodedata
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.paragraph import Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, 'word'); os.makedirs(OUTDIR, exist_ok=True)
PNG = os.path.join(OUTDIR, 'figures_png')
BIB = os.path.join(HERE, 'overleaf', 'references.bib')
# --- explanation markers -----------------------------------------------------
# With --links, every element gets a small blue tag that hyperlinks to the matching bookmark in
# Kyarr_paper_explained.docx. Word resolves the "#E12" part itself, so the link lands on the entry.
EXPL_ON = '--links' in sys.argv
EXPL_TARGET = 'Kyarr_paper_explained.docx'
R_NS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"')

# ============================================================================ bibliography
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
        if not tok: continue
        parts.append('-'.join(p[0] for p in tok.split('-') if p))
    return ''.join(parts)

def authors_of(f):
    raw = f.get('author', '')
    if raw.startswith('{') and raw.endswith('}') and ' and ' not in raw:
        return [(delatex(raw), '', True)]
    res = []
    for a in raw.split(' and '):
        a = delatex(a.strip())
        if ',' in a:
            fam, giv = [x.strip() for x in a.split(',', 1)]
        else:
            bits = a.split(); fam, giv = bits[-1], ' '.join(bits[:-1])
        res.append((fam, giv, False))
    return res

JOURNAL = {
    'Theoretical and Applied Climatology': 'Theor Appl Climatol',
    'Bulletin of the American Meteorological Society': 'Bull Am Meteorol Soc',
    'Information Sciences': 'Inf Sci',
    'Quarterly Journal of the Royal Meteorological Society': 'Q J R Meteorol Soc',
    'Monthly Weather Review': 'Mon Weather Rev',
    'Climate Dynamics': 'Clim Dyn',
    'Meteorological Applications': 'Meteorol Appl',
    'Weather and Forecasting': 'Weather Forecast',
    'Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences': 'Philos Trans R Soc A',
    'Tellus A: Dynamic Meteorology and Oceanography': 'Tellus A',
    'Nature Climate Change': 'Nat Clim Change',
    "Earth's Future": "Earth's Future",
    'Nature': 'Nature',
    'Environmental Data Science': 'Environ Data Sci',
    'International Journal of Forecasting': 'Int J Forecast',
    'Atmósfera': 'Atmósfera',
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
    'ashok2025kyarr': dict(pages='653'),
    'sharma2025bias': dict(pages='e41'),
    'wilks2019statistical': dict(source='4th edn. Elsevier'),
    'ronneberger2015unet': dict(source='In: Medical Image Computing and Computer-Assisted Intervention – MICCAI 2015. Springer, Cham, pp 234–241'),
    'wu2018groupnorm': dict(source='In: Computer Vision – ECCV 2018. Springer, Cham, pp 3–19'),
}

BIBD = parse_bib(BIB)
def ref_parts(key):
    f, o = BIBD[key], OVERRIDE.get(key, {})
    au = [(a, b, False) for a, b in o['authors']] if 'authors' in o else authors_of(f)
    year = o.get('year', f.get('year', ''))
    return f, o, au, year

def cite_name(key):
    _, _, au, year = ref_parts(key)
    if au[0][2]: names = au[0][0]
    elif len(au) == 1: names = au[0][0]
    elif len(au) == 2: names = f'{au[0][0]} and {au[1][0]}'
    else: names = f'{au[0][0]} et al.'
    return names, year

def format_reference(key):
    f, o, au, year = ref_parts(key)
    if au[0][2]:
        who = au[0][0]
    else:
        lst = au if len(au) <= 4 else au[:3]
        who = ', '.join(f'{fam} {initials(giv)}' for fam, giv, _ in lst) + (' et al' if len(au) > 4 else '')
    title = o.get('title', delatex(f.get('title', '')))
    title = title.rstrip('.')
    doi = f.get('doi', '')
    typ = f['_type']
    if 'source' in o:
        body = o['source']
    elif typ == 'article':
        j = delatex(f.get('journal', ''))
        body = JOURNAL.get(j, j)
        vol, pages = f.get('volume', ''), o.get('pages', f.get('pages', '').replace('--', '–'))
        if vol: body += f' {vol}'
        if pages: body += f':{pages}'
    elif typ == 'book':
        body = delatex(f.get('publisher', ''))
    else:
        body = delatex(f.get('journal', f.get('booktitle', f.get('publisher', ''))))
    link = o.get('url') or (f'https://doi.org/{doi.lower() if not doi.startswith("10.48550") else doi}' if doi else '')
    return f'{who} ({year}) {title}. {body}.' + (f' {link}' if link else '')

def sort_key(key):
    _, _, au, year = ref_parts(key)
    s = unicodedata.normalize('NFKD', au[0][0]).encode('ascii', 'ignore').decode().lower()
    return (s, year)

CITED = set()
def cite(spec):
    """'@k1;k2' -> (A et al. 2017; B 2019)   '@t:k' -> A and B (2025)"""
    textual = spec.startswith('t:')
    keys = [k.strip() for k in (spec[2:] if textual else spec).split(';')]
    for k in keys:
        assert k in BIBD, f'unknown citation key {k}'
        CITED.add(k)
    if textual:
        return '; '.join(f'{n} ({y})' for n, y in map(cite_name, keys))
    return '(' + '; '.join(f'{n} {y}' for n, y in map(cite_name, keys)) + ')'

# ============================================================================ document helpers
def base_document(page='A4'):
    d = docx.Document()
    s = d.sections[0]
    if page == 'A4': s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    else: s.page_width, s.page_height = Cm(21.59), Cm(27.94)
    for side in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(s, side, Cm(2.54))
    st = d.styles['Normal']
    st.font.name = 'Times New Roman'; st.font.size = Pt(12)
    rpr = st.element.get_or_add_rPr(); rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None: rfonts = parse_xml(f'<w:rFonts {NS}/>'); rpr.insert(0, rfonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'): rfonts.set(qn(a), 'Times New Roman')
    st.paragraph_format.line_spacing = 1.15
    st.paragraph_format.space_after = Pt(6)
    return d

def add_line_numbers(d):
    sp = d.sections[0]._sectPr
    ln = parse_xml(f'<w:lnNumType {NS} w:countBy="1" w:restart="continuous"/>')
    cols = sp.find(qn('w:cols'))
    (cols.addprevious(ln) if cols is not None else sp.append(ln))

def add_page_numbers(d):
    p = d.sections[0].footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for xml in [f'<w:r {NS}><w:fldChar w:fldCharType="begin"/></w:r>',
                f'<w:r {NS}><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>',
                f'<w:r {NS}><w:fldChar w:fldCharType="separate"/></w:r>',
                f'<w:r {NS}><w:t>1</w:t></w:r>',
                f'<w:r {NS}><w:fldChar w:fldCharType="end"/></w:r>']:
        p._p.append(parse_xml(xml))

TOKEN = re.compile(r'(\*\*.+?\*\*|\*[^*\s][^*]*?\*|\^\{[^}]*\}|_\{[^}]*\}|\[@[^\]]+\]|\[CONFIRM:[^\]]*\])')
def add_runs(p, text, bold=False, size=None):
    for tok in TOKEN.split(text):
        if not tok: continue
        run_bold, italic, sup_, sub_, red = bold, False, False, False, False
        if tok.startswith('**'): tok, run_bold = tok[2:-2], True
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2: tok, italic = tok[1:-1], True
        elif tok.startswith('^{'): tok, sup_ = tok[2:-1], True
        elif tok.startswith('_{'): tok, sub_ = tok[2:-1], True
        elif tok.startswith('[@'): tok = cite(tok[2:-1])
        elif tok.startswith('[CONFIRM:'): red, run_bold = True, True
        r = p.add_run(tok)
        r.bold = run_bold or None; r.italic = italic or None
        if sup_: r.font.superscript = True
        if sub_: r.font.subscript = True
        if size: r.font.size = Pt(size)
        if red:
            r.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            r._r.get_or_add_rPr().append(parse_xml(f'<w:highlight {NS} w:val="yellow"/>'))
    return p

def add_expl(p, tag):
    """Append a blue 'E12 ->' hyperlink pointing at that bookmark in the explanation document."""
    if not EXPL_ON or not tag: return p
    rid = p.part.relate_to(f'{EXPL_TARGET}#{tag}', RT.HYPERLINK, is_external=True)
    p._p.append(parse_xml(
        f'<w:hyperlink {NS} {R_NS} r:id="{rid}"><w:r><w:rPr>'
        f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
        f'<w:b/><w:color w:val="0B4FA8"/><w:sz w:val="16"/></w:rPr>'
        f'<w:t xml:space="preserve">  {tag}\u2192</w:t></w:r></w:hyperlink>'))
    return p

def para(d, text, align='justify', bold=False, size=None, after=None, keep=False, expl=None):
    p = d.add_paragraph()
    p.alignment = {'justify': WD_ALIGN_PARAGRAPH.JUSTIFY, 'center': WD_ALIGN_PARAGRAPH.CENTER,
                   'left': WD_ALIGN_PARAGRAPH.LEFT}[align]
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if keep: p.paragraph_format.keep_with_next = True
    return add_expl(add_runs(p, text, bold=bold, size=size), expl)

def heading(d, text, expl=None):
    p = para(d, text, bold=True, keep=True, expl=expl)
    p.paragraph_format.space_before = Pt(10)
    return p

def labelled(d, label, text, expl=None):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(label + ' '); r.bold = True
    return add_expl(add_runs(p, text), expl)

def numbered(d, items):
    for i, t in enumerate(items, 1):
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.6)
        p.paragraph_format.space_after = Pt(3)
        add_runs(p, f'{i}. {t}')

# ---- OMML equation builders ------------------------------------------------
def _e(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def mr(t, plain=False):
    sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ''
    return (f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'
            f'<m:t xml:space="preserve">{_e(t)}</m:t></m:r>')
def fn(name): return mr(name, plain=True)
def sub(b, s): return f'<m:sSub><m:e>{b}</m:e><m:sub>{s}</m:sub></m:sSub>'
def sup(b, s): return f'<m:sSup><m:e>{b}</m:e><m:sup>{s}</m:sup></m:sSup>'
def frac(n, dd): return f'<m:f><m:num>{n}</m:num><m:den>{dd}</m:den></m:f>'
def paren(e, b='(', c=')'):
    return (f'<m:d><m:dPr><m:begChr m:val="{b}"/><m:endChr m:val="{c}"/><m:grow m:val="1"/></m:dPr>'
            f'<m:e>{e}</m:e></m:d>')
def nsum(e, lo='', hi=''):
    # limLoc/grow put the limits above and below a full-height sigma instead of beside a small one,
    # which is what Word does by default for maths sitting in a text paragraph.
    hide = '' if (lo or hi) else '<m:subHide m:val="1"/><m:supHide m:val="1"/>'
    loc = '<m:limLoc m:val="undOvr"/>' if (lo or hi) else ''
    return (f'<m:nary><m:naryPr><m:chr m:val="∑"/>{loc}<m:grow m:val="1"/>{hide}</m:naryPr>'
            f'<m:sub>{lo}</m:sub><m:sup>{hi}</m:sup><m:e>{e}</m:e></m:nary>')
def sqrt(e): return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{e}</m:e></m:rad>'
def bar(e): return f'<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>{e}</m:e></m:bar>'

EQN = [0]
def equation(d, omml, expl=None):
    EQN[0] += 1
    xml = (f'<w:p {NS}><w:pPr><w:tabs><w:tab w:val="center" w:pos="4513"/><w:tab w:val="right" w:pos="9026"/></w:tabs>'
           f'<w:spacing w:before="60" w:after="120"/></w:pPr><w:r><w:tab/></w:r><m:oMath>{omml}</m:oMath>'
           f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/></w:rPr><w:tab/>'
           f'<w:t>({EQN[0]})</w:t></w:r></w:p>')
    el = parse_xml(xml)
    body = d.element.body; body.insert(list(body).index(body.sectPr), el)
    if EXPL_ON and expl:            # sits just right of the formula, before the equation number
        tail = el[-1]                               # the run carrying the tab and "(n)"
        add_expl(Paragraph(el, d._body), expl)      # appended at the very end ...
        link = el[-1]; el.remove(link); tail.addprevious(link)   # ... then moved before it
    return EQN[0]

def table(d, number, caption, header, rows, widths_cm, font=10, bold_rows=(), expl=None):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(12)
    r = p.add_run(f'Table {number} '); r.bold = True
    add_expl(add_runs(p, caption), expl)
    t = d.add_table(rows=1 + len(rows), cols=len(header)); t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate([header] + rows):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci); cell.width = Cm(widths_cm[ci])
            cp = cell.paragraphs[0]; cp.paragraph_format.space_after = Pt(0); cp.paragraph_format.line_spacing = 1.0
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
            add_runs(cp, str(val), bold=(ri == 0 or ri in bold_rows), size=font)
    tr = t.rows[0]._tr; trpr = tr.get_or_add_trPr(); trpr.append(parse_xml(f'<w:tblHeader {NS}/>'))
    return t

# ============================================================================ MANUSCRIPT
m = base_document('A4'); add_line_numbers(m); add_page_numbers(m)

para(m, 'What learned post-processing can and cannot correct: deep learning, data assimilation and satellite '
        'verification of rainfall forecasts for Super Cyclonic Storm Kyarr (2019)', bold=True, expl='E01')
para(m, 'Nirmit Pujara^{1}, Nishant Kumar^{1}, Kuvar Satya Singh^{2,}^{*}', after=0)
para(m, '')
para(m, '^{1}School of Computer Science Engineering and Information Systems (SCORE), Vellore Institute of '
        'Technology, Vellore, Tamil Nadu - 632014, India', after=0)
para(m, '^{2}Centre for Disaster Mitigation and Management (CDMM), Vellore Institute of Technology, Vellore, Tamil Nadu - 632014, India', expl='E02')
para(m, '')
para(m, '^{*}Corresponding Author', after=0)
para(m, 'Email: kuvarsatya.singh@vit.ac.in', after=0)
para(m, '')

para(m, 'ABSTRACT', bold=True, keep=True)
para(m, 'Tropical-cyclone rainfall over the Arabian Sea cannot be nowcast with radar-based deep learning because the basin '
        'has almost no radar coverage, so skill must come from numerical weather prediction and satellite observation. '
        'This study examines what a deep network can add to Weather Research and Forecasting (WRF) model rainfall for '
        'Super Cyclonic Storm Kyarr (24–31 October 2019), using a control run (CNTL) and a data-assimilation run (DA) '
        'and verifying against Global Precipitation Measurement Integrated Multi-satellitE Retrievals (GPM IMERG). A '
        'spatiotemporal transformer is evaluated in two experiments under a leakage-controlled, rolling-origin '
        'cross-validation protocol. In a perfect-model experiment, with WRF rainfall as the target, skill relative to '
        'persistence grows monotonically with lead time, and the model significantly outperforms advected persistence '
        'at 9–12 h but only marginally at 3 h. In an observational experiment, with IMERG as the target, the learned '
        'correction does not reliably reduce root-mean-square error relative to simply smoothing and rescaling WRF '
        'rainfall; it beats that baseline in only one of eight cross-validation comparisons. It does significantly '
        'improve heavy-rain spatial skill and rain-area bias: with DA inputs it reaches useful 5-mm Fractions Skill Score '
        'at a neighbourhood of about 50 km, against about 150 km for raw or smoothed WRF. The transformer outperforms a '
        'parameter-matched U-Net. The dominant error is storm position: data assimilation reduces the mean track error '
        'from 148 to 85 km and the displacement of the simulated rainfall field from 302 to 106 km, and DA inputs '
        'outperform CNTL inputs for every model. A zero-rainfall forecast scores a lower error than raw WRF, which shows '
        'that error-based scores alone mislead for displaced cyclone rainfall.', expl='E03')
para(m, 'Keywords: Tropical cyclone rainfall. Arabian Sea. Deep learning. Forecast post-processing. Data assimilation. '
        'Spatial verification', expl='E04')

# ---------------------------------------------------------------- 1 Introduction
heading(m, '1. Introduction', expl='E05')
para(m, 'Tropical cyclones (TCs) are among the most destructive natural hazards, and rainfall is one of their most '
        'damaging impacts. The Arabian Sea has seen a marked increase in extremely severe cyclonic storms in recent '
        'decades [@murakami2017arabian; deshpande2021changing], and convection-permitting experiments indicate that '
        'warming enhances the extreme rainfall these storms produce [@pathaikara2026warming]. Super Cyclonic Storm '
        'Kyarr, which formed over the east-central Arabian Sea on 24 October 2019, reached a peak intensity of 130 kt '
        'with an estimated central pressure of 922 hPa and became only the second super cyclonic storm recorded over '
        'the basin since 1965 [@imd2019kyarr]. Short-range rainfall guidance for such storms is valuable, and it is '
        'difficult to produce.', expl='E06')
para(m, 'Deep learning has transformed precipitation nowcasting, from convolutional recurrent networks '
        '[@shi2015convlstm] to generative models [@ravuri2021skilful] and space–time transformers '
        '[@gao2022earthformer]. These systems learn to extrapolate observed radar reflectivity. The Arabian Sea has '
        'essentially no offshore radar, so for this basin nowcast skill has to come from numerical weather prediction '
        '(NWP) and satellite retrievals.', expl='E07')
para(m, 'Statistical post-processing of NWP output is the established route to that skill '
        '[@vannitsem2021postprocessing], and neural networks have become competitive post-processors '
        '[@rasp2018neural; gronquist2021postprocessing; schultz2021deep]. Deep bias correction of gridded '
        'precipitation has also been demonstrated over India [@sharma2025bias]. A second, physically based route is '
        'data assimilation (DA), which improves the initial state of the model [@kalnay2003atmospheric; '
        'barker2012wrfda]. For TCs over the north Indian Ocean, three-dimensional variational assimilation in WRF '
        'measurably reduces track error [@makar2025da], including for Kyarr itself [@ashok2025kyarr].', expl='E08')
para(m, 'Verification is the third difficulty. High-resolution rainfall forecasts that place a realistic storm in the '
        'wrong location are penalised twice by point-wise scores: once for missing the observed rain and once for the '
        'rain they place elsewhere. This double penalty motivated spatial verification methods '
        '[@gilleland2009intercomparison; ebert2008fuzzy], including neighbourhood scores such as the Fractions Skill '
        'Score [@roberts2008fss], object-based methods [@davis2006object] and structure–amplitude–location '
        'decompositions [@wernli2008sal]. It follows that a learned post-processor can lower point-wise error simply by '
        'smoothing a displaced forecast, without adding meteorological skill.', expl='E09')
para(m, 'The present study therefore asks what a deep network can and cannot add to WRF rainfall for an intense '
        'Arabian Sea cyclone, and how its contribution compares with that of data assimilation. Three questions are '
        'addressed: (i) in a controlled perfect-model setting, can a network extract predictive information from the '
        'simulated atmospheric state, and how does that skill depend on lead time; (ii) against satellite observations, '
        'what does learned correction add beyond simple statistical post-processing of the same forecast; and (iii) how '
        'does data assimilation change what remains to be corrected. The contributions are a leakage-controlled '
        'evaluation protocol for a single-storm dataset with pre-registered selection rules and full disclosure of '
        'test-set use; a perfect-model experiment showing that skill over persistence increases with lead time; an '
        'observational experiment benchmarked against a smoothed-and-rescaled forecast, a zero-rain forecast and a '
        'parameter-matched U-Net; and three consistent measures of the benefit of assimilation, based on storm track, '
        'rainfall displacement and post-processed skill.', expl='E10')
para(m, 'The rest of the paper is organised as follows. Section 2 describes the case, the model simulations, the data, '
        'the deep-learning model and the verification methodology. Section 3 presents the results for the storm track, '
        'the rainfall displacement, the perfect-model experiment and the observational experiment, followed by a '
        'discussion. The conclusions are given in Section 4.', expl='E11')

# ---------------------------------------------------------------- 2 Methodology
heading(m, '2. Methodology', expl='E12')
heading(m, '2.1. Super Cyclonic Storm Kyarr')
para(m, 'Kyarr developed from a low-pressure area over the southeast Arabian Sea, concentrated into a depression at '
        '0300 UTC on 24 October 2019 and intensified into a super cyclonic storm by 0000 UTC on 27 October '
        '[@imd2019kyarr]. After an initial east-northeastward motion it recurved west-northwestward, maintained super '
        'cyclonic intensity for 51 h and weakened over the open sea while moving west-southwestward, without making '
        'landfall. A second system, Maha, co-existed over the Arabian Sea from 30 October [@imd2019kyarr]. Fig. 1 shows '
        'the observed track together with the observed rainfall accumulated over the study period.', expl='E13')

heading(m, '2.2. Model simulations')
para(m, 'Two simulations of Kyarr were performed by the third author with version 4.0 of the Advanced Research '
        'WRF model [@skamarock2019wrf]: a control run (CNTL) and an otherwise identical run whose initial condition '
        'was improved by data assimilation (DA). The configuration is that of [@t:ashok2025kyarr] and is summarised '
        'in Table 1. Two domains were used, an outer domain of 451 × 377 points at 15 km horizontal resolution and a '
        'moving nested domain of 221 × 221 points at 3 km, both with 51 vertical levels. The physics comprises the '
        'Kain–Fritsch cumulus scheme [@kain2004kf], switched off in the 3 km domain where convection is resolved '
        'explicitly, the Yonsei University planetary boundary layer scheme [@hong2006ysu], Goddard microphysics '
        '[@tao2016goddard], the Rapid Radiative Transfer Model for long-wave radiation [@mlawer1997rrtm], the Dudhia '
        'short-wave scheme [@dudhia1989sw], the Noah land surface model [@ek2003noah] and option 1 of the air–sea '
        'flux algorithm. Initial and lateral boundary conditions are the NCEP Final (FNL) operational global analyses '
        'at 1° × 1° resolution [@ncep2000fnl], with the lateral boundaries updated every 6 h. Both runs were '
        'initialised at 0000 UTC on 24 October 2019.', expl='E14')
para(m, 'The DA run assimilates observations at the initial time with the three-dimensional variational (3DVAR) '
        'component of WRFDA [@barker2012wrfda]. Regional background error statistics were generated for the outer '
        'domain with the CV7 option by the National Meteorological Center method [@wu2002bes] over 1 October to '
        '30 November 2019. The assimilated data comprise NCEP PREPBUFR conventional observations (radiosonde and '
        'pilot upper-air reports, SYNOP and METAR land surface reports, and ship, buoy and other marine surface '
        'reports), scatterometer surface winds, and bias-corrected satellite radiances from the Advanced Microwave '
        'Sounding Unit-A, the Microwave Humidity Sounder and the Advanced Technology Microwave Sounder. A full '
        'description of the assimilation experiments, including the observation counts and the resulting analysis '
        'increments, is given by [@t:ashok2025kyarr].', expl='E15')
para(m, 'The fields used here (Table 2) were supplied post-processed to a regular latitude–longitude grid with a '
        'spacing of about 16.5 km, which corresponds to the 15 km parent domain; the 3 km nest covers a smaller area '
        'than the region analysed in this study. They span 0000 UTC 24 October to 0000 UTC 31 October 2019 at '
        '3-hourly intervals, on ten pressure levels over a 68 × 102 grid covering 58.1–73.8°E and 12.0–22.0°N. The '
        'time axis and variable identities were read from the file metadata and checked physically: the variable θ′ '
        'is the WRF perturbation potential temperature (θ − 300 K), verified by recomputing θ from the temperature '
        'field at every level.', expl='E16')
para(m, 'The rainfall target is the 3-h increment of the accumulated model rainfall *R*:', keep=True)
equation(m, sub(mr('y'), mr('i')) + mr('=') + fn('max') + paren(sub(mr('R'), mr('i+1')) + mr('−') + sub(mr('R'), mr('i')) + mr(', 0')), expl='E17')
para(m, 'Over the full period WRF produces about 44% more rain than IMERG (a domain-mean IMERG/WRF ratio of 0.696 for '
        'CNTL). The excess is in intensity rather than area: the fraction of wet grid points agrees closely (14.05% '
        'simulated, 13.66% observed), whereas the largest 3-h accumulation is 221.9 mm in WRF against 117.1 mm in IMERG.', expl='E18')

heading(m, '2.3. Data')
para(m, 'Observed rainfall is taken from the GPM IMERG V07 Final Run half-hourly product at 0.1° resolution '
        '[@huffman2023imerg]. A total of 440 granules covering 23 October to 1 November 2019 were used, with no gaps and '
        'no missing values over the domain. IMERG reports a rate in mm h^{−1}, so the 3-h accumulation ending at WRF '
        'time *t*_{k} is', keep=True)
equation(m, sub(mr('A'), mr('k')) + mr('=0.5') + nsum(sub(mr('r'), mr('j')), mr('j=1'), mr('6')), expl='E20')
para(m, 'where *r*_{j} are the six half-hourly rates whose windows start within the 3 h before *t*_{k}. Every window '
        'received exactly six granules. The accumulations were regridded bilinearly to the WRF grid, and an explicit '
        'timestamp check confirmed that the WRF increment and the IMERG accumulation with the same index describe the '
        'same 3-h window. Best-track positions are taken from the International Best Track Archive for Climate '
        'Stewardship (IBTrACS) [@knapp2010ibtracs].', expl='E19')

heading(m, '2.4. Deep-learning model')
para(m, 'Each example consists of four consecutive time levels of input and the rainfall increment at the next level. '
        'The network (Fig. 2; 156,806 parameters) encodes each input time separately before combining them in time. A '
        'three-dimensional convolution collapses the ten pressure levels of the six-channel atmospheric volume (*u*, '
        '*v*, θ′, *T*, relative humidity and a validity mask) into 24 horizontal feature maps. A two-dimensional '
        'convolution encodes the rainfall field together with its first temporal difference, a minimal motion cue, '
        'into 12 further maps. The concatenated maps are downsampled by two strided convolutions; each resulting grid '
        'cell is treated as a sequence of four tokens and passed through a two-layer, four-head pre-norm transformer '
        'encoder [@vaswani2017attention] with model dimension 64. The final token is upsampled to full resolution with '
        'skip connections, and group normalisation [@wu2018groupnorm] is used throughout.', expl='E21')
para(m, 'Two heads share the decoder output **z**. An occurrence head produces a logit *o* for rain above 0.1 mm, and '
        'an intensity head predicts a correction added to the most recent input rainfall frame *r*_{t}:', keep=True, expl='E22')
equation(m, sub(mr('î'), mr('t+1')) + mr('=') + sub(mr('r'), mr('t')) + mr('+') + sub(mr('f'), fn('int')) + paren(mr('z')), expl='E23')
para(m, 'The loss combines binary cross-entropy on occurrence with a squared error on intensity computed over wet '
        'points only (*w* = 1 where the target exceeds 0.1 mm), with the log-scaled target ỹ = log(1 + *y*)/*s*:', keep=True)
equation(m, mr('ℒ=') + fn('BCE') + paren(mr('o, w')) + mr('+') +
         frac(nsum(mr('w') + sup(paren(mr('î−ỹ')), mr('2'))), nsum(mr('w'))), expl='E24')
para(m, 'At inference the prediction is', keep=True)
equation(m, mr('ŷ=g·') + fn('1') + paren(mr('σ') + paren(mr('o')) + mr('≥τ'), '[', ']') + mr('·') +
         paren(fn('exp') + paren(mr('s·') + fn('max') + paren(mr('î, 0'))) + mr('−1')), expl='E25')
para(m, 'where the threshold τ is chosen on the validation window to bring the 1-mm frequency bias closest to one, and '
        'the gain *g* does the same jointly at 1, 5 and 10 mm. Training uses AdamW [@loshchilov2019adamw] with a learning '
        'rate of 1.5 × 10^{−3}, weight decay of 3 × 10^{−4} and a cosine schedule over 90 epochs, with batches of four '
        'random 48 × 72 crops, dropout of 0.15 and gradient clipping at 1.0 (Table 9). The checkpoint with the lowest '
        'validation loss is retained, subject to a minimum of 15 epochs: because of the persistence anchor in Eq. (3), '
        'an under-trained network reduces to persistence and scores deceptively well. Reported predictions are ensemble '
        'means over independently seeded models.', expl='E26')

heading(m, '2.5. Experimental design and evaluation protocol')
para(m, 'The 52 examples overlap and are ordered in time, so all splits are chronological. The fixed split trains on '
        'examples 0–21, validates on 22–27 and holds out 28–51; the held-out targets are the 24 accumulation windows from '
        '0000 UTC 28 October to 0000 UTC 31 October, the last three days of the simulation.', expl='E27')
para(m, 'Two experiments use the same inputs and architecture. In Experiment A (perfect model) the target is WRF rainfall: treating the model output '
        'as truth isolates whether a network can learn the evolution of the simulated rainfall from the simulated state, '
        'independently of model error, following the reasoning of identical-twin predictability experiments '
        '[@lorenz1982predictability; kalnay2003atmospheric]. In Experiment B (observational) the target is IMERG '
        'rainfall, so the network acts as a learned post-processor of the WRF forecast. Experiment B considers three '
        'sources of rainfall history (WRF, IMERG or both); only WRF history is available in real time at a 3-h lead, '
        'because IMERG near-real-time products lag by several hours, so the IMERG and combined configurations are '
        'hindcast upper bounds. In both experiments training pools CNTL and DA examples from the same time windows; '
        'pooling never crosses time, because CNTL and DA describe the same storm at the same timestamps.', expl='E28')
para(m, 'All modelling decisions are made on four rolling-origin cross-validation (CV) folds '
        '[@tashman2000outofsample; bergmeir2012crossvalidation], never on the held-out window. Each fold uses a '
        'four-example validation block immediately before its test block, with test blocks starting at examples 22, 30, '
        '37 and 44, so the training window grows from 18 to 40 examples. Normalisation statistics, the logarithmic target '
        'scale, the occurrence threshold and the intensity gain are refitted inside each fold, and assertions executed '
        'before training confirm that no training or validation index, and no training target, falls in the test window. '
        'Selection rules were fixed in code before any result was computed.', expl='E29')
para(m, 'In Experiment A the held-out window was evaluated four times (a 4-member ensemble at 3 h, a 12-member ensemble '
        'at 3 h, the lead-time evaluation at 6–12 h, and single-experiment variants scored against IMERG), none of which '
        'selected a configuration. Experiment B evaluated its held-out window once, for configurations fixed by the CV '
        'rule. The zero-forecast and blurred-WRF benchmarks were added after the Experiment B results had been seen; their '
        'parameters are fitted on validation data only, and every conclusion drawn from them is checked on all four folds.', expl='E30')

heading(m, '2.6. Benchmarks')
para(m, 'Eulerian persistence repeats the last rainfall field. Advected persistence estimates motion between the last '
        'two fields and translates the last field forward [@germann2002scale]. Motion is estimated by phase correlation '
        'in Experiment A; because phase correlation returned zero motion in 23 of 24 test windows on IMERG, '
        'Experiment B instead searches for the shift of up to eight grid cells (about 135 km per 3 h) that '
        'maximises spatial correlation. Raw WRF is the simulated rainfall, and a zero forecast predicts no rain anywhere. Blurred WRF '
        'applies a Gaussian filter and a multiplicative gain to WRF rainfall, with the filter width (0–8 cells) chosen by '
        'validation RMSE and the gain by least squares on the validation window, giving widths of 8 cells for CNTL and 6 '
        'for DA; it quantifies how much of any improvement amounts to smoothing and rescaling. Finally, a three-level '
        'U-Net [@ronneberger2015unet] with 217,458 parameters shares the transformer’s inputs, heads, loss, calibration, '
        'folds and training schedule, but stacks times, variables and levels as input channels.', expl='E31')

heading(m, '2.7. Verification')
para(m, 'Continuous skill is measured by the root-mean-square error (RMSE) and the Pearson correlation coefficient (CC) '
        'between forecast ŷ and observation *y* over the *N* grid points, with the correlation averaged over windows:', keep=True, expl='E32')
equation(m, fn('RMSE') + mr('=') + sqrt(frac(mr('1'), mr('N')) + nsum(sup(paren(sub(mr('ŷ'), mr('n')) + mr('−') + sub(mr('y'), mr('n'))), mr('2')), mr('n=1'), mr('N'))), expl='E33')
equation(m, fn('CC') + mr('=') + frac(
    nsum(paren(sub(mr('ŷ'), mr('n')) + mr('−') + bar(mr('ŷ'))) + paren(sub(mr('y'), mr('n')) + mr('−') + bar(mr('y')))),
    sqrt(nsum(sup(paren(sub(mr('ŷ'), mr('n')) + mr('−') + bar(mr('ŷ'))), mr('2'))) + nsum(sup(paren(sub(mr('y'), mr('n')) + mr('−') + bar(mr('y'))), mr('2'))))), expl='E34')
para(m, 'Categorical skill at a threshold uses hits *h*, misses *m* and false alarms *f* pooled over windows '
        '[@wilks2019statistical], giving the probability of detection, success ratio, critical success index and '
        'frequency bias, displayed together on performance diagrams [@roebber2009performance]:', keep=True, expl='E35')
equation(m, fn('POD') + mr('=') + frac(mr('h'), mr('h+m')) + mr(',  ') + fn('SR') + mr('=') + frac(mr('h'), mr('h+f')) +
         mr(',  ') + fn('CSI') + mr('=') + frac(mr('h'), mr('h+m+f')) + mr(',  ') + fn('FB') + mr('=') + frac(mr('h+f'), mr('h+m')), expl='E36')
para(m, 'Spatial skill uses the Fractions Skill Score (FSS) [@roberts2008fss], computed from the forecast and observed '
        'exceedance fractions *P* and *O* within an *n* × *n* neighbourhood:', keep=True, expl='E37')
equation(m, fn('FSS') + mr('=1−') + frac(paren(sup(paren(mr('P−O')), mr('2')), '⟨', '⟩'),
                                          paren(sup(mr('P'), mr('2')), '⟨', '⟩') + mr('+') + paren(sup(mr('O'), mr('2')), '⟨', '⟩')), expl='E38')
para(m, 'Unless stated otherwise *n* = 5 cells (about 83 km), and FSS_{q} denotes threshold *q* mm. Skill is considered '
        'useful above 0.5 + *f*_{0}/2, where *f*_{0} is the observed base rate [@roberts2008fss]. Uncertainty is '
        'quantified by paired bootstrap resampling of test windows [@efron1993bootstrap] with 2000 resamples; a '
        'difference is called significant when its 95% interval excludes zero. The simulated storm centre is tracked as '
        'the minimum of smoothed 850-hPa perturbation pressure, starting from the observed position and searching within '
        '250 km of the previous centre, and compared with IBTrACS by great-circle distance; at 1000 hPa the storm core '
        'lies below the pressure surface and is masked. Finally, the WRF rainfall field over the held-out window is '
        'translated by every integer shift within ±24 cells (2401 shifts), and the shift that maximises the mean spatial '
        'correlation with IMERG is recorded.', expl='E39')

# ---------------------------------------------------------------- 3 Results
heading(m, '3. Results and discussion', expl='E40')
heading(m, '3.1. Track')
para(m, 'The simulations diverge from the observed storm in position rather than in structure (Fig. 4). The CNTL centre '
        'runs progressively ahead of (west of) and south of the best track; its daily mean track error rises from 51 km '
        'on the first day to 263 km on the seventh, with a mean of 148 km over the simulation. The DA track error stays '
        'between 49 and 111 km and averages 85 km, which is 42% lower, and over the held-out window the reduction is 54% '
        '(233 against 106 km).', expl='E41')
heading(m, '3.2. Rainfall agreement and displacement')
para(m, 'Agreement between simulated and observed rainfall decays in parallel with the growing track error '
        '(Fig. 5a). The mean spatial correlation with IMERG over the first, middle and last thirds of the run is 0.54, '
        '0.34 and 0.00 for CNTL, against 0.57, 0.45 and 0.21 for DA. The shift analysis identifies the cause '
        '(Fig. 5c, d), which cover the same window as the observed rainfall in Fig. 5b. Over the held-out window, translating CNTL rainfall by 302 km (298 km east, 50 km north) raises its '
        'correlation with IMERG from 0.02 to 0.49; for DA a translation of 106 km (66 km east, 83 km south) raises it from '
        '0.23 to 0.57. Both optima lie inside the search domain and form sharp peaks. Assimilation therefore reduces the '
        'displacement of the rainfall field by 65%, and once displacement is removed the two experiments reach similar '
        'correlation: they simulate similar rainfall structure and differ mainly in where they place it. A raw lag '
        'correlation for DA peaks three windows late, but after the spatial shift the peak moves to within one window of '
        'zero lag, so no timing error should be inferred; for a translating storm, displacement and lag are '
        'geometrically confounded.', expl='E42')

heading(m, '3.3. Perfect-model experiment')
para(m, 'Skill relative to persistence increases monotonically with lead time (Fig. 3; Table 2). From 3 to 12 h on '
        'CNTL, Eulerian persistence degrades by 77% (6.40 to 11.34 mm/3 h), advected persistence by 83% (5.85 to 10.70) '
        'and the network by 61% (5.16 to 8.29), indicating that the network draws on the atmospheric state rather than on '
        'the persistence anchor. Against advected persistence the improvement is significant at 9 and 12 h on CNTL and at '
        '12 h on DA; at 3 h it is marginal on CNTL and absent on DA, and the CNTL result at 6 h is not significant although '
        'it lies between two significant results. Against Eulerian persistence the network is significantly better in '
        'seven of the eight lead–experiment combinations. At 3 h, enlarging the ensemble does not change the conclusion: '
        'the CNTL RMSE for 1, 2, 4, 8 and 12 members is 5.759, 5.157, 5.214, 5.250 and 5.176 mm/3 h, flat beyond two '
        'members, and the 12-member improvement over advected persistence, [0.02, 1.28], excludes zero by less than the '
        'ensemble-to-ensemble variation of about ±0.07 mm/3 h.', expl='E43')
para(m, 'Ablation identifies rainfall history as the decisive input (Table 4). A network given only the atmospheric state '
        'scores 8.52 mm/3 h; adding rainfall history reduces this by 26%, to 6.30, and brings the 1-mm frequency bias from '
        '1.28 to 1.06. The two-head design leaves RMSE essentially unchanged but brings the frequency bias to 1.00 and '
        'reduces the mean absolute error from 1.178 to 1.139. Training-set size limits skill more than architecture does '
        '(Table 5): across eleven configurations, the largest gain came from pooling CNTL and DA examples, which doubles '
        'the training set and reduced the cross-validated CNTL error from 5.557 to 4.876 mm/3 h. The same ordering holds '
        'against IMERG on the held-out window, where joint training is better than single-experiment training by 0.35 '
        'mm/3 h with CNTL inputs (8.912 against 9.259) and 0.27 mm/3 h with DA inputs (5.517 against 5.789). Several '
        'plausible changes failed their pre-committed tests: selecting checkpoints by validation RMSE in millimetres '
        'chose identical epochs on CNTL and slightly degraded DA; adding perturbation pressure as an input improved CNTL '
        'in only one of four folds; and flip augmentation, a shrinkage penalty and a single-head variant were neutral or '
        'harmful.', expl='E44')

heading(m, '3.4. Observational experiment')
para(m, 'Under the pre-committed rule, cross-validation selected IMERG rainfall history for the transformer and combined '
        'history for the U-Net (Table 6). With observed history available, both architectures essentially tie with '
        'advected IMERG persistence (2.978 and 2.968 against 2.968 mm/3 h). With only WRF history, the operationally '
        'available configuration, the transformer is far more accurate than the U-Net (6.093 against 10.591 mm/3 h), '
        'although the U-Net figure is dominated by a collapse on the smallest fold.', expl='E45')
para(m, 'On the held-out window the operational transformer roughly halves the RMSE of raw WRF (Table 7), from 10.81 to '
        '5.51 mm/3 h with CNTL inputs and from 8.80 to 4.47 with DA inputs. Most of this reduction does not reflect learned '
        'skill. A forecast of zero rain everywhere scores 5.33, better than raw WRF and statistically indistinguishable '
        'from the CNTL-input transformer (Table 8), and blurring and rescaling WRF gives 5.29 with CNTL inputs and 4.67 '
        'with DA inputs. Against blurred WRF the transformer is significantly worse with CNTL inputs and significantly '
        'better with DA inputs, but the latter advantage does not replicate across folds (Section 3.5). With the same WRF '
        'history and inputs, the transformer is significantly more accurate than the parameter-matched U-Net, by '
        '[0.50, 1.03] mm/3 h with CNTL inputs and [0.45, 0.80] mm/3 h with DA inputs.', expl='E46')
para(m, 'The advantage of the networks lies in the structure of the rain field (Figs. 6–9). Against blurred WRF, both '
        'networks with both input sets are significantly closer to an unbiased 1-mm rain area and significantly better '
        'in FSS_{5} (Table 8), with no significant difference in CSI. Blurring removes the displaced intensity peaks but '
        'spreads light rain over too large an area, with 1-mm frequency biases of 1.43 (DA) and 1.90 (CNTL), and reduces '
        'the heavy-rain core to a 20-mm maximum (Fig. 6d); the networks keep a compact rain shield with a more intense '
        'core. At 5 mm with DA inputs the transformer’s success ratio is 0.61 against 0.37 for blurred WRF, at a slightly '
        'lower probability of detection (0.44 against 0.48; Fig. 8b). The networks do under-forecast the heavy-rain area, '
        'with 5-mm frequency biases of 0.71 (transformer) and 0.63 (U-Net).', expl='E47')
para(m, 'The skilful scale shows the same result (Fig. 9): with DA inputs both networks exceed the useful-skill threshold for 5-mm rain at a neighbourhood of about '
        '50 km, whereas raw and blurred WRF need about 150 km; with CNTL inputs no WRF-based forecast is useful for 5-mm '
        'rain below about 400 km. At the end of the window the storm leaves the regime the networks learned (Fig. 7): the '
        'CNTL storm lies on the western boundary, the DA field contains a second circulation in the southeast of the '
        'domain, consistent in location with the concurrent system Maha [@imd2019kyarr], and the transformer spreads '
        'light rain between the two circulations.', expl='E48')

heading(m, '3.5. Sensitivity to training-set size')
para(m, 'Cross-validation shows that the observational correction is strongly limited by data (Fig. 10). With 18 '
        'training examples, both networks using WRF history are less accurate than raw WRF. With 26–40 examples the '
        'transformer’s error falls to within 0.03–0.61 mm/3 h of blurred WRF, and below it once, while the U-Net remains up '
        'to 1.3 mm/3 h worse on CNTL inputs. The transformer beats blurred WRF in only one of eight fold–input '
        'combinations and the U-Net in two, so the held-out RMSE advantage of the DA-input transformer is not robust. The '
        'trend is still improving at the largest training size, which suggests that more training data, rather than a '
        'larger model, is the most promising route to further gains.', expl='E49')

heading(m, '3.6. Discussion')
para(m, 'The zero-rain forecast is the most instructive benchmark in this study. It beats raw WRF because a realistic '
        'storm placed 300 km from its observed position is penalised at both locations, whereas an empty field is '
        'penalised only once [@gilleland2009intercomparison; ebert2008fuzzy]. Any method that reduces rainfall amplitude '
        'or spreads it out lowers RMSE, and so does a network trained with a squared-error loss; the claims that survive '
        'comparison with blurred WRF concern heavy-rain structure and rain area, measured with neighbourhood and '
        'categorical scores. Learned post-processing of cyclone rainfall should therefore routinely be benchmarked against '
        'a smoothed-and-rescaled forecast and a zero forecast.', expl='E50')
para(m, 'The networks improve the forecast by concentrating rainfall rather than spreading it, but they cannot relocate '
        'the storm: the networks with WRF rainfall history never see an observed storm position, so they cannot reduce '
        'the displacement in Fig. 5. Where the simulation is displaced by 300 km (CNTL), learned correction adds little. '
        'Data assimilation is the larger lever. Three independent measures agree on its benefit: mean track error falls by '
        '42% (54% over the held-out window), rainfall displacement by 65%, and DA inputs outperform CNTL inputs for every '
        'network, every score and both experiments. Assimilation also sets the ceiling for post-processing, since 5-mm '
        'skill that is useful at 50 km is reached only from DA inputs.', expl='E51')
para(m, 'Once observed rainfall history is supplied, the WRF atmospheric state adds no detectable skill at a 3-h lead, '
        'consistent with long operational experience that extrapolation of observations dominates at the shortest leads '
        'while NWP guidance gains weight with lead time [@bowler2006steps; haiden2011inca]. The lead-time dependence in '
        'Experiment A shows the same crossover within a single model, which makes a lead-dependent blend of network and '
        'advected persistence a natural extension.', expl='E52')
para(m, 'The study has limitations. All results come from a single cyclone and 52 overlapping examples, so no '
        'generalisation claim is made. The 3-hourly WRF output limits both the sample size and the shortest lead, '
        'and the 3-h margins in Experiment A are marginal. The zero and blurred benchmarks were introduced after '
        'the Experiment B results were known. Pooled training means that the assimilation comparison in the '
        'post-processed experiments is not fully independent, and IMERG itself under-detects brief intense '
        'rainfall.', expl='E53')

# ---------------------------------------------------------------- 4 Conclusion
heading(m, '4. Conclusion')
para(m, 'This study evaluated what a spatiotemporal transformer can add to WRF rainfall forecasts of Super Cyclonic Storm '
        'Kyarr (2019), using control and data-assimilation simulations verified against GPM IMERG. The findings are '
        'summarised as follows.', expl='E54')
numbered(m, [
    'In a perfect-model setting the network learns genuine predictive information from the simulated atmospheric '
    'state, and its skill over persistence increases with lead time, with significant gains over advected persistence '
    'at 9–12 h.',
    'Rainfall history is the decisive input (a 26% error reduction), and training-set size limits skill more than '
    'architecture does.',
    'Against satellite observations, learned correction of WRF rainfall does not reliably reduce point-wise error beyond '
    'smoothing and rescaling, and a zero-rain forecast outperforms the raw simulation on RMSE.',
    'The learned correction significantly improves heavy-rain structure and rain-area bias; with DA inputs it attains '
    'useful 5-mm skill at about 50 km against about 150 km for raw or smoothed WRF, and the transformer outperforms a '
    'parameter-matched U-Net.',
    'Data assimilation is the larger and more reliable improvement, reducing the mean track error by 42% (148 to 85 km) '
    'and the rainfall displacement by 65% (302 to 106 km).',
])
para(m, 'Hourly WRF output from the same simulations, which would provide about 164 examples and leads of 1–6 h, and '
        'additional cyclones for leave-one-storm-out evaluation are the most promising next steps.', expl='E55')

labelled(m, 'Acknowledgements:', 'The authors thank the NASA Goddard Earth Sciences Data and Information Services Center '
         'for the IMERG data, the NOAA National Centers for Environmental Information for IBTrACS, the India '
         'Meteorological Department for the cyclone report, and NCAR for the WRF model. Model training was carried out '
         'on GPU resources provided by Kaggle.', expl='E56')
labelled(m, 'Author contribution:', 'Nirmit Pujara: methodology, software, formal analysis, visualisation and writing of '
         'the original draft. Nishant Kumar: investigation, validation, and writing – review and editing. Kuvar Satya '
         'Singh: conceptualisation, WRF simulations, supervision, and writing – review and editing.', expl='E57')
labelled(m, 'Data availability:', 'GPM IMERG and IBTrACS data are publicly available from the sources cited. The WRF '
         'simulations and the datasets analysed during this work are available from the corresponding author upon '
         'reasonable request.', expl='E58')
labelled(m, 'Code availability:', 'The analysis code and the training notebooks used in this work are available '
         'from the corresponding author upon reasonable request.', expl='E59')
para(m, 'Declarations', bold=True, keep=True)
labelled(m, 'Conflict of interest', 'The authors declare that they have no conflicts of interest.', expl='E60')
labelled(m, 'Use of generative AI', 'During the preparation of this work the authors used Claude (Anthropic), an '
         'AI assistant, to help develop and debug the analysis code, check the evaluation protocol and draft and '
         'edit the text. All reported numbers and figures were produced by executed code on the study data. The '
         'authors reviewed and edited the content and take full responsibility for the content of the publication.', expl='E61')

# ---------------------------------------------------------------- references
para(m, 'References', bold=True, keep=True, expl='E62')
for key in sorted(CITED, key=sort_key):
    p = m.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.63); p.paragraph_format.first_line_indent = Cm(-0.63)
    p.paragraph_format.space_after = Pt(4)
    p.add_run(format_reference(key))

# ---------------------------------------------------------------- tables
p = m.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
para(m, 'Tables', bold=True)
table(m, 1, 'Configuration of the WRF simulations, following [@t:ashok2025kyarr]', ['Setting', 'Value'], [
    ['Model', 'Advanced Research WRF (ARW) version 4.0'],
    ['Domains', 'D1 451 × 377 points at 15 km; moving nest D2 221 × 221 points at 3 km'],
    ['Vertical levels', '51'],
    ['Initial and boundary conditions', 'NCEP FNL operational global analyses, 1° × 1°; boundaries updated every 6 h'],
    ['Initial time', '0000 UTC 24 October 2019'],
    ['Cumulus', 'Kain–Fritsch (switched off in D2)'],
    ['Microphysics', 'Goddard'],
    ['Boundary layer', 'Yonsei University (YSU)'],
    ['Radiation', 'RRTM long-wave; Dudhia short-wave'],
    ['Land surface', 'Noah land surface model'],
    ['Air–sea flux', 'ISFTCFLX option 1'],
    ['Assimilation (DA run)', 'WRFDA 3DVAR at the initial time; regional background error statistics, CV7 option, '
                              'NMC method, 1 October–30 November 2019'],
    ['Assimilated observations', 'NCEP PREPBUFR conventional reports (upper air, land surface, marine), '
                                 'scatterometer winds, and AMSU-A, MHS and ATMS radiances with bias correction']],
      [4.6, 11.4], expl='E63')
table(m, 2, 'WRF output used in this study', ['Property', 'Value'], [
    ['Period', '0000 UTC 24 Oct 2019 – 0000 UTC 31 Oct 2019 (168 h)'],
    ['Output interval', '3 h (57 time levels; 56 rainfall increments)'],
    ['Domain and grid', '58.1–73.8°E, 12.0–22.0°N; 68 × 102 points, about 16.5 km'],
    ['Pressure levels', '1000, 950, 850, 700, 600, 500, 400, 300, 200, 100 hPa'],
    ['Experiments', 'CNTL (no assimilation); DA (with assimilation)'],
    ['Model inputs', 'u, v, θ′, T, relative humidity; validity mask'],
    ['Other fields', 'perturbation pressure (tested as input and rejected; used for tracking)'],
    ['Rainfall', 'accumulated precipitation, differenced to 3-h increments']], [4.0, 12.0], expl='E64')
table(m, 3, 'Experiment A: held-out RMSE (mm/3 h) by lead time and 95% bootstrap intervals of the improvement '
            '(RMSE of baseline minus RMSE of network; bold intervals exclude zero). N is the number of test windows',
      ['Exp.', 'Lead', 'N', 'Eulerian', 'Advected', 'Network', 'vs Eulerian', 'vs advected'], [
    ['CNTL', '+3 h', '24', '6.398', '5.850', '5.155', '**[0.80, 1.69]**', '**[0.05, 1.28]**'],
    ['CNTL', '+6 h', '23', '9.290', '8.346', '7.698', '**[1.17, 2.00]**', '[−0.18, 1.40]'],
    ['CNTL', '+9 h', '22', '10.603', '9.847', '7.933', '**[2.29, 3.07]**', '**[1.23, 2.59]**'],
    ['CNTL', '+12 h', '21', '11.343', '10.700', '8.290', '**[2.68, 3.48]**', '**[1.67, 3.11]**'],
    ['DA', '+3 h', '24', '5.969', '5.690', '5.807', '[−0.47, 0.85]', '[−0.79, 0.57]'],
    ['DA', '+6 h', '23', '8.038', '7.392', '7.387', '**[0.17, 1.15]**', '[−0.83, 0.73]'],
    ['DA', '+9 h', '22', '9.144', '8.342', '7.529', '**[1.04, 2.18]**', '[−0.00, 1.58]'],
    ['DA', '+12 h', '21', '9.850', '9.070', '7.558', '**[1.68, 2.90]**', '**[0.88, 2.12]**']],
      [1.4, 1.4, 0.9, 1.9, 1.9, 1.9, 3.2, 3.4], font=9.5, expl='E65')
table(m, 4, 'Experiment A ablation on CNTL at 3 h (held-out window; RMSE as mean ± standard deviation over three seeds; '
            'CSI and frequency bias at 1 mm)', ['Configuration', 'RMSE', 'MAE', 'CC', 'CSI', 'FB'], [
    ['Atmospheric state only', '8.520 ± 0.53', '1.562', '0.692', '0.418', '1.28'],
    ['+ rainfall history', '6.298 ± 0.11', '1.178', '0.803', '0.517', '1.06'],
    ['+ two output heads', '6.262 ± 0.48', '1.139', '0.779', '0.509', '1.00'],
    ['Eulerian persistence', '6.398', '1.256', '0.778', '0.512', '0.97']], [5.2, 2.8, 1.8, 1.8, 1.8, 1.6], expl='E66')
table(m, 5, 'Experiment A cross-validation: mean RMSE over four folds (mm/3 h) and improvement over Eulerian persistence '
            'with the number of folds won', ['Configuration', 'CNTL', 'vs Eulerian', 'DA', 'vs Eulerian'], [
    ['Eulerian persistence', '6.582', '–', '6.043', '–'],
    ['Advected persistence', '5.911', '+0.672 (3/4)', '5.328', '+0.715 (3/4)'],
    ['Single-experiment training', '5.557', '+1.026 (3/4)', '5.254', '+0.789 (3/4)'],
    ['Joint CNTL + DA training', '**4.876**', '**+1.707 (4/4)**', '**5.230**', '+0.813 (3/4)']], [5.4, 2.0, 3.0, 2.0, 3.0], expl='E67')
table(m, 6, 'Experiment B cross-validation: mean RMSE against IMERG (mm/3 h) over four folds and the number of folds in '
            'which each configuration beats advected IMERG persistence (two-member ensembles)',
      ['Model', 'Rain history', 'CNTL inputs', 'Won', 'DA inputs', 'Won', 'Mean'], [
    ['Raw WRF', '–', '10.473', '', '8.587', '', '9.530'],
    ['IMERG persistence', '–', '3.106', '', '3.106', '', '3.106'],
    ['IMERG advected', '–', '2.968', '', '2.968', '', '2.968'],
    ['Transformer', 'WRF', '6.490', '0/4', '5.695', '0/4', '6.093'],
    ['Transformer', 'IMERG', '3.130', '2/4', '2.826', '3/4', '2.978'],
    ['Transformer', 'Both', '3.158', '2/4', '2.803', '4/4', '2.981'],
    ['U-Net', 'WRF', '10.710', '0/4', '10.473', '0/4', '10.591'],
    ['U-Net', 'IMERG', '3.074', '2/4', '3.204', '2/4', '3.139'],
    ['U-Net', 'Both', '2.957', '2/4', '2.978', '2/4', '2.968']], [3.4, 2.3, 2.3, 1.3, 2.3, 1.3, 1.9], font=10, expl='E68')
table(m, 7, 'Experiment B held-out scores against IMERG (24 windows). Network rows use WRF rainfall history unless stated; '
            'CSI and frequency bias at 1 mm; FSS with a 5-cell neighbourhood',
      ['Forecast', 'RMSE', 'CC', 'CSI', 'FB', 'FSS₁', 'FSS₅'], [
    ['Zero forecast', '5.331', '–', '0.000', '0.00', '0.000', '0.000'],
    ['IMERG persistence', '3.204', '0.798', '0.616', '1.00', '0.895', '0.870'],
    ['IMERG advected persistence', '3.087', '0.810', '0.618', '1.00', '0.903', '0.882'],
    ['*CNTL inputs*', '', '', '', '', '', ''],
    ['Raw WRF', '10.813', '0.017', '0.164', '0.97', '0.383', '0.139'],
    ['Blurred WRF', '5.288', '0.134', '0.228', '1.90', '0.431', '0.149'],
    ['U-Net', '6.266', '0.122', '0.245', '1.05', '0.478', '0.208'],
    ['Transformer', '5.506', '0.122', '0.208', '1.52', '0.433', '0.213'],
    ['Transformer, IMERG history', '3.690', '0.774', '0.570', '1.04', '0.838', '0.750'],
    ['*DA inputs*', '', '', '', '', '', ''],
    ['Raw WRF', '8.797', '0.232', '0.287', '0.86', '0.607', '0.502'],
    ['Blurred WRF', '4.674', '0.422', '0.398', '1.43', '0.673', '0.501'],
    ['U-Net', '5.070', '0.363', '0.399', '1.04', '0.701', '0.575'],
    ['Transformer', '4.468', '0.427', '0.373', '1.06', '0.680', '0.563'],
    ['Transformer, IMERG history', '3.097', '0.798', '0.618', '1.00', '0.887', '0.849']],
      [5.4, 1.8, 1.7, 1.7, 1.5, 1.8, 1.8], font=10, expl='E69')
table(m, 8, 'Experiment B: 95% paired-bootstrap intervals of the improvement of each network over blurred WRF with the '
            'same inputs (positive values favour the network; |FB − 1| evaluated at 1 mm). Bold intervals are '
            'significant in favour of the network, italic intervals against it',
      ['Inputs', 'Network', 'RMSE', 'CSI (1 mm)', '|FB − 1|', 'FSS₅'], [
    ['CNTL', 'Transformer', '*[−0.32, −0.11]*', '[−0.04, 0.00]', '**[0.19, 0.55]**', '**[0.04, 0.09]**'],
    ['CNTL', 'U-Net', '*[−1.32, −0.63]*', '[−0.01, 0.05]', '**[0.67, 1.01]**', '**[0.02, 0.10]**'],
    ['DA', 'Transformer', '**[0.06, 0.35]**', '[−0.06, 0.01]', '**[0.15, 0.44]**', '**[0.00, 0.12]**'],
    ['DA', 'U-Net', '*[−0.68, −0.14]*', '[−0.02, 0.02]', '**[0.18, 0.50]**', '**[0.04, 0.11]**'],
    ['CNTL', 'Transformer vs zero forecast', '[−0.41, 0.07]', '', '', ''],
    ['DA', 'Transformer vs zero forecast', '**[0.55, 1.19]**', '', '', '']],
      [1.5, 4.3, 2.8, 2.6, 2.4, 2.4], font=10, expl='E70')
table(m, 9, 'Training and evaluation settings', ['Setting', 'Value'], [
    ['Input sequence', '4 time levels (9 h of history)'],
    ['Transformer', '2 layers, 4 heads, model dimension 64, pre-norm; 156,806 parameters'],
    ['U-Net', '3 levels, base width 16, group normalisation; 217,458 parameters'],
    ['Optimiser', 'AdamW, learning rate 1.5 × 10⁻³, weight decay 3 × 10⁻⁴'],
    ['Schedule', 'cosine annealing to 10⁻⁵ over 90 epochs'],
    ['Batch and augmentation', '4 random 48 × 72 crops'],
    ['Regularisation', 'dropout 0.15; gradient clipping at 1.0'],
    ['Wet threshold', '0.1 mm'],
    ['Checkpoint selection', 'minimum validation loss, not before epoch 15'],
    ['Ensemble size', 'Experiment A: 3–4 (CV), 4 (held-out), 12 (one 3-h evaluation); Experiment B: 2 (CV), 4 (held-out)'],
    ['Bootstrap', '2000 paired resamples of test windows (1000 for performance diagrams)'],
    ['Hardware', 'NVIDIA T4 GPU']], [4.4, 11.6], expl='E71')

if not EXPL_ON:
    MS = os.path.join(OUTDIR, 'Manuscript.docx'); m.save(MS)
    print('wrote', MS, '| equations', EQN[0], '| references', len(CITED), 'of', len(BIBD))
missing = set(BIBD) - CITED
if missing: print('  bib entries not cited in Word text:', sorted(missing))

# ============================================================================ FIGURES FILE
f = base_document('Letter')
FIGS = [
    ('fig01_case.png', 'Fig. 1', ' Study area. Shading shows GPM IMERG rainfall accumulated from 0000 UTC 24 October to 0000 '
     'UTC 31 October 2019; the red line is the IBTrACS best track of Super Cyclonic Storm Kyarr over the same period, with '
     'open circles at 0000 UTC on each date. The dashed box is the analysis domain of the WRF output.', 16.0),
    ('fig02_architecture.png', 'Fig. 2', ' Architecture of the spatiotemporal transformer. The atmospheric state and the '
     'rainfall history for each of four input times are encoded separately, merged and downsampled; a transformer then '
     'attends across the four times at every grid cell. Two heads predict rain occurrence and a correction to the most '
     'recent rainfall frame.', 16.0),
    ('fig03_leadtime.png', 'Fig. 3(a-d)', ' Experiment A (target: WRF rainfall). (a, b) RMSE of the network and of Eulerian '
     'and advected persistence against lead time on the held-out window. (c, d) Improvement of the network over advected '
     'persistence with 95% bootstrap intervals; filled markers denote intervals that exclude zero. Four-member ensembles.', 15.5),
    ('fig04_track.png', 'Fig. 4(a-b)', ' Storm position. (a) IBTrACS best track (red) and WRF storm centres of CNTL (black) '
     'and DA (green), tracked as the 850-hPa perturbation-pressure minimum from 0000 UTC 24 October to 0000 UTC 31 October '
     '2019; open markers are placed at 0000 UTC. (b) Track error (in km) against simulation hour; shading marks the '
     'held-out window.', 16.0),
    ('fig05_displacement.png', 'Fig. 5(a-d)', ' Rainfall agreement with IMERG. (a) Spatial correlation between WRF and '
     'IMERG 3-h rainfall against simulation hour and date, with mean values for the first, middle and last thirds of '
     'the run; shading marks the held-out window. (b) IMERG rainfall accumulated over that window. (c, d) Mean spatial '
     'correlation over the same window as a function of the translation applied to WRF rainfall; the cross marks no '
     'shift and the circle the optimum. Panels (b)-(d) all describe 0000 UTC 28 October to 0000 UTC 31 October 2019.', 16.0),
    ('fig06_maps.png', 'Fig. 6(a-h)', ' Rainfall (mm/3 h) for 0000–0300 UTC 28 October 2019 from IMERG, raw WRF, blurred '
     'WRF, IMERG advected persistence and the networks. The window was chosen by a rule fixed in advance: maximise the peak '
     'rainfall of the weakest panel, subject to every panel’s peak lying at least six cells from the domain edge. Panel '
     'headings give FSS₅ and the maximum accumulation; all panels share the same accumulation window.', 16.0),
    ('fig07_maps_late.png', 'Fig. 7(a-d)', ' As Fig. 6 for 2100 UTC 30 October to 0000 UTC 31 October 2019, the final '
     'held-out window. The CNTL storm lies at the western domain edge, the DA field contains a second circulation to the '
     'southeast, and the transformer spreads rain between the two.', 16.0),
    ('fig08_performance.png', 'Fig. 8(a-b)', ' Performance diagrams for the held-out window at (a) 1 mm and (b) 5 mm. Curved '
     'lines show CSI and dashed lines through the origin show frequency bias; whiskers are 95% bootstrap intervals of the '
     'probability of detection and success ratio. Open markers use CNTL inputs and filled markers DA inputs.', 16.0),
    ('fig09_fss_scale.png', 'Fig. 9(a-d)', ' Fractions Skill Score against neighbourhood width on the held-out window for '
     '(a, b) 1-mm and (c, d) 5-mm thresholds, with CNTL inputs (left) and DA inputs (right). The grey line marks the '
     'useful-skill threshold, 0.56 at 1 mm and 0.52 at 5 mm.', 15.5),
    ('fig10_scaling.png', 'Fig. 10(a-b)', ' Experiment B cross-validated RMSE against the number of training examples in '
     'each fold for (a) CNTL and (b) DA inputs. Networks use WRF rainfall history; blurred WRF is refitted on each fold’s '
     'validation block. Values above the axis limit are marked with triangles and their values.', 16.0),
]
for fname, label, cap, width in FIGS:
    path = os.path.join(PNG, fname); assert os.path.exists(path), path
    p = f.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    c = f.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; c.paragraph_format.space_after = Pt(18)
    r = c.add_run(label); r.bold = True
    c.add_run(cap)
if not EXPL_ON:
    FG = os.path.join(OUTDIR, 'Figures.docx'); f.save(FG)
    print('wrote', FG, '|', len(FIGS), 'figures')

# ---------------------------------------------------------------- linked reading copy
# One self-contained Word file: text, tables and figures, every element carrying its marker.
if EXPL_ON:
    FIG_TAGS = [f'E{n}' for n in range(72, 82)]
    p = m.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
    para(m, 'Figures', bold=True)
    for (fname, label, cap, width), tag in zip(FIGS, FIG_TAGS):
        path = os.path.join(PNG, fname)
        pp = m.add_paragraph(); pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.keep_with_next = True
        pp.add_run().add_picture(path, width=Cm(min(width, 15.9)))
        cc = m.add_paragraph(); cc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        cc.paragraph_format.space_after = Pt(18)
        r = cc.add_run(label.replace('Fig. ', 'Fig. ')); r.bold = True
        add_runs(cc, cap)
        add_expl(cc, tag)
    OUT2 = os.path.join(HERE, 'Kyarr_paper_with_explanations', 'Kyarr_paper_linked.docx')
    os.makedirs(os.path.dirname(OUT2), exist_ok=True)
    m.save(OUT2)
    print('wrote', OUT2, '| equations', EQN[0], '| figures', len(FIGS), '| references', len(CITED))
