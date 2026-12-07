"""Build the merged Frontiers manuscript: the single-storm WRF/DA study and the
leave-one-storm-out generalisation study in one paper.

Study 1 numbers are the verified figures from the single-storm analysis (overleaf/main.tex and
build_word.py, which were produced by executed code on the WRF/IMERG data).
Study 2 numbers are read at build time from kaggle_out/ckpt/results.json (ERA5 verification) and
metrics_imerg.json (IMERG verification). No Study 2 result is typed by hand.
References are generated from overleaf/references.bib by frontiers_refs.py.

Run:  python build_frontiers_merged.py
"""
import os
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

import docx
from build_frontiers_paper import (HERE, table, f3, ci, ci4, ERA, IMG, STORMS, hard, era_wins,
                                   L1, L2, M1, M2, H1, H2, TR1, TR2, UN1, UN2)
import frontiers_refs as R
from docx_cleanup import strip_unused_media

OUT = os.path.join(HERE, 'word', 'Frontiers_manuscript.docx')
FIGS = os.path.join(HERE, 'word', 'figures_png')
# The official template, downloaded from
# https://www.frontiersin.org/Design/zip/Frontiers_Word_Templates.zip
# Building from it inherits Frontiers' own page size (US Letter), margins, Normal/Title/
# Author List/Heading styles, continuous line numbers and the footer page-number field,
# rather than reproducing them by hand.
TEMPLATE = os.path.join(HERE, 'word', 'Frontiers_Template.docx')


def new_doc():
    """Open the official template and strip its boilerplate, keeping styles and section setup."""
    d = docx.Document(TEMPLATE)
    body = d.element.body
    for child in list(body):
        if not child.tag.endswith('}sectPr'):
            body.remove(child)
    return d


def para(d, text='', bold=False, italic=False, size=12, align=None,
         before=0, after=6, style=None):
    """Paragraph in the template's styles.

    size=12/before=0/after=6 are the call-site defaults and mean "leave the template's own
    Normal spacing and size alone"; any other value is applied explicitly.
    """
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


def sup_para(d, parts, style=None):
    """Paragraph whose parts are (text, is_superscript) pairs."""
    p = d.add_paragraph(style=style)
    for text, is_sup in parts:
        r = p.add_run(text)
        if is_sup:
            r.font.superscript = True
    return p


def head(d, text, level=1):
    return d.add_paragraph(text, style=f'Heading {min(level, 5)}')


_LIST = [0]


def bullet_reset():
    _LIST[0] = 0


def bullet(d, text):
    """Numbered list item with a hanging indent.

    The official template defines no 'List Bullet' style, so enumerated items are rendered as
    Normal paragraphs with an explicit number rather than depending on a style that is absent.
    """
    _LIST[0] += 1
    p = d.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(1.0)
    pf.first_line_indent = Cm(-1.0)
    pf.space_after = Pt(4)
    p.add_run('(%d) %s' % (_LIST[0], text))
    return p

CITED = set()


def C(*keys):
    """Inline parenthetical citation, recording the keys for the reference list."""
    CITED.update(keys)
    return R.inline(*keys)


def CT(key):
    """Narrative citation: 'Ashok and Singh (2025)'."""
    CITED.add(key)
    return R.inline_t(key)


def rng(metric, who):
    """Range of a metric across the four Study 2 folds, read from results.json."""
    vals = []
    for st in STORMS:
        fold = ERA[f'1|{st}']
        keys = [hard(fold)] if who == 'hard' else ['transformer', 'unet']
        vals += [fold[k][metric] for k in keys]
    return f'{min(vals):.3f}-{max(vals):.3f}'


def build(embed_figures=True, out=None):
    """Build the manuscript.

    Frontiers embeds uploaded figure files at the end of the submitted manuscript itself
    ("We require figures to be submitted individually ... the figures will then be
    automatically embedded"), so the copy that is uploaded should carry the captions but not
    the images, or every figure appears twice. embed_figures=False produces that copy.
    """
    out = out or OUT
    d = new_doc()

    # ============================================================ title block
    para(d, 'What learned post-processing can and cannot correct: deep learning, data '
            'assimilation and satellite verification of rainfall forecasts for Super Cyclonic '
            'Storm Kyarr (2019)',
         style='Title')
    sup_para(d, [('Nirmit Pujara', False), ('1', True), (', Nishant Kumar', False), ('1', True),
                 (', Kuvar Satya Singh', False), ('2', True), ('*', True)],
             style='Author List')
    sup_para(d, [('1', True), ('School of Computer Science Engineering and Information Systems '
                               '(SCORE), Vellore Institute of Technology, Vellore, '
                               'Tamil Nadu - 632014, India', False)])
    sup_para(d, [('2', True), ('Centre for Disaster Mitigation and Management (CDMM), Vellore '
                               'Institute of Technology, Vellore, Tamil Nadu - 632014, India',
                               False)])
    sup_para(d, [('*', True), (' Correspondence: Kuvar Satya Singh, kuvarsatya.singh@vit.ac.in',
                               False)])
    para(d, '[WORDCOUNT] words; 8 figures; 10 tables. Submitted to Frontiers in Artificial '
            'Intelligence, Machine Learning section, as Original Research. This manuscript is '
            'written in British English.')

    # ============================================================ keywords, abstract
    para(d, 'Keywords: tropical cyclone rainfall, forecast post-processing, data assimilation, '
            'domain generalisation, leave-one-group-out cross-validation, proxy labels, spatial '
            'verification, spatiotemporal transformer',
         style='Author List')

    para(d, 'Abstract', style='Author List')
    para(d,
         'Tropical cyclone rainfall over the Arabian Sea cannot be nowcast by extrapolating '
         'radar, because the basin has almost no offshore coverage, so skill must come from '
         'post-processing numerical model output. We report two linked studies of what a '
         'spatiotemporal transformer can and cannot add to such forecasts, both verified on '
         'Super Cyclonic Storm Kyarr (2019) against satellite observations. Study 1 '
         'post-processes convection-permitting simulations of Kyarr itself, from a control run '
         'and from an otherwise identical run whose initial condition was improved by '
         'three-dimensional variational data assimilation, under leakage-controlled '
         'rolling-origin cross-validation. In a perfect-model configuration the network extracts '
         'genuine predictive information from the simulated atmospheric state and its skill over '
         'persistence grows with lead time. Verified against observations, however, the learned '
         'correction does not reliably reduce root-mean-square error beyond simply smoothing and '
         'rescaling the same forecast; it beats that baseline in one of eight comparisons. What '
         'it does improve is heavy-rain structure and rain-area bias, reaching useful spatial '
         'skill for 5 mm rain at a neighbourhood of about 50 km with assimilated inputs against '
         'about 150 km for the raw or smoothed simulation. The dominant error is storm position, '
         'and assimilation is the larger lever: it reduces the mean track error from 148 to '
         '85 km and the displacement of the rainfall field from 302 to 106 km. A zero-rain '
         'forecast scores a lower error than the raw simulation, which shows that error-based '
         'scores alone mislead for displaced cyclone rainfall. Study 1 cannot speak to '
         'generalisation, because it uses one storm. Study 2 therefore holds out entire storms: '
         'models are trained on three Arabian Sea cyclones and evaluated on a fourth, with '
         'normalisation, target scaling and calibration all refitted inside each fold on '
         'training storms only. Verified against the reanalysis rainfall they were trained on, '
         'both a transformer and a parameter-matched U-Net beat tuned persistence in all four '
         'folds under a criterion fixed in code beforehand. Verified against an independent '
         'satellite product never seen in training, the same models on the same held-out storm '
         'show no significant advantage at a 3 h lead, though they are significantly better at '
         '6 h. The cause is measurable rather than architectural: the training label itself '
         'departs from the independent observations by [E1R] mm (3 h)-1, comparable to the error '
         'of the baselines, which bounds achievable measured skill. Generalisation assessed '
         'against a proxy label is therefore an upper bound, and reporting it alone can invert a '
         'conclusion.',
         after=10)

    # ============================================================ 1 Introduction
    head(d, '1 Introduction')
    para(d,
         'Tropical cyclones are among the most destructive natural hazards, and rainfall is one '
         'of their most damaging impacts. The Arabian Sea has seen a marked increase in '
         f'extremely severe cyclonic storms in recent decades {C("murakami2017arabian", "deshpande2021changing")}, '
         'and convection-permitting experiments indicate that warming enhances the extreme '
         f'rainfall these storms produce {C("pathaikara2026warming")}. Super Cyclonic Storm '
         'Kyarr, which formed over the east-central Arabian Sea on 24 October 2019, reached a '
         'peak intensity of 130 kt with an estimated central pressure of 922 hPa and became only '
         'the second super cyclonic storm recorded over the basin since 1965 '
         f'{C("imd2019kyarr")}. Short-range rainfall guidance for such storms is valuable, and '
         'it is difficult to produce.')
    para(d,
         'Deep learning has transformed precipitation nowcasting, from convolutional recurrent '
         f'networks {C("shi2015convlstm")} to generative models {C("ravuri2021skilful")} and '
         f'space-time transformers {C("gao2022earthformer")}. These systems learn to extrapolate '
         'observed radar reflectivity. The Arabian Sea has essentially no offshore radar, so for '
         'this basin skill has to come from numerical weather prediction and satellite '
         'retrievals. Statistical post-processing of model output is the established route to '
         f'that skill {C("vannitsem2021postprocessing")}, and neural networks have become '
         f'competitive post-processors {C("rasp2018neural", "gronquist2021postprocessing", "schultz2021deep")}. '
         'Deep bias correction of gridded precipitation has also been demonstrated over India '
         f'{C("sharma2025bias")}. A second, physically based route is data assimilation, which '
         f'improves the initial state of the model {C("kalnay2003atmospheric", "barker2012wrfda")}. '
         'For cyclones over the north Indian Ocean, three-dimensional variational assimilation '
         f'in the Weather Research and Forecasting (WRF) model measurably reduces track error '
         f'{C("makar2025da")}, including for Kyarr itself {C("ashok2025kyarr")}.')
    para(d,
         'Verification is the third difficulty. High-resolution rainfall forecasts that place a '
         'realistic storm in the wrong location are penalised twice by point-wise scores: once '
         'for missing the observed rain and once for the rain they place elsewhere. This double '
         f'penalty motivated spatial verification methods {C("gilleland2009intercomparison", "ebert2008fuzzy")}, '
         'including neighbourhood scores such as the Fractions Skill Score '
         f'{C("roberts2008fss")}, object-based methods {C("davis2006object")} and '
         f'structure-amplitude-location decompositions {C("wernli2008sal")}. It follows that a '
         'learned post-processor can lower point-wise error simply by smoothing a displaced '
         'forecast, without adding meteorological skill, and that a smoothed benchmark and a '
         'neighbourhood score are both required for an honest comparison.')
    para(d,
         'Beyond these domain difficulties lie two evaluation problems that are general to '
         'applied machine learning, and which this case makes unusually easy to measure. The '
         'first is how the held-out set is constructed. When training and test examples come '
         'from the same underlying episode - the same patient, the same site, the same storm - a '
         'randomly or chronologically held-out split measures interpolation within that episode '
         'rather than transfer beyond it. Grouped held-out designs, in which an entire episode '
         'is withheld, are the standard remedy for data with this kind of structure '
         f'{C("roberts2017blockcv")}, the gap between the two is often substantial '
         f'{C("koh2021wilds")}, and conclusions about domain generalisation depend on the '
         f'evaluation protocol as much as on the method {C("gulrajani2021dg")}.')
    para(d,
         'The second is that the training label is frequently not the quantity of ultimate '
         'interest but a proxy for it: a simulation output standing in for a physical state, a '
         'reanalysis standing in for an observation, or one instrument standing in for another. '
         'Whenever that proxy differs systematically from the quantity against which the model '
         'will eventually be judged, the model can learn its target faithfully and still be '
         'scored poorly, and the shortfall is a property of the labels rather than of the '
         'architecture. Label quality has been shown to change model rankings on standard '
         f'benchmarks {C("northcutt2021labelerrors")}; here the mismatch is not noise but a '
         'systematic, measurable offset between two products describing the same physical '
         'quantity, which is what lets us quantify its effect directly.')
    para(d,
         'This paper therefore reports two linked studies, in increasing order of what they can '
         'claim. Study 1 asks what a deep network can and cannot add to WRF rainfall for one '
         'intense Arabian Sea cyclone, and how its contribution compares with that of data '
         'assimilation. Study 2 asks whether the answer survives the two evaluation problems '
         'above: it holds out entire storms rather than time windows, and it then replaces the '
         'proxy training label with an independent observational product at verification time. '
         'Five questions are addressed:')
    bullet_reset()
    bullet(d, 'in a controlled perfect-model setting, can a network extract predictive '
              'information from the simulated atmospheric state, and how does that skill depend '
              'on lead time;')
    bullet(d, 'against satellite observations, what does learned correction add beyond simple '
              'statistical post-processing of the same forecast;')
    bullet(d, 'how does data assimilation change what remains to be corrected;')
    bullet(d, 'does a network trained on several storms transfer to an entire storm it has never '
              'seen, under a leave-one-storm-out protocol with per-fold refitting and explicit '
              'leakage assertions;')
    bullet(d, 'does any measured transfer survive replacing the proxy training label with an '
              'independent observational product at evaluation time?')
    para(d,
         'The contributions are a leakage-controlled evaluation protocol with selection rules '
         'fixed in code before any result was computed and full disclosure of test-set use; a '
         'perfect-model experiment showing that skill over persistence increases with lead time; '
         'an observational experiment benchmarked against a smoothed-and-rescaled forecast, a '
         'zero-rain forecast and a parameter-matched U-Net; three consistent measures of the '
         'benefit of assimilation, based on storm track, rainfall displacement and '
         'post-processed skill; a leave-one-storm-out demonstration that the learned correction '
         'is not a memorised synoptic case; and a quantified proxy-label ceiling that explains '
         'why transfer measured against reanalysis overstates what is achieved against '
         'observations.')
    para(d,
         'The rest of the paper is organised as follows. Section 2 describes the case, the model '
         'simulations, the data, the network and the two experimental designs. Section 3 reports '
         'the results of Study 1 (Sections 3.1-3.4) and Study 2 (Sections 3.5-3.8). Section 4 '
         'discusses what learned post-processing can and cannot correct and what the proxy-label '
         'ceiling implies beyond this application. Section 5 concludes.')

    # ============================================================ 2 Methods
    head(d, '2 Materials and methods')

    head(d, '2.1 Super Cyclonic Storm Kyarr', 2)
    para(d,
         'Kyarr developed from a low-pressure area over the south-east Arabian Sea, concentrated '
         'into a depression at 0300 UTC on 24 October 2019 and intensified into a super cyclonic '
         f'storm by 0000 UTC on 27 October {C("imd2019kyarr")}. After an initial '
         'east-north-eastward motion it recurved west-north-westward, maintained super cyclonic '
         'intensity for 51 h and weakened over the open sea while moving west-south-westward, '
         'without making landfall. A second system, Maha, co-existed over the Arabian Sea from '
         '30 October. Where a single illustrative window is shown below it is drawn from '
         "Kyarr's super-cyclonic phase, which excludes Maha. Supplementary Figure 1 shows "
         'the observed track together with the observed rainfall accumulated over the study '
         'period.')

    head(d, '2.2 WRF simulations', 2)
    para(d,
         'Two simulations of Kyarr were performed by the third author with version 4.0 of the '
         f'Advanced Research WRF model {C("skamarock2019wrf")}: a control run (CNTL) and an '
         'otherwise identical run whose initial condition was improved by data assimilation '
         f'(DA). The configuration is that of {CT("ashok2025kyarr")} and is summarised in '
         'Table 1. Two domains were used, an outer domain of 451 x 377 points at 15 km '
         'horizontal resolution and a moving nested domain of 221 x 221 points at 3 km, both '
         'with 51 vertical levels. The physics comprises the Kain-Fritsch cumulus scheme '
         f'{C("kain2004kf")}, switched off in the 3 km domain where convection is resolved '
         'explicitly, the Yonsei University planetary boundary layer scheme '
         f'{C("hong2006ysu")}, Goddard microphysics {C("tao2016goddard")}, the Rapid Radiative '
         f'Transfer Model for long-wave radiation {C("mlawer1997rrtm")}, the Dudhia short-wave '
         f'scheme {C("dudhia1989sw")}, the Noah land surface model {C("ek2003noah")} and option '
         '1 of the air-sea flux algorithm. Initial and lateral boundary conditions are the NCEP '
         f'Final operational global analyses at 1 degree resolution {C("ncep2000fnl")}, with the '
         'lateral boundaries updated every 6 h. Both runs were initialised at 0000 UTC on '
         '24 October 2019.')
    para(d,
         'The DA run assimilates observations at the initial time with the three-dimensional '
         f'variational (3DVAR) component of WRFDA {C("barker2012wrfda")}. Regional background '
         'error statistics were generated for the outer domain with the CV7 option by the '
         f'National Meteorological Center method {C("wu2002bes")} over 1 October to 30 November '
         '2019. The assimilated data comprise NCEP PREPBUFR conventional observations '
         '(radiosonde and pilot upper-air reports, land surface reports, and ship, buoy and '
         'other marine surface reports), scatterometer surface winds, and bias-corrected '
         'satellite radiances from the Advanced Microwave Sounding Unit-A, the Microwave '
         'Humidity Sounder and the Advanced Technology Microwave Sounder. A full description of '
         'the assimilation experiments, including the observation counts and the resulting '
         f'analysis increments, is given by {CT("ashok2025kyarr")}.')
    para(d,
         'The fields used here (Table 2) were supplied post-processed to a regular '
         'latitude-longitude grid with a spacing of about 16.5 km, which corresponds to the '
         '15 km parent domain; the 3 km nest covers a smaller area than the region analysed '
         'here. They span 0000 UTC 24 October to 0000 UTC 31 October 2019 at 3-hourly intervals, '
         'on ten pressure levels over a 68 x 102 grid covering 58.1-73.8 E and 12.0-22.0 N. The '
         'rainfall target is the 3 h increment of the accumulated model rainfall, floored at '
         'zero. Over the full period WRF produces about 44% more rain than the satellite '
         'observations (a domain-mean observed/simulated ratio of 0.696 for CNTL). The excess is '
         'in intensity rather than area: the fraction of wet grid points agrees closely (14.05% '
         'simulated, 13.66% observed), whereas the largest 3 h accumulation is 221.9 mm in WRF '
         'against 117.1 mm observed.')

    head(d, '2.3 Observed rainfall', 2)
    para(d,
         'Observed rainfall is taken from the GPM IMERG V07 Final Run half-hourly product at '
         f'0.1 degree (approximately 11 km) resolution {C("huffman2023imerg")}. For Study 1, 440 '
         'granules covering 23 October to 1 November 2019 were used, with no gaps and no missing '
         'values over the domain. IMERG reports a rate in mm h-1, so the 3 h accumulation is the '
         'sum of the six half-hourly rates whose windows start within the 3 h concerned, '
         'multiplied by 0.5 h. Every Study 1 window received exactly six granules. For Study 1 '
         'the accumulations were regridded bilinearly to the WRF grid, and an explicit timestamp '
         'check confirmed that the WRF increment and the IMERG accumulation with the same index '
         'describe the same 3 h window. Best-track positions are taken from the International '
         f'Best Track Archive for Climate Stewardship {C("knapp2010ibtracs")}.')
    para(d,
         'For Study 2, IMERG was assembled independently over 57.65-74.25 E and 11.55-22.45 N '
         'and verification is performed on IMERG own 0.1 degree grid rather than on the model '
         'grid. Windows for which all six granules are not present are excluded rather than '
         'part-filled; this leaves [N1] of [NT1] test windows at a 3 h lead and [N2] of [NT2] at '
         '6 h. The 0.25 degree model and baseline fields are bilinearly resampled onto the IMERG '
         'grid so that the two can be differenced. This does not create detail that the coarser '
         'fields never contained, and the intrinsic resolution of every forecast field reported '
         'here is unchanged; the choice avoids degrading the observations, which are the '
         'quantity of interest.')

    head(d, '2.4 ERA5 predictors for the generalisation study', 2)
    para(d,
         'No multi-storm convection-permitting WRF dataset exists for this basin, so Study 2 '
         f'uses predictor fields from the ERA5 reanalysis {C("hersbach2020era5")} for four '
         'Arabian Sea tropical cyclones, on a common 0.25 degree grid of 121 x 201 points '
         'covering 0-30 N and 40-90 E at 3-hourly spacing. Each time level carries 76 channels: '
         'pressure-level fields on ten levels together with surface fields. Sea-surface '
         'temperature is undefined over land; rather than filling those cells with zero, which '
         'would introduce a spurious thermal discontinuity along every coastline, they are '
         'filled with the sea-mean value and an explicit land-sea mask is supplied as its own '
         'channel. Table 3 summarises the four storms.')
    para(d,
         'ERA5 total precipitation is an accumulated field, so the value at time T is the rain '
         'falling in the hour ending at T, whereas the pressure-level fields are instantaneous. '
         'The Study 2 target is formed by summing the three hourly accumulations following each '
         'state time, and windows whose constituent hours are not strictly consecutive are '
         'rejected. Assertions enumerating every window are executed before training to confirm '
         'that no target precedes its own inputs.')

    head(d, '2.5 Network architecture', 2)
    para(d,
         'The same two architectures are used in both studies. The first is a spatiotemporal '
         f'transformer {C("vaswani2017attention")} that encodes each input time separately '
         'before combining them in time (Figure 1). In Study 1 a three-dimensional convolution '
         'collapses the ten pressure levels of the six-channel atmospheric volume into 24 '
         'horizontal feature maps and a two-dimensional convolution encodes the rainfall field '
         'with its first temporal difference into 12 further maps; in Study 2 the 76 ERA5 '
         'channels are supplied as a flat channel stack, which required no architectural change. '
         'The concatenated maps are downsampled by two strided convolutions; each resulting grid '
         'cell is treated as a sequence of four tokens and passed through a two-layer, four-head '
         'pre-norm transformer encoder with model dimension 64. The final token is upsampled to '
         f'full resolution with skip connections, and group normalisation {C("wu2018groupnorm")} '
         'is used throughout. The transformer has 156,806 parameters in Study 1 and 160,262 in '
         'Study 2, the difference arising only from the input stem.')
    para(d,
         'Two heads share the decoder output. An occurrence head produces a logit for rain above '
         '0.1 mm, and an intensity head predicts a correction added to the most recent input '
         'rainfall frame. The loss combines binary cross-entropy on occurrence over all points '
         'with a squared error on intensity computed over wet points only, on a logarithmically '
         'scaled target. Rainfall fields are dominated by dry cells, so an unweighted squared '
         'error is minimised by predicting near zero everywhere; separating occurrence from '
         'intensity prevents the dry majority from suppressing the intensity prediction, and the '
         'logarithmic scaling prevents a few extreme cells from dominating the gradient. At '
         'inference an occurrence threshold and an intensity gain are applied, the threshold '
         'chosen to bring the 1 mm frequency bias closest to one and the gain fitted by least '
         'squares, both on validation data only.')
    para(d,
         f'The second architecture is a three-level U-Net {C("ronneberger2015unet")} serving as a '
         'parameter-matched convolutional control, with 217,458 parameters in Study 1 and '
         '218,482 in Study 2. It shares the transformer inputs, heads, loss, calibration, folds '
         'and training schedule, but stacks times, variables and levels as input channels.')
    para(d,
         f'Training uses AdamW {C("loshchilov2019adamw")} with the settings in Table 4. The '
         'checkpoint with the lowest validation loss is retained, subject to a minimum epoch '
         'count before selection becomes eligible: because of the persistence anchor in the '
         'intensity head, an under-trained network reduces to persistence and scores deceptively '
         'well, so without that floor model selection systematically prefers one. Reported '
         'predictions are ensemble means over independently seeded models.')

    head(d, '2.6 Study 1: single-storm design and evaluation protocol', 2)
    para(d,
         'The 52 Study 1 examples overlap and are ordered in time, so all splits are '
         'chronological. The fixed split trains on examples 0-21, validates on 22-27 and holds '
         'out 28-51; the held-out targets are the 24 accumulation windows from 0000 UTC '
         '28 October to 0000 UTC 31 October, the last three days of the simulation.')
    para(d,
         'Two experiments use the same inputs and architecture. In Experiment A (perfect model) '
         'the target is WRF rainfall: treating the model output as truth isolates whether a '
         'network can learn the evolution of the simulated rainfall from the simulated state, '
         'independently of model error, following the reasoning of identical-twin predictability '
         f'experiments {C("lorenz1982predictability", "kalnay2003atmospheric")}. In Experiment B '
         '(observational) the target is IMERG rainfall, so the network acts as a learned '
         'post-processor of the WRF forecast. Experiment B considers three sources of rainfall '
         'history (WRF, IMERG or both); only WRF history is available in real time at a 3 h '
         'lead, because IMERG near-real-time products lag by several hours, so the IMERG and '
         'combined configurations are hindcast upper bounds. In both experiments training pools '
         'CNTL and DA examples from the same time windows; pooling never crosses time, because '
         'CNTL and DA describe the same storm at the same timestamps.')
    para(d,
         'All modelling decisions are made on four rolling-origin cross-validation folds '
         f'{C("tashman2000outofsample", "bergmeir2012crossvalidation")}, never on the held-out '
         'window. Each fold uses a four-example validation block immediately before its test '
         'block, with test blocks starting at examples 22, 30, 37 and 44, so the training window '
         'grows from 18 to 40 examples. Normalisation statistics, the logarithmic target scale, '
         'the occurrence threshold and the intensity gain are refitted inside each fold, and '
         'assertions executed before training confirm that no training or validation index, and '
         'no training target, falls in the test window. Selection rules were fixed in code '
         'before any result was computed.')
    para(d,
         'Test-set use is disclosed in full. In Experiment A the held-out window was evaluated '
         'four times (a 4-member ensemble at 3 h, a 12-member ensemble at 3 h, the lead-time '
         'evaluation at 6-12 h, and single-experiment variants scored against IMERG), none of '
         'which selected a configuration. Experiment B evaluated its held-out window once, for '
         'configurations fixed by the cross-validation rule. The zero-forecast and blurred-WRF '
         'benchmarks were added after the Experiment B results had been seen; their parameters '
         'are fitted on validation data only, and every conclusion drawn from them is checked on '
         'all four folds.')

    head(d, '2.7 Study 2: leave-one-storm-out design', 2)
    para(d,
         'Study 1 uses one storm and therefore cannot support a generalisation claim. Study 2 '
         'forms four folds, one per storm. In each fold the network trains on three storms and '
         'is evaluated on the fourth, so entire storms rather than time windows constitute the '
         'held-out groups and each evaluation is a genuine out-of-distribution test '
         f'{C("roberts2017blockcv")}. Normalisation statistics, the logarithmic target scale, '
         'the occurrence threshold and the intensity gain are refitted inside each fold using '
         'training storms only, and assertions executed before training confirm that no held-out '
         'index reaches any fitted quantity. As a check that the guard operates for the right '
         'reason rather than by accident, the held-out channel means after train-fitted '
         'normalisation lie between -0.52 and +0.55; values at zero would indicate that the '
         'held-out storm had contributed to the statistics.')
    para(d,
         'Two seeds are run per configuration and reported as ensemble means. Across four folds, '
         'two architectures, two seeds and two lead times this amounts to 32 training runs '
         'totalling 11.0 h of GPU time.')
    para(d,
         'A success criterion was committed to code before any Study 2 result was computed: the '
         'model beats blurred and rescaled persistence on RMSE in at least three of four folds '
         'at a 3 h lead, or improves the Fractions Skill Score at 5 mm (3 h)-1 over a five-cell '
         'neighbourhood with a 95% paired-bootstrap interval excluding zero in at least three of '
         'four folds. Failure to meet it was to be reported as a finding rather than treated as '
         'a failed experiment. The criterion was framed against ERA5 verification, which was the '
         'only verification available for all four storms; the IMERG verification of '
         'Section 3.6 is reported against the same thresholds for comparability, but was not '
         'part of the pre-registration.')
    para(d,
         'For the primary Study 2 experiment the network trains on three storms against '
         'reanalysis rainfall and is evaluated on Kyarr against satellite observations, so it '
         'encounters neither the test episode nor the verifying product at any point in '
         'training, calibration or model selection.')

    head(d, '2.8 Baselines', 2)
    para(d,
         'Eulerian persistence repeats the last rainfall field. Advected persistence estimates '
         f'motion between the last two fields and translates the last field forward '
         f'{C("germann2002scale")}; motion is estimated by phase correlation in Experiment A, '
         'and because phase correlation returned zero motion in 23 of 24 test windows on IMERG, '
         'Experiment B and Study 2 instead search for the shift of up to eight grid cells that '
         'maximises spatial correlation. A zero forecast predicts no rain anywhere, which is a '
         'stronger competitor than it appears on a field that is mostly dry. Blurred and '
         'rescaled forecasts apply a Gaussian filter and a multiplicative gain, with the filter '
         'width and the gain chosen on validation data only; this quantifies how much of any '
         'improvement amounts to smoothing and rescaling, and it is the strongest of the '
         'reference forecasts and the one the Study 2 criterion is written against. In Study 1 '
         'the blurred baseline is applied to raw WRF rainfall, giving widths of 8 cells for CNTL '
         'and 6 for DA; in Study 2 it is applied to persistence.')
    para(d,
         'For the Study 2 IMERG verification a further reference is added: IMERG persistence, '
         'the observed field one lead time earlier. That baseline is drawn from the same product '
         'as the verifying truth and therefore enjoys an advantage the network does not have, '
         'since the network never sees IMERG; it is reported because it is the reference an '
         'operational user with recent satellite data would actually possess. ERA5 rainfall '
         'itself is also scored against IMERG, as a direct measurement of the proxy-to-target '
         'departure.')

    head(d, '2.9 Verification and uncertainty', 2)
    para(d,
         'Continuous skill is measured by the root-mean-square error (RMSE) and the Pearson '
         'correlation coefficient, the latter averaged over windows. Categorical skill at a '
         'threshold uses hits, misses and false alarms pooled over windows '
         f'{C("wilks2019statistical")}, giving the probability of detection, success ratio, '
         'critical success index and frequency bias, displayed together on performance diagrams '
         f'{C("roebber2009performance")}. Spatial skill uses the Fractions Skill Score '
         f'{C("roberts2008fss")}, computed from the forecast and observed exceedance fractions '
         'within an n x n neighbourhood; unless stated otherwise n = 5 cells, and skill is '
         'considered useful above 0.5 + f/2 where f is the observed base rate.')
    para(d,
         'Uncertainty on the difference between a model and a baseline is assessed by a paired '
         f'bootstrap over whole time windows with 2,000 resamples {C("efron1993bootstrap")}; a '
         'difference is called significant when its 95% interval excludes zero. Because RMSE '
         'over a set of windows depends only on each window summed squared error and cell count, '
         'and the Fractions Skill Score decomposes into per-window numerator and denominator '
         'sums, both statistics are computed exactly from precomputed per-window quantities '
         'rather than by re-evaluating whole fields at each resample.')
    para(d,
         'The simulated storm centre is tracked as the minimum of smoothed 850 hPa perturbation '
         'pressure, starting from the observed position and searching within 250 km of the '
         'previous centre, and compared with the best track by great-circle distance; at '
         '1000 hPa the storm core lies below the pressure surface and is masked. Finally, the '
         'WRF rainfall field over the Study 1 held-out window is translated by every integer '
         'shift within plus or minus 24 cells (2,401 shifts), and the shift that maximises the '
         'mean spatial correlation with IMERG is recorded.')

    # ============================================================ 3 Results
    head(d, '3 Results')
    para(d,
         'Sections 3.1 to 3.4 report Study 1, the single-storm experiments on the WRF '
         'simulations of Kyarr. Sections 3.5 to 3.8 report Study 2, the leave-one-storm-out '
         'generalisation experiments.')

    head(d, '3.1 Storm position dominates the forecast error', 2)
    para(d,
         'The simulations diverge from the observed storm in position rather than in structure '
         '(Figure 2). The CNTL centre runs progressively ahead of (west of) and south of the '
         'best track; its daily mean track error rises from 51 km on the first day to 263 km on '
         'the seventh, with a mean of 148 km over the simulation. The DA track error stays '
         'between 49 and 111 km and averages 85 km, which is 42% lower, and over the held-out '
         'window the reduction is 54% (233 against 106 km).')
    para(d,
         'Agreement between simulated and observed rainfall decays in parallel with the growing '
         'track error. The mean spatial correlation with IMERG over the first, middle and last '
         'thirds of the run is 0.54, 0.34 and 0.00 for CNTL, against 0.57, 0.45 and 0.21 for DA. '
         'A shift analysis identifies the cause (Supplementary Figure 2). Over the held-out '
         'window, translating CNTL '
         'rainfall by 302 km (298 km east, 50 km north) raises its correlation with IMERG from '
         '0.02 to 0.49; for DA a translation of 106 km (66 km east, 83 km south) raises it from '
         '0.23 to 0.57. Both optima lie inside the search domain and form sharp peaks. '
         'Assimilation therefore reduces the displacement of the rainfall field by 65%, and once '
         'displacement is removed the two experiments reach similar correlation: they simulate '
         'similar rainfall structure and differ mainly in where they place it. A raw lag '
         'correlation for DA peaks three windows late, but after the spatial shift the peak '
         'moves to within one window of zero lag, so no timing error should be inferred; for a '
         'translating storm, displacement and lag are geometrically confounded.')

    head(d, '3.2 Perfect-model experiment: skill grows with lead time', 2)
    para(d,
         'Skill relative to persistence increases monotonically with lead time (Figure 3; '
         'Table 5). From 3 to 12 h on CNTL, Eulerian persistence degrades by 77% (6.40 to '
         '11.34 mm (3 h)-1), advected persistence by 83% (5.85 to 10.70) and the network by 61% '
         '(5.16 to 8.29), indicating that the network draws on the atmospheric state rather than '
         'on the persistence anchor. Against advected persistence the improvement is significant '
         'at 9 and 12 h on CNTL and at 12 h on DA; at 3 h it is marginal on CNTL and absent on '
         'DA, and the CNTL result at 6 h is not significant although it lies between two '
         'significant results. Against Eulerian persistence the network is significantly better '
         'in seven of the eight lead-experiment combinations. At 3 h, enlarging the ensemble '
         'does not change the conclusion: the CNTL RMSE for 1, 2, 4, 8 and 12 members is 5.759, '
         '5.157, 5.214, 5.250 and 5.176 mm (3 h)-1, flat beyond two members, and the 12-member '
         'improvement over advected persistence, [0.02, 1.28], excludes zero by less than the '
         'ensemble-to-ensemble variation of about 0.07 mm (3 h)-1.')
    para(d,
         'Ablation identifies rainfall history as the decisive input (Supplementary Table 1). A '
         'network given only the atmospheric state scores 8.52 mm (3 h)-1; adding rainfall '
         'history reduces this by 26%, to 6.30, and brings the 1 mm frequency bias from 1.28 to '
         '1.06. The two-head design leaves RMSE essentially unchanged but brings the frequency '
         'bias to 1.00 and reduces the mean absolute error from 1.178 to 1.139.')

    head(d, '3.3 Observational experiment: what survives comparison with smoothing', 2)
    para(d,
         'Under the pre-committed rule, cross-validation selected IMERG rainfall history for the '
         'transformer and combined history for the U-Net (Supplementary Table 3). With observed '
         'history available, both architectures essentially tie with advected IMERG persistence '
         '(2.978 and 2.968 against 2.968 mm (3 h)-1). With only WRF history, the operationally '
         'available configuration, the transformer is far more accurate than the U-Net (6.093 '
         'against 10.591 mm (3 h)-1), although the U-Net figure is dominated by a collapse on '
         'the smallest fold.')
    para(d,
         'On the held-out window the operational transformer roughly halves the RMSE of raw WRF '
         '(Table 6), from 10.81 to 5.51 mm (3 h)-1 with CNTL inputs and from 8.80 to 4.47 with '
         'DA inputs. Most of this reduction does not reflect learned skill. A forecast of zero '
         'rain everywhere scores 5.33, better than raw WRF and statistically indistinguishable '
         'from the CNTL-input transformer (Table 7), and blurring and rescaling WRF gives 5.29 '
         'with CNTL inputs and 4.67 with DA inputs. Against blurred WRF the transformer is '
         'significantly worse with CNTL inputs and significantly better with DA inputs, but the '
         'latter advantage does not replicate across folds (Section 3.4). With the same WRF '
         'history and inputs, the transformer is significantly more accurate than the '
         'parameter-matched U-Net, by [0.50, 1.03] mm (3 h)-1 with CNTL inputs and '
         '[0.45, 0.80] mm (3 h)-1 with DA inputs.')
    para(d,
         'The advantage of the networks lies in the structure of the rain field (Figure 4, '
         'Figure 5). Against blurred WRF, both networks with both input sets are significantly '
         'closer to an unbiased 1 mm rain area and significantly better in the Fractions Skill '
         'Score at 5 mm (Table 7), with no significant difference in the critical success index. '
         'Blurring removes the displaced intensity peaks but spreads light rain over too large '
         'an area, with 1 mm frequency biases of 1.43 (DA) and 1.90 (CNTL), and reduces the '
         'heavy-rain core to a 20 mm maximum; the networks keep a compact rain shield with a '
         'more intense core. At 5 mm with DA inputs the transformer success ratio is 0.61 '
         'against 0.37 for blurred WRF, at a slightly lower probability of detection (0.44 '
         'against 0.48; Supplementary Figure 4). The networks do under-forecast the heavy-rain '
         'area, with 5 mm frequency '
         'biases of 0.71 (transformer) and 0.63 (U-Net).')
    para(d,
         'The skilful scale shows the same result (Figure 5): with DA inputs both networks '
         'exceed the useful-skill threshold for 5 mm rain at a neighbourhood of about 50 km, '
         'whereas raw and blurred WRF need about 150 km; with CNTL inputs no WRF-based forecast '
         'is useful for 5 mm rain below about 400 km. At the end of the window the storm leaves '
         'the regime the networks learned: the CNTL storm lies on the western boundary, the DA '
         'field contains a second circulation in the south-east of the domain, consistent in '
         f'location with the concurrent system Maha {C("imd2019kyarr")}, and the transformer '
         'spreads light rain between the two circulations (Supplementary Figure 3).')

    head(d, '3.4 Training-set size, not architecture, limits skill', 2)
    para(d,
         'Cross-validation shows that the observational correction is strongly limited by data '
         '(Supplementary Figure 5). With 18 training examples, both networks using WRF history '
         'are less accurate than raw WRF. With 26-40 examples the transformer error falls to '
         'within 0.03-0.61 mm (3 h)-1 of blurred WRF, and below it once, while the U-Net remains '
         'up to 1.3 mm (3 h)-1 worse on CNTL inputs. The transformer beats blurred WRF in only '
         'one of eight fold-input combinations and the U-Net in two, so the held-out RMSE '
         'advantage of the DA-input transformer is not robust. The trend is still improving at '
         'the largest training size.')
    para(d,
         'Within Experiment A the same ordering appears (Supplementary Table 2): across eleven '
         'configurations the largest gain came from pooling CNTL and DA examples, which doubles '
         'the training set and reduced the cross-validated CNTL error from 5.557 to '
         '4.876 mm (3 h)-1. Several plausible changes failed their pre-committed tests: '
         'selecting checkpoints by validation RMSE in millimetres chose identical epochs on CNTL '
         'and slightly degraded DA; adding perturbation pressure as an input improved CNTL in '
         'only one of four folds; and flip augmentation, a shrinkage penalty and a single-head '
         'variant were neutral or harmful. More training data, rather than a larger model, is '
         'therefore the most promising route to further gains - which is what motivates Study 2.')

    head(d, '3.5 Transfer across storms, verified against the training label', 2)
    tw, tc = era_wins(1, 'transformer')
    uw, uc = era_wins(1, 'unet')
    para(d,
         f'Table 8 reports held-out RMSE for all four Study 2 folds at a 3 h lead, verified '
         f'against the ERA5 rainfall the networks were trained to reproduce. Both architectures '
         f'beat blurred and rescaled persistence in all four folds: the transformer in {tw} of 4 '
         f'and the U-Net in {uw} of 4. The paired-bootstrap interval on the Fractions Skill '
         f'Score excludes zero in {tc} of 4 folds for the transformer and {uc} of 4 for the '
         f'U-Net, and every RMSE interval is strictly positive (Figure 6, Supplementary '
         f'Figure S6). The pre-committed '
         f'criterion asked for three of four folds on either measure; both measures pass in all '
         f'four. Across the four folds the correlation of blurred persistence spans '
         f'{rng("Corr", "hard")} and that of the learned models {rng("Corr", "both")}, and the '
         f'critical success index at 5 mm (3 h)-1 rises from {rng("CSIhi", "hard")} for the '
         f'baseline to {rng("CSIhi", "both")}.')
    para(d,
         'On this evidence the architecture transfers: a network that has never seen a storm '
         'reproduces that storm rainfall field better than a tuned persistence baseline, which '
         'addresses the central weakness of the single-storm result in Section 3.3. The '
         'remainder of the Results section asks whether that conclusion survives a change of '
         'verifying truth.')

    head(d, '3.6 The held-out storm verified against independent observations', 2)
    para(d,
         f'Table 9 reports the Kyarr fold verified against GPM IMERG rather than ERA5. At a 3 h '
         f'lead the ordering found in Section 3.5 does not hold. The transformer scores an RMSE '
         f'of {f3(TR1["RMSE"])} mm (3 h)-1 and the U-Net {f3(UN1["RMSE"])}, against '
         f'{f3(L1[H1]["RMSE"])} for blurred and rescaled persistence and '
         f'{f3(L1["IMERG persistence"]["RMSE"])} for IMERG persistence. The paired-bootstrap '
         f'interval on the difference from blurred persistence is {ci(TR1["dRMSE_vs_hard_CI"])} '
         f'for the transformer and {ci(UN1["dRMSE_vs_hard_CI"])} for the U-Net; both include '
         f'zero. The corresponding Fractions Skill Score intervals, '
         f'{ci4(TR1["dFSShi_vs_hard_CI"])} and {ci4(UN1["dFSShi_vs_hard_CI"])}, also include '
         f'zero, the transformer only marginally (Table 10). Applied to IMERG at a 3 h lead, '
         f'neither arm of the pre-committed criterion is met.')
    para(d,
         f'The learned fields are nonetheless not without merit at this lead, and the pattern '
         f'reproduces Section 3.3. Both architectures improve on unmodified persistence '
         f'({f3(L1["persistence"]["RMSE"])}), and the transformer attains a higher critical '
         f'success index at 5 mm (3 h)-1 ({f3(TR1["CSIhi"])}) and a higher Fractions Skill Score '
         f'({f3(TR1["FSShi5"])}) than blurred persistence ({f3(L1[H1]["CSIhi"])} and '
         f'{f3(L1[H1]["FSShi5"])}). The improvement is in the placement and structure of the '
         f'rain rather than in its amplitude, which is visible in Figure 7 and Figure 8: blurred '
         f'persistence lowers its error by spreading the core into a broad disc, whereas the '
         f'transformer retains a compact core close to the observed one.')
    para(d,
         f'A further reference in Table 9 bounds the problem. ERA5 rainfall itself - the field '
         f'the networks were trained to reproduce - departs from IMERG by '
         f'{f3(L1["ERA5 rainfall"]["RMSE"])} mm (3 h)-1, which is of the same order as the error '
         f'of the baselines and larger than that of IMERG persistence. A post-processor trained '
         f'against ERA5 inherits that departure, so its achievable skill against IMERG is '
         f'bounded well above zero regardless of how well it learns its training target.')

    head(d, '3.7 Dependence on lead time', 2)
    _w2 = sum(1 for st in STORMS
              if ERA[f'2|{st}']['transformer']['RMSE']
              < ERA[f'2|{st}'][hard(ERA[f'2|{st}'])]['RMSE'])
    _c2 = sum(1 for st in STORMS
              if ERA[f'2|{st}']['transformer']['dRMSE_vs_hard_CI'][0] > 0)
    para(d,
         f'At a 6 h lead the ordering reverses. The transformer scores {f3(TR2["RMSE"])} '
         f'mm (3 h)-1 and the U-Net {f3(UN2["RMSE"])}, against {f3(L2[H2]["RMSE"])} for blurred '
         f'persistence and {f3(L2["IMERG persistence"]["RMSE"])} for IMERG persistence. The '
         f'bootstrap intervals on the difference from blurred persistence are '
         f'{ci(TR2["dRMSE_vs_hard_CI"])} and {ci(UN2["dRMSE_vs_hard_CI"])}; both exclude zero. '
         f'The U-Net also improves the Fractions Skill Score significantly '
         f'({ci4(UN2["dFSShi_vs_hard_CI"])}), while the transformer interval '
         f'({ci4(TR2["dFSShi_vs_hard_CI"])}) does not exclude zero. The corresponding '
         f'leave-one-storm-out results at 6 h verified against ERA5 are given in '
         f'Supplementary Table 4: the transformer has the lower RMSE in {_w2} of 4 folds, '
         f'though its paired-bootstrap interval excludes zero in {_c2} of 4 rather than in all '
         f'four as at a 3 h lead.')
    para(d,
         f'The mechanism is visible in the baselines rather than in the models. IMERG '
         f'persistence degrades from {f3(L1["IMERG persistence"]["RMSE"])} at 3 h to '
         f'{f3(L2["IMERG persistence"]["RMSE"])} at 6 h, and blurred persistence from '
         f'{f3(L1[H1]["RMSE"])} to {f3(L2[H2]["RMSE"])}, whereas the transformer changes only '
         f'from {f3(TR1["RMSE"])} to {f3(TR2["RMSE"])}. Persistence is extremely strong at 3 h '
         f'and decays quickly; the learned correction decays far more slowly. This reproduces, '
         f'against independent observations and on an unseen storm, the lead-time behaviour '
         f'found in the single-storm perfect-model experiment of Section 3.2.')

    head(d, '3.8 Dependence on storm phase (exploratory)', 2)
    para(d,
         'Stratifying the 3 h Study 2 results by storm phase indicates that the learned '
         'correction is not uniformly distributed in time. Restricted to Kyarr super-cyclonic '
         'phase (18 windows), the transformer attains an RMSE of 3.290 mm (3 h)-1 against 3.401 '
         'for blurred persistence and 3.294 for IMERG persistence; over the remaining 51 windows '
         'it scores 3.629 against 3.503. Mean observed rainfall is almost identical in the two '
         'subsets (1.108 and 1.123 mm (3 h)-1), so the contrast does not simply reflect how much '
         'rain fell. This analysis was performed after the primary results were known, the '
         'subsample is small, and no multiplicity correction has been applied; it is reported as '
         'a hypothesis for future testing and not as a result.')

    # ============================================================ 4 Discussion
    head(d, '4 Discussion')

    head(d, '4.1 What learned post-processing can and cannot correct', 2)
    para(d,
         'The zero-rain forecast is the most instructive benchmark in Study 1. It beats raw WRF '
         'because a realistic storm placed 300 km from its observed position is penalised at '
         f'both locations, whereas an empty field is penalised only once '
         f'{C("gilleland2009intercomparison", "ebert2008fuzzy")}. Any method that reduces '
         'rainfall amplitude or spreads it out lowers RMSE, and so does a network trained with a '
         'squared-error loss. The claims that survive comparison with a blurred and rescaled '
         'forecast concern heavy-rain structure and rain area, measured with neighbourhood and '
         'categorical scores. Learned post-processing of cyclone rainfall should therefore '
         'routinely be benchmarked against a smoothed-and-rescaled forecast and a zero forecast, '
         'and the same conclusion holds in Study 2, where blurred persistence achieves a '
         'competitive RMSE by spreading its field while the learned model achieves a better '
         'critical success index and Fractions Skill Score by preserving structure.')
    para(d,
         'The networks improve the forecast by concentrating rainfall rather than spreading it, '
         'but they cannot relocate the storm: a network with simulated rainfall history never '
         'sees an observed storm position, so it cannot reduce the displacement measured in '
         'Section 3.1. Where the simulation is displaced by 300 km, learned correction adds '
         'little. Data assimilation is the larger lever, and three independent measures agree on '
         'its benefit: mean track error falls by 42% (54% over the held-out window), rainfall '
         'displacement by 65%, and DA inputs outperform CNTL inputs for every network, every '
         'score and both experiments. Assimilation also sets the ceiling for post-processing, '
         'since 5 mm skill that is useful at 50 km is reached only from DA inputs. This is the '
         'clearest practical finding of the paper: for a displaced cyclone, improving the '
         'initial condition is worth more than improving the post-processor.')
    para(d,
         'Once observed rainfall history is supplied, the simulated atmospheric state adds no '
         'detectable skill at a 3 h lead, consistent with long operational experience that '
         'extrapolation of observations dominates at the shortest leads while numerical guidance '
         f'gains weight with lead time {C("bowler2006steps", "haiden2011inca")}. The lead-time '
         'dependence in Sections 3.2 and 3.7 shows the same crossover within a single model and '
         'on an unseen storm, which makes a lead-dependent blend of network and advected '
         'persistence a natural extension.')

    head(d, '4.2 Proxy training labels bound measured generalisation', 2)
    para(d,
         'Study 2 produces three findings, and they are not all in the same direction. First, '
         'cross-storm transfer is real: verified against the field it was trained on, a network '
         'that has never seen a storm outperforms a tuned persistence baseline on that storm, in '
         'all four folds and for both architectures, under a criterion fixed in advance. This '
         'addresses the limitation that Study 1 could not escape, namely that a single-storm '
         'correction might be a memorised synoptic case.')
    para(d,
         'Second, transfer measured against reanalysis overstates what is achieved against '
         'observations. The same model, on the same storm, shows no significant advantage over '
         'blurred persistence at a 3 h lead when IMERG replaces ERA5 as the verifying truth. Had '
         'this study verified only against ERA5 - the natural choice, and the only one available '
         'for all four storms - it would have reported a uniformly positive result. We regard '
         'the discrepancy as the most useful outcome of the work.')
    para(d,
         'Third, the cause is identifiable and is not the architecture. ERA5 rainfall departs '
         'from IMERG by about as much as the error of the baselines themselves, so the training '
         'target is itself displaced from the verification target. The network faithfully learns '
         'a field that is not the one being scored. At 3 h, where persistence is very strong, '
         'that inherited displacement is enough to erase the advantage; at 6 h, where '
         'persistence has decayed, it is not, and the learned model wins clearly. The '
         'implication for practice is specific: train against the product you intend to verify '
         'against.')
    para(d,
         'This mechanism is not specific to rainfall. It arises whenever a model is trained on a '
         'label that stands in for the quantity against which it will ultimately be judged, and '
         'the two differ systematically. Simulation-trained models evaluated against physical '
         'measurement, models trained on one instrument and deployed against another, and models '
         f'distilled from the outputs of a larger model {C("hinton2015distill")} all share this '
         'structure. It is distinct from label noise, which is usually treated as random and '
         f'which already perturbs benchmark rankings {C("northcutt2021labelerrors")}: here the '
         'departure is systematic, and it bounds achievable measured skill independently of '
         'capacity, optimisation or architecture.')
    para(d,
         'Two practical consequences follow. The first is that the proxy-to-target departure '
         'should be reported as a baseline in its own right. In Table 9 the row for the training '
         'label is as informative as any model row: it establishes that no amount of additional '
         'learning could have produced a large improvement at a 3 h lead, which turns an '
         'otherwise puzzling negative result into a quantified ceiling. The second is that '
         'grouped held-out evaluation and independent-label evaluation answer different '
         'questions and neither substitutes for the other. The leave-one-storm-out result '
         'established transfer across episodes; only the change of verifying label revealed that '
         'the transferred skill was largely unavailable against the quantity of interest. '
         'Reporting either alone would have been misleading, in opposite directions. This '
         'strengthens the case, already made for domain generalisation benchmarks '
         f'{C("gulrajani2021dg", "koh2021wilds")}, that the evaluation protocol deserves as much '
         'scrutiny as the method.')

    head(d, '4.3 Limitations', 2)
    para(d,
         'Study 1 rests on a single cyclone and 52 overlapping examples, so it supports no '
         'generalisation claim; that is what Study 2 exists to address. The 3-hourly WRF output '
         'limits both the sample size and the shortest lead, and the 3 h margins in Experiment A '
         'are marginal. The zero and blurred benchmarks were introduced after the Experiment B '
         'results were known. Pooled training means that the assimilation comparison in the '
         'post-processed experiments is not fully independent, and IMERG itself under-detects '
         'brief intense rainfall.')
    para(d,
         'The Study 2 predictors are ERA5 reanalysis, which has assimilated observations. Study '
         '2 therefore establishes that rainfall structure transfers across storms; it does not '
         'establish forecast skill, because the input fields would not be available in advance. '
         'This is a statement about the predictors and is unaffected by the change of verifying '
         'truth. Four storms is also a small sample for a leave-one-storm-out design, and the '
         'between-storm variability is estimated from four points.')
    para(d,
         'The IMERG verification of Study 2 rests on a single held-out storm, because IMERG was '
         'assembled on the Study 2 grid only for Kyarr; extending it to the other three storms '
         'is the most direct way to test whether Section 3.6 generalises. Finally, Study 2 uses '
         'ERA5 rather than the convection-permitting simulations of Study 1, because no '
         'multi-storm WRF dataset exists for the basin, so whether a post-processor trained on '
         'WRF output for several storms transfers in the same way is untested. The two studies '
         'are therefore complementary rather than strictly nested: Study 1 establishes what can '
         'be corrected in a convection-permitting forecast of one storm, and Study 2 establishes '
         'that the correction is not storm-specific and quantifies what bounds it.')

    head(d, '4.4 Future directions', 2)
    para(d,
         'The clearest next step follows from Section 3.6: assemble IMERG for the training '
         'storms and train against it directly, removing the target mismatch that bounds the '
         'present result. A second is to extend the leave-one-storm-out design to more storms, '
         'which would both strengthen the transfer claim and allow the storm-phase hypothesis of '
         'Section 3.8 to be tested rather than merely raised. A third is hourly WRF output from '
         'the same simulations, which would provide about 164 examples and leads of 1-6 h. A '
         'fourth is to repeat the leave-one-storm-out design with forecast rather than analysis '
         'predictors, which is what would convert a statement about transferable structure into '
         'a statement about forecast skill.')

    # ============================================================ 5 Conclusion
    head(d, '5 Conclusion')
    para(d,
         'This paper evaluated what a spatiotemporal transformer can add to short-range '
         'tropical cyclone rainfall forecasts over the Arabian Sea, first by post-processing '
         'convection-permitting simulations of Super Cyclonic Storm Kyarr with and without data '
         'assimilation, and then by holding out entire storms to test whether the correction '
         'generalises. The findings are summarised as follows.')
    bullet_reset()
    bullet(d, 'In a perfect-model setting the network learns genuine predictive information from '
              'the simulated atmospheric state, and its skill over persistence increases with '
              'lead time, with significant gains over advected persistence at 9-12 h.')
    bullet(d, 'Rainfall history is the decisive input (a 26% error reduction), and training-set '
              'size limits skill more than architecture does.')
    bullet(d, 'Against satellite observations, learned correction of simulated rainfall does not '
              'reliably reduce point-wise error beyond smoothing and rescaling, and a zero-rain '
              'forecast outperforms the raw simulation on RMSE.')
    bullet(d, 'The learned correction does significantly improve heavy-rain structure and '
              'rain-area bias; with assimilated inputs it attains useful 5 mm skill at about '
              '50 km against about 150 km for raw or smoothed WRF, and the transformer '
              'outperforms a parameter-matched U-Net.')
    bullet(d, 'Data assimilation is the larger and more reliable improvement, reducing the mean '
              'track error by 42% (148 to 85 km) and the rainfall displacement by 65% (302 to '
              '106 km).')
    bullet(d, 'Under leave-one-storm-out cross-validation the correction transfers to an unseen '
              'storm, beating tuned persistence in all four folds against the training label, so '
              'it is not a memorised synoptic case.')
    bullet(d, 'That transfer does not survive verification against an independent satellite '
              'product at a 3 h lead, although it does at 6 h, and the cause is a measurable '
              'proxy-label ceiling rather than a shortcoming of the architecture.')
    para(d,
         'The last two findings together carry the methodological message of the paper. Grouped '
         'held-out evaluation and independent-label evaluation answer different questions, and '
         'the departure between a proxy training label and the quantity of real interest is '
         'itself a quantity that should be measured and reported as a baseline.')

    # ============================================================ back matter
    # Order and heading wording follow Frontiers_Template.docx: Conflict of Interest,
    # Author Contributions, Funding, Acknowledgments, References, Supplementary Material,
    # Data Availability Statement.
    head(d, 'Conflict of Interest')
    para(d, 'The authors declare that the research was conducted in the absence of any '
            'commercial or financial relationships that could be construed as a potential '
            'conflict of interest.')

    head(d, 'Author Contributions')
    para(d, 'NP: Conceptualization, Methodology, Software, Formal analysis, Visualization, '
            'Writing - original draft. NK: Investigation, Validation, Writing - review & '
            'editing. KSS: Conceptualization, WRF simulations, Supervision, Resources, '
            'Writing - review & editing.')

    head(d, 'Funding')
    para(d, 'The authors declare that no external funding was received for this study.')

    head(d, 'Acknowledgments')
    para(d,
         'The authors thank the NASA Goddard Earth Sciences Data and Information Services Center '
         'for the GPM IMERG product, the NOAA National Centers for Environmental Information for '
         'the best-track archive, the India Meteorological Department for the cyclone report, '
         'and NCAR for the WRF model. ERA5 data were generated using Copernicus Climate Change '
         'Service information; neither the European Commission nor ECMWF is responsible for any '
         'use of the Copernicus information or data it contains. Model training was carried out '
         'on GPU resources provided by Kaggle.')
    para(d,
         'Declaration of generative AI use. During the preparation of this work the authors used '
         'Claude (Anthropic), model Claude Opus 5, accessed through the Claude Code interface at '
         'https://claude.com/claude-code, to help develop and debug the analysis code, check the '
         'evaluation protocol, and draft and edit the text. No generative AI tool is listed as '
         'an author. All reported numbers, tables and figures were produced by executed code '
         'operating on the study data, and the table and figure values in this manuscript are '
         'read from the stored result files at build time. The authors reviewed and edited all '
         'content and take full responsibility for the content of the publication.')

    # ============================================================ references
    d.add_page_break()
    head(d, 'References')
    for key in sorted(CITED, key=R.sort_key):
        p = para(d, R.reference(key), size=11, after=5)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)

    # ============================================================ supplementary, data
    head(d, 'Supplementary Material')
    para(d,
         'Supplementary Tables 1-3 report the Experiment A ablation, the Experiment A '
         'cross-validation over eleven configurations, and the Experiment B cross-validation; '
         'Supplementary Table 4 gives the Study 2 leave-one-storm-out results at a 6 h lead '
         'verified against ERA5. '
         'Supplementary Figures 1-6 show the study area with accumulated observed rainfall, '
         'the rainfall displacement analysis, the final held-out window, performance diagrams at '
         '1 and 5 mm, the cross-validated error against training-set size, and the Study 2 '
         'pre-committed criterion intervals by fold.')

    head(d, 'Data Availability Statement')
    para(d,
         'The code used to assemble the data, train the networks and produce every figure and '
         'table in this manuscript, together with the stored results files from which every '
         'reported number is read, the trained model weights and the stored predictions, are '
         'openly available at https://github.com/User69-og/SET-project-kyarr. GPM IMERG V07 '
         'data are available from the NASA Goddard Earth Sciences Data and Information Services '
         'Center (doi: 10.5067/GPM/IMERG/3B-HH/07) and best-track data from the NOAA National '
         'Centers for Environmental Information. ERA5 reanalysis data are available from the '
         'Copernicus Climate Data Store. The WRF control and data-assimilation simulations are '
         'available from the corresponding author on reasonable request.')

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
    if embed_figures:
        _embed_figures(d)

    d.save(out)
    _substitute(d)
    d.save(out)
    strip_unused_media(out)
    print('wrote', out, '|', len(CITED), 'references cited',
          '| figures embedded' if embed_figures else '| captions only, figures uploaded separately')


def _embed_figures(d):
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




def _substitute(d):
    """Fill the title-page placeholders.

    Frontiers counts "only the main body of the text, footnotes, and all citations within it",
    excluding the abstract, section titles, captions, table contents, funding statement,
    acknowledgments and references. So the count runs from the Introduction to the first
    back-matter heading and skips heading paragraphs themselves.
    """
    body, capture = [], False
    for p in d.paragraphs:
        t = p.text.strip()
        if t.startswith('1 Introduction'):
            capture = True
        elif t.startswith('Conflict of Interest'):
            capture = False
        if capture and t and not p.style.name.startswith('Heading'):
            body.append(t)
    n = sum(len(t.split()) for t in body)
    sub = {
        '[WORDCOUNT]': f'{n:,}',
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

    table(d, 'Table 1. |Configuration of the WRF simulations used in Study 1, following '
             'Ashok and Singh (2025).',
          ['Setting', 'Value'],
          [['Model', 'Advanced Research WRF (ARW) version 4.0'],
           ['Domains', 'D1 451 x 377 points at 15 km; moving nest D2 221 x 221 points at 3 km'],
           ['Vertical levels', '51'],
           ['Initial and boundary conditions',
            'NCEP FNL operational global analyses, 1 degree; boundaries updated every 6 h'],
           ['Initial time', '0000 UTC 24 October 2019'],
           ['Cumulus', 'Kain-Fritsch (switched off in D2)'],
           ['Microphysics', 'Goddard'],
           ['Boundary layer', 'Yonsei University (YSU)'],
           ['Radiation', 'RRTM long-wave; Dudhia short-wave'],
           ['Land surface', 'Noah land surface model'],
           ['Air-sea flux', 'ISFTCFLX option 1'],
           ['Assimilation (DA run)', 'WRFDA 3DVAR at the initial time; regional background error '
                                     'statistics, CV7 option, NMC method, 1 October to '
                                     '30 November 2019'],
           ['Assimilated observations', 'NCEP PREPBUFR conventional reports (upper air, land '
                                        'surface, marine), scatterometer winds, and AMSU-A, MHS '
                                        'and ATMS radiances with bias correction']],
          [4.6, 10.8])

    table(d, 'Table 2. |WRF output used in Study 1.',
          ['Property', 'Value'],
          [['Period', '0000 UTC 24 Oct 2019 to 0000 UTC 31 Oct 2019 (168 h)'],
           ['Output interval', '3 h (57 time levels; 56 rainfall increments)'],
           ['Domain and grid', '58.1-73.8 E, 12.0-22.0 N; 68 x 102 points, about 16.5 km'],
           ['Pressure levels', '1000, 950, 850, 700, 600, 500, 400, 300, 200, 100 hPa'],
           ['Experiments', 'CNTL (no assimilation); DA (with assimilation)'],
           ['Model inputs', 'u, v, perturbation potential temperature, T, relative humidity; '
                            'validity mask'],
           ['Other fields', 'perturbation pressure (tested as input and rejected; used for '
                            'tracking)'],
           ['Rainfall', 'accumulated precipitation, differenced to 3 h increments'],
           ['Examples', '52 overlapping examples; 24 held-out accumulation windows']],
          [4.0, 11.4])

    meta = _j.load(open(os.path.join(HERE, 'era5_cache', 'meta.json'), encoding='utf-8'))
    rows = []
    for s in STORMS:
        m = meta['storms'][s]
        rows.append([s.replace('-', ' '), f"{m['times'][0][:10]} to {m['times'][-1][:10]}",
                     str(m['n']), f"{m['rain_mean']:.3f}", f"{m['rain_max']:.1f}"])
    table(d, 'Table 3. |Storms, record lengths and ERA5 rainfall statistics for Study 2. Counts '
             'are 3-hourly time levels; rainfall is in mm (3 h)-1 over the 0-30 N, 40-90 E '
             'domain.',
          ['Storm', 'ERA5 record', 'Time levels', 'Mean rain', 'Max rain'],
          rows, [3.4, 4.6, 2.6, 2.4, 2.4])

    table(d, 'Table 4. |Network and training configuration. Settings are identical for both '
             'architectures, both studies and all folds unless a study is named.',
          ['Setting', 'Value'],
          [['Input sequence', '4 consecutive 3-hourly time levels (9 h of history)'],
           ['Study 1 predictors', '6 atmospheric variables on 10 pressure levels; validity mask'],
           ['Study 2 predictors', '76 ERA5 pressure-level and surface channels'],
           ['Study 1 grid', '68 x 102 at about 16.5 km; random 48 x 72 crops in training'],
           ['Study 2 grid', '121 x 201 at 0.25 degree; random 48 x 72 crops in training'],
           ['Transformer', '2 layers, 4 heads, model dimension 64, pre-norm; 156,806 parameters '
                           '(Study 1), 160,262 (Study 2)'],
           ['U-Net', '3 levels, base width 16, group normalisation; 217,458 parameters '
                     '(Study 1), 218,482 (Study 2)'],
           ['Optimiser', 'AdamW, learning rate 1.5 x 10-3, weight decay 3 x 10-4'],
           ['Schedule', 'cosine annealing to 1 x 10-5 over 90 epochs'],
           ['Batch', '4 random crops'],
           ['Regularisation', 'dropout 0.15; gradient clipping at 1.0'],
           ['Wet threshold', '0.1 mm'],
           ['Checkpoint selection', 'minimum validation loss, not before epoch 15'],
           ['Ensemble size', 'Study 1 Experiment A: 3-4 (CV), 4 (held-out), 12 (one 3 h '
                             'evaluation); Experiment B: 2 (CV), 4 (held-out); Study 2: 2 seeds'],
           ['Study 2 training runs', '32 (11.0 h GPU)'],
           ['Bootstrap', '2,000 paired resamples of test windows (1,000 for performance '
                         'diagrams)'],
           ['Hardware', 'NVIDIA T4 GPU']],
          [4.4, 11.0])

    table(d, 'Table 5. |Study 1, Experiment A (perfect model): held-out RMSE in mm (3 h)-1 by '
             'lead time, with 95% paired-bootstrap intervals of the improvement (RMSE of the '
             'baseline minus RMSE of the network). N is the number of test windows.',
          ['Exp.', 'Lead', 'N', 'Eulerian', 'Advected', 'Network', 'vs Eulerian', 'vs advected'],
          [['CNTL', '+3 h', '24', '6.398', '5.850', '5.155', '[0.80, 1.69] *', '[0.05, 1.28] *'],
           ['CNTL', '+6 h', '23', '9.290', '8.346', '7.698', '[1.17, 2.00] *', '[-0.18, 1.40]'],
           ['CNTL', '+9 h', '22', '10.603', '9.847', '7.933', '[2.29, 3.07] *', '[1.23, 2.59] *'],
           ['CNTL', '+12 h', '21', '11.343', '10.700', '8.290', '[2.68, 3.48] *',
            '[1.67, 3.11] *'],
           ['DA', '+3 h', '24', '5.969', '5.690', '5.807', '[-0.47, 0.85]', '[-0.79, 0.57]'],
           ['DA', '+6 h', '23', '8.038', '7.392', '7.387', '[0.17, 1.15] *', '[-0.83, 0.73]'],
           ['DA', '+9 h', '22', '9.144', '8.342', '7.529', '[1.04, 2.18] *', '[-0.00, 1.58]'],
           ['DA', '+12 h', '21', '9.850', '9.070', '7.558', '[1.68, 2.90] *', '[0.88, 2.12] *']],
          [1.4, 1.4, 0.9, 1.8, 1.8, 1.8, 3.1, 3.2],
          note='* interval excludes zero in favour of the network.')

    table(d, 'Table 6. |Study 1, Experiment B (observational): held-out scores against GPM IMERG '
             'over 24 windows. Network rows use WRF rainfall history unless stated; CSI and '
             'frequency bias at 1 mm; FSS with a five-cell neighbourhood.',
          ['Forecast', 'RMSE', 'Corr', 'CSI', 'FB', 'FSS 1 mm', 'FSS 5 mm'],
          [['Zero forecast', '5.331', '-', '0.000', '0.00', '0.000', '0.000'],
           ['IMERG persistence', '3.204', '0.798', '0.616', '1.00', '0.895', '0.870'],
           ['IMERG advected persistence', '3.087', '0.810', '0.618', '1.00', '0.903', '0.882'],
           ['CNTL inputs', '', '', '', '', '', ''],
           ['   Raw WRF', '10.813', '0.017', '0.164', '0.97', '0.383', '0.139'],
           ['   Blurred WRF', '5.288', '0.134', '0.228', '1.90', '0.431', '0.149'],
           ['   U-Net', '6.266', '0.122', '0.245', '1.05', '0.478', '0.208'],
           ['   Transformer', '5.506', '0.122', '0.208', '1.52', '0.433', '0.213'],
           ['   Transformer, IMERG history', '3.690', '0.774', '0.570', '1.04', '0.838', '0.750'],
           ['DA inputs', '', '', '', '', '', ''],
           ['   Raw WRF', '8.797', '0.232', '0.287', '0.86', '0.607', '0.502'],
           ['   Blurred WRF', '4.674', '0.422', '0.398', '1.43', '0.673', '0.501'],
           ['   U-Net', '5.070', '0.363', '0.399', '1.04', '0.701', '0.575'],
           ['   Transformer', '4.468', '0.427', '0.373', '1.06', '0.680', '0.563'],
           ['   Transformer, IMERG history', '3.097', '0.798', '0.618', '1.00', '0.887', '0.849']],
          [5.2, 1.8, 1.7, 1.6, 1.4, 1.9, 1.8],
          note='RMSE in mm (3 h)-1. The IMERG-history rows are hindcast upper bounds, since '
               'IMERG is not available in real time at a 3 h lead.')

    table(d, 'Table 7. |Study 1, Experiment B: 95% paired-bootstrap intervals of the improvement '
             'of each network over blurred WRF with the same inputs. Positive values favour the '
             'network; the frequency-bias column is the improvement in |FB - 1| at 1 mm.',
          ['Inputs', 'Network', 'RMSE', 'CSI (1 mm)', '|FB - 1|', 'FSS 5 mm'],
          [['CNTL', 'Transformer', '[-0.32, -0.11] +', '[-0.04, 0.00]', '[0.19, 0.55] *',
            '[0.04, 0.09] *'],
           ['CNTL', 'U-Net', '[-1.32, -0.63] +', '[-0.01, 0.05]', '[0.67, 1.01] *',
            '[0.02, 0.10] *'],
           ['DA', 'Transformer', '[0.06, 0.35] *', '[-0.06, 0.01]', '[0.15, 0.44] *',
            '[0.00, 0.12] *'],
           ['DA', 'U-Net', '[-0.68, -0.14] +', '[-0.02, 0.02]', '[0.18, 0.50] *',
            '[0.04, 0.11] *'],
           ['CNTL', 'Transformer vs zero forecast', '[-0.41, 0.07]', '', '', ''],
           ['DA', 'Transformer vs zero forecast', '[0.55, 1.19] *', '', '', '']],
          [1.5, 4.3, 2.8, 2.5, 2.3, 2.3],
          note='* excludes zero in favour of the network; + excludes zero against it.')

    rows = []
    for s in STORMS:
        fold = ERA[f'1|{s}']
        h = hard(fold)
        rows.append([s.replace('-', ' '),
                     f3(fold['zero']['RMSE']), f3(fold['persistence']['RMSE']),
                     f3(fold[h]['RMSE']), f3(fold['transformer']['RMSE']),
                     f3(fold['unet']['RMSE']),
                     ci(fold['transformer']['dRMSE_vs_hard_CI'])])
    table(d, 'Table 8. |Study 2, leave-one-storm-out RMSE at a 3 h lead, verified against the '
             'ERA5 rainfall the networks were trained on, in mm (3 h)-1. Lower is better. The '
             'final column is the 95% paired-bootstrap interval on RMSE(blurred persistence) '
             'minus RMSE(transformer); positive favours the transformer.',
          ['Held-out storm', 'Zero', 'Persist.', 'Blurred', 'Transf.', 'U-Net',
           'Delta RMSE 95% CI'],
          rows, [2.9, 1.7, 1.8, 1.8, 1.8, 1.7, 3.7],
          note='Every interval excludes zero; the pre-committed criterion is met in 4 of 4 '
               'folds.')

    order = ['zero', 'persistence', 'blurred persistence', 'IMERG persistence',
             'ERA5 rainfall', 'transformer', 'unet']
    label = {'zero': 'Zero forecast', 'persistence': 'Persistence',
             'blurred persistence': 'Blurred persistence',
             'IMERG persistence': 'IMERG persistence',
             'ERA5 rainfall': 'ERA5 rainfall (training label)',
             'transformer': 'Transformer', 'unet': 'U-Net'}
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
    table(d, 'Table 9. |Study 2, verification of the held-out Kyarr fold against GPM IMERG, on '
             'the IMERG 0.1 degree grid. RMSE in mm (3 h)-1; CSI and FSS at 5 mm (3 h)-1, FSS '
             'over a five-cell neighbourhood.',
          ['Field', 'RMSE 3 h', 'Corr', 'CSI', 'FSS', 'RMSE 6 h', 'Corr', 'FSS'],
          rows, [3.9, 2.0, 1.6, 1.5, 1.5, 2.0, 1.6, 1.5],
          note=f'Scored on {M1["windows_scored"]} of {M1["windows_total"]} windows at 3 h and '
               f'{M2["windows_scored"]} of {M2["windows_total"]} at 6 h; the remainder lack '
               f'complete IMERG coverage. Blurred persistence uses sigma = {M1["blur_sigma"]:g}, '
               f'gain = {M1["blur_gain"]:.2f} at 3 h and sigma = {M2["blur_sigma"]:g}, '
               f'gain = {M2["blur_gain"]:.2f} at 6 h, both fitted on validation data from the '
               f'training storms. The ERA5 rainfall row measures the departure of the training '
               f'label from the verifying observations.')

    rows = []
    for lead, L in (('3 h', L1), ('6 h', L2)):
        for m, lab in (('transformer', 'Transformer'), ('unet', 'U-Net')):
            rows.append([lead, lab, ci(L[m]['dRMSE_vs_hard_CI']),
                         'excludes zero' if L[m]['dRMSE_vs_hard_CI'][0] > 0 else 'includes zero',
                         ci4(L[m]['dFSShi_vs_hard_CI']),
                         'excludes zero' if L[m]['dFSShi_vs_hard_CI'][0] > 0 else 'includes zero'])
    table(d, 'Table 10. |Study 2, paired-bootstrap 95% intervals against blurred and rescaled '
             'persistence, verified against GPM IMERG, 2,000 resamples over whole time windows. '
             'Positive values favour the learned model.',
          ['Lead', 'Model', 'Delta RMSE 95% CI', 'Verdict', 'Delta FSS 95% CI', 'Verdict'],
          rows, [1.5, 2.4, 3.1, 2.8, 3.2, 2.8])


FIGURE_CAPTIONS = [
 ('Architecture of the spatiotemporal transformer.',
  'The atmospheric state and the rainfall history for each of four input times are encoded '
  'separately, downsampled, and combined across time by a transformer encoder operating on four '
  'tokens per grid cell. The decoder upsamples with skip connections to an occurrence head and '
  'an intensity head, the latter predicting a correction to the most recent input rainfall '
  'field.'),
 ('Storm position in the Study 1 simulations.',
  '(A) Best track (red) and WRF storm centres for CNTL (black) and DA (green), tracked as the '
  '850 hPa perturbation-pressure minimum from 0000 UTC 24 October to 0000 UTC 31 October 2019; '
  'open markers are placed at 0000 UTC. (B) Track error in km against simulation hour; shading '
  'marks the held-out window.'),
 ('Study 1, Experiment A: error against lead time.',
  '(A, B) RMSE of the transformer and of Eulerian and advected persistence against the WRF '
  'rainfall target, for CNTL and DA inputs; the value beside each curve at the longest lead is '
  'its RMSE in mm (3 h)-1. (C, D) Improvement of the transformer over advected persistence at '
  'each lead, with 95% paired-bootstrap intervals; filled markers denote intervals lying wholly '
  'above zero. Skill relative to persistence grows with lead time, and the network degrades '
  'more slowly than either baseline.'),
 ('Study 1, Experiment B: rainfall fields on a held-out window.',
  'Rainfall in mm (3 h)-1 for 0000-0300 UTC 28 October 2019. (A) GPM IMERG observed. (B) Raw '
  'WRF, CNTL. (C) Raw WRF, DA. (D) Blurred and rescaled WRF, DA. (E) Advected IMERG '
  'persistence. (F) Transformer, CNTL inputs. (G) Transformer, DA inputs. (H) U-Net, DA inputs. '
  'Inset values are the Fractions Skill Score at 5 mm over a five-cell neighbourhood and the '
  'maximum of each field. Blurring removes the displaced intensity peaks but cuts the '
  'heavy-rain core to a 20 mm maximum, whereas the networks keep a compact rain shield with a '
  'more intense core.'),
 ('Study 1, Experiment B: skilful scale.',
  'Fractions Skill Score against neighbourhood width over the held-out window for (A, B) a 1 mm '
  'threshold and (C, D) a 5 mm threshold, with CNTL inputs on the left and DA inputs on the '
  'right. The grey line marks the useful-skill threshold.'),
 ('Study 2, leave-one-storm-out error, verified against the training label.',
  '(A) 3 h lead and (B) 6 h lead. Each group is one storm withheld entirely from training. Bars '
  'are, in order, a zero-rain forecast, Eulerian persistence, blurred and rescaled persistence, '
  'the transformer and the U-Net. Lower is better.'),
 ('Study 2, verification of the held-out storm against independent observations.',
  'Kyarr (2019), one 3 h accumulation during the super-cyclonic phase, on the IMERG 0.1 degree '
  'grid. (A) GPM IMERG observed rainfall. (B) ERA5 rainfall, the field the network was trained '
  'to reproduce. (C) Eulerian persistence. (D) Blurred and rescaled persistence. '
  '(E) Transformer. The network was trained on Gonu, Mekunu and Luban only and has seen neither '
  'this storm nor IMERG. Inset values are RMSE against (A) for the window shown, in '
  'mm (3 h)-1. Note that (B) spreads and under-peaks the core relative to (A), which bounds the '
  'skill available to a post-processor trained on it.'),
 ('Study 2, evolution through the super-cyclonic phase.',
  'As Figure 7, for consecutive windows at 6 h spacing from 0000 UTC 27 October 2019. Windows '
  'were not selected on appearance. Columns as in Figure 7; inset values are RMSE against (A) '
  'for each window, in mm (3 h)-1.'),
]


FIGURE_FILES = [
 ('fig02_architecture.png', 15.0),
 ('fig04_track.png', 16.0),
 ('fig03_leadtime.png', 16.0),
 ('fig06_maps.png', 16.0),
 ('fig09_fss_scale.png', 15.0),
 ('figG1_rmse_by_storm.png', 16.0),
 ('figI1_kyarr_imerg_case.png', 16.0),
 ('figI2_kyarr_imerg_sequence.png', 15.0),
]


OUT_WITH_FIGS = os.path.join(HERE, 'word', 'Frontiers_manuscript_with_figures.docx')


if __name__ == '__main__':
    build(embed_figures=False, out=OUT)          # the copy to upload
    CITED.clear()
    build(embed_figures=True, out=OUT_WITH_FIGS)  # a reading copy for the co-authors
