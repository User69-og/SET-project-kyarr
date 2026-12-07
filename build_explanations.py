"""Build Kyarr_paper_explained.docx from explanation_content.py.

The document carries a Word bookmark on every block (E01 ... E81), a clickable index, and
Heading styles so the whole thing can be navigated from Word's navigation pane
(View -> Navigation Pane). Run:  python build_explanations.py
"""
import io, os, re, sys
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from explanation_content import B, PRIMER  # noqa: E402
from explanation_details import DETAIL     # noqa: E402

OUT = os.path.join(HERE, 'Kyarr_paper_with_explanations', 'Kyarr_paper_explained.docx')

PARTS = [('Front matter', 'E01', 'E04'), ('1  Introduction', 'E05', 'E11'),
         ('2  Methodology', 'E12', 'E39'), ('3  Results and discussion', 'E40', 'E53'),
         ('4  Conclusion', 'E54', 'E55'), ('Back matter', 'E56', 'E62'),
         ('Tables', 'E63', 'E71'), ('Figures', 'E72', 'E81')]

_bid = [1000]


def bookmark(par, name):
    """Wrap a paragraph in a Word bookmark so hyperlinks and Ctrl+G can reach it."""
    _bid[0] += 1
    s = OxmlElement('w:bookmarkStart'); s.set(qn('w:id'), str(_bid[0])); s.set(qn('w:name'), name)
    e = OxmlElement('w:bookmarkEnd');   e.set(qn('w:id'), str(_bid[0]))
    par._p.insert(0, s); par._p.append(e)


def link_to(par, anchor, text, bold=False):
    """An internal hyperlink to a bookmark in this same document."""
    h = OxmlElement('w:hyperlink'); h.set(qn('w:anchor'), anchor)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
    c = OxmlElement('w:color'); c.set(qn('w:val'), '0B4FA8'); rPr.append(c)
    u = OxmlElement('w:u'); u.set(qn('w:val'), 'single'); rPr.append(u)
    if bold: rPr.append(OxmlElement('w:b'))
    rf = OxmlElement('w:rFonts'); rf.set(qn('w:ascii'), 'Times New Roman')
    rf.set(qn('w:hAnsi'), 'Times New Roman'); rPr.append(rf)
    r.append(rPr)
    t = OxmlElement('w:t'); t.text = text; t.set(qn('xml:space'), 'preserve'); r.append(t)
    h.append(r); par._p.append(h)


def shade(par, fill):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), fill)
    pPr.append(shd)


def md(par, text, size=10.5, italic=False):
    """Write text into a paragraph, honouring **bold** and *italic* spans."""
    for i, part in enumerate(re.split(r'\*\*(.+?)\*\*', text)):
        if not part: continue
        if i % 2 == 1:                                   # a **bold** span
            r = par.add_run(part); r.font.size = Pt(size)
            r.bold = True; r.italic = italic or None
            continue
        for j, sub in enumerate(re.split(r'\*(.+?)\*', part)):   # *italic* inside the rest
            if not sub: continue
            r = par.add_run(sub); r.font.size = Pt(size)
            r.italic = (j % 2 == 1) or italic or None
    return par


def field(par, label, text):
    r = par.add_run(label + '  '); r.bold = True; r.font.size = Pt(10.5)
    md(par, text)


def build():
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Times New Roman'; st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    doc.styles['Normal'].paragraph_format.space_after = Pt(6)
    for s in doc.sections:
        s.left_margin = s.right_margin = Inches(1.0)

    # ---------------------------------------------------------------- title
    h = doc.add_paragraph(); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run('Explanatory companion to the Kyarr manuscript')
    r.bold = True; r.font.size = Pt(17)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('What learned post-processing can and cannot correct: deep learning, data '
                  'assimilation and satellite verification of rainfall forecasts for Super '
                  'Cyclonic Storm Kyarr (2019)')
    r.italic = True; r.font.size = Pt(11)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('Pujara N, Kumar N, Singh KS').font.size = Pt(11)

    doc.add_paragraph()
    p = doc.add_paragraph(); shade(p, 'FFF6D5')
    r = p.add_run('How to use this document'); r.bold = True; r.font.size = Pt(12)
    doc.add_paragraph(
        'Every paragraph, equation, table and figure of the paper carries a small blue marker such '
        'as E12 in the accompanying file Kyarr_paper_linked.docx. Each marker has an entry here, in '
        'the same order as the paper, giving what the element says in plain words, why it is in the '
        'paper, any technical terms it uses, where its numbers come from, and the question a '
        'reviewer is most likely to ask about it. Every table, figure and equation also gets a '
        'line-by-line walkthrough: every column, every row, every panel, every axis and every '
        'symbol is explained in turn.'
    ).runs[0].font.size = Pt(11)
    doc.add_paragraph(
        'The sections that follow this page explain the study from the beginning - the problem, the '
        'vocabulary, the dates and numbers, what was done and what was found - and end with a list '
        'of every abbreviation used in the paper. They assume no prior knowledge of the project. '
        'The entry-by-entry part starts after the index.'
    ).runs[0].font.size = Pt(11)
    doc.add_paragraph(
        'Ctrl+click a blue marker in the paper to come straight to its entry here. You can also '
        'click a tag in the index below, press Ctrl+F and type the tag, or open '
        'View > Navigation Pane and click the entry in the sidebar. Every tag is highlighted in yellow.'
    ).runs[0].font.size = Pt(11)
    p = doc.add_paragraph()
    r = p.add_run('Keep both files in the same folder, or the links will not find this document. '
                  'The markers exist only in the copy in this folder; the version submitted to the '
                  'journal carries none of them.')
    r.font.size = Pt(11); r.italic = True

    # ---------------------------------------------------------------- primer
    doc.add_page_break()
    for i, (title, paras) in enumerate(PRIMER):
        hp = doc.add_heading(title, level=1)
        hp.paragraph_format.keep_with_next = True
        if i: hp.paragraph_format.space_before = Pt(16)
        for rr in hp.runs:
            rr.font.name = 'Times New Roman'; rr.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
        for t in paras:
            pp = md(doc.add_paragraph(), t, size=11)
            if t.startswith('**') and len(t) < 420: pp.paragraph_format.space_after = Pt(3)

    # ---------------------------------------------------------------- index
    doc.add_page_break()
    r = doc.add_paragraph().add_run('Index'); r.bold = True; r.font.size = Pt(14)
    doc.add_paragraph('Click any tag to jump to its explanation.').runs[0].font.size = Pt(10)
    t = doc.add_table(rows=1, cols=3); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, txt, w in zip(t.rows[0].cells, ('Tag', 'Where in the paper', 'What it is'),
                         (0.7, 1.9, 3.9)):
        c.width = Inches(w)
        rr = c.paragraphs[0].add_run(txt); rr.bold = True; rr.font.size = Pt(10)
    for b in B:
        row = t.add_row().cells
        for c, w in zip(row, (0.7, 1.9, 3.9)): c.width = Inches(w)
        link_to(row[0].paragraphs[0], b['tag'], b['tag'], bold=True)
        rr = row[1].paragraphs[0].add_run(b['where']); rr.font.size = Pt(10)
        rr = row[2].paragraphs[0].add_run(b['title']); rr.font.size = Pt(10)

    # ---------------------------------------------------------------- blocks
    for part, lo, hi in PARTS:
        doc.add_page_break()
        hp = doc.add_heading(part, level=1)
        for rr in hp.runs:
            rr.font.name = 'Times New Roman'; rr.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
        for b in [x for x in B if lo <= x['tag'] <= hi]:
            hb = doc.add_heading(level=2)
            rt = hb.add_run(f" {b['tag']} ")
            rt.font.name = 'Times New Roman'; rt.font.size = Pt(12)
            rt.font.highlight_color = WD_COLOR_INDEX.YELLOW
            rt.font.color.rgb = RGBColor(0, 0, 0)
            rr = hb.add_run(f"   {b['title']}")
            rr.font.name = 'Times New Roman'; rr.font.size = Pt(12.5)
            rr.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
            bookmark(hb, b['tag'])

            p = doc.add_paragraph(); shade(p, 'F0F0F0')
            rr = p.add_run(f"{b['kind']}  |  {b['where']}")
            rr.font.size = Pt(9.5); rr.italic = True

            field(doc.add_paragraph(), 'In plain words.', b['says'])
            field(doc.add_paragraph(), 'Why it is in the paper.', b['why'])
            if b['terms']:  field(doc.add_paragraph(), 'Terms used here.', b['terms'])
            if b['source']: field(doc.add_paragraph(), 'Where it comes from.', b['source'])
            if b['ask']:    field(doc.add_paragraph(), 'Likely question.', b['ask'])
            for label, text in DETAIL.get(b['tag'], ()):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.28)
                p.paragraph_format.space_after = Pt(3)
                r = p.add_run(label + '  -  '); r.bold = True; r.font.size = Pt(10.5)
                md(p, text)
            if DETAIL.get(b['tag']):
                doc.paragraphs[-1].paragraph_format.space_after = Pt(10)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print(f'wrote {OUT}: {len(B)} explanations')


if __name__ == '__main__':
    build()
