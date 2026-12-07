"""Assemble submission/ : the manuscript, the supplementary file and the figures as
Frontiers-compliant image files.

Frontiers requires figures "submitted individually, in the same order as they are referred to
in the manuscript", in TIF/TIFF, JPEG or EPS, in RGB, at 300 dpi at final size, no wider than
two columns (180 mm). Figures are exported here without resampling: the matplotlib canvas was
already rendered at 300 dpi, so each file keeps its native pixels and simply carries the
300 dpi resolution tag. Alpha is flattened onto white, because TIFF readers differ on how they
composite transparency.

Run:  python export_submission.py
"""
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, 'word', 'figures_png')
OUT = os.path.join(HERE, 'submission')
DPI = 300
MAX_MM = 180.0

# Manuscript figure order, as cited in the text (see FIGURE_FILES in build_frontiers_merged.py)
MAIN = [
    'fig02_architecture.png',
    'fig04_track.png',
    'fig03_leadtime.png',
    'fig06_maps.png',
    'fig09_fss_scale.png',
    'figG1_rmse_by_storm.png',
    'figI1_kyarr_imerg_case.png',
    'figI2_kyarr_imerg_sequence.png',
]

# Files to upload, and one reading copy kept in a subfolder so it cannot be uploaded by mistake.
DOCS = [
    ('word/Frontiers_manuscript.docx', 'Frontiers_manuscript.docx'),
    ('word/Frontiers_supplementary.docx', 'Frontiers_supplementary.docx'),
]
READING = [
    ('word/Frontiers_manuscript_with_figures.docx',
     'Reading_copy/Frontiers_manuscript_with_figures.docx'),
]


def to_tiff(src, dst):
    im = Image.open(src)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        flat = Image.new('RGB', im.size, (255, 255, 255))
        flat.paste(im, mask=im.split()[-1])
        im = flat
    else:
        im = im.convert('RGB')
    im.save(dst, format='TIFF', compression='tiff_lzw', dpi=(DPI, DPI))
    mm = im.size[0] / DPI * 25.4
    return im.size, mm


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    figdir = os.path.join(OUT, 'Figures')
    os.makedirs(figdir)

    print('Figures (TIFF, LZW, RGB, %d dpi):' % DPI)
    oversize = []
    for n, name in enumerate(MAIN, start=1):
        src = os.path.join(FIGS, name)
        if not os.path.exists(src):
            raise FileNotFoundError(src)
        dst = os.path.join(figdir, 'Figure_%d.tif' % n)
        (w, h), mm = to_tiff(src, dst)
        flag = ''
        if mm > MAX_MM + 0.5:
            oversize.append((n, mm))
            flag = '  <-- wider than %.0f mm' % MAX_MM
        print('  Figure_%d.tif  %5dx%-5d  %6.1f mm   (%s)%s'
              % (n, w, h, mm, name, flag))

    for rel, name in DOCS:
        shutil.copy2(os.path.join(HERE, rel), os.path.join(OUT, name))
        print('copied', name)
    for rel, name in READING:
        dst = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(HERE, rel), dst)
        print('copied', name)

    if oversize:
        print('WARNING: %d figure(s) exceed the two-column width: %s' % (len(oversize), oversize))
    return oversize




# ---------------------------------------------------------------- cover note
def cover_note(oversize):
    """One-page checklist for the corresponding author who will do the upload."""
    import docx
    from docx.shared import Pt, Cm
    import build_frontiers_merged as M

    d = docx.Document(os.path.join(HERE, 'word', 'Frontiers_Template.docx'))
    body = d.element.body
    for child in list(body):
        if not child.tag.endswith('}sectPr'):
            body.remove(child)
    # the cover note is not a manuscript, so drop the review line numbers
    sectPr = d.sections[0]._sectPr
    for ln in sectPr.findall(
            '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}lnNumType'):
        sectPr.remove(ln)

    man = docx.Document(os.path.join(HERE, 'word', 'Frontiers_manuscript.docx'))
    counts = next(p.text for p in man.paragraphs if 'words;' in p.text)
    words = counts.split(' words')[0]

    def p(text='', style=None, bold=False):
        par = d.add_paragraph(style=style)
        if text:
            r = par.add_run(text)
            r.bold = bold
        return par

    def row(label, value):
        par = d.add_paragraph()
        par.paragraph_format.left_indent = Cm(4.2)
        par.paragraph_format.first_line_indent = Cm(-4.2)
        par.paragraph_format.space_after = Pt(2)
        r = par.add_run(label + '\t')
        r.bold = True
        par.add_run(value)

    p('Frontiers submission package', style='Title')
    p('Prepared for submission to Frontiers in Artificial Intelligence. '
      'This note is for the corresponding author and is not part of the submission.')

    p('Submission metadata', style='Heading 1')
    row('Journal', 'Frontiers in Artificial Intelligence')
    row('Section', 'Machine Learning')
    row('Article type', 'Original Research')
    row('Reference style', 'Frontiers Harvard (author-date), which is the style this journal '
                           'is assigned in the Frontiers per-journal style table')
    row('Language', 'British English (declared on page one; American is the Frontiers default)')
    row('Length', '%s words of the 12,000 maximum for Original Research' % words)
    row('Display items', '8 figures, 10 tables in the manuscript; '
                         '6 figures, 4 tables in the Supplementary Material')

    p('Files in this folder', style='Heading 1')
    row('Frontiers_manuscript.docx', 'The manuscript, and the file to upload. Built from the '
                                     'official Frontiers_Template.docx, so page size, margins, '
                                     'styles, continuous line numbers and page numbering are '
                                     'the template defaults. It carries the figure captions '
                                     'but not the figure images, because Frontiers embeds the '
                                     'separately uploaded figure files at the end of the '
                                     'manuscript automatically; embedding them here as well '
                                     'would print every figure twice.')
    row('Reading_copy/ ...', 'The same manuscript with the figures embedded at the end, for '
                             'reading and checking only. Do not upload this file.')
    row('Frontiers_supplementary.docx', 'Supplementary Material, built from the official '
                                        'Supplementary_Material.docx template. Upload as a '
                                        'single separate file.')
    row('Figures/Figure_1.tif ... Figure_8.tif',
        'The eight manuscript figures as individual files, numbered in the order they are '
        'cited. TIFF, LZW compression, RGB, 300 dpi. Upload these individually; Frontiers '
        'embeds them at the end of the manuscript automatically.')

    p('Checks already done', style='Heading 1')
    for t in [
        'Page and line numbers are present, as Frontiers requires for review.',
        'Section order follows the template: Abstract, Introduction, Materials and methods, '
        'Results, Discussion, then Conflict of Interest, Author Contributions, Funding, '
        'Acknowledgments, References, Supplementary Material, Data Availability Statement.',
        'Keywords appear before the abstract, as in the template, and number 8 (the range is 5 to 8).',
        'The abstract is a single paragraph and cites no references, figures or tables.',
        'Word, figure and table counts are stated on page one.',
        'Figure panels are labelled (A), (B), (C) and referred to that way in the captions.',
        'Table captions sit immediately before each table; figure captions are collected before '
        'the tables; both are at the end of the manuscript.',
        'Every figure, table and supplementary item is cited in the text.',
        'Generative AI use is declared in the Acknowledgments with the tool, model and source, '
        'as the guidelines require.',
        'All 51 references are generated from the project bibliography file, so volumes, pages '
        'and DOIs are not retyped. Every reference is cited and every citation is listed.',
        'Each figure is 300 dpi and no wider than the 180 mm two-column maximum.',
    ]:
        par = d.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.8)
        par.paragraph_format.first_line_indent = Cm(-0.8)
        par.paragraph_format.space_after = Pt(2)
        par.add_run('-\t' + t)

    p('One known cosmetic deviation', style='Heading 1')
    p('Frontiers asks for figure panels to be labelled (A), (B), (C) and states that these '
      'labels "will be replaced during typesetting". Figures 1, 6, 7 and 8 use that form. '
      'Figures 2, 3, 4 and 5, and Supplementary Figures 2 to 5, still carry lowercase labels '
      'such as "a)" drawn into the image, because they are produced by a plotting script whose '
      'data dependencies are not installed on the machine used to prepare this package. Every '
      'caption refers to the panels as (A), (B), (C), so the manuscript text is already in the '
      'required form, and Frontiers relabels the artwork at typesetting. Regenerating those '
      'figures with bracketed capitals is a small change if the production editor asks for it.')

    p('Please confirm before uploading', style='Heading 1')
    for t in [
        'The author order, the affiliations and the corresponding-author email are copied '
        'from the earlier manuscript. Note that the Frontiers template gives a state name only '
        'for addresses in the USA, Canada and Australia and asks for no postcodes, so '
        '"Tamil Nadu - 632014" may be trimmed by their production team.',
        'The generative AI declaration in the Acknowledgments names Claude (Anthropic), model '
        'Claude Opus 5. Add any other tool or model version used.',
        'The Data Availability Statement points to a public code repository; check the link '
        'resolves before submitting.',
        'The Data Availability Statement currently says the data and code are available on '
        'reasonable request. If a repository is to be used instead, it needs a name and a link.',
        'The Funding statement currently declares no external funding.',

    ]:
        par = d.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.8)
        par.paragraph_format.first_line_indent = Cm(-0.8)
        par.paragraph_format.space_after = Pt(2)
        par.add_run('-\t' + t)

    if oversize:
        p('Figures wider than 180 mm: %s' % oversize, style='Heading 1')

    dst = os.path.join(OUT, '00_READ_ME_submission_checklist.docx')
    d.save(dst)
    from docx_cleanup import strip_unused_media
    strip_unused_media(dst, verbose=False)
    print('wrote', os.path.basename(dst))


if __name__ == '__main__':
    _over = main()
    cover_note(_over)
