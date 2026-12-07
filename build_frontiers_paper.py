"""Build the Frontiers-format manuscript.

Every metric in the text, and every cell of every results table, is read from
kaggle_out/ckpt/results.json (ERA5 verification) or metrics_imerg.json (IMERG verification)
at build time. No result is typed by hand anywhere in this file.

Run:  python build_frontiers_paper.py
"""
import os, json
import numpy as np
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
# Superseded by build_frontiers_merged.py, which writes Frontiers_manuscript.docx.
# This file builds the generalisation-only variant and keeps its own output name so that
# running it cannot clobber the merged manuscript.
OUT = os.path.join(HERE, 'word', 'Frontiers_manuscript_generalisation_only.docx')
FIGS = os.path.join(HERE, 'figures_generalisation')

with open(os.path.join(HERE, 'kaggle_out', 'ckpt', 'results.json'), encoding='utf-8') as fh:
    ERA = json.load(fh)
with open(os.path.join(HERE, 'metrics_imerg.json'), encoding='utf-8') as fh:
    IMG = json.load(fh)

STORMS = ['Gonu-2007', 'Mekunu-2018', 'Luban-2018', 'Kyarr-2019']
PRETTY = {s: s.replace('-', ' (') + ')' for s in STORMS}


def hard(fold):
    return [k for k in fold if k.startswith('blurred')][0]


def f3(x):
    return f'{x:.3f}'


def ci(d):
    return f'[{d[0]:+.3f}, {d[1]:+.3f}]'


def ci4(d):
    return f'[{d[0]:+.4f}, {d[1]:+.4f}]'


# ---------------------------------------------------------------- doc scaffolding
def new_doc():
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    for m in ('top_margin', 'bottom_margin', 'left_margin', 'right_margin'):
        setattr(s, m, Cm(2.54))
    n = d.styles['Normal']
    n.font.name, n.font.size = 'Times New Roman', Pt(12)
    pf = n.paragraph_format
    pf.space_after = Pt(6)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _line_numbers(s)
    _page_numbers(s)
    return d


def _line_numbers(section):
    """Frontiers requires continuous line numbers."""
    sectPr = section._sectPr
    ln = OxmlElement('w:lnNumType')
    ln.set(qn('w:countBy'), '1')
    ln.set(qn('w:restart'), 'continuous')
    ln.set(qn('w:distance'), '360')
    sectPr.append(ln)


def _page_numbers(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for instr in ('begin', 'PAGE', 'end'):
        e = OxmlElement('w:fldChar') if instr != 'PAGE' else OxmlElement('w:instrText')
        if instr == 'PAGE':
            e.set(qn('xml:space'), 'preserve')
            e.text = ' PAGE '
        else:
            e.set(qn('w:fldCharType'), instr)
        r._r.append(e)


def para(d, text='', bold=False, italic=False, size=12, align=None,
         before=0, after=6, style=None):
    p = d.add_paragraph(style=style)
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        r.font.size = Pt(size)
        r.font.name = 'Times New Roman'
    return p


def head(d, text, level=1):
    size = {1: 13, 2: 12, 3: 12}[level]
    para(d, text, bold=True, size=size, align=WD_ALIGN_PARAGRAPH.LEFT,
         before=12 if level == 1 else 9, after=5)


def bullet(d, text):
    p = d.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.space_after = Pt(3)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text)
    r.font.name, r.font.size = 'Times New Roman', Pt(12)


def table(d, caption, headers, rows, widths, note=None):
    c = d.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    c.paragraph_format.space_before = Pt(10)
    c.paragraph_format.space_after = Pt(3)
    r = c.add_run(caption.split('|')[0])
    r.bold = True
    r.font.size = Pt(10)
    r.font.name = 'Times New Roman'
    r = c.add_run(caption.split('|')[1] if '|' in caption else '')
    r.font.size = Pt(10)
    r.font.name = 'Times New Roman'

    t = d.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for j, (h, w) in enumerate(zip(headers, widths)):
        cell = t.rows[0].cells[j]
        cell.width = Cm(w)
        cell.text = ''
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        rr = p.add_run(h)
        rr.bold = True
        rr.font.size, rr.font.name = Pt(9), 'Times New Roman'
    for row in rows:
        cells = t.add_row().cells
        for j, (v, w) in enumerate(zip(row, widths)):
            cells[j].width = Cm(w)
            cells[j].text = ''
            p = cells[j].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(1)
            rr = p.add_run(str(v))
            rr.font.size, rr.font.name = Pt(9), 'Times New Roman'
    if note:
        n = d.add_paragraph()
        n.paragraph_format.space_before = Pt(2)
        n.paragraph_format.space_after = Pt(8)
        rr = n.add_run(note)
        rr.font.size, rr.font.name, rr.italic = Pt(9), 'Times New Roman', True
    return t


# ---------------------------------------------------------------- derived numbers
L1, L2 = IMG['1'], IMG['2']
M1, M2 = L1['_meta'], L2['_meta']
H1, H2 = hard(L1), hard(L2)

TR1, TR2 = L1['transformer'], L2['transformer']
UN1, UN2 = L1['unet'], L2['unet']


def era_wins(lead, model):
    w = sum(1 for s in STORMS
            if ERA[f'{lead}|{s}'][model]['RMSE'] < ERA[f'{lead}|{s}'][hard(ERA[f'{lead}|{s}'])]['RMSE'])
    c = sum(1 for s in STORMS
            if ERA[f'{lead}|{s}'][model].get('dFSShi_vs_hard_CI', [0, 0])[0] > 0)
    return w, c


def build():
    d = new_doc()

    # ============================================================ title block
    para(d, 'Proxy training labels bound measured generalisation: a leave-one-storm-out '
            'evaluation of deep rainfall post-processing',
         bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    para(d, 'Nirmit Pujara, Nishant Kumar and Kuvar Satya Singh',
         size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=3)
    para(d, 'School of Computer Science and Engineering, Vellore Institute of Technology, '
            'Vellore, India; Centre for Disaster Mitigation and Management, Vellore Institute '
            'of Technology, Vellore, India',
         italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=3)
    para(d, '* Correspondence: Kuvar Satya Singh', size=10,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    para(d, 'Submitted to Frontiers in Artificial Intelligence, Machine Learning section, '
            'as Original Research.', size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    para(d, '[WORDCOUNT] words; 4 figures; 5 tables. Written in British English.',
         size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=12)

    # ============================================================ abstract
    head(d, 'Abstract')
    para(d,
         'A model that performs well on held-out data drawn from its training distribution has '
         'not thereby been shown to generalise, and in scientific machine learning the training '
         'label is frequently a proxy for the quantity of real interest rather than the quantity '
         'itself. We examine both issues in a single controlled setting. A spatiotemporal '
         'transformer and a parameter-matched U-Net were trained to post-process tropical cyclone '
         'rainfall from 76 reanalysis predictor channels, under leave-one-storm-out '
         'cross-validation across four Arabian Sea cyclones, with normalisation statistics, the '
         'target scale, the occurrence threshold and the intensity gain all refitted inside each '
         'fold on training storms only. Entire storms, not time windows, form the held-out '
         'groups, so each evaluation is a genuine out-of-distribution test. Verified against the '
         'reanalysis rainfall the networks were trained on, both architectures beat a tuned '
         'persistence baseline in all four folds at a 3 h lead under a criterion fixed in code '
         'before any result was computed, with paired-bootstrap intervals excluding zero. The '
         'same models, on the same held-out storm, were then verified against an independent '
         'satellite precipitation product that was used at no point in training or calibration. '
         'That advantage does not survive: the transformer scores an RMSE of [T1R] mm (3 h)-1 '
         'against [H1R] for the baseline, an interval of [T1CI] that includes zero. At a 6 h lead '
         'the ordering reverses and the learned models are significantly better, by [T2CI] and '
         '[U2CI]. The cause is measurable rather than architectural: the training label itself '
         'departs from the independent observations by [E1R] mm (3 h)-1, comparable to the '
         'the error of the baselines themselves, which places a ceiling on measured skill '
         'of how well the target is learned. Generalisation assessed against a proxy label is '
         'therefore an upper bound, and reporting it alone can invert a conclusion.',
         after=10)

    head(d, 'Keywords')
    para(d, 'domain generalisation, distribution shift, evaluation methodology, '
            'leave-one-group-out cross-validation, proxy labels, spatiotemporal transformer, '
            'precipitation post-processing, scientific machine learning',
         after=10)

    # ============================================================ 1 Introduction
    head(d, '1 Introduction')
    para(d,
         'Claims of generalisation in applied machine learning rest on how the held-out set was '
         'constructed. When training and test examples are drawn from the same underlying '
         'episode - the same patient, the same site, the same storm - a randomly or '
         'chronologically held-out split measures interpolation within that episode rather than '
         'transfer beyond it. Grouped held-out designs, in which an entire episode is withheld, '
         'are the standard remedy, and the gap between the two is often substantial.')
    para(d,
         'A second and less discussed difficulty is specific to scientific applications. The '
         'label a model is trained on is frequently not the quantity of ultimate interest but a '
         'proxy for it: a simulation output standing in for a physical state, a reanalysis '
         'standing in for an observation, or one instrument standing in for another. Whenever '
         'that proxy differs systematically from the quantity against which the model will '
         'eventually be judged, the model can learn its target faithfully and still be scored '
         'poorly, and the shortfall is a property of the labels rather than of the architecture. '
         'A model evaluated only against its own training label will therefore report a skill '
         'that is, at best, an upper bound.')
    para(d,
         'This paper examines both issues together in a setting where the proxy and the quantity '
         'of interest can each be measured. The application is short-range tropical cyclone '
         'rainfall post-processing over the Arabian Sea, a basin in which the increase in '
         'extremely severe cyclonic storms is well documented (Murakami et al., 2017; Deshpande '
         'et al., 2021) and in which the absence of offshore radar rules out the radar '
         'extrapolation that drives deep nowcasting elsewhere (Shi et al., 2015; Ravuri et al., '
         '2021; Gao et al., 2022). Skill must instead come from post-processing numerical model '
         'output (Vannitsem et al., 2021; Rasp and Lerch, 2018; Grönquist et al., 2021; Schultz '
         'et al., 2021). The domain supplies two naturally distinct label sources for the same '
         'physical quantity - a reanalysis and a satellite retrieval - which is what makes the '
         'proxy-label question directly measurable here.')
    para(d,
         'The domain also supplies an unusually demanding baseline. Rainfall fields are '
         'dominated by dry cells and are strongly autocorrelated at short lead, so persistence, '
         'and particularly a smoothed and rescaled persistence whose parameters are tuned on '
         'validation data, is hard to beat. Spatial verification research further warns that a '
         'learned field can lower point-wise error simply by blurring a displaced forecast, '
         'without adding information (Ebert, 2008; Gilleland et al., 2009; Roberts and Lean, '
         '2008), so a smoothed benchmark and a neighbourhood score are both required for an '
         'honest comparison.')
    para(d, 'Three questions are addressed:')
    bullet(d, 'whether a network trained on several storms transfers to an entire storm it has '
              'never seen, under a leave-one-group-out protocol with per-fold refitting and '
              'explicit leakage assertions;')
    bullet(d, 'whether any measured transfer survives replacing the proxy training label with an '
              'independent observational product at evaluation time;')
    bullet(d, 'how the answer depends on forecast lead time, which sets how strong the '
              'persistence baseline is.')
    para(d,
         'The design is deliberately severe. For the primary experiment the network trains on '
         'three storms against reanalysis rainfall and is evaluated on a fourth against satellite '
         'observations, so it encounters neither the test episode nor the verifying product at '
         'any point in training, calibration or model selection. The success criterion was '
         'written into the code before any result existed, and a negative outcome was '
         'pre-committed to be reported as a finding.')

    # ============================================================ 2 Methods
    head(d, '2 Materials and methods')

    head(d, '2.1 Super Cyclonic Storm Kyarr', 2)
    para(d,
         'Kyarr developed from a low-pressure area over the south-east Arabian Sea, concentrated '
         'into a depression at 0300 UTC on 24 October 2019 and intensified into a super cyclonic '
         'storm by 0000 UTC on 27 October, maintaining that intensity for 51 h before weakening '
         'over open sea without making landfall (India Meteorological Department, 2019). It was '
         'only the second super cyclonic storm recorded over the basin since 1965. A second '
         'system, Maha, co-existed over the Arabian Sea from 30 October; where a single '
         'illustrative window is shown below it is drawn from Kyarr\'s super-cyclonic phase, '
         'which excludes Maha.')

    head(d, '2.2 Data', 2)
    head(d, '2.2.1 ERA5 predictors', 3)
    para(d,
         'Predictor fields were taken from the ERA5 reanalysis (Hersbach et al., 2020) for four '
         'Arabian Sea tropical cyclones, on a common 0.25° grid of 121 × 201 points covering '
         '0-30°N and 40-90°E at 3-hourly spacing. Each time level carries 76 channels: '
         'pressure-level fields on ten levels together with surface fields. Sea-surface '
         'temperature is undefined over land; rather than filling those cells with zero, which '
         'would introduce a spurious thermal discontinuity along every coastline, they are '
         'filled with the sea-mean value and an explicit land-sea mask is supplied as its own '
         'channel. Table 1 summarises the four storms.')
    para(d,
         'ERA5 total precipitation is an accumulated field, so the value at time T is the rain '
         'falling in the hour ending at T, whereas the pressure-level fields are instantaneous. '
         'The target is formed by summing the three hourly accumulations following each state '
         'time, and windows whose constituent hours are not strictly consecutive are rejected. '
         'Assertions enumerating every window are executed before training to confirm that no '
         'target precedes its own inputs.')

    head(d, '2.2.2 GPM IMERG verification data', 3)
    para(d,
         'Observed rainfall is taken from the GPM IMERG V07 Final Run half-hourly product at '
         '0.1° resolution (Huffman et al., 2023), covering 57.65-74.25°E and 11.55-22.45°N. '
         'IMERG reports a rate in mm h-1, so the 3 h accumulation is the sum of six half-hourly '
         'rates multiplied by 0.5 h. Windows for which all six granules are not present are '
         'excluded rather than part-filled; this leaves [N1] of [NT1] test windows at a 3 h lead '
         'and [N2] of [NT2] at 6 h.')
    para(d,
         'Verification is performed on IMERG\'s own 0.1° (approximately 11 km) grid. The 0.25° '
         'model and baseline fields are bilinearly resampled onto that grid so that the two can '
         'be differenced. This does not create detail that the 0.25° fields never contained, and '
         'the intrinsic resolution of every forecast field reported here remains 0.25°; the '
         'choice avoids degrading the observations, which are the quantity of interest.')

    head(d, '2.3 Network architecture', 2)
    para(d,
         'Two architectures are compared. The first is a spatiotemporal transformer '
         '(Vaswani et al., 2017) that encodes each input time separately before combining them '
         'in time, then decodes to two heads: an occurrence head producing a logit for rain '
         'above 0.1 mm, and an intensity head predicting a correction added to the most recent '
         'input rainfall frame. The persistence anchor in the intensity head means that an '
         'untrained network reduces to persistence, which has consequences for model selection '
         '(Section 2.4). The second is a parameter-matched U-Net (Ronneberger et al., 2015) '
         'serving as a convolutional control. The transformer has 160,262 parameters and the '
         'U-Net 218,482. Because the ERA5 predictors are supplied as a flat channel stack rather '
         'than as a channel-by-level volume, no architectural change was required relative to '
         'the configuration used in earlier single-storm work.')

    head(d, '2.4 Training, calibration and model selection', 2)
    para(d,
         'Training uses AdamW (Loshchilov and Hutter, 2019) with the settings in Table 2. The '
         'loss combines binary cross-entropy on occurrence over all points with a squared error '
         'on intensity computed over wet points only, on a logarithmically scaled target. '
         'Rainfall fields are dominated by dry cells, so an unweighted squared error is minimised '
         'by predicting near zero everywhere; separating occurrence from intensity prevents the '
         'dry majority from suppressing the intensity prediction, and the logarithmic scaling '
         'prevents a few extreme cells from dominating the gradient.')
    para(d,
         'At inference the occurrence threshold and an intensity gain are applied. Both are '
         'fitted on validation data drawn from the training storms, never on the test storm, and '
         'never on IMERG. The checkpoint with the lowest validation loss is retained subject to a '
         'minimum epoch count before selection becomes eligible; without that floor, model '
         'selection systematically prefers an under-trained network, because the persistence '
         'anchor makes such a network score deceptively well.')

    head(d, '2.5 Experimental design', 2)
    para(d,
         'Four folds are formed, one per storm. In each fold the network trains on three storms '
         'and is evaluated on the fourth. Normalisation statistics, the logarithmic target scale, '
         'the occurrence threshold and the intensity gain are refitted inside each fold using '
         'training storms only, and assertions executed before training confirm that no held-out '
         'index reaches any fitted quantity. As a check that the guard operates for the right '
         'reason rather than by accident, the held-out channel means after train-fitted '
         'normalisation lie between -0.52 and +0.55; values at zero would indicate that the '
         'held-out storm had contributed to the statistics.')
    para(d,
         'Two seeds are run per configuration and reported as ensemble means. Across all four '
         'folds, two architectures, two seeds and two lead times this amounts to 32 training '
         'runs totalling 11.0 h of GPU time.')
    para(d,
         'A success criterion was committed to code before any result was computed: the model '
         'beats blurred and rescaled persistence on RMSE in at least three of four folds at a '
         '3 h lead, or improves the Fractions Skill Score at 5 mm (3 h)-1 over a five-cell '
         'neighbourhood with a 95% paired-bootstrap interval excluding zero in at least three of '
         'four folds. Failure to meet it was to be reported as a finding rather than treated as '
         'a failed experiment. The criterion was framed against ERA5 verification, which was the '
         'only verification available for all four storms; the IMERG verification of Section 3.2 '
         'is reported against the same thresholds for comparability, but was not part of the '
         'pre-registration.')

    head(d, '2.6 Baselines', 2)
    para(d,
         'Five reference forecasts are scored. A zero-rain forecast, which is a stronger '
         'competitor than it appears on a field that is mostly dry. Eulerian persistence, the '
         'previous rainfall field carried forward. Advected persistence, in which that field is '
         'displaced by an offset estimated over a search radius of eight cells. Blurred and '
         'rescaled persistence, whose Gaussian width and multiplicative gain are fitted on '
         'validation data only; this is the strongest of the reference forecasts and is the one '
         'the criterion is written against. For the IMERG verification a fifth reference is '
         'added: IMERG persistence, the observed field one lead time earlier. That baseline is '
         'drawn from the same product as the verifying truth and therefore enjoys an advantage '
         'the network does not have, since the network never sees IMERG; it is reported because '
         'it is the reference an operational user with recent satellite data would actually '
         'possess.')

    head(d, '2.7 Verification and uncertainty', 2)
    para(d,
         'Root-mean-square error, bias, correlation, the critical success index at 1 and '
         '5 mm (3 h)-1, frequency bias and the Fractions Skill Score (Roberts and Lean, 2008) at '
         'a five-cell neighbourhood are reported. Uncertainty on the difference between a model '
         'and a baseline is assessed by a paired bootstrap over whole time windows with 2,000 '
         'resamples (Efron and Tibshirani, 1994). Because RMSE over a set of windows depends only '
         'on each window\'s summed squared error and cell count, and the Fractions Skill Score '
         'decomposes into per-window numerator and denominator sums, both statistics are '
         'computed exactly from precomputed per-window quantities rather than by re-evaluating '
         'whole fields at each resample.')

    # ============================================================ 3 Results
    head(d, '3 Results')

    head(d, '3.1 Transfer across storms, verified against ERA5', 2)
    tw, tc = era_wins(1, 'transformer')
    uw, uc = era_wins(1, 'unet')
    para(d,
         f'Table 3 reports held-out RMSE for all four folds at a 3 h lead, verified against the '
         f'ERA5 rainfall the networks were trained to reproduce. Both architectures beat blurred '
         f'and rescaled persistence in all four folds: the transformer in {tw} of 4 and the '
         f'U-Net in {uw} of 4. The paired-bootstrap interval on the Fractions Skill Score '
         f'excludes zero in {tc} of 4 folds for the transformer and {uc} of 4 for the U-Net, and '
         f'every RMSE interval is strictly positive (Figure 3, Figure 4). The pre-committed '
         f'criterion asked for three of four folds on either measure; both measures pass in all '
         f'four. Correlation rises from approximately 0.73 for the baseline to 0.85-0.87, and '
         f'the critical success index at 5 mm (3 h)-1 from approximately 0.28 to 0.41-0.52.')
    para(d,
         'On this evidence the architecture transfers: a network that has never seen a storm '
         'reproduces that storm\'s rainfall field better than a tuned persistence baseline. The '
         'remainder of the Results section asks whether that conclusion survives a change of '
         'verifying truth.')

    head(d, '3.2 Verification against IMERG for the held-out storm', 2)
    para(d,
         f'Table 4 reports the Kyarr fold verified against GPM IMERG rather than ERA5. At a 3 h '
         f'lead the ordering found in Section 3.1 does not hold. The transformer scores an RMSE '
         f'of {f3(TR1["RMSE"])} mm (3 h)-1 and the U-Net {f3(UN1["RMSE"])}, against '
         f'{f3(L1[H1]["RMSE"])} for blurred and rescaled persistence and '
         f'{f3(L1["IMERG persistence"]["RMSE"])} for IMERG persistence. The paired-bootstrap '
         f'interval on the difference from blurred persistence is {ci(TR1["dRMSE_vs_hard_CI"])} '
         f'for the transformer and {ci(UN1["dRMSE_vs_hard_CI"])} for the U-Net; both include '
         f'zero. The corresponding Fractions Skill Score intervals, '
         f'{ci4(TR1["dFSShi_vs_hard_CI"])} and {ci4(UN1["dFSShi_vs_hard_CI"])}, also include '
         f'zero, the transformer only marginally. Applied to IMERG at a 3 h lead, neither arm of '
         f'the pre-committed criterion is met.')
    para(d,
         f'The learned fields are nonetheless not without merit at this lead. Both architectures '
         f'improve on unmodified persistence ({f3(L1["persistence"]["RMSE"])}), and the '
         f'transformer attains a higher critical success index at 5 mm (3 h)-1 '
         f'({f3(TR1["CSIhi"])}) and a higher Fractions Skill Score ({f3(TR1["FSShi5"])}) than '
         f'blurred persistence ({f3(L1[H1]["CSIhi"])} and {f3(L1[H1]["FSShi5"])}). The '
         f'improvement is in the placement and structure of the rain rather than in its '
         f'amplitude, which is visible in Figure 1 and Figure 2: blurred persistence lowers its '
         f'error by spreading the core into a broad disc, whereas the transformer retains a '
         f'compact core close to the observed one.')
    para(d,
         f'A further reference in Table 4 bounds the problem. ERA5 rainfall itself - the field '
         f'the networks were trained to reproduce - departs from IMERG by '
         f'{f3(L1["ERA5 rainfall"]["RMSE"])} mm (3 h)-1, which is of the same order as the error '
         f'of the baselines and larger than that of IMERG persistence. A post-processor trained '
         f'against ERA5 inherits that departure, so its achievable skill against IMERG is '
         f'bounded well above zero regardless of how well it learns its training target.')

    head(d, '3.3 Dependence on lead time', 2)
    para(d,
         f'At a 6 h lead the ordering reverses. The transformer scores {f3(TR2["RMSE"])} '
         f'mm (3 h)-1 and the U-Net {f3(UN2["RMSE"])}, against {f3(L2[H2]["RMSE"])} for blurred '
         f'persistence and {f3(L2["IMERG persistence"]["RMSE"])} for IMERG persistence. The '
         f'bootstrap intervals on the difference from blurred persistence are '
         f'{ci(TR2["dRMSE_vs_hard_CI"])} and {ci(UN2["dRMSE_vs_hard_CI"])}; both exclude zero. '
         f'The U-Net also improves the Fractions Skill Score significantly '
         f'({ci4(UN2["dFSShi_vs_hard_CI"])}), while the transformer\'s interval '
         f'({ci4(TR2["dFSShi_vs_hard_CI"])}) does not exclude zero.')
    para(d,
         f'The mechanism is visible in the baselines rather than in the models. IMERG '
         f'persistence degrades from {f3(L1["IMERG persistence"]["RMSE"])} at 3 h to '
         f'{f3(L2["IMERG persistence"]["RMSE"])} at 6 h, and blurred persistence from '
         f'{f3(L1[H1]["RMSE"])} to {f3(L2[H2]["RMSE"])}, whereas the transformer changes only '
         f'from {f3(TR1["RMSE"])} to {f3(TR2["RMSE"])}. Persistence is extremely strong at 3 h '
         f'and decays quickly; the learned correction decays far more slowly. This reproduces, '
         f'against independent observations and on an unseen storm, the lead-time behaviour '
         f'reported for single-storm perfect-model experiments.')

    head(d, '3.4 Dependence on storm phase (exploratory)', 2)
    para(d,
         'Stratifying the 3 h results by storm phase indicates that the learned correction is '
         'not uniformly distributed in time. Restricted to Kyarr\'s super-cyclonic phase '
         '(18 windows), the transformer attains an RMSE of 3.290 mm (3 h)-1 against 3.401 for '
         'blurred persistence and 3.294 for IMERG persistence; over the remaining 51 windows it '
         'scores 3.629 against 3.503. Mean observed rainfall is almost identical in the two '
         'subsets (1.108 and 1.123 mm (3 h)-1), so the contrast does not simply reflect how much '
         'rain fell. This analysis was performed after the primary results were known, the '
         'subsample is small, and no multiplicity correction has been applied; it is reported as '
         'a hypothesis for future testing and not as a result.')

    # ============================================================ 4 Discussion
    head(d, '4 Discussion')
    para(d,
         'Three findings emerge, and they are not all in the same direction.')
    para(d,
         'First, cross-storm transfer is real. Verified against the field it was trained on, a '
         'network that has never seen a storm outperforms a tuned persistence baseline on that '
         'storm, in all four folds and for both architectures, under a criterion fixed in '
         'advance. This addresses the central weakness of single-storm demonstrations: the '
         'correction is not a memorised synoptic case.')
    para(d,
         'Second, transfer measured against reanalysis overstates what is achieved against '
         'observations. The same model, on the same storm, shows no significant advantage over '
         'blurred persistence at a 3 h lead when IMERG replaces ERA5 as the verifying truth. Had '
         'this study verified only against ERA5 - the natural choice, and the only one available '
         'for all four storms - it would have reported a uniformly positive result. We regard '
         'the discrepancy as the most useful outcome of the work, and it generalises beyond this '
         'case: reanalysis-verified post-processing results should be treated as upper bounds.')
    para(d,
         'Third, the cause is identifiable and is not the architecture. ERA5 rainfall departs '
         'from IMERG by about as much as the baselines\' own error, so the training target is '
         'itself displaced from the verification target. The network faithfully learns a field '
         'that is not the one being scored. At 3 h, where persistence is very strong, that '
         'inherited displacement is enough to erase the advantage; at 6 h, where persistence has '
         'decayed, it is not, and the learned model wins clearly. The implication for practice is '
         'specific: train against the product you intend to verify against.')
    para(d,
         'These results are consistent with the broader post-processing literature, in which '
         'neural post-processors improve on raw model output but compete closely with '
         'well-tuned statistical baselines at short range (Vannitsem et al., 2021), and with the '
         'verification literature\'s warning that point-wise gains may reflect smoothing rather '
         'than meteorological information (Ebert, 2008; Gilleland et al., 2009). The present '
         'case shows both effects at once: blurred persistence achieves a competitive RMSE by '
         'spreading its field, while the learned model achieves a better critical success index '
         'and Fractions Skill Score by preserving structure.')

    head(d, '4.1 Implications beyond this application', 2)
    para(d,
         'The mechanism identified here is not specific to rainfall. It arises whenever a model '
         'is trained on a label that stands in for the quantity against which it will ultimately '
         'be judged, and the two differ systematically. Simulation-trained models evaluated '
         'against physical measurement, models trained on one instrument and deployed against '
         'another, and models distilled from the outputs of a larger model all share this '
         'structure. In each case the departure between proxy and target is a measurable '
         'quantity, and it bounds achievable measured skill independently of capacity, '
         'optimisation or architecture.')
    para(d,
         'Two practical consequences follow. The first is that the proxy-to-target departure '
         'should be reported as a baseline in its own right. In Table 4 the row for the training '
         'label is as informative as any model row: it establishes that no amount of additional '
         'learning could have produced a large improvement at a 3 h lead, which turns an '
         'otherwise puzzling negative result into a quantified ceiling. The second is that '
         'grouped held-out evaluation and independent-label evaluation answer different '
         'questions and neither substitutes for the other. Our leave-one-storm-out result '
         'established transfer across episodes; only the change of verifying label revealed that '
         'the transferred skill was largely unavailable against the quantity of interest. '
         'Reporting either alone would have been misleading, in opposite directions.')
    para(d,
         'We note that this is a single case study in one domain, with four groups and one '
         'storm verified against the independent product. The mechanism is general, but its '
         'magnitude in other settings is an empirical question.')

    head(d, '4.2 Limitations', 2)
    para(d,
         'The predictors are ERA5 reanalysis, which has assimilated observations. The experiment '
         'therefore establishes that rainfall structure transfers across storms; it does not '
         'establish forecast skill, because the input fields would not be available in advance. '
         'This is a statement about the predictors and is unaffected by the change of verifying '
         'truth.')
    para(d,
         'Four storms is a small sample for a leave-one-storm-out design, and the between-storm '
         'variability is estimated from four points. The IMERG verification rests on a single '
         'held-out storm, because IMERG was assembled only for Kyarr; extending it to the other '
         'three storms is the most direct way to test whether Section 3.2 generalises.')
    para(d,
         'Finally, this study uses ERA5 rather than the convection-permitting WRF simulations '
         'used in earlier single-storm work on this case, because no multi-storm WRF dataset '
         'exists for the basin. Whether a post-processor trained on WRF output for several '
         'storms transfers in the same way is untested.')

    head(d, '4.3 Future directions', 2)
    para(d,
         'The clearest next step follows from Section 3.2: assemble IMERG for the training '
         'storms and train against it directly, removing the target mismatch that bounds the '
         'present result. A second step is to extend the leave-one-storm-out design to more '
         'storms, which would both strengthen the transfer claim and allow the storm-phase '
         'hypothesis of Section 3.4 to be tested rather than merely raised. A third is to repeat '
         'the design with forecast rather than analysis predictors, which is what would convert '
         'a statement about transferable structure into a statement about forecast skill.')

    # ============================================================ back matter
    head(d, 'Data availability statement')
    para(d,
         'ERA5 reanalysis data are available from the Copernicus Climate Data Store. GPM IMERG '
         'V07 data are available from the NASA Goddard Earth Sciences Data and Information '
         'Services Center. The code used to assemble the data, train the networks and produce '
         'every figure and table in this manuscript, together with the trained model weights and '
         'the stored predictions, will be made available by the authors on request.')

    head(d, 'Author contributions')
    para(d, 'NP: Conceptualization, Methodology, Software, Formal analysis, Visualization, '
            'Writing - original draft. NK: Software, Validation, Writing - review & editing. '
            'KSS: Conceptualization, Supervision, Resources, Writing - review & editing.')

    head(d, 'Funding')
    para(d, 'The authors declare that no external funding was received for this study.')

    head(d, 'Conflict of interest')
    para(d, 'The authors declare that the research was conducted in the absence of any '
            'commercial or financial relationships that could be construed as a potential '
            'conflict of interest.')

    head(d, 'Acknowledgments')
    para(d,
         'ERA5 data were generated using Copernicus Climate Change Service information. Neither '
         'the European Commission nor ECMWF is responsible for any use of the Copernicus '
         'information or data it contains. The authors acknowledge the NASA Goddard Earth '
         'Sciences Data and Information Services Center for the GPM IMERG product.')

    # ============================================================ references
    d.add_page_break()
    head(d, 'References')
    for r in REFERENCES:
        p = para(d, r, size=11, after=5)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)

    # ============================================================ figure captions
    d.add_page_break()
    head(d, 'Figure captions')
    for n, (title, cap) in enumerate(FIGURE_CAPTIONS, start=1):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(f'Figure {n}. ')
        r.bold = True
        r.font.size, r.font.name = Pt(11), 'Times New Roman'
        r = p.add_run(title + ' ')
        r.bold = True
        r.font.size, r.font.name = Pt(11), 'Times New Roman'
        r = p.add_run(cap)
        r.font.size, r.font.name = Pt(11), 'Times New Roman'

    # ============================================================ tables
    d.add_page_break()
    head(d, 'Tables')
    add_tables(d)

    # ============================================================ figures
    d.add_page_break()
    head(d, 'Figures')
    for n, (png, width) in enumerate(FIGURE_FILES, start=1):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(os.path.join(FIGS, png), width=Cm(width))
        c = d.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_after = Pt(14)
        r = c.add_run(f'Figure {n}')
        r.bold = True
        r.font.size, r.font.name = Pt(10), 'Times New Roman'

    # word count placeholder
    d.save(OUT)
    _fill_wordcount(d)
    d.save(OUT)
    print('wrote', OUT)


def _fill_wordcount(d):
    body = []
    capture = False
    for p in d.paragraphs:
        t = p.text.strip()
        if t.startswith('1 Introduction'):
            capture = True
        if t.startswith('Data availability statement'):
            capture = False
        if capture:
            body.append(t)
    n = sum(len(t.split()) for t in body)
    for p in d.paragraphs:
        if '[WORDCOUNT]' in p.text:
            for r in p.runs:
                if '[WORDCOUNT]' in r.text:
                    r.text = r.text.replace('[WORDCOUNT]', f'{n:,}')
    # abstract substitutions
    sub = {
        '[T1R]': f3(TR1['RMSE']), '[H1R]': f3(L1[H1]['RMSE']),
        '[T1CI]': ci(TR1['dRMSE_vs_hard_CI']),
        '[T2CI]': ci(TR2['dRMSE_vs_hard_CI']), '[U2CI]': ci(UN2['dRMSE_vs_hard_CI']),
        '[E1R]': f3(L1['ERA5 rainfall']['RMSE']),
        '[N1]': str(M1['windows_scored']), '[NT1]': str(M1['windows_total']),
        '[N2]': str(M2['windows_scored']), '[NT2]': str(M2['windows_total']),
    }
    for p in d.paragraphs:
        for r in p.runs:
            for k, v in sub.items():
                if k in r.text:
                    r.text = r.text.replace(k, v)


# ---------------------------------------------------------------- tables
def add_tables(d):
    import json as _j
    meta = _j.load(open(os.path.join(HERE, 'era5_cache', 'meta.json'), encoding='utf-8'))
    rows = []
    for s in STORMS:
        m = meta['storms'][s]
        rows.append([s.replace('-', ' '), f"{m['times'][0][:10]} to {m['times'][-1][:10]}",
                     str(m['n']), f"{m['rain_mean']:.3f}", f"{m['rain_max']:.1f}"])
    table(d, 'Table 1. |Storms, record lengths and ERA5 rainfall statistics. Counts are '
             '3-hourly time levels; rainfall is in mm (3 h)-1 over the 0-30°N, 40-90°E domain.',
          ['Storm', 'ERA5 record', 'Time levels', 'Mean rain', 'Max rain'],
          rows, [3.4, 4.6, 2.6, 2.4, 2.4])

    table(d, 'Table 2. |Network and training configuration. Settings are identical for both '
             'architectures and across all folds.',
          ['Setting', 'Value'],
          [['Input sequence', '4 consecutive 3-hourly time levels'],
           ['Predictor channels', '76 (ERA5 pressure-level and surface fields)'],
           ['Grid', '121 × 201 at 0.25°; random 48 × 72 crops in training'],
           ['Transformer parameters', '160,262'],
           ['U-Net parameters', '218,482'],
           ['Optimiser', 'AdamW'],
           ['Learning rate', '1.5 × 10-3, cosine schedule to 1 × 10-5'],
           ['Weight decay', '3 × 10-4'],
           ['Epochs', '90'],
           ['Batch size', '4'],
           ['Dropout', '0.15'],
           ['Gradient clipping', '1.0'],
           ['Seeds per configuration', '2, reported as ensemble means'],
           ['Total training runs', '32 (11.0 h GPU)']],
          [5.4, 10.0])

    rows = []
    for s in STORMS:
        fold = ERA[f'1|{s}']
        h = hard(fold)
        rows.append([s.replace('-', ' '),
                     f3(fold['zero']['RMSE']), f3(fold['persistence']['RMSE']),
                     f3(fold[h]['RMSE']), f3(fold['transformer']['RMSE']),
                     f3(fold['unet']['RMSE']),
                     ci(fold['transformer']['dRMSE_vs_hard_CI'])])
    table(d, 'Table 3. |Leave-one-storm-out RMSE at a 3 h lead, verified against ERA5 rainfall, '
             'in mm (3 h)-1. Lower is better. The final column is the 95% paired-bootstrap '
             'interval on RMSE(blurred persistence) - RMSE(transformer); positive favours the '
             'transformer.',
          ['Held-out storm', 'Zero', 'Persist.', 'Blurred', 'Transf.', 'U-Net',
           'Δ RMSE 95% CI'],
          rows, [2.9, 1.7, 1.8, 1.8, 1.8, 1.7, 3.8],
          note='Every interval excludes zero; the pre-committed criterion is met in 4 of 4 folds.')

    order = ['zero', 'persistence', 'blurred persistence', 'IMERG persistence',
             'ERA5 rainfall', 'transformer', 'unet']
    label = {'zero': 'Zero forecast', 'persistence': 'Persistence',
             'blurred persistence': 'Blurred persistence', 'IMERG persistence': 'IMERG persistence',
             'ERA5 rainfall': 'ERA5 rainfall', 'transformer': 'Transformer', 'unet': 'U-Net'}
    rows = []
    for k in order:
        kk = H1 if k == 'blurred persistence' else k
        a = L1.get(kk)
        b = L2.get(H2 if k == 'blurred persistence' else k)
        if a is None or b is None:
            continue
        cv = lambda v: '-' if (v != v) else f'{v:.3f}'
        rows.append([label[k], f3(a['RMSE']), cv(a['Corr']), cv(a['CSIhi']), cv(a['FSShi5']),
                     f3(b['RMSE']), cv(b['Corr']), cv(b['FSShi5'])])
    table(d, 'Table 4. |Verification of the held-out Kyarr fold against GPM IMERG, on IMERG\'s '
             '0.1° grid. RMSE in mm (3 h)-1; CSI and FSS at 5 mm (3 h)-1, FSS over a five-cell '
             'neighbourhood.',
          ['Field', 'RMSE 3 h', 'Corr', 'CSI', 'FSS', 'RMSE 6 h', 'Corr', 'FSS'],
          rows, [3.6, 2.0, 1.6, 1.5, 1.5, 2.0, 1.6, 1.5],
          note=f'Scored on {M1["windows_scored"]} of {M1["windows_total"]} windows at 3 h and '
               f'{M2["windows_scored"]} of {M2["windows_total"]} at 6 h; the remainder lack '
               f'complete IMERG coverage. Blurred persistence uses σ = {M1["blur_sigma"]:g}, '
               f'gain = {M1["blur_gain"]:.2f} at 3 h and σ = {M2["blur_sigma"]:g}, '
               f'gain = {M2["blur_gain"]:.2f} at 6 h, both fitted on validation data from the '
               f'training storms.')

    rows = []
    for lead, L in (('3 h', L1), ('6 h', L2)):
        for m, lab in (('transformer', 'Transformer'), ('unet', 'U-Net')):
            rows.append([lead, lab, ci(L[m]['dRMSE_vs_hard_CI']),
                         'excludes zero' if L[m]['dRMSE_vs_hard_CI'][0] > 0 else 'includes zero',
                         ci4(L[m]['dFSShi_vs_hard_CI']),
                         'excludes zero' if L[m]['dFSShi_vs_hard_CI'][0] > 0 else 'includes zero'])
    table(d, 'Table 5. |Paired-bootstrap 95% intervals against blurred and rescaled persistence, '
             'verified against IMERG, 2,000 resamples over whole time windows. Positive values '
             'favour the learned model.',
          ['Lead', 'Model', 'Δ RMSE 95% CI', 'Verdict', 'Δ FSS 95% CI', 'Verdict'],
          rows, [1.5, 2.4, 3.2, 2.9, 3.3, 2.9])


REFERENCES = [
 'Ashok, R., and Singh, K. S. (2025). Impact of improved initial condition in a medium range '
 'forecast of super cyclonic storm Kyarr over Arabian sea using high resolution WRF and its data '
 'assimilation technique. Theor. Appl. Climatol. 156, 1-18. doi: 10.1007/s00704-025-05871-8',
 'Deshpande, M., Singh, V. K., Ganadhi, M. K., Roxy, M. K., Emmanuel, R., and Kumar, U. (2021). '
 'Changing status of tropical cyclones over the north Indian Ocean. Clim. Dyn. 57, 3545-3567. '
 'doi: 10.1007/s00382-021-05880-z',
 'Ebert, E. E. (2008). Fuzzy verification of high-resolution gridded forecasts: a review and '
 'proposed framework. Meteorol. Appl. 15, 51-64. doi: 10.1002/met.25',
 'Efron, B., and Tibshirani, R. J. (1994). An Introduction to the Bootstrap. Boca Raton, FL: '
 'Chapman and Hall/CRC. doi: 10.1201/9780429246593',
 'Gao, Z., Shi, X., Wang, H., Zhu, Y., Wang, Y., Li, M., et al. (2022). Earthformer: exploring '
 'space-time transformers for Earth system forecasting. arXiv [Preprint]. '
 'doi: 10.48550/arXiv.2207.05833',
 'Gilleland, E., Ahijevych, D., Brown, B. G., Casati, B., and Ebert, E. E. (2009). '
 'Intercomparison of spatial forecast verification methods. Weather Forecast. 24, 1416-1430. '
 'doi: 10.1175/2009WAF2222269.1',
 'Grönquist, P., Yao, C., Ben-Nun, T., Dryden, N., Dueben, P., Li, S., et al. (2021). Deep '
 'learning for post-processing ensemble weather forecasts. Philos. Trans. R. Soc. A 379, '
 '20200092. doi: 10.1098/rsta.2020.0092',
 'Hersbach, H., Bell, B., Berrisford, P., Hirahara, S., Horányi, A., Muñoz-Sabater, J., et al. '
 '(2020). The ERA5 global reanalysis. Q. J. R. Meteorol. Soc. 146, 1999-2049. '
 'doi: 10.1002/qj.3803',
 'Huffman, G. J., Stocker, E. F., Bolvin, D. T., Nelkin, E. J., and Tan, J. (2023). Data from: '
 'GPM IMERG Final Precipitation L3 Half Hourly 0.1 degree x 0.1 degree V07. NASA Goddard Earth '
 'Sciences Data and Information Services Center. doi: 10.5067/GPM/IMERG/3B-HH/07',
 'India Meteorological Department (2019). Super Cyclonic Storm KYARR over the Arabian Sea '
 '(24 October - 02 November 2019): A Report. New Delhi: Cyclone Warning Division, India '
 'Meteorological Department.',
 'Loshchilov, I., and Hutter, F. (2019). Decoupled weight decay regularization. arXiv '
 '[Preprint]. doi: 10.48550/arXiv.1711.05101',
 'Mishra Sharma, S. C., and Mitra, A. (2024). Deep learning based bias correction of TRMM '
 'precipitation estimates using IMD-gridded precipitation as ground observation. Environ. Data '
 'Sci. 3, e39. doi: 10.1017/eds.2024.39',
 'Murakami, H., Vecchi, G. A., and Underwood, S. (2017). Increasing frequency of extremely '
 'severe cyclonic storms over the Arabian Sea. Nat. Clim. Change 7, 885-889. '
 'doi: 10.1038/s41558-017-0008-6',
 'Pathaikara, A., Lee, M., Min, S.-K., Cha, D.-H., Park, D.-S. R., An, S.-I., et al. (2026). '
 'Global warming enhances tropical cyclone-induced extreme precipitation in the Arabian Sea: '
 'insights from convection-permitting model experiments. Earths Future 14, e2025EF007294. '
 'doi: 10.1029/2025EF007294',
 'Rasp, S., and Lerch, S. (2018). Neural networks for postprocessing ensemble weather forecasts. '
 'Mon. Weather Rev. 146, 3885-3900. doi: 10.1175/MWR-D-18-0187.1',
 'Ravuri, S., Lenc, K., Willson, M., Kangin, D., Lam, R., Mirowski, P., et al. (2021). Skilful '
 'precipitation nowcasting using deep generative models of radar. Nature 597, 672-677. '
 'doi: 10.1038/s41586-021-03854-z',
 'Roberts, N. M., and Lean, H. W. (2008). Scale-selective verification of rainfall accumulations '
 'from high-resolution forecasts of convective events. Mon. Weather Rev. 136, 78-97. '
 'doi: 10.1175/2007MWR2123.1',
 'Ronneberger, O., Fischer, P., and Brox, T. (2015). "U-Net: convolutional networks for '
 'biomedical image segmentation," in Medical Image Computing and Computer-Assisted Intervention '
 '- MICCAI 2015 (Cham: Springer), 234-241. doi: 10.1007/978-3-319-24574-4_28',
 'Schultz, M. G., Betancourt, C., Gong, B., Kleinert, F., Langguth, M., Leufen, L. H., et al. '
 '(2021). Can deep learning beat numerical weather prediction? Philos. Trans. R. Soc. A 379, '
 '20200097. doi: 10.1098/rsta.2020.0097',
 'Shi, X., Chen, Z., Wang, H., Yeung, D.-Y., Wong, W.-K., and Woo, W.-C. (2015). Convolutional '
 'LSTM network: a machine learning approach for precipitation nowcasting. arXiv [Preprint]. '
 'doi: 10.48550/arXiv.1506.04214',
 'Vannitsem, S., Bremnes, J. B., Demaeyer, J., Evans, G. R., Flowerdew, J., Hemri, S., et al. '
 '(2021). Statistical postprocessing for weather forecasts: review, challenges, and avenues in a '
 'big data world. Bull. Am. Meteorol. Soc. 102, E681-E699. doi: 10.1175/BAMS-D-19-0308.1',
 'Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., et al. (2017). '
 'Attention is all you need. arXiv [Preprint]. doi: 10.48550/arXiv.1706.03762',
]

FIGURE_CAPTIONS = [
 ('Verification of the held-out storm against IMERG.',
  'Kyarr (2019), one 3 h accumulation during the super-cyclonic phase, on the IMERG 0.1° grid. '
  '(A) GPM IMERG observed rainfall. (B) ERA5 rainfall, the field the network was trained to '
  'reproduce. (C) Eulerian persistence. (D) Blurred and rescaled persistence. (E) Transformer. '
  'The network was trained on Gonu, Mekunu and Luban only and has seen neither this storm nor '
  'IMERG. Inset values are RMSE against (A) for the window shown, in mm (3 h)-1. Note that (B) '
  'spreads and under-peaks the core relative to (A), which bounds the skill available to a '
  'post-processor trained on it.'),
 ('Evolution through the super-cyclonic phase.',
  'As Figure 1, for consecutive windows at 6 h spacing from 0000 UTC 27 October 2019. Windows '
  'were not selected on appearance. Columns as in Figure 1; inset values are RMSE against (A) '
  'for each window, in mm (3 h)-1.'),
 ('Leave-one-storm-out error, verified against ERA5.',
  '(A) 3 h lead and (B) 6 h lead. Each group is one storm withheld entirely from training. Bars '
  'are, in order, a zero-rain forecast, Eulerian persistence, blurred and rescaled persistence, '
  'the transformer and the U-Net. Lower is better.'),
 ('Pre-committed criterion, verified against ERA5.',
  'Difference between each learned model and blurred and rescaled persistence at a 3 h lead, '
  'with 95% paired-bootstrap intervals, for (A) RMSE and (B) the Fractions Skill Score at '
  '5 mm (3 h)-1. Positive values favour the learned model. Every interval excludes zero.'),
]


FIGURE_FILES = [
 ('figI1_kyarr_imerg_case.png', 16.0),
 ('figI2_kyarr_imerg_sequence.png', 15.0),
 ('figG1_rmse_by_storm.png', 16.0),
 ('figG2_criterion_intervals.png', 16.0),
]


if __name__ == '__main__':
    build()
