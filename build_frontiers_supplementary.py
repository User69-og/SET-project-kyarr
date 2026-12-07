"""Build word/Frontiers_supplementary.docx: the supplementary tables and figures cited by
the merged Frontiers manuscript.

Run:  python build_frontiers_supplementary.py
"""
import os
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

import docx
from docx_cleanup import strip_unused_media
from build_frontiers_paper import HERE, table, f3, ci, ERA, STORMS, hard

OUT = os.path.join(HERE, 'word', 'Frontiers_supplementary.docx')
FIGS = os.path.join(HERE, 'word', 'figures_png')
# Frontiers' own Supplementary_Material.docx, from the same template zip as the manuscript
# template. It carries the 'Supplementary Material' title style and, correctly, no line numbers.
TEMPLATE = os.path.join(HERE, 'word', 'Frontiers_Supp_Template.docx')


def new_doc():
    d = docx.Document(TEMPLATE)
    body = d.element.body
    for child in list(body):
        if not child.tag.endswith('}sectPr'):
            body.remove(child)
    return d


def para(d, text='', bold=False, italic=False, size=12, align=None,
         before=0, after=6, style=None):
    p = d.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    if before != 0:
        p.paragraph_format.space_before = Pt(before)
    if after != 6:
        p.paragraph_format.space_after = Pt(after)
    if text:
        r = p.add_run(text)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
        if size != 12:
            r.font.size = Pt(size)
    return p


def head(d, text, level=1):
    return d.add_paragraph(text, style=f'Heading {min(level, 5)}')

SUPP_FIGS = [
 ('fig01_case.png', 15.0, 'Study area.',
  'Shading shows GPM IMERG rainfall accumulated from 0000 UTC 24 October to 0000 UTC '
  '31 October 2019 over the Study 1 analysis domain; the line shows the observed best track of '
  'Super Cyclonic Storm Kyarr.'),
 ('fig05_displacement.png', 16.0, 'Rainfall agreement and displacement.',
  '(A) Spatial correlation between WRF and GPM IMERG 3 h rainfall against simulation hour for '
  'CNTL and DA. (B) Observed rainfall over the held-out window. (C, D) Mean spatial correlation '
  'with the observations as a function of the translation applied to the CNTL and DA rainfall '
  'fields; the marked optimum is the displacement reported in Section 3.1.'),
 ('fig07_maps_late.png', 16.0, 'The final held-out window.',
  'As Figure 4 for 2100 UTC 30 October to 0000 UTC 31 October 2019. The CNTL storm lies at the '
  'western domain edge, the DA field contains a second circulation to the south-east consistent '
  'in location with the concurrent system Maha, and the transformer spreads light rain between '
  'the two circulations.'),
 ('fig08_performance.png', 16.0, 'Performance diagrams for the Study 1 held-out window.',
  '(A) 1 mm threshold and (B) 5 mm threshold. Curved lines show the critical success index and '
  'dashed lines through the origin show frequency bias; whiskers are 95% bootstrap intervals of '
  'the probability of detection and the success ratio. Open markers use CNTL inputs and filled '
  'markers DA inputs.'),
 ('fig10_scaling.png', 16.0, 'Cross-validated error against training-set size.',
  'Study 1, Experiment B cross-validated RMSE against the number of training examples in each '
  'fold for (A) CNTL and (B) DA inputs, with raw and blurred WRF shown for reference. The trend '
  'is still improving at the largest training size.'),
 ('figG2_criterion_intervals.png', 16.0,
  'Study 2 pre-committed criterion, verified against the training label.',
  'Difference between each learned model and blurred and rescaled persistence at a 3 h lead, '
  'with 95% paired-bootstrap intervals, for (A) RMSE and (B) the Fractions Skill Score at '
  '5 mm (3 h)-1. Positive values favour the learned model. Every interval excludes zero.'),
]


def build():
    d = new_doc()
    para(d, 'Supplementary Material', style='Supplementary Material')
    para(d, 'What learned post-processing can and cannot correct: deep learning, data '
            'assimilation and satellite verification of rainfall forecasts for Super Cyclonic '
            'Storm Kyarr (2019)',
         italic=True)
    para(d, 'Nirmit Pujara, Nishant Kumar and Kuvar Satya Singh')

    head(d, 'Supplementary Tables')

    table(d, 'Supplementary Table 1. |Study 1, Experiment A ablation on CNTL at a 3 h lead '
             '(held-out window). RMSE is the mean plus or minus the standard deviation over '
             'three seeds, in mm (3 h)-1; CSI and frequency bias are evaluated at 1 mm.',
          ['Configuration', 'RMSE', 'MAE', 'Corr', 'CSI', 'FB'],
          [['Atmospheric state only', '8.520 +/- 0.53', '1.562', '0.692', '0.418', '1.28'],
           ['+ rainfall history', '6.298 +/- 0.11', '1.178', '0.803', '0.517', '1.06'],
           ['+ two output heads', '6.262 +/- 0.48', '1.139', '0.779', '0.509', '1.00'],
           ['Eulerian persistence', '6.398', '1.256', '0.778', '0.512', '0.97']],
          [5.2, 2.8, 1.8, 1.8, 1.8, 1.6],
          note='Rainfall history is the decisive input; the two-head design mainly corrects the '
               'frequency bias.')

    table(d, 'Supplementary Table 2. |Study 1, Experiment A cross-validation: mean RMSE over '
             'four rolling-origin folds in mm (3 h)-1, with the improvement over Eulerian '
             'persistence and the number of folds won.',
          ['Configuration', 'CNTL', 'vs Eulerian', 'DA', 'vs Eulerian'],
          [['Eulerian persistence', '6.582', '-', '6.043', '-'],
           ['Advected persistence', '5.911', '+0.672 (3/4)', '5.328', '+0.715 (3/4)'],
           ['Single-experiment training', '5.557', '+1.026 (3/4)', '5.254', '+0.789 (3/4)'],
           ['Joint CNTL + DA training', '4.876', '+1.707 (4/4)', '5.230', '+0.813 (3/4)']],
          [5.4, 2.0, 3.0, 2.0, 3.0],
          note='Pooling CNTL and DA examples doubles the training set and gives the largest '
               'single gain of the eleven configurations tested.')

    table(d, 'Supplementary Table 3. |Study 1, Experiment B cross-validation: mean RMSE against '
             'GPM IMERG in mm (3 h)-1 over four folds, and the number of folds in which each '
             'configuration beats advected IMERG persistence (two-member ensembles).',
          ['Model', 'Rain history', 'CNTL inputs', 'Won', 'DA inputs', 'Won', 'Mean'],
          [['Raw WRF', '-', '10.473', '', '8.587', '', '9.530'],
           ['IMERG persistence', '-', '3.106', '', '3.106', '', '3.106'],
           ['IMERG advected', '-', '2.968', '', '2.968', '', '2.968'],
           ['Transformer', 'WRF', '6.490', '0/4', '5.695', '0/4', '6.093'],
           ['Transformer', 'IMERG', '3.130', '2/4', '2.826', '3/4', '2.978'],
           ['Transformer', 'Both', '3.158', '2/4', '2.803', '4/4', '2.981'],
           ['U-Net', 'WRF', '10.710', '0/4', '10.473', '0/4', '10.591'],
           ['U-Net', 'IMERG', '3.074', '2/4', '3.204', '2/4', '3.139'],
           ['U-Net', 'Both', '2.957', '2/4', '2.978', '2/4', '2.968']],
          [3.4, 2.3, 2.3, 1.3, 2.3, 1.3, 1.9],
          note='The pre-committed rule selected IMERG history for the transformer and combined '
               'history for the U-Net. Only the WRF-history rows are available in real time at a '
               '3 h lead.')

    rows = []
    for s in STORMS:
        fold = ERA[f'2|{s}']
        h = hard(fold)
        rows.append([s.replace('-', ' '), f3(fold['zero']['RMSE']),
                     f3(fold['persistence']['RMSE']), f3(fold[h]['RMSE']),
                     f3(fold['transformer']['RMSE']), f3(fold['unet']['RMSE']),
                     ci(fold['transformer']['dRMSE_vs_hard_CI'])])
    table(d, 'Supplementary Table 4. |Study 2, leave-one-storm-out RMSE at a 6 h lead, verified '
             'against ERA5 rainfall, in mm (3 h)-1. The final column is the 95% '
             'paired-bootstrap interval on RMSE(blurred persistence) minus RMSE(transformer); '
             'positive favours the transformer. Companion to Table 8 of the main text.',
          ['Held-out storm', 'Zero', 'Persist.', 'Blurred', 'Transf.', 'U-Net',
           'Delta RMSE 95% CI'],
          rows, [2.9, 1.7, 1.8, 1.8, 1.8, 1.7, 3.7])

    d.add_page_break()
    head(d, 'Supplementary Figures')
    for n, (png, width, title, cap) in enumerate(SUPP_FIGS, start=1):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(os.path.join(FIGS, png), width=Cm(width))
        c = d.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        c.paragraph_format.space_after = Pt(16)
        r = c.add_run(f'Supplementary Figure {n}. ')
        r.bold = True
        r = c.add_run(title + ' ')
        r.bold = True
        c.add_run(cap)

    d.save(OUT)
    strip_unused_media(OUT)
    print('wrote', OUT)


if __name__ == '__main__':
    build()
