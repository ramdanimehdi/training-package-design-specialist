"""Normalize Arabic Office documents using preinstalled lxml. Never edit in place."""
import re
import sys
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
AR = re.compile('[ء-يٱ-ۓ]')
LAT = re.compile('[A-Za-z]')

def prop(parent, tag, before=()):
    child = parent.find(tag)
    if child is None:
        child = ET.Element(tag)
        index = next((i for i, x in enumerate(parent) if x.tag in before), len(parent))
        parent.insert(index, child)
    return child

def text(node, ns):
    return ''.join(e.text or '' for e in node.iter(ns+'t'))

def normalize(root, title=None, body=None):
    for ns in (W,A):
        for table in root.iter(ns+'tbl'):
            if not AR.search(text(table,ns)):
                continue
            tp = prop(table,ns+'tblPr', [ns+'tblGrid',ns+'tr'])
            if ns == W:
                prop(tp,W+'bidiVisual',[W+s for s in 'tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription tblPrChange'.split()]).set(W+'val','1')
            else:
                tp.set('rtl','1')
        for p in root.iter(ns+'p'):
            if not AR.search(text(p,ns)):
                continue
            pp = prop(p,ns+'pPr',list(x.tag for x in p))
            if ns==W:
                after = 'textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange'
                prop(pp,W+'bidi',[W+s for s in ('adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc '+after).split()]).set(W+'val','1')
                j = prop(pp,W+'jc',[W+s for s in after.split()])
                if j.get(W+'val') not in ('center','both','distribute'):
                    j.set(W+'val','start')
                style=pp.find(W+'pStyle')
                label=style.get(W+'val','').lower() if style is not None else ''
                family=title if label.startswith(('heading','title','subtitle')) else body
                for run in p.iter(W+'r'):
                    s = text(run,W)
                    if not s.strip():
                        continue
                    rp = prop(run,W+'rPr',[e.tag for e in run])
                    if family and AR.search(s):
                        fonts=prop(rp,W+'rFonts',[e.tag for e in rp if e.tag!=W+'rStyle'])
                        fonts.attrib.pop(W+'cstheme',None)
                        fonts.set(W+'cs',family)
                    if AR.search(s) and not LAT.search(s) and not re.search(r'\d',s):
                        prop(rp,W+'rtl',[W+x for x in 'cs em lang eastAsianLayout specVanish oMath rPrChange'.split()]).set(W+'val','1')
                    elif rp.find(W+'rtl') is not None:
                        rp.remove(rp.find(W+'rtl'))
            else:
                pp.set('rtl','1')
                if pp.get('algn') not in ('ctr','just','dist','justLow'):
                    pp.set('algn','r')
                if pp.get('marL') and not pp.get('marR'):
                    pp.set('marR',pp.attrib.pop('marL'))
                for r in p.iter(A+'r'):
                    if AR.search(text(r,A)):
                        rp=prop(r,A+'rPr',[A+'t'])
                        rp.set('lang','ar-SA')
                        if title:
                            prop(rp,A+'cs',[A+x for x in ('sym','hlinkClick','hlinkMouseOver','rtl','extLst')]).set('typeface',title)

def fix(src,dst,title=None,body=None):
    src,dst=Path(src),Path(dst)
    if src.suffix.lower() not in ('.docx','.pptx') or dst.suffix!=src.suffix or src.resolve()==dst.resolve():
        raise ValueError('Provide distinct input and output with identical Office extensions')
    with ZipFile(src) as zin, ZipFile(dst,'x') as zout:
        for entry in zin.infolist():
            data=zin.read(entry)
            if re.fullmatch(r'(word/(document|header\d*|footer\d*|footnotes|endnotes|comments)|ppt/(slides|notesSlides|slideLayouts|slideMasters|diagrams)/[^/]+)\.xml',entry.filename):
                root=ET.fromstring(data,ET.XMLParser(resolve_entities=False,no_network=True))
                normalize(root,title,body)
                data=ET.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
            zout.writestr(entry,data)
if __name__=='__main__':
    if sys.argv[1:2]==['--fonts']:
        from arabic_fonts import available, choose
        names=available()
        if not choose(names):
            sys.exit('Check fonts in host before applying')
        fix(*sys.argv[2:],title=choose(names),body=choose(names,True))
    else:
        fix(*sys.argv[1:])
