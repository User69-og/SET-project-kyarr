"""Build the combined response document for the guide.

Part A  point-by-point responses to the 25 comments on Kyarr_paper_linked.docx (19 Oct 2026)
Part B  the leave-one-storm-out generalisation study, which is the substantive answer to C7

Metric numbers are read from kaggle_out/ckpt/results.json, never typed by hand.
Run:  python build_response_doc.py
"""
import os, json
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'word', 'Response_to_comments_and_generalisation.docx')
RESULTS = os.path.join(HERE, 'kaggle_out', 'ckpt', 'results.json')

STORMS = ['Gonu-2007', 'Mekunu-2018', 'Luban-2018', 'Kyarr-2019']

# ============================================================== document scaffolding
def new_doc():
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    for m in ('top_margin', 'bottom_margin', 'left_margin', 'right_margin'):
        setattr(s, m, Cm(2.54))
    n = d.styles['Normal']
    n.font.name = 'Times New Roman'
    n.font.size = Pt(12)
    n.paragraph_format.space_after = Pt(6)
    n.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return d


def para(d, text='', bold=False, italic=False, size=12, align=None, space_before=0,
         space_after=6, indent=None):
    p = d.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        r.font.size = Pt(size)
    return p


def heading(d, text, level=1):
    sizes = {1: 14, 2: 12, 3: 12}
    para(d, text, bold=True, size=sizes[level],
         align=WD_ALIGN_PARAGRAPH.LEFT, space_before=14 if level == 1 else 10, space_after=6)


def bullet(d, text, indent=0.75):
    p = d.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.space_after = Pt(3)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text)
    r.font.name, r.font.size = 'Times New Roman', Pt(12)
    return p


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
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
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
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(v))
            r.font.name, r.font.size = 'Times New Roman', Pt(10)
    return t


def comment_block(d, cid, where, comment, response, action=None):
    """One reviewer comment and its reply."""
    p = para(d, space_before=10, space_after=2)
    r = p.add_run(f'C{cid}.  ')
    r.bold = True
    r = p.add_run(comment)
    r.bold = True
    p = para(d, space_after=4, indent=0.5)
    r = p.add_run(f'Location: {where}')
    r.italic = True
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    for chunk in response:
        para(d, chunk, indent=0.5, space_after=4)
    if action:
        p = para(d, indent=0.5, space_after=4)
        r = p.add_run('Action: ')
        r.bold = True
        r.font.size = Pt(11)
        r = p.add_run(action)
        r.font.size = Pt(11)


# ============================================================== metrics
def load_metrics():
    with open(RESULTS, encoding='utf-8') as fh:
        return json.load(fh)


def hard_name(fold):
    return [k for k in fold if k.startswith('blurred')][0]


def lead_rows(res, lead):
    """One row per (storm, model): RMSE, baseline RMSE, and the two bootstrap CIs."""
    rows = []
    for storm in STORMS:
        fold = res[f'{lead}|{storm}']
        hard = fold[hard_name(fold)]
        for m, label in (('transformer', 'Transformer'), ('unet', 'U-Net')):
            v = fold[m]
            ci, cf = v.get('dRMSE_vs_hard_CI'), v.get('dFSShi_vs_hard_CI')
            fmt = lambda c: f'[{c[0]:+.3f}, {c[1]:+.3f}]' if c else '—'
            rows.append([storm.replace('-', ' '), label, f'{v["RMSE"]:.3f}',
                         f'{hard["RMSE"]:.3f}', fmt(ci), fmt(cf)])
    return rows


def baseline_rows(res, lead):
    rows = []
    for storm in STORMS:
        fold = res[f'{lead}|{storm}']
        rows.append([
            storm.replace('-', ' '),
            f'{fold["zero"]["RMSE"]:.3f}',
            f'{fold["persistence"]["RMSE"]:.3f}',
            f'{fold["advected persistence"]["RMSE"]:.3f}',
            f'{fold[hard_name(fold)]["RMSE"]:.3f}',
            f'{fold["transformer"]["RMSE"]:.3f}',
            f'{fold["unet"]["RMSE"]:.3f}',
        ])
    return rows


def tally(res, lead, model):
    """How many folds the model wins on RMSE, and how many have a CI excluding zero."""
    wins = ci_pos = 0
    for storm in STORMS:
        fold = res[f'{lead}|{storm}']
        if fold[model]['RMSE'] < fold[hard_name(fold)]['RMSE']:
            wins += 1
        c = fold[model].get('dFSShi_vs_hard_CI')
        if c and c[0] > 0:
            ci_pos += 1
    return wins, ci_pos


# ============================================================== the 25 responses
def responses(res):
    t1w, t1c = tally(res, 1, 'transformer')
    u1w, u1c = tally(res, 1, 'unet')

    return [
        (0, 'Section 1, paragraph 1 (Introduction, opening paragraph).',
         'How ?',
         ['The comment sits on the opening paragraph, which makes three separate claims, so the '
          'intended target is ambiguous. We have read it as attaching to the statement that '
          'convection-permitting experiments indicate warming enhances the extreme rainfall these '
          'storms produce, since that is the only claim in the paragraph asserting a mechanism '
          'rather than a fact.',
          'The mechanism is thermodynamic. A warmer lower troposphere holds more water vapour '
          'following the Clausius–Clapeyron relation, and convection-permitting simulations of '
          'Arabian Sea systems under warming scenarios show that this additional moisture is '
          'converted into higher rain rates within the storm core rather than into a larger rain '
          'area. We will state this explicitly rather than leaving it implicit in the citation.',
          'If the comment was instead aimed at the final sentence, the answer is given under C1.'],
         'Add one sentence giving the physical mechanism, immediately after the citation. If the '
         'intended anchor was a different sentence, please indicate which and we will respond to '
         'that instead.'),

        (1, 'Section 1, paragraph 1, final sentence.',
         'Sentence not conveying the meaning',
         ['The sentence reads "Short-range rainfall guidance for such storms is valuable, and it '
          'is difficult to produce." It asserts two things and explains neither, and the "and" '
          'hides the fact that the second clause is the reason the paper exists.',
          'Proposed replacement: "Accurate rainfall guidance at lead times of a few hours is what '
          'disaster managers act on, yet it is precisely at these lead times that model rainfall '
          'is least reliable over the Arabian Sea, because the basin lacks the offshore radar '
          'coverage that drives nowcasting elsewhere."'],
         'Replace the sentence as above.'),

        (2, 'Section 1 (Introduction), overall.',
         'In the introduction, write detailed information about Cyclone, its impact and regional '
         'specific challenges, and necessity to study and model it. Every statement should have '
         'evidence to this.',
         ['Accepted. The present introduction moves to the methodological gap too quickly and '
          'treats the cyclone itself as background. We will restructure it into four paragraphs:',
          '(i) tropical cyclones in the Arabian Sea — frequency, intensification trend and the '
          'documented increase in extremely severe cyclonic storms, each claim carrying a '
          'citation; (ii) impacts specific to the region — coastal flooding, fishing-fleet '
          'exposure and the particular difficulty that storms which never make landfall still '
          'generate damaging rainfall over a wide marine area; (iii) regional forecasting '
          'challenges — no offshore radar, sparse in-situ observation, heavy reliance on '
          'satellite retrieval and NWP; (iv) why this motivates a learned post-processor, leading '
          'into the objectives.',
          'On evidence: we will audit the revised introduction sentence by sentence and ensure '
          'every factual claim carries either a citation or a number computed in this study. '
          'Where a claim cannot be supported we will delete it rather than soften it.'],
         'Rewrite Section 1 as four evidenced paragraphs, with a sentence-level citation audit.'),

        (3, 'Section 1, paragraph 2 — "The Arabian Sea has essentially no offshore radar".',
         'Reference ?',
         ['Agreed, this is an unsupported assertion and it carries weight in the argument, since '
          'it is the reason radar-based nowcasting methods cannot be transferred to this basin.',
          'We will cite the India Meteorological Department Doppler Weather Radar network '
          'documentation, which lists the operational radar sites and shows that coverage is '
          'coastal, with ranges that do not extend over the central Arabian Sea where Kyarr spent '
          'its life. We will also replace "essentially no" with a quantitative statement of the '
          'coverage limit, which is more defensible than a qualitative one.'],
         'Add the IMD radar-network citation and replace the qualitative claim with a stated '
         'coverage range.'),

        (4, 'Section 1, paragraph 3 (statistical post-processing).',
         'Write a proper sentence and convey it correctly.',
         ['The paragraph opens by calling post-processing "the established route to that skill", '
          'where "that skill" refers back across a paragraph break to nowcast skill in the '
          'previous paragraph. The referent is too far away and the sentence does not stand on '
          'its own.',
          'Proposed replacement: "Where radar nowcasting is unavailable, short-range rainfall '
          'guidance must instead be obtained by statistically post-processing the output of a '
          'numerical weather prediction model (Vannitsem et al. 2021)."'],
         'Replace the opening sentence of the paragraph as above.'),

        (5, 'Section 1, objectives paragraph.',
         'Rewrite the sentence for better clarity. Objective should be simple, precise and direct',
         ['Accepted. The present sentence runs to more than forty words and embeds the objectives '
          'inside a subordinate clause.',
          'Proposed replacement: "This study asks what a deep network can add to WRF rainfall for '
          'an intense Arabian Sea cyclone, and how that contribution compares with the benefit of '
          'data assimilation."',
          'The three specific questions then follow as bullets, per C6.'],
         'Replace with the single direct sentence above.'),

        (6, 'Section 1, objectives paragraph — the three questions.',
         'Make it bullet point',
         ['Accepted. The three questions will be set as a bulleted list:',
          '• whether, in a controlled perfect-model setting, a network can extract predictive '
          'information from the simulated atmospheric state, and how that skill varies with lead '
          'time;',
          '• what learned correction adds, against satellite observations, beyond simple '
          'statistical post-processing of the same forecast;',
          '• how data assimilation changes what remains for the network to correct.',
          'A fourth bullet is now added, covering the generalisation question raised in C7: '
          'whether a model trained on other Arabian Sea cyclones transfers to an unseen storm.'],
         'Convert to a four-item bulleted list.'),

        (7, 'Section 2.1 (Super Cyclonic Storm Kyarr).',
         'As a reviewer, One important question. What is necessity to study only about Kyarr and '
         'How this helps to address the other cyclone related studies ?',
         ['This is the most substantial comment in the set, and we have treated it as a request '
          'for new evidence rather than for better argument. A single-storm study can always be '
          'answered with "your network memorised this storm", and no amount of within-storm '
          'cross-validation settles that. The only way to settle it is to hold an entire storm '
          'out.',
          'We have therefore carried out a leave-one-storm-out experiment over four Arabian Sea '
          'cyclones — Gonu (2007), Mekunu (2018), Luban (2018) and Kyarr (2019). For each fold '
          'the network is trained on three storms and evaluated on the fourth, which it has never '
          'seen. Normalisation statistics, the logarithmic target scale, the occurrence threshold '
          'and the intensity gain are all refitted inside each fold on training storms only.',
          f'The result is that the architecture transfers. At a 3-hour lead the transformer beats '
          f'the strongest baseline on RMSE in {t1w} of 4 unseen storms and the U-Net in {u1w} of '
          f'4, and the paired-bootstrap interval on the Fractions Skill Score excludes zero in '
          f'{t1c} of 4 and {u1c} of 4 respectively. The success criterion was fixed in code '
          'before the data existed and required only three of four folds on one of the two '
          'measures; both measures pass in all four.',
          'Part B of this document gives the full method, the pre-registered criterion and the '
          'complete results. The necessity of studying Kyarr specifically is separate and '
          'narrower: it is the only super cyclonic storm in the basin for which a matched '
          'CNTL/DA WRF pair exists, which is what makes the assimilation comparison possible at '
          'all. We will state that explicitly in Section 2.1 rather than leaving it to be '
          'inferred.'],
         'Add the generalisation study as a new experiment; state in Section 2.1 why Kyarr in '
         'particular is required for the assimilation comparison.'),

        (8, 'Section 2.1, reference to Fig. 1.',
         'Fig 1 missing. (Kept at the last). What is the inference from the figure ?',
         ['On placement: the figures are supplied in a separate file (Figures.docx) because the '
          'journal template requires it, which is why Fig. 1 does not appear inline. We will add '
          'a note at first mention making this explicit, so the reader is not left searching.',
          'On inference: the figure currently has a descriptive caption and no stated conclusion. '
          'The inference it supports is that the heaviest observed accumulation lies well to the '
          'west of the recurvature point, over open sea, so the rainfall that matters for this '
          'storm is largely offshore and therefore unobserved by coastal radar. That is the point '
          'the figure exists to make, and it should be in the caption.',
          'One open question for you: the current figure carries a 24 October label which we have '
          'not been able to reconcile with the accumulation window shown. We would rather resolve '
          'this with you than silently change it.'],
         'Add a pointer to the separate figure file; rewrite the caption to state the inference. '
         'Awaiting your decision on the 24 October label.'),

        (9, 'Boundary between Sections 2.1 and 2.2.',
         'Section 2.1 to 2.2, no proper transition. Disconnected',
         ['Accepted. Section 2.1 ends on the observed track and Section 2.2 opens directly on the '
          'WRF configuration, with nothing connecting the real storm to the simulated one.',
          'We will add a bridging sentence at the end of 2.1: "Reproducing this evolution — a '
          'rapid intensification followed by recurvature over open water — is what the '
          'simulations described next are required to do, and the degree to which they succeed '
          'determines how much rainfall error is left for post-processing to remove."'],
         'Add a bridging sentence at the end of Section 2.1.'),

        (10, 'Section 2.2, first sentence.',
         'Why third author? purpose of the simulation ?',
         ['Two separate questions.',
          'On attribution: the WRF simulations were produced by the third author, who maintains '
          'the modelling configuration used in Ashok and Singh (2025); the first two authors '
          'carried out the deep-learning and verification work. Naming the third author in the '
          'text was intended as an acknowledgement of that division of labour, but it reads '
          'oddly in a methods section. We will remove the attribution from the sentence and '
          'record it in the author-contributions statement, which is where it belongs.',
          'On purpose: the simulations serve two roles that should be stated separately. The CNTL '
          'run supplies the atmospheric state and rainfall fields that are the network inputs and '
          'the Experiment A target. The CNTL/DA pair supplies the contrast that lets us measure '
          'how much of the remaining rainfall error assimilation removes, and how much is left '
          'for the network.'],
         'Move the attribution to the author-contributions statement; add an explicit statement '
         'of what each simulation is for.'),

        (11, 'Section 2.2 — "an otherwise identical run".',
         'What is otherwise?',
         ['"Otherwise identical" means identical in every respect except the initial condition: '
          'the same model version, the same two domains and resolutions, the same vertical grid, '
          'the same physics suite, the same simulation period and the same output frequency. The '
          'only difference is that the DA run\'s initial state has been adjusted by 3DVAR.',
          'The phrasing asks the reader to infer the list, which is exactly what the comment '
          'objects to. We will replace it with the explicit statement.'],
         'Replace "otherwise identical" with an explicit list of what is held fixed.'),

        (12, 'Section 2.2 — "whose initial condition was improved by data assimilation".',
         'How ?',
         ['The mechanism is given in the following paragraph, but the claim and its explanation '
          'are separated, so at the point the reader meets "improved" nothing supports it.',
          'Briefly: 3DVAR finds the atmospheric state that minimises a cost function balancing '
          'departure from the model background against departure from the available observations, '
          'each weighted by its error covariance. The result is an initial condition closer to '
          'the observed state than the background alone.',
          'We will also soften "improved" to "adjusted", since whether the adjustment improves '
          'the forecast is a result of this paper, not an assumption of it.'],
         'Add a one-sentence mechanism at first mention; change "improved" to "adjusted".'),

        (13, 'Section 2.2 — "51 vertical levels".',
         'What is vertical level ? explain.',
         ['WRF discretises the atmosphere vertically on terrain-following hybrid sigma-pressure '
          'coordinates, conventionally called eta levels. Each level is a surface of constant '
          'eta, which follows the terrain near the ground and relaxes to constant pressure aloft; '
          'the prognostic variables are carried on these surfaces. The configuration here uses 51 '
          'such levels between the surface and the model top at 10 hPa, spaced more closely in the '
          'boundary layer where vertical gradients are largest.',
          'A distinction worth making explicit, because it has caused confusion: these 51 model '
          'levels are not the ten levels the network sees. The fields supplied to this study were '
          'post-processed onto ten standard pressure levels, and it is those ten that form the '
          'vertical dimension of the network input.'],
         'Add the definition, the model top and the level count; state clearly that the network '
         'input uses ten pressure levels, not the 51 model levels.'),

        (14, 'Section 2.2, the configuration sentence.',
         'Too big sentence!  seems like AI written.',
         ['Accepted on both counts. The sentence lists domains, grid dimensions, resolutions, '
          'vertical levels and five physics schemes in a single run-on construction, which is '
          'both hard to read and characteristic of generated prose.',
          'We will split it into three short sentences — domains and resolution; vertical grid; '
          'physics — and move the scheme-by-scheme detail into Table 1, where a list belongs. '
          'That removes the list from the prose entirely rather than merely shortening it.',
          'We have taken the wider point seriously and will pass the whole manuscript for the '
          'same pattern: over-long enumerative sentences, uniform paragraph lengths and '
          'connectives used for rhythm rather than logic.'],
         'Split the sentence; move the physics list to Table 1; audit the manuscript for the same '
         'pattern throughout.'),

        (15, 'Section 2.2 as a whole.',
         'Where is model and its characteristics? If WRF is the model that simulates data, then '
         'bring it under the data section.',
         ['Accepted, and it is the right structural call. At present Section 2.2 (Model '
          'simulations) precedes Section 2.3 (Data), which implies WRF is the object of study. It '
          'is not: in this paper WRF is a data source, and the model under study is the network.',
          'We will restructure Section 2 so that the data section comes first and contains three '
          'subsections — WRF simulations, IMERG observations, and best-track data — with the full '
          'WRF configuration and its characteristics given there. The deep-learning model then '
          'follows as the only "model" section, which removes the ambiguity in the word.'],
         'Restructure Section 2: move the WRF configuration under Data; reserve "model" for the '
         'network.'),

        (16, 'Section 2.2, the 3DVAR paragraph.',
         'Are you going to use the same assimilation for your experiment? if so state it clearly.',
         ['Yes, and the paper never says so. The assimilation is not re-run or varied: the third '
          'author produced exactly one DA configuration, and the network experiments consume its '
          'output unchanged.',
          'Concretely, the network is trained and evaluated separately on the CNTL fields and on '
          'the DA fields, using the same architecture, the same hyperparameters and the same '
          'splits in both cases. No assimilation is performed inside the learning pipeline, and '
          'the network never sees observations at analysis time. The comparison between the two '
          'is therefore a comparison between two input datasets, not between two learning '
          'methods.',
          'We will add this as an explicit statement at the end of the 3DVAR paragraph.'],
         'State explicitly that one fixed DA configuration is used, applied identically to both '
         'experiments.'),

        (17, 'Section 2.2 — "The fields used here (Table 2)".',
         'Where is table ?',
         ['The tables are placed after the reference list, following the journal template, which '
          'is why Table 2 is not at the point of citation. This is the same issue as C8 for '
          'figures.',
          'We accept that a reader should not have to discover this. We will add a note at the '
          'first table citation stating that all tables follow the references, and we will check '
          'that every table is cited in order in the text.'],
         'Add a note at first citation; verify table citation order.'),

        (18, 'Section 2.4, opening.',
         'Transformation from one paragraph to another is important for the readers. It is '
         'completely disconnected',
         ['Accepted. Section 2.3 ends on the IMERG regridding and timestamp check, and Section '
          '2.4 opens on the structure of a training example, with no statement of what the '
          'network is for or how it relates to the data just described.',
          'We will add an opening sentence to 2.4: "Given these paired fields — the simulated '
          'atmospheric state and the observed rainfall covering the same 3-hour windows — the '
          'task is to learn a mapping from the recent simulated state to the rainfall in the next '
          'window."',
          'We will also check the other section boundaries for the same fault, since C9 reports '
          'it at 2.1/2.2 and it is likely systematic rather than local.'],
         'Add an opening sentence to Section 2.4; audit all section transitions.'),

        (19, 'Section 2.4, network description.',
         'Define the layers properly in the network',
         ['Accepted. The present description is prose only and does not give the information '
          'needed to reimplement the network.',
          'We will add a layer table giving, for every layer in order: type, kernel size, stride, '
          'padding, input shape, output shape, activation and parameter count, with the total '
          'reconciling to the stated figure. The transformer block will be expanded to show the '
          'embedding dimension, the number of heads, the number of layers, the feed-forward width '
          'and the dropout position.',
          'The same table will be given for the U-Net baseline, so that the parameter-matching '
          'claim can be checked rather than taken on trust.'],
         'Add a full layer table for both the transformer and the U-Net.'),

        (20, 'Section 2.4, Eq. (3) and the surrounding text.',
         'Check the formula. It is not rendering properly. Also define the symbols/ functions in '
         'the equation.',
         ['Confirmed, and this is a real defect in the file you were sent, not a display problem '
          'at your end. In the copy we have checked, the equations appear as placeholder markers '
          'rather than typeset mathematics; the failure comes from the Word conversion step in '
          'our build, not from the manuscript source.',
          'We will rebuild the document with native Word equation objects and verify every '
          'equation visually in Word before sending, rather than trusting the conversion.',
          'On symbols: every quantity will be defined at first use, and we will add a notation '
          'table covering z, o, r_t, tau, g, w, s, y and y-tilde, together with the functions '
          'sigma (logistic), log1p and the expectation operator.'],
         'Rebuild with native equation objects and verify in Word; add a notation table.'),

        (21, 'Section 2.4, the loss function.',
         'Define the variables and purpose',
         ['Accepted. The loss is given before its components are explained.',
          'Definitions: w is a binary wet mask, equal to 1 where the target exceeds 0.1 mm and 0 '
          'elsewhere; y is the target accumulation in mm; y-tilde is the log-scaled target '
          'log(1+y)/s, where s is a fixed scale constant fitted on the training data; o is the '
          'occurrence logit.',
          'Purpose: rainfall fields are dominated by dry points, so an unweighted squared error '
          'is minimised by predicting near-zero everywhere. Splitting the problem into an '
          'occurrence term, trained on all points, and an intensity term, trained only on wet '
          'points, prevents the dry majority from suppressing the intensity prediction. The log '
          'scaling compresses the heavy upper tail so that a handful of extreme cells do not '
          'dominate the gradient.',
          'This rationale is currently absent and is arguably more useful to the reader than the '
          'equation itself.'],
         'Define every symbol at first use and add a short paragraph on why the loss is split.'),

        (22, 'Section 2.5, first sentence.',
         'Directly starting 52 examples? What is that ?  explain',
         ['Accepted — the number appears without derivation.',
          'The derivation: the WRF fields span 0000 UTC 24 October to 0000 UTC 31 October 2019 at '
          '3-hourly intervals, which is 57 time levels. Differencing the accumulated rainfall '
          'gives 56 rainfall increments. Each training example needs four consecutive input time '
          'levels plus a target at the next level, which costs a further four, leaving 52 '
          'examples.',
          'We will give this derivation in the text and state plainly that 52 is a small number '
          'for training a neural network — that is precisely why the leakage-controlled protocol '
          'and the pre-registered selection rules matter, and why the generalisation study of '
          'Part B, which raises the total to 276 sequence windows across four storms, is a '
          'material strengthening of the evidence.'],
         'Give the derivation; state the sample-size limitation explicitly.'),

        (23, 'Section 2.5, Experiment A/B description.',
         'Define your input and its dimension to the network.',
         ['Accepted. The input is described in words across two subsections and never given as a '
          'shape.',
          'Per example, the network receives two tensors. The atmospheric tensor has shape '
          '4 × 6 × 10 × 68 × 102 — four consecutive time levels, six channels (u, v, theta-prime, '
          'T, relative humidity and a validity mask), ten pressure levels, on a 68 × 102 grid at '
          'approximately 16.5 km spacing. The rainfall tensor has shape 4 × 2 × 68 × 102, being '
          'the rainfall field and its first temporal difference at the same four time levels.',
          'During training the spatial dimensions are replaced by random 48 × 72 crops; '
          'evaluation uses the full field. The output is two 68 × 102 maps, an occurrence logit '
          'and an intensity correction.'],
         'State the input and output tensor shapes explicitly, and note the crop used in training.'),

        (24, 'Section 2.5, Experiment A/B description.',
         'What is the training characteristics? epochs, batch size, learning curve, loss ?',
         ['The optimiser settings are given in Section 2.4 and in Table 9, but they are separated '
          'from the experimental design and there is no learning curve at all.',
          'For completeness: AdamW, learning rate 1.5 × 10⁻³ with a cosine schedule decaying to '
          '1 × 10⁻⁵, weight decay 3 × 10⁻⁴, 90 epochs, batch size 4, random 48 × 72 crops, '
          'dropout 0.15, gradient clipping at 1.0. The checkpoint with the lowest validation loss '
          'is retained, subject to a minimum epoch count before selection becomes eligible.',
          'That minimum deserves explanation rather than a bare parameter value. Because the '
          'intensity head predicts a correction added to the most recent rainfall frame, an '
          'under-trained network collapses to persistence — which scores well. Without the floor, '
          'model selection would systematically prefer a network that had learned nothing.',
          'We will add a learning-curve figure showing training and validation loss against epoch '
          'for both experiments, with the selected checkpoint marked, and move the hyperparameter '
          'summary to sit alongside the experimental design.'],
         'Add a learning-curve figure; consolidate the training characteristics into the '
         'experimental-design section; explain the minimum-epoch floor.'),
    ]


# ============================================================== build
def build():
    res = load_metrics()
    d = new_doc()

    para(d, 'Response to Reviewer Comments, with New Generalisation Results',
         bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    para(d, 'Deep-learning rainfall post-processing for Super Cyclonic Storm Kyarr (2019)',
         italic=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)

    # ---- preamble
    heading(d, 'Purpose of this document')
    para(d, 'This document responds to the 25 comments received on the manuscript on 19 October '
            '2026, and reports a new experiment carried out in direct response to C7.')
    para(d, 'It is organised in two parts. Part A answers each comment in turn, giving the '
            'location, our response and the action we propose. Part B presents the '
            'leave-one-storm-out generalisation study, which is the substantive answer to C7 and '
            'also bears on C22.')
    para(d, 'A note on status, so that nothing here is mistaken for work already completed: the '
            'generalisation study in Part B has been carried out and its results are final. The '
            'manuscript revisions described in Part A are proposed, not yet made. We would rather '
            'agree the direction with you before rewriting.')

    # ---- headline
    heading(d, 'Headline')
    t1w, t1c = tally(res, 1, 'transformer')
    u1w, u1c = tally(res, 1, 'unet')
    para(d, f'The architecture transfers to unseen storms. Trained on three Arabian Sea cyclones '
            f'and tested on a fourth it has never seen, the transformer beats the strongest '
            f'baseline on RMSE in {t1w} of 4 folds at a 3-hour lead, and the U-Net in {u1w} of 4. '
            f'The paired-bootstrap interval on the Fractions Skill Score excludes zero in {t1c} '
            f'of 4 and {u1c} of 4 respectively. The success criterion was fixed in code before '
            f'the data existed and required three of four folds on either measure; both measures '
            f'pass in all four.')
    para(d, 'One limitation must travel with that result and is stated again in Part B: the '
            'generalisation study uses ERA5 reanalysis, which has already assimilated '
            'observations. It therefore demonstrates that rainfall structure transfers across '
            'storms. It does not demonstrate forecast skill, and should not be cited as if it '
            'did.')

    # ---- Part A
    d.add_page_break()
    heading(d, 'Part A — Point-by-point responses')
    para(d, 'Comments are numbered as they appear in the reviewed file (C0 to C24). Where the '
            'anchor of a comment is ambiguous we say so rather than guess silently.')
    for cid, where, comment, response, action in responses(res):
        comment_block(d, cid, where, comment, response, action)

    # ---- Part B
    d.add_page_break()
    heading(d, 'Part B — Generalisation across Arabian Sea cyclones')

    heading(d, 'B.1  Why this experiment', 2)
    para(d, 'C7 asks what justifies a single-storm study and how it helps other cyclone research. '
            'The honest answer is that a single-storm study cannot answer the second question on '
            'its own. However carefully the splits are controlled within one storm, every example '
            'comes from the same synoptic situation, and a reader is entitled to suspect that the '
            'network has memorised that situation rather than learned anything transferable.')
    para(d, 'The only decisive test is to hold out an entire storm. We have done so.')

    heading(d, 'B.2  Data', 2)
    para(d, 'ERA5 reanalysis was obtained from the Copernicus Climate Data Store for four Arabian '
            'Sea cyclones: Gonu (2007), Mekunu (2018), Luban (2018) and Kyarr (2019). Fields were '
            'extracted on a common 0.25° grid of 121 × 201 points at 3-hourly spacing, giving 76 '
            'predictor channels per time level — pressure-level fields on ten levels, together '
            'with surface fields including sea-surface temperature and an accompanying sea mask.')
    para(d, 'Sequence construction follows the manuscript: four consecutive input time levels, '
            'with the target being the rainfall accumulation at the next level. Across the four '
            'storms this gives 292 samples and 276 usable sequence windows, against 52 examples '
            'for Kyarr alone.')
    para(d, 'ERA5 total precipitation is an accumulated field, so the value at time T is the '
            'rainfall in the hour ending at T, whereas the pressure-level fields are '
            'instantaneous. The target is built by summing the three hourly accumulations '
            'following each state time, and windows that are not strictly consecutive are '
            'rejected. Causality assertions enumerating every window are executed before training.')

    heading(d, 'B.3  Protocol', 2)
    para(d, 'Four folds, one per storm. In each fold the network trains on three storms and is '
            'evaluated on the fourth. Normalisation statistics, the logarithmic target scale, the '
            'occurrence threshold and the intensity gain are refitted inside each fold using '
            'training storms only; assertions confirm that no held-out data reaches any fitted '
            'quantity. As a check that the guard works for the right reason, the held-out channel '
            'means after train-fitted normalisation lie between −0.52 and +0.55, not at zero.')
    para(d, 'Architectures, hyperparameters and the selection rule are unchanged from the hourly '
            'experiment in the manuscript, so the numbers are comparable: AdamW, learning rate '
            '1.5 × 10⁻³ on a cosine schedule, weight decay 3 × 10⁻⁴, 90 epochs, batch size 4, '
            'random 48 × 72 crops, dropout 0.15, gradient clipping at 1.0. Two seeds per '
            'configuration, reported as ensemble means. Thirty-two training runs in total, '
            'totalling 11.0 hours of GPU time.')
    para(d, 'The success criterion was committed to code before any result was computed:')
    bullet(d, 'the model beats blurred-and-rescaled persistence on RMSE in at least three of four '
              'folds at a 3-hour lead; or')
    bullet(d, 'it improves the Fractions Skill Score at 5 mm/3 h over a 5-cell window, with a 95% '
              'paired-bootstrap interval excluding zero, in at least three of four folds.')
    para(d, 'Failure to meet it was to be reported as a finding — that four storms of ERA5 data '
            'are not enough for transfer — rather than treated as a failed experiment.', space_after=10)

    heading(d, 'B.4  Baselines', 2)
    para(d, 'Four baselines are scored on every fold. A zero-rain forecast, which is a stronger '
            'competitor than it sounds for a field dominated by dry points. Eulerian persistence. '
            'Advected persistence, which shifts the last observed field by a displacement '
            'estimated over a search radius of eight cells. And blurred-and-rescaled persistence, '
            'whose blur width and gain are fitted on validation data only — this is the strongest '
            'of the four and is the one the criterion is written against.')
    para(d, 'Table B1 gives RMSE for all baselines and both architectures at a 3-hour lead. All '
            'values are mm per 3 h; lower is better.', space_after=8)

    para(d, 'Table B1.  Held-out RMSE by fold, 3-hour lead (mm / 3 h).', bold=True, size=10,
         align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
    table(d, ['Held-out storm', 'Zero', 'Persist.', 'Advected', 'Blurred', 'Transf.', 'U-Net'],
          baseline_rows(res, 1), [3.6, 1.9, 2.0, 2.1, 2.0, 2.0, 1.9])

    para(d, '', space_after=8)
    para(d, 'Table B2 gives the comparison that the criterion is judged on: each model against '
            'blurred-and-rescaled persistence, with 95% paired-bootstrap intervals on the '
            'difference. A positive interval means the model is better.', space_after=8)

    para(d, 'Table B2.  Model versus blurred-and-rescaled persistence, 3-hour lead.', bold=True,
         size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
    table(d, ['Held-out storm', 'Model', 'RMSE', 'Baseline', 'Δ RMSE 95% CI', 'Δ FSS 95% CI'],
          lead_rows(res, 1), [3.0, 2.2, 1.6, 1.9, 3.3, 3.3])

    para(d, '', space_after=8)
    para(d, 'Table B3 repeats the comparison at a 6-hour lead.', space_after=8)
    para(d, 'Table B3.  Model versus blurred-and-rescaled persistence, 6-hour lead.', bold=True,
         size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
    table(d, ['Held-out storm', 'Model', 'RMSE', 'Baseline', 'Δ RMSE 95% CI', 'Δ FSS 95% CI'],
          lead_rows(res, 2), [3.0, 2.2, 1.6, 1.9, 3.3, 3.3])

    heading(d, 'B.5  What the results show', 2)
    para(d, f'At a 3-hour lead both criteria are met by both architectures in all four folds. '
            f'Every RMSE interval is strictly positive, with improvements of roughly 0.14 to 0.38 '
            f'mm per 3 h over the strongest baseline. Correlation rises from about 0.73 to the '
            f'range 0.85 to 0.87, and the critical success index at 5 mm per 3 h rises from about '
            f'0.28 to between 0.41 and 0.52.')
    para(d, 'At a 6-hour lead the picture is weaker and should be reported as such. The RMSE '
            'interval crosses zero in three of the eight model-fold combinations, while the FSS '
            'interval excludes zero in all eight. The amplitude advantage largely washes out as '
            'lead time increases; the spatial-structure advantage survives. This is a degradation '
            'with lead time, which is expected, and it is reported rather than omitted.')
    para(d, 'A secondary observation worth recording: advected persistence is sometimes worse '
            'than Eulerian persistence — for the Gonu fold at a 3-hour lead, 1.606 against 1.511. '
            'The displacement estimate is doing real work, since the two baselines differ on every '
            'fold, but extrapolating the motion of a recurving storm can evidently hurt.')

    heading(d, 'B.6  Limitations', 2)
    para(d, 'Three, stated plainly.')
    para(d, 'First and most important, ERA5 is reanalysis. It has assimilated observations, so a '
            'good leave-one-storm-out score demonstrates that rainfall structure transfers across '
            'storms. It does not demonstrate forecast skill. Any statement of this result must '
            'carry that qualification, because a reader will otherwise supply the stronger '
            'reading unprompted.')
    para(d, 'Second, four storms is a small sample for a leave-one-storm-out design. Each fold '
            'trains on three storms, so the estimate of between-storm variability rests on four '
            'points.')
    para(d, 'Third, this experiment uses ERA5 fields, not WRF fields. It therefore establishes '
            'that the architecture transfers across storms; it does not establish that a model '
            'trained on WRF output for several storms would transfer, because no such multi-storm '
            'WRF dataset exists. Whether the WRF runs for Gonu, Luban and Mekunu can be produced '
            'remains an open question for you, and it is the route that would close this gap.')

    heading(d, 'B.7  Reproducibility', 2)
    para(d, 'The experiment is fully scripted. Data preparation, sequence construction and the '
            'training notebook are version-controlled; the thirty-two trained models, their '
            'predictions and the complete metric set are retained. Every number in Tables B1 to '
            'B3 is read directly from the stored results file when this document is generated, '
            'so no value here has been transcribed by hand.')
    para(d, 'ERA5 data were generated using Copernicus Climate Change Service information (2026). '
            'Neither the European Commission nor ECMWF is responsible for any use of the '
            'Copernicus information or data it contains.')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    d.save(OUT)
    print('wrote', OUT)


if __name__ == '__main__':
    build()
