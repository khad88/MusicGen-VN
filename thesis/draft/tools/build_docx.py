"""Build the thesis draft .docx with pandoc, using the PTIT template's page setup and fonts.

Needs: pip install pypandoc_binary (a separate venv is fine; the project .venv is not required).
Usage, from thesis/draft/:  python tools/build_docx.py ../Khung_do_an.docx . Ban_nhap_do_an.docx
"""
import re
import sys
import zipfile
from pathlib import Path

import pypandoc

template, draft_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
work = out.parent / "_build"
work.mkdir(parents=True, exist_ok=True)
ref = work / "reference.docx"

TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'

def pstyle(sid, name, ppr, rpr="", based="Normal", kind="paragraph", extra=""):
    return (f'<w:style w:type="{kind}" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="{based}"/>{extra}<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')

NEW_STYLES = {
    # body text: justified, first-line indent 1 cm, 1.3 line spacing, upright 13 pt Times New Roman
    "BodyText": pstyle("BodyText", "Body Text",
                       '<w:spacing w:before="0" w:after="120" w:line="312" w:lineRule="auto"/><w:ind w:firstLine="567"/><w:jc w:val="both"/>',
                       TNR + '<w:sz w:val="26"/><w:szCs w:val="26"/>'),
    "FirstParagraph": pstyle("FirstParagraph", "First Paragraph", "", "", based="BodyText", extra='<w:next w:val="BodyText"/>'),
    "Compact": pstyle("Compact", "Compact",
                      '<w:spacing w:before="0" w:after="60" w:line="300" w:lineRule="auto"/><w:jc w:val="both"/>',
                      TNR + '<w:sz w:val="26"/><w:szCs w:val="26"/>'),
    "TableText": pstyle("TableText", "Table Text",
                        '<w:spacing w:before="20" w:after="20" w:line="252" w:lineRule="auto"/><w:jc w:val="left"/>',
                        TNR + '<w:sz w:val="22"/><w:szCs w:val="22"/>'),
    "ImageCaption": pstyle("ImageCaption", "Image Caption",
                           '<w:spacing w:before="60" w:after="240"/><w:jc w:val="center"/>',
                           TNR + '<w:i/><w:sz w:val="24"/><w:szCs w:val="24"/>'),
    "TableCaption": pstyle("TableCaption", "Table Caption",
                           '<w:keepNext/><w:spacing w:before="240" w:after="80"/><w:jc w:val="center"/>',
                           TNR + '<w:i/><w:sz w:val="24"/><w:szCs w:val="24"/>'),
    "CaptionedFigure": pstyle("CaptionedFigure", "Captioned Figure", '<w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/>'),
    "Figure": pstyle("Figure", "Figure", '<w:keepNext/><w:jc w:val="center"/>'),
    "SourceCode": pstyle("SourceCode", "Source Code",
                         '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="284"/>',
                         '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="19"/>'),
    "CoverText": pstyle("CoverText", "Cover Text",
                        '<w:spacing w:before="0" w:after="160"/><w:jc w:val="center"/>',
                        TNR + '<w:sz w:val="28"/><w:szCs w:val="28"/>'),
    "CoverTitle": pstyle("CoverTitle", "Cover Title",
                         '<w:spacing w:before="600" w:after="360" w:line="312" w:lineRule="auto"/><w:jc w:val="center"/>',
                         TNR + '<w:b/><w:sz w:val="32"/><w:szCs w:val="32"/>'),
    "Signature": pstyle("Signature", "Signature",
                        '<w:spacing w:before="0" w:after="60"/><w:ind w:left="4536"/><w:jc w:val="center"/>',
                        TNR + '<w:sz w:val="26"/>'),
    "Todo": ('<w:style w:type="character" w:customStyle="1" w:styleId="Todo"><w:name w:val="Todo"/><w:qFormat/>'
             '<w:rPr><w:highlight w:val="yellow"/></w:rPr></w:style>'),
    "VerbatimChar": ('<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar"><w:name w:val="Verbatim Char"/>'
                     '<w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="22"/></w:rPr></w:style>'),
    "Table": ('<w:style w:type="table" w:customStyle="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/>'
              '<w:tblPr><w:tblBorders>'
              + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                        for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
              + '</w:tblBorders><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
              '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="E8EDF4"/></w:tcPr></w:tblStylePr>'
              '</w:style>'),
}


def build_reference():
    with zipfile.ZipFile(template) as zin, zipfile.ZipFile(ref, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            if name.startswith("word/fonts/"):
                continue                                            # drop 10 MB of embedded fonts
            data = zin.read(name)
            if name == "word/styles.xml":
                s = data.decode("utf-8")
                for sid, xml in NEW_STYLES.items():
                    s, n = re.subn(rf'<w:style [^>]*w:styleId="{sid}"[^>]*>.*?</w:style>', lambda m: xml, s, flags=re.S)
                    if not n:
                        s = s.replace("</w:styles>", xml + "</w:styles>")
                # chapters start on a new page; headings in Times New Roman
                s, n = re.subn(r'(<w:style [^>]*w:styleId="Heading1"[^>]*>.*?<w:keepLines\s*/>)', r'\1<w:pageBreakBefore/>', s, count=1, flags=re.S)
                assert n == 1, "Heading1 has no keepLines to anchor pageBreakBefore"
                data = s.encode("utf-8")
            elif name == "word/fontTable.xml":
                data = re.sub(rb"<w:embed(Regular|Bold|Italic|BoldItalic)[^>]*/>", b"", data)
            elif name == "word/_rels/fontTable.xml.rels":
                data = (b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                        b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
            elif name == "word/settings.xml":
                data = re.sub(rb"<w:embedTrueTypeFonts[^>]*/>|<w:saveSubsetFonts[^>]*/>", b"", data)
            zout.writestr(item, data)


FOOTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          '<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
          '</w:p></w:ftr>')


def postprocess(path):
    tmp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                s = data.decode("utf-8")
                # table cells: smaller table text style
                def cells(m):
                    return re.sub(r'<w:pStyle w:val="(Compact|BodyText|FirstParagraph)"\s*/>', '<w:pStyle w:val="TableText"/>', m.group(0))
                s = re.sub(r"<w:tc>.*?</w:tc>", cells, s, flags=re.S)
                # "to fill in" spans: direct yellow highlight (Word ignores highlight set only in a style)
                s = re.sub(r'(<w:rPr>\s*<w:rStyle w:val="Todo"\s*/>.*?)(</w:rPr>)', r'\1<w:highlight w:val="yellow"/>\2', s, flags=re.S)
                # page number footer on the final section
                s = re.sub(r"(<w:sectPr[^>]*>)", r'\1<w:footerReference w:type="default" r:id="rIdPageFooter"/>', s, count=1)
                if 'xmlns:r=' not in s[:2000]:
                    s = s.replace("<w:document ", '<w:document xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
                data = s.encode("utf-8")
            elif item.filename == "word/_rels/document.xml.rels":
                data = data.replace(b"</Relationships>",
                                    b'<Relationship Id="rIdPageFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="pagefooter.xml"/></Relationships>')
            elif item.filename == "[Content_Types].xml":
                data = data.replace(b"</Types>",
                                    b'<Override PartName="/word/pagefooter.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
            zout.writestr(item, data)
        assert "word/pagefooter.xml" not in names
        zout.writestr("word/pagefooter.xml", FOOTER)
    tmp.replace(path)


build_reference()
md = draft_dir / "ban-nhap-do-an.md"
pypandoc.convert_file(str(md), "docx", format="markdown", outputfile=str(out),
                      extra_args=[f"--reference-doc={ref}", f"--resource-path={draft_dir}"])
postprocess(out)
print("ok", out, f"{out.stat().st_size / 1e6:.2f} MB")
