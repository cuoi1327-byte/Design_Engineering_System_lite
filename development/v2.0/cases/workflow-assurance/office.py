"""Write deterministic, editable Office packages for the investment review."""
from decimal import Decimal
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
TYPE = "http://schemas.openxmlformats.org/package/2006/content-types"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
PNS = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{REL}"'


def rels(*items):
    links = "".join(f'<Relationship Id="rId{i}" Type="{REL}/{kind}" Target="{target}"/>'
                    for i, (kind, target) in enumerate(items, 1))
    return f'<Relationships xmlns="{PKG}">{links}</Relationships>'


def archive(path, parts, types):
    overrides = "".join(f'<Override PartName="/{name}" ContentType="{mime}"/>'
                        for name, mime in types.items())
    types_xml = (f'<Types xmlns="{TYPE}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                 f'<Default Extension="xml" ContentType="application/xml"/>{overrides}</Types>')
    with ZipFile(path, "w") as file:
        for name, xml in {"[Content_Types].xml": types_xml, **parts}.items():
            file.writestr(ZipInfo(name), xml, compress_type=ZIP_DEFLATED)


def worksheet(data, path, cell):
    a = data["assumptions"]
    rows = [[cell("A1", "Scanner investment review · GBP · synthetic")]]
    labels = ("Unit price", "Unit variable cost", "Annual fixed costs", "Upfront investment", "Annual discount rate")
    for i, (label, field) in enumerate(zip(labels, ("unit_price", "unit_cost", "annual_fixed", "upfront", "discount_rate")), 2):
        rows.append([cell(f"A{i}", label), cell(f"B{i}", Decimal(a[field]))])
    rows.append([cell("A7", "Non-negative NPV from annual units"),
                 cell("B7", data["break_even_annual_units"],
                      "ROUNDUP(($B$4+$B$5/(1/(1+$B$6)+1/(1+$B$6)^2))/($B$2-$B$3),0)")])
    rows.append([cell("A8", "Annual volume"), cell("B8", "Annual cash proxy GBP"), cell("C8", "NPV GBP")])
    for n, row in enumerate(data["scenarios"], 9):
        rows.append([cell(f"A{n}", row["annual_units"]),
                     cell(f"B{n}", Decimal(row["annual_cash_proxy"]), f"A{n}*($B$2-$B$3)-$B$4"),
                     cell(f"C{n}", Decimal(row["npv"]), f"ROUND(-$B$5+B{n}/(1+$B$6)+B{n}/(1+$B$6)^2,2)")])
    rows.append([cell(f"A{len(rows)+1}", "Same volume in both years. Cash proxy excludes tax and working capital.")])
    cells = "".join(f'<row r="{i}">{"".join(row)}</row>' for i, row in enumerate(rows, 1))
    parts = {
        "_rels/.rels": rels(("officeDocument", "xl/workbook.xml")),
        "xl/workbook.xml": (f'<workbook xmlns="{X}" xmlns:r="{REL}"><sheets>'
                            '<sheet name="Investment" sheetId="1" r:id="rId1"/></sheets>'
                            '<calcPr calcMode="auto" fullCalcOnLoad="1"/></workbook>'),
        "xl/_rels/workbook.xml.rels": rels(("worksheet", "worksheets/sheet1.xml")),
        "xl/worksheets/sheet1.xml": (f'<worksheet xmlns="{X}"><cols><col min="1" max="1" width="42" customWidth="1"/>'
                                     '<col min="2" max="3" width="26" customWidth="1"/></cols>'
                                     f'<sheetData>{cells}</sheetData></worksheet>'),
    }
    archive(path, parts, {"xl/workbook.xml": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
                          "xl/worksheets/sheet1.xml": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"})


GROUP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
         '<p:grpSpPr/>')
MAP = ('bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
       'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" '
       'hlink="hlink" folHlink="folHlink"')


def solid(color):
    return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'


def theme():
    values = ("122F38", "FFFFFF", "24535B", "F6F2E8", "28685B", "993C28",
              "315674", "9B6746", "646D55", "626586", "156179", "754E72")
    keys = "dk1 lt1 dk2 lt2 accent1 accent2 accent3 accent4 accent5 accent6 hlink folHlink".split()
    colours = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in zip(keys, values))
    fonts = "".join(f'<a:{role}Font><a:latin typeface="{face}"/><a:ea typeface=""/><a:cs typeface=""/></a:{role}Font>'
                    for role, face in (("major", "Georgia"), ("minor", "Arial")))
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    line = f'<a:ln w="12700">{fill}<a:prstDash val="solid"/></a:ln>'
    effect = '<a:effectStyle><a:effectLst/></a:effectStyle>'
    return (f'<a:theme xmlns:a="{A}" name="Investment"><a:themeElements>'
            f'<a:clrScheme name="Investment">{colours}</a:clrScheme><a:fontScheme name="Reading">{fonts}</a:fontScheme>'
            f'<a:fmtScheme name="Plain"><a:fillStyleLst>{fill*3}</a:fillStyleLst>'
            f'<a:lnStyleLst>{line*3}</a:lnStyleLst><a:effectStyleLst>{effect*3}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{fill*3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def shape(i, text, position, size, color, font):
    x, y, w, h = (round(n * 914400) for n in position)
    run = (f'<a:r><a:rPr lang="en-GB" sz="{size*100}">{solid(color)}'
           f'<a:latin typeface="{font}"/></a:rPr><a:t>{escape(text)}</a:t></a:r>')
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Text {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr lIns="0" rIns="0" tIns="0" bIns="0"/><a:lstStyle/><a:p>{run}</a:p></p:txBody></p:sp>')


def slides(data, path, headline):
    a = data["assumptions"]
    scenarios = [f'{r["annual_units"]} annual units  |  cash proxy GBP {r["annual_cash_proxy"]}  |  NPV GBP {r["npv"]}'
                 for r in data["scenarios"]]
    rows = [
        ("Scanner purchase decision", [headline, "Validate annual demand and full cash flows before approving spend.",
          "The fixture compares the same annual volume in each of two years."]),
        *(("Scenario evidence", scenarios[i:i+5]) for i in range(0, len(scenarios), 5)),
        ("Assumptions and next decision", [
            f'GBP {a["unit_price"]} price, GBP {a["unit_cost"]} unit cost, GBP {a["annual_fixed"]} annual fixed costs.',
            f'GBP {a["upfront"]} paid today. Annual discount rate {a["discount_rate"]}.',
            "Cash proxy excludes tax, working capital and residual value.",
            "Ask operations to validate committed volumes. Finance signs off the cash profile.",
        ]),
    ]
    write_slides(rows, path)


def write_slides(rows, path):
    indices = range(1, len(rows)+1)
    parts = {
        "_rels/.rels": rels(("officeDocument", "ppt/presentation.xml")),
        "ppt/presentation.xml": (f'<p:presentation {PNS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
                                 '<p:sldIdLst>' + "".join(f'<p:sldId id="{i+255}" r:id="rId{i+1}"/>' for i in indices) +
                                 '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>'),
        "ppt/_rels/presentation.xml.rels": rels(("slideMaster","slideMasters/slideMaster1.xml"),
                                                *(("slide",f"slides/slide{i}.xml") for i in indices)),
        "ppt/slideMasters/slideMaster1.xml": (f'<p:sldMaster {PNS}><p:cSld><p:spTree>{GROUP}</p:spTree></p:cSld>'
           f'<p:clrMap {MAP}/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>'),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": rels(("slideLayout","../slideLayouts/slideLayout1.xml"),("theme","../theme/theme1.xml")),
        "ppt/slideLayouts/slideLayout1.xml": f'<p:sldLayout {PNS} type="blank"><p:cSld name="Blank"><p:spTree>{GROUP}</p:spTree></p:cSld></p:sldLayout>',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": rels(("slideMaster","../slideMasters/slideMaster1.xml")),
        "ppt/theme/theme1.xml": theme(),
    }
    pres = "application/vnd.openxmlformats-officedocument.presentationml."
    types = {"ppt/presentation.xml": pres+"presentation.main+xml",
             "ppt/slideMasters/slideMaster1.xml":pres+"slideMaster+xml",
             "ppt/slideLayouts/slideLayout1.xml":pres+"slideLayout+xml",
             "ppt/theme/theme1.xml":"application/vnd.openxmlformats-officedocument.theme+xml"}
    for i, (title, lines) in enumerate(rows, 1):
        edits = shape(2,title,(.75,.72,11.8,1.35),36,"122F38","Georgia")
        edits += "".join(shape(j+3,line,(.75,2.1+j*.89,11.8,.78),23 if i==1 and j==0 else 18,
                               "28685B" if i==1 and j==0 else "122F38","Arial")
                         for j,line in enumerate(lines))
        bg = f'<p:bg><p:bgPr>{solid("F6F2E8")}<a:effectLst/></p:bgPr></p:bg>'
        name = f"ppt/slides/slide{i}.xml"
        parts[name] = f'<p:sld {PNS}><p:cSld>{bg}<p:spTree>{GROUP}{edits}</p:spTree></p:cSld></p:sld>'
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = rels(("slideLayout","../slideLayouts/slideLayout1.xml"))
        types[name] = pres+"slide+xml"
    archive(path,parts,types)
