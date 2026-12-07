"""Frontiers (Harvard) reference strings and inline citations, generated from overleaf/references.bib.

Nothing here is typed by hand except journal abbreviations and the publisher/venue strings for
non-article entry types. Volumes, pages, years, DOIs and author lists come from the .bib file.

    from frontiers_refs import inline, reference, sort_key
    inline('murakami2017arabian', 'deshpande2021changing')  -> '(Murakami et al., 2017; Deshpande et al., 2021)'
    inline_t('ashok2025kyarr')                              -> 'Ashok and Singh (2025)'
"""
import re, unicodedata
from springer_refs import BIBD, parts, delatex

# ------------------------------------------------------------------ abbreviations
FJ = {
    'Theoretical and Applied Climatology': 'Theor. Appl. Climatol.',
    'Bulletin of the American Meteorological Society': 'Bull. Am. Meteorol. Soc.',
    'Information Sciences': 'Inf. Sci.',
    'Quarterly Journal of the Royal Meteorological Society': 'Q. J. R. Meteorol. Soc.',
    'Monthly Weather Review': 'Mon. Weather Rev.',
    'Climate Dynamics': 'Clim. Dyn.',
    'Meteorological Applications': 'Meteorol. Appl.',
    'Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences':
        'Philos. Trans. R. Soc. A',
    'Weather and Forecasting': 'Weather Forecast.',
    'Tellus A: Dynamic Meteorology and Oceanography': 'Tellus A',
    'Nature Climate Change': 'Nat. Clim. Change',
    "Earth's Future": 'Earths Future',
    'Nature': 'Nature',
    'Environmental Data Science': 'Environ. Data Sci.',
    'International Journal of Forecasting': 'Int. J. Forecast.',
    'Atmosfera': 'Atmosfera',
    'Journal of Applied Meteorology': 'J. Appl. Meteorol.',
    'Journal of the Atmospheric Sciences': 'J. Atmos. Sci.',
    'Journal of Geophysical Research: Atmospheres': 'J. Geophys. Res. Atmos.',
    'Ecography': 'Ecography',
}

# Venue / publisher strings for entries that are not plain journal articles, and page
# corrections checked against the publisher record.
BODY = {
    'ashok2025kyarr': None,            # article; pages fixed below
    'efron1993bootstrap': 'Boca Raton, FL: Chapman and Hall/CRC.',
    'wilks2019statistical': 'Amsterdam: Elsevier.',
    'kalnay2003atmospheric': 'Cambridge: Cambridge University Press.',
    'ronneberger2015unet': '"U-Net: convolutional networks for biomedical image segmentation," in '
                           'Medical Image Computing and Computer-Assisted Intervention - MICCAI 2015 '
                           '(Cham: Springer), 234-241.',
    'wu2018groupnorm': '"Group normalization," in Computer Vision - ECCV 2018 (Cham: Springer), 3-19.',
    'vaswani2017attention': 'arXiv [Preprint].',
    'shi2015convlstm': 'arXiv [Preprint].',
    'gao2022earthformer': 'arXiv [Preprint].',
    'loshchilov2019adamw': 'arXiv [Preprint].',
    'hinton2015distill': 'arXiv [Preprint].',
    'gulrajani2021dg': '"In search of lost domain generalization," in International Conference on '
                       'Learning Representations (ICLR 2021).',
    'northcutt2021labelerrors': '"Pervasive label errors in test sets destabilize machine learning '
                                'benchmarks," in Proceedings of the 35th Conference on Neural '
                                'Information Processing Systems (NeurIPS 2021), Datasets and '
                                'Benchmarks Track.',
    'koh2021wilds': '"WILDS: a benchmark of in-the-wild distribution shifts," in Proceedings of the '
                    '38th International Conference on Machine Learning (PMLR), 139, 5637-5664.',
    'skamarock2019wrf': 'NCAR Technical Note NCAR/TN-556+STR. Boulder, CO: National Center for '
                        'Atmospheric Research.',
    'huffman2023imerg': 'Greenbelt, MD: NASA Goddard Earth Sciences Data and Information Services '
                        'Center.',
    'ncep2000fnl': 'Boulder, CO: Research Data Archive, NSF National Center for Atmospheric Research.',
    'imd2019kyarr': 'New Delhi: Cyclone Warning Division, India Meteorological Department.',
}
PAGES = {'ashok2025kyarr': '1-18', 'sharma2025bias': 'e39'}
TITLE = {
    'barker2012wrfda': "The Weather Research and Forecasting Model's community "
                       'variational/ensemble data assimilation system: WRFDA',
    'skamarock2019wrf': 'A description of the Advanced Research WRF model version 4',
    'knapp2010ibtracs': 'The International Best Track Archive for Climate Stewardship (IBTrACS): '
                        'unifying tropical cyclone data',
    'haiden2011inca': 'The Integrated Nowcasting through Comprehensive Analysis (INCA) system and '
                      'its validation over the eastern Alpine region',
    'ncep2000fnl': 'NCEP FNL operational model global tropospheric analyses, continuing from '
                   'July 1999',
    'pathaikara2026warming': 'Global warming enhances tropical cyclone-induced extreme '
                             'precipitation in the Arabian Sea: insights from '
                             'convection-permitting model experiments',
    'imd2019kyarr': 'Super Cyclonic Storm KYARR over the Arabian Sea (24 October - 02 November 2019): '
                    'A Report',
    'huffman2023imerg': 'Data from: GPM IMERG Final Precipitation L3 Half Hourly 0.1 degree x '
                        '0.1 degree V07',
}
# Titles kept in sentence case, as Frontiers requires, except proper nouns.
SENTENCE_KEEP = ('WRF', 'IMERG', 'GPM', 'U-Net', 'ERA5', 'NCEP', 'WILDS', 'STEPS', 'INCA',
                 'RRTM', 'SAL', 'IBTrACS', 'KYARR', 'TRMM', 'IMD', 'NU-WRF', 'MC3E', 'Kyarr',
                 'Arabian', 'Indian', 'Goddard', 'Alpine', 'Eta', 'Noah', 'Kain', 'Fritsch',
                 'Yonsei', 'Dudhia', 'AdamW', 'FNL', 'January', 'February', 'March', 'April',
                 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December',
                 'Part', 'Sea', 'Ocean', 'Earth', 'Bay', 'Bengal')


ACC = {"'a": chr(225), "'e": chr(233), "'i": chr(237), "'o": chr(243), "'u": chr(250),
       "'c": chr(263), "'y": chr(253), "'n": chr(324), "'s": chr(347), "'z": chr(378),
       '~n': chr(241), '~a': chr(227), '~o': chr(245),
       '"a': chr(228), '"e': chr(235), '"o': chr(246), '"u': chr(252),
       '`a': chr(224), '`e': chr(232), '`i': chr(236), '`o': chr(242), '`u': chr(249),
       '^a': chr(226), '^e': chr(234), '^i': chr(238), '^o': chr(244), '^u': chr(251),
       'cc': chr(231), 'o': chr(248), 'ss': chr(223)}


def _accents(t):
    bs = chr(92)
    for k in sorted(ACC, key=len, reverse=True):
        t = t.replace(bs + k, ACC[k])
    return t


def _init(giv):
    out = []
    for tok in giv.replace('.', '. ').split():
        tok = tok.strip('.')
        if tok:
            out.append('-'.join(p[0].upper() + '.' for p in tok.split('-') if p))
    return ' '.join(out)


def _who(au, full=True):
    if au[0][2]:
        return au[0][0]
    names = [f'{fam}, {_init(giv)}'.rstrip(', ') for fam, giv, _ in au]
    if len(names) > 6:
        return ', '.join(names[:6]) + ', et al.'
    if len(names) == 1:
        return names[0]
    return ', '.join(names[:-1]) + (', and ' if len(names) > 2 else ', and ') + names[-1]


def sentence_case(t):
    """Frontiers wants article titles in sentence case; acronyms and proper nouns are kept."""
    out, cap = [], True
    for tok in t.split(' '):
        bare = tok.strip('.,:;()"')
        bare = bare.replace(chr(8211), '-').replace(chr(8212), '-')
        head = bare.split('-')[0]
        keep = (bare in SENTENCE_KEEP or head in SENTENCE_KEEP or head.isupper()
                or any(c.isdigit() for c in head)
                or any(c.isupper() for c in head[1:]))
        w = tok if keep else (tok if cap else tok[:1].lower() + tok[1:])
        sep = '-' if '-' in w else (chr(8211) if chr(8211) in w else '')
        if not keep and sep:
            a, _, b = w.partition(sep)
            bh = b.strip('.,:;()"')
            if not (bh in SENTENCE_KEEP or bh.isupper() or any(c.isupper() for c in bh[1:])):
                w = a + sep + b[:1].lower() + b[1:]
        if cap and w:
            w = w[:1].upper() + w[1:]
        out.append(w)
        cap = tok.endswith(':')
    return ' '.join(out)


def reference(key):
    f, o, au, year = parts(key)
    title = TITLE.get(key) or sentence_case(delatex(f.get('title', '')))
    title = title.rstrip('.')
    end = '' if title.endswith(('?', '!')) else '.'
    body = BODY.get(key)
    if body is not None and body.startswith('"'):
        return _accents(f'{_who(au)} ({year}). {body}'
                        + (f' doi: {_doi(f)}' if _doi(f) else ''))
    if body is None:
        j = delatex(f.get('journal', ''))
        jj = FJ.get(j, j)
        vol = f.get('volume', '')
        pg = PAGES.get(key, f.get('pages', '').replace('--', '-'))
        body = jj + (f' {vol}' if vol else '') + (f', {pg}' if pg else '') + '.'
    tail = f' doi: {_doi(f)}' if _doi(f) else ''
    return _accents(f'{_who(au)} ({year}). {title}{end} {body}{tail}')


def _doi(f):
    doi = f.get('doi', '')
    if doi.upper().startswith('10.48550/ARXIV'):
        doi = '10.48550/arXiv' + doi[len('10.48550/ARXIV'):]
    return doi


def _short(key):
    f, o, au, year = parts(key)
    if au[0][2] or len(au) == 1:
        return _accents(f'{au[0][0]}, {year}')
    if len(au) == 2:
        return _accents(f'{au[0][0]} and {au[1][0]}, {year}')
    return _accents(f'{au[0][0]} et al., {year}')


def inline(*keys):
    return '(' + '; '.join(_short(k) for k in keys) + ')'


def inline_t(key):
    s = _short(key)
    i = s.rfind(', ')
    return f'{s[:i]} ({s[i + 2:]})'


def sort_key(key):
    f, o, au, year = parts(key)
    fam = au[0][0]
    return (unicodedata.normalize('NFKD', fam).encode('ascii', 'ignore').decode().lower(), year)


if __name__ == '__main__':
    for k in sorted(BIBD, key=sort_key):
        print(reference(k))
        print()
