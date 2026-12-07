"""Remove media parts a .docx no longer references.

Building from the Frontiers templates inherits their example images: the body paragraphs that
displayed them are stripped, but the image parts and their relationships survive and add
several hundred kilobytes. This drops image relationships whose r:embed/r:link id is unused by
the owning part, then deletes every word/media/* part that no surviving relationship targets
(which also catches parts the template left behind with no relationship at all).
"""
import os
import re
import shutil
import zipfile

IMAGE_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'
REL_TAG = re.compile('<Relationship[^>]*/>')
USED_ID = re.compile('r:(?:embed|link)="([^"]+)"')


def _owner_of(rels_name):
    """word/_rels/document.xml.rels -> word/document.xml"""
    d, base = os.path.split(rels_name)
    return os.path.join(os.path.dirname(d), base[:-5]).replace(os.sep, '/')


def _resolve(owner, target):
    return os.path.normpath(os.path.join(os.path.dirname(owner), target)).replace(os.sep, '/')


def strip_unused_media(path, verbose=True):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}

    rels_files = [n for n in names if n.endswith('.rels')]
    new_rels = {}

    # 1. drop image relationships the owning part never references
    for rels in rels_files:
        owner = _owner_of(rels)
        if owner not in data:
            continue
        used = set(USED_ID.findall(data[owner].decode('utf-8', 'replace')))
        xml = data[rels].decode('utf-8')
        changed = False
        for tag in REL_TAG.findall(xml):
            if IMAGE_REL not in tag:
                continue
            rid = re.search('Id="([^"]+)"', tag)
            if rid and rid.group(1) not in used:
                xml = xml.replace(tag, '')
                changed = True
        if changed:
            new_rels[rels] = xml.encode('utf-8')

    # 2. keep only media that a surviving internal relationship still targets
    kept = set()
    for rels in rels_files:
        xml = new_rels.get(rels, data[rels]).decode('utf-8')
        owner = _owner_of(rels)
        for tag in REL_TAG.findall(xml):
            if 'TargetMode="External"' in tag:
                continue
            t = re.search('Target="([^"]+)"', tag)
            if t:
                kept.add(_resolve(owner, t.group(1)))
    drop = {n for n in names if n.startswith('word/media/')} - kept

    if not drop and not new_rels:
        return 0

    tmp = path + '.tmp'
    freed = 0
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out:
        for info in src.infolist():
            if info.filename in drop:
                freed += info.file_size
                continue
            out.writestr(info, new_rels.get(info.filename, data[info.filename]))
    shutil.move(tmp, path)
    if verbose and drop:
        print('  stripped %d unused image part(s), %d KB' % (len(drop), freed // 1024))
    return len(drop)
