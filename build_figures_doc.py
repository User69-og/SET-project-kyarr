"""Build the figures-only document: how the prediction improved.

Figures come from make_generalisation_figures.py; run that first.
Run:  python build_figures_doc.py
"""
import os, json
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, 'figures_generalisation')
OUT = os.path.join(HERE, 'word', 'Figures_prediction_improvement.docx')
RESULTS = os.path.join(HERE, 'kaggle_out', 'ckpt', 'results.json')
STORMS = ['Gonu-2007', 'Mekunu-2018', 'Luban-2018', 'Kyarr-2019']

with open(RESULTS, encoding='utf-8') as fh:
    RES = json.load(fh)


def hard_key(fold):
    return [k for k in fold if k.startswith('blurred')][0]


def new_doc():
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    for m in ('top_margin', 'bottom_margin', 'left_margin', 'right_margin'):
        setattr(s, m, Cm(2.0))
    n = d.styles['Normal']
    n.font.name, n.font.size = 'Times New Roman', Pt(11)
    n.paragraph_format.space_after = Pt(6)
    n.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return d


def para(d, text='', bold=False, italic=False, size=11, align=None,
         space_before=0, space_after=6, colour=None):
    p = d.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        r.font.size = Pt(size)
        if colour:
            r.font.color.rgb = colour
    return p


def heading(d, text):
    para(d, text, bold=True, size=13, align=WD_ALIGN_PARAGRAPH.LEFT,
         space_before=12, space_after=6)


def figure(d, png, number, title, caption, width=17.0):
    para(d, '', space_after=2)
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(os.path.join(FIGS, png), width=Cm(width))
    c = d.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    c.paragraph_format.space_after = Pt(12)
    r = c.add_run(f'Fig. {number}  ')
    r.bold = True
    r.font.size = Pt(10)
    r = c.add_run(title + ' ')
    r.bold = True
    r.font.size = Pt(10)
    r = c.add_run(caption)
    r.font.size = Pt(10)


def table(d, headers, rows, widths):
    t = d.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for j, (h, w) in enumerate(zip(headers, widths)):
        c = t.rows[0].cells[j]
        c.width = Cm(w)
        c.text = ''
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        r.bold = True
        r.font.name, r.font.size = 'Times New Roman', Pt(10)
    for row in rows:
        cells = t.add_row().cells
        for j, (v, w) in enumerate(zip(row, widths)):
            cells[j].width = Cm(w)
            cells[j].text = ''
            p = cells[j].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(v))
            r.bold = (j == 0)
            r.font.name, r.font.size = 'Times New Roman', Pt(10)
    return t


def build():
    d = new_doc()

    para(d, 'How the Prediction Improved', bold=True, size=16,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(d, 'Figures from the leave-one-storm-out generalisation study, four Arabian Sea cyclones',
         italic=True, size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

    # ---------------------------------------------------------------- Fig 1
    best = min(((s, RES[f'1|{s}']['transformer']['RMSE'] / RES[f'1|{s}'][hard_key(RES[f'1|{s}'])]['RMSE'])
                for s in STORMS), key=lambda t: t[1])

    figure(d, 'figG3_kyarr_case.png', 1,
           'What the improvement looks like.',
           'Kyarr 2019 was held out entirely — the model never saw this storm during training. '
           '(a) is the ERA5 rainfall that actually occurred. (b) persistence carries the previous '
           'field forward, placing the core too far east. (c) blurring and rescaling that field '
           'lowers the error but smears the core into a broad patch, losing the structure. '
           '(d) the transformer keeps a compact, correctly placed core. This is the distinction '
           'the Fractions Skill Score in Fig. 3 is designed to measure, and it is why a lower '
           'RMSE alone would not have been convincing.')

    # ---------------------------------------------------------------- Fig 2
    d.add_page_break()
    figure(d, 'figG5_kyarr_sequence.png', 2,
           'The same behaviour through time, not one lucky frame.',
           'Eight consecutive windows through Kyarr\'s super-cyclonic phase at 6 h spacing, '
           'starting 0000 UTC 27 October. No window was chosen on how it looks — they simply '
           'follow one another. The transformer has the lowest RMSE in all eight, and the visual '
           'pattern is consistent: persistence lags the core, blurring spreads it out, the model '
           'keeps it tight. Numbers are RMSE for that panel against (a).',
           width=15.5)

    # ---------------------------------------------------------------- Fig 3
    d.add_page_break()
    figure(d, 'figG4_all_storms_cases.png', 3,
           'The same behaviour on all four storms.',
           'One case per held-out storm, selected by an identical rule for each: the wettest '
           'window in the middle 60% of that storm\'s record, which drops the pre-genesis and '
           'post-dissipation ends. Each row is a storm the model never saw. Note Luban, where the '
           'transformer\'s RMSE for this single window (1.21) is marginally worse than persistence '
           '(1.18) — single-window scores are noisy, which is exactly why the verdict rests on '
           'the aggregate figures that follow rather than on any one case.')

    # ---------------------------------------------------------------- Fig 4
    figure(d, 'figG1_rmse_by_storm.png', 4,
           'Error on every unseen storm.',
           'Each group is one storm held out of training entirely. Lower is better. Both learned '
           'models sit below all three reference forecasts in every group at a 3 h lead. The zero '
           'forecast is included because it is a surprisingly strong competitor on a field that is '
           'mostly dry, and blurred persistence is the strongest reference — it is the one the '
           'success criterion was written against. At 6 h the margin narrows, which is expected '
           'and is reported rather than omitted.')

    # ---------------------------------------------------------------- Fig 5
    figure(d, 'figG2_criterion_intervals.png', 5,
           'The result is statistically separated from the baseline.',
           'Difference between each learned model and blurred persistence, with 95% paired-'
           'bootstrap intervals. Positive means the model is better. Every interval lies entirely '
           'to the right of zero, on both measures, for both architectures, on all four unseen '
           'storms. The success criterion was written into the code before any of this data '
           'existed, and asked only for three of four folds on one of the two measures.')

    # ---------------------------------------------------------------- comparison
    d.add_page_break()
    heading(d, 'What changed since the previous run')

    para(d, 'A caution first, because it is the thing most likely to be misread. The RMSE values '
            'in this study are not comparable with the RMSE values in the Kyarr-only work. The '
            'earlier numbers are errors against GPM IMERG observations over one storm; these are '
            'errors against ERA5 rainfall over four. Different truth field, different storms, '
            'different domain. Placing the two sets of numbers side by side would suggest an '
            'improvement of roughly a factor of three, and that number would be meaningless.',
         space_after=8)
    para(d, 'What genuinely improved is the strength of the evidence, and that can be compared.',
         space_after=8)

    table(d,
          ['', 'Previous run (Kyarr only)', 'This run (four storms)'],
          [['Storms', '1 — Kyarr 2019', '4 — Gonu, Mekunu, Luban, Kyarr'],
           ['Training examples', '52', '276 sequence windows'],
           ['Predictors', 'WRF CNTL / DA fields', 'ERA5 reanalysis, 76 channels'],
           ['Target', 'GPM IMERG / WRF rainfall', 'ERA5 total precipitation'],
           ['What was held out', 'A time window inside the same storm',
            'An entire storm, never seen in training'],
           ['Beat the reference', '2 of 4 CV folds (CNTL input),\n3 of 4 (DA input)',
            '4 of 4 unseen storms, both architectures'],
           ['Reference it beat', 'Advected persistence',
            'Blurred + rescaled persistence (stronger)'],
           ['Criterion set in advance', 'Selection rules pre-committed',
            'Full success criterion pre-committed']],
          [4.2, 6.2, 6.6])

    para(d, '', space_after=8)
    para(d, 'The substantive change is in the last four rows. Previously the model was tested on '
            'unseen time inside a storm it had already learned, and it beat a weaker reference in '
            'some folds but not all. Now it is tested on a storm it has never encountered, against '
            'a stronger reference, and it wins everywhere — with the pass mark fixed in advance.',
         space_after=8)

    heading(d, 'The limitation that travels with these figures')
    para(d, 'ERA5 is reanalysis: it has already assimilated observations. These figures therefore '
            'show that rainfall structure transfers across Arabian Sea cyclones. They do not show '
            'forecast skill, and should not be presented as if they did. Closing that gap needs '
            'WRF runs for the other three storms.',
         space_after=6)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    d.save(OUT)
    print('wrote', OUT)


if __name__ == '__main__':
    build()
