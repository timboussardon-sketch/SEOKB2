"""Construit gabarit-rapport.docx, le document de styles du rapport Word d'audit.

Part du gabarit par défaut de pandoc et le règle : A4, Arial, titres outremer,
tableaux bordés bleu pâle avec en-tête teinté, pied de page numéroté, style « Source ».
À relancer seulement pour changer la mise en forme :  python3 gabarit.py
"""
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ICI = Path(__file__).parent
SORTIE = ICI / 'gabarit-rapport.docx'
POLICE = 'Arial'
OUTREMER, ENCRE, DOUX, BORD, ENTETE = '1D44D4', '10163A', '4A5380', 'D3DCF5', 'DFE7FB'

FONTS = f'<w:rFonts w:ascii="{POLICE}" w:hAnsi="{POLICE}" w:cs="{POLICE}" w:eastAsia="{POLICE}"/>'

TABLE = f'''<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/><w:semiHidden/><w:unhideWhenUsed/><w:qFormat/>
<w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblBorders>
<w:top w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/><w:left w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/>
<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/><w:right w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/>
<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/></w:tblBorders>
<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>
<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="{OUTREMER}"/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{ENTETE}"/><w:vAlign w:val="bottom"/></w:tcPr></w:tblStylePr>
</w:style>'''

SOURCE = (f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="Source"><w:name w:val="Source"/><w:basedOn w:val="BodyText"/>'
          f'<w:qFormat/><w:pPr><w:spacing w:before="60" w:after="200"/></w:pPr><w:rPr><w:color w:val="{DOUX}"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr></w:style>')

FOOTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="right"/></w:pPr>'
          f'<w:r><w:rPr><w:color w:val="{DOUX}"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
          f'<w:r><w:rPr><w:color w:val="{DOUX}"/><w:sz w:val="16"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          f'<w:r><w:rPr><w:color w:val="{DOUX}"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')

SECT = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdPiedRapport"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1247" w:right="1134" w:bottom="1247" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')


def style(s, sid, fn):
    m = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid, s, re.S)
    if not m:
        sys.exit(f'style introuvable dans le gabarit pandoc : {sid}')
    return s[:m.start()] + fn(m.group(0)) + s[m.end():]


def rpr(bloc, contenu):
    """Remplace le rPr d'un style de paragraphe (ou l'ajoute)."""
    bloc = re.sub(r'<w:rPr>.*?</w:rPr>', '', bloc, flags=re.S)
    return bloc.replace('</w:style>', f'<w:rPr>{FONTS}{contenu}</w:rPr></w:style>')


def ppr(bloc, contenu):
    bloc = re.sub(r'<w:pPr>.*?</w:pPr>', '', bloc, flags=re.S)
    return bloc.replace('<w:rPr>', f'<w:pPr>{contenu}</w:pPr><w:rPr>', 1)


def construire():
    brut = subprocess.run(['pandoc', '--print-default-data-file', 'reference.docx'], capture_output=True, check=True).stdout
    src = zipfile.ZipFile(io.BytesIO(brut))
    f = {n: src.read(n) for n in src.namelist()}

    s = f['word/styles.xml'].decode('utf-8')
    s = re.sub(r'<w:rFonts [^>]*/>', FONTS, s)
    s = re.sub(r'<w:docDefaults>.*?</w:docDefaults>',
               f'<w:docDefaults><w:rPrDefault><w:rPr>{FONTS}<w:color w:val="{ENCRE}"/><w:sz w:val="20"/><w:szCs w:val="20"/>'
               '<w:lang w:val="fr-FR" w:eastAsia="fr-FR" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
               '<w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>', s, flags=re.S)
    def titre(niveau, taille, avant, apres, saut=''):
        # ordre du schéma : keepNext, keepLines, pageBreakBefore, spacing, outlineLvl
        p = f'<w:keepNext/><w:keepLines/>{saut}<w:spacing w:before="{avant}" w:after="{apres}"/><w:outlineLvl w:val="{niveau}"/>'
        return lambda bloc: ppr(rpr(bloc, f'<w:b/><w:color w:val="{OUTREMER}"/><w:sz w:val="{taille}"/><w:szCs w:val="{taille}"/>'), p)
    s = style(s, 'Heading1', titre(0, 34, 0, 200, '<w:pageBreakBefore/>'))
    s = style(s, 'Heading2', titre(1, 25, 360, 120))
    s = style(s, 'Heading3', titre(2, 21, 280, 100))
    s = style(s, 'Title', lambda b: ppr(rpr(b, f'<w:b/><w:color w:val="{OUTREMER}"/><w:sz w:val="60"/><w:szCs w:val="60"/>'),
                                        '<w:spacing w:before="600" w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>'))
    s = style(s, 'Subtitle', lambda b: ppr(rpr(b, f'<w:color w:val="{ENCRE}"/><w:sz w:val="26"/><w:szCs w:val="26"/>'),
                                           '<w:spacing w:before="0" w:after="120"/><w:jc w:val="left"/>'))
    s = style(s, 'Date', lambda b: ppr(rpr(b, f'<w:color w:val="{DOUX}"/><w:sz w:val="20"/><w:szCs w:val="20"/>'),
                                       '<w:spacing w:before="0" w:after="120"/><w:jc w:val="left"/>'))
    # le retrait du texte des cellules est porté par le paragraphe, pas par la cellule : Pages mesure mal les marges de cellule
    s = style(s, 'Compact', lambda b: re.sub(r'<w:spacing [^>]*/>', '<w:spacing w:before="60" w:after="60"/><w:ind w:left="100" w:right="100"/>', b))
    s = style(s, 'Hyperlink', lambda b: re.sub(r'<w:color [^>]*/>', f'<w:color w:val="{OUTREMER}"/>', b))
    s = style(s, 'Normal', lambda b: b.replace('</w:style>', f'<w:rPr>{FONTS}<w:color w:val="{ENCRE}"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>'))
    s = style(s, 'Table', lambda b: TABLE)
    s = s.replace('</w:styles>', SOURCE + '</w:styles>')
    f['word/styles.xml'] = s.encode('utf-8')

    d = f['word/document.xml'].decode('utf-8')
    d, n = re.subn(r'<w:sectPr>.*?</w:sectPr>', SECT, d, flags=re.S)
    assert n == 1, 'sectPr introuvable'
    if 'xmlns:r=' not in d:
        d = d.replace('<w:document ', '<w:document xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    f['word/document.xml'] = d.encode('utf-8')

    f['word/footer1.xml'] = FOOTER.encode('utf-8')
    r = f['word/_rels/document.xml.rels'].decode('utf-8')
    f['word/_rels/document.xml.rels'] = r.replace(
        '</Relationships>', '<Relationship Id="rIdPiedRapport" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>').encode('utf-8')
    c = f['[Content_Types].xml'].decode('utf-8')
    f['[Content_Types].xml'] = c.replace(
        '</Types>', '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>').encode('utf-8')

    with zipfile.ZipFile(SORTIE, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in src.namelist():
            z.writestr(n, f[n])
        z.writestr('word/footer1.xml', f['word/footer1.xml'])
    print('écrit', SORTIE, SORTIE.stat().st_size, 'octets')


if __name__ == '__main__':
    construire()
