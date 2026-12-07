"""Insert the blue explanation markers into overleaf/main.tex.

Each marker renders as a small blue arrow (for example "E12 ->") that links to
Kyarr_paper_explained.docx. The markers appear only when the file is compiled with \\def\\EXPLON{1},
so the clean submission PDF is unaffected.

Run once:  python add_explanation_links.py
It is idempotent: running it again does nothing if the markers are already present.
"""
import io, os, re, sys

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overleaf', 'main.tex')

PREAMBLE = r"""
%% --- explanation markers (only when compiled with \def\EXPLON{1}) -------------
\newif\ifexplmark \explmarkfalse
\ifdefined\EXPLON \explmarktrue \fi
\newcommand{\explfile}{Kyarr\_paper\_explained.docx}
\newcommand{\expl}[1]{\ifexplmark\unskip\,\href{\explfile}{\textcolor{blue}{\scriptsize\textbf{E#1}$\rightarrow$}}\fi}
"""

# (unique line prefix, tag, mode)
#   append   - put the marker at the end of that line
#   title    - put it just before \par}
#   heading  - put it inside the \section{...} braces, hidden from the PDF bookmarks
BODY = [
    (r'{\bfseries What learned post-processing',            '01', 'title'),
    (r'\textsuperscript{2}Centre for Disaster Mitigation',  '02', 'append'),
    ('Tropical-cyclone rainfall over the Arabian Sea',      '03', 'append'),
    ('Keywords: Tropical cyclone rainfall.',                '04', 'append'),
    (r'\section{Introduction}',                             '05', 'heading'),
    ('Tropical cyclones (TCs) are among the most',          '06', 'append'),
    ('Deep learning has transformed precipitation',         '07', 'append'),
    ('Statistical post-processing of NWP output',           '08', 'append'),
    ('Verification is the third difficulty.',               '09', 'append'),
    ('The present study therefore asks',                    '10', 'append'),
    ('The rest of the paper is organised',                  '11', 'append'),
    (r'\section{Methodology}',                              '12', 'heading'),
    ('Kyarr developed from a low-pressure area',            '13', 'append'),
    ('Two simulations of Kyarr were performed',             '14', 'append'),
    ('The DA run assimilates observations',                 '15', 'append'),
    ('The fields used here (Table~',                        '16', 'append'),
    ('Over the full period WRF produces',                   '18', 'append'),
    ('where $r_j$ are the six half-hourly rates',           '19', 'append'),
    ('Each example consists of four consecutive',           '21', 'append'),
    (r'Two heads share the decoder output',                 '22', 'append'),
    ('where the threshold $\\tau$ is chosen',               '26', 'append'),
    ('The 52 examples overlap and are ordered',             '27', 'append'),
    ('Two experiments use the same inputs',                 '28', 'append'),
    ('All modelling decisions are made on four',            '29', 'append'),
    ('In Experiment A the held-out window was evaluated',   '30', 'append'),
    ('Eulerian persistence repeats the last',               '31', 'append'),
    ('Continuous skill is measured by the root-mean-square','32', 'append'),
    ('Categorical skill at a threshold uses hits',          '35', 'append'),
    ('Spatial skill uses the Fractions Skill Score',        '37', 'append'),
    ('Unless stated otherwise $n = 5$ cells',               '39', 'append'),
    (r'\section{Results and discussion}',                   '40', 'heading'),
    ('The simulations diverge from the observed storm',     '41', 'append'),
    ('Agreement between simulated and observed rainfall',   '42', 'append'),
    ('Skill relative to persistence increases',             '43', 'append'),
    ('Ablation identifies rainfall history',                '44', 'append'),
    ('Under the pre-committed rule, cross-validation',      '45', 'append'),
    ('On the held-out window the operational transformer',  '46', 'append'),
    ('The advantage of the networks lies in the structure', '47', 'append'),
    ('The skilful scale shows the same result',             '48', 'append'),
    ('Cross-validation shows that the observational',       '49', 'append'),
    ('The zero-rain forecast is the most instructive',      '50', 'append'),
    ('The networks improve the forecast by concentrating',  '51', 'append'),
    ('Once observed rainfall history is supplied',          '52', 'append'),
    ('The study has limitations.',                          '53', 'append'),
    (r'\section{Conclusion}',                               '54', 'heading'),
    ('Hourly WRF output from the same simulations',         '55', 'append'),
    (r'\textbf{Acknowledgements:}',                         '56', 'append'),
    (r'\textbf{Author contribution:}',                      '57', 'append'),
    (r'\textbf{Data availability:}',                        '58', 'append'),
    (r'\textbf{Code availability:}',                        '59', 'append'),
    (r'\textbf{Conflict of interest}',                      '60', 'append'),
    (r'\textbf{Use of generative AI}',                      '61', 'append'),
]

# equations: the marker goes on the \end{equation} line, so it prints directly under the formula
EQUATIONS = [('eq:increment', '17'), ('eq:imerg', '20'), ('eq:anchor', '23'), ('eq:loss', '24'),
             ('eq:inference', '25'), ('eq:rmse', '33'), ('eq:cc', '34'),
             ('eq:categorical', '36'), ('eq:fss', '38')]

# captions: located through the \label that follows them
CAPTIONS = [('tab:wrf', '63'), ('tab:data', '64'), ('tab:lead', '65'), ('tab:ablation', '66'),
            ('tab:cvA', '67'), ('tab:cvB', '68'), ('tab:heldB', '69'), ('tab:ciB', '70'),
            ('tab:hyper', '71'), ('fig:case', '72'), ('fig:arch', '73'), ('fig:lead', '74'),
            ('fig:track', '75'), ('fig:displacement', '76'), ('fig:maps', '77'), ('fig:late', '78'),
            ('fig:perf', '79'), ('fig:fss', '80'), ('fig:scaling', '81')]


def main():
    src = io.open(TEX, encoding='utf-8').read()
    if r'\newcommand{\expl}' in src:
        print('markers already present - nothing to do'); return 0

    src = src.replace('\\newcommand{\\mmh}{mm/3\\,h}', '\\newcommand{\\mmh}{mm/3\\,h}\n' + PREAMBLE, 1)
    lines = src.split('\n')
    used = set()

    def find(pred, what):
        hits = [i for i, l in enumerate(lines) if pred(l)]
        assert len(hits) == 1, f'{what}: matched {len(hits)} lines, expected exactly 1'
        return hits[0]

    for prefix, tag, mode in BODY:
        i = find(lambda l, p=prefix: l.startswith(p), repr(prefix))
        assert tag not in used, tag; used.add(tag)
        if mode == 'append':
            lines[i] = lines[i] + f'\\expl{{{tag}}}'
        elif mode == 'title':
            assert lines[i].endswith(r'\par}')
            lines[i] = lines[i][:-len(r'\par}')] + f'\\expl{{{tag}}}' + r'\par}'
        elif mode == 'heading':
            assert lines[i].endswith('}')
            lines[i] = lines[i][:-1] + f'\\texorpdfstring{{\\expl{{{tag}}}}}{{}}' + '}'

    for label, tag in EQUATIONS:
        i = find(lambda l, lb=label: l.strip() == f'\\label{{{lb}}}', label)
        j = i + 1
        assert lines[j].strip() == r'\end{equation}', f'{label}: no \\end{{equation}} after the label'
        assert tag not in used, tag; used.add(tag)
        lines[j] = lines[j] + f'\\expl{{{tag}}}'

    for label, tag in CAPTIONS:
        i = find(lambda l, lb=label: l.strip() == f'\\label{{{lb}}}', label)
        j = i - 1
        assert lines[j].startswith(r'\caption{') and lines[j].rstrip().endswith('}'), \
            f'{label}: the line above the label is not a one-line caption'
        assert tag not in used, tag; used.add(tag)
        c = lines[j].rstrip()
        lines[j] = c[:-1] + f'\\expl{{{tag}}}' + '}'

    io.open(TEX, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'inserted {len(used)} markers into {TEX}')
    missing = {f'{n:02d}' for n in range(1, 82)} - used - {'62'}
    print('tags without a marker in the PDF:', sorted(missing) or 'none', '(E62 is the reference list)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
