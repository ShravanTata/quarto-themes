"""Build the PowerPoint reference documents for the waveparticle theme.

    python tools/build_pptx_reference.py      # needs: pip install python-pptx

Writes _extensions/waveparticle/waveparticle.pptx (light),
waveparticle-dark.pptx, and compact versions of both (smaller text, for dense
decks): waveparticle-compact.pptx and waveparticle-compact-dark.pptx. Quarto/Pandoc copy their theme colours, fonts, slide
master and layouts into every `format: waveparticle-pptx` export.

Start point is Pandoc's own default reference.pptx, so every layout Pandoc
looks up by name ("Title Slide", "Title and Content", "Section Header",
"Two Content", "Comparison", "Content with Caption", "Blank") keeps its
placeholders; only geometry, colours and fonts change. All colours are theme
colours, so the dark document is the same file with a different colour scheme.
"""

import copy
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from lxml import etree
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "_extensions" / "waveparticle"
LOGO = EXT / "waveparticle-logo.png"

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
A = "{%s}" % NS["a"]
P = "{%s}" % NS["p"]

# Same palettes as waveparticle.scss. Scheme slots:
#   dk1/lt1 = text/background, dk2 = faded (light) or border (dark),
#   lt2 = border (light) or faded (dark), accent1-2 = salient/popout,
#   accent3-6 = the colour-blind-safe matplotlib cycle, hlink = salient.
PALETTES = {
    "light": dict(dk1="2B2B2B", lt1="FCFCFB", dk2="6B7280", lt2="E6E5E0",
                  accent1="2670C8", accent2="BB4C16", accent3="00845F",
                  accent4="6B4FBF", accent5="B0568A", accent6="A26F00",
                  hlink="2670C8", folHlink="7048B8"),
    # Dark: background in dk1, text in lt1; the master's colour map is flipped.
    "dark": dict(dk1="11111B", lt1="CDD6F4", dk2="313244", lt2="9399B2",
                 accent1="89B4FA", accent2="FAB387", accent3="1A9E75",
                 accent4="7D7AE8", accent5="CF6C96", accent6="B58800",
                 hlink="89B4FA", folHlink="CBA6F7"),
}
FLIPPED_MAP = dict(bg1="dk1", tx1="lt1", bg2="dk2", tx2="lt2")
# Text sizes (pt). "default" matches the Reveal theme at 36 px; "compact"
# matches `base-font-size: 28` for dense decks (reviews, many tables).
SIZES = {
    "default": dict(title=32, body=(22, 20, 18), table=16, cover=40, cover_sub=22, para_gap=6,
                    section=48, section_sub=22, column_head=22, caption_text=20),
    "compact": dict(title=26, body=(17, 15, 14), table=12, cover=34, cover_sub=19, para_gap=4,
                    section=40, section_sub=19, column_head=17, caption_text=16),
}
FONT_SANS = "IBM Plex Sans"
FONT_MONO = "JetBrains Mono"

# Geometry (inches) on a 13.333 x 7.5 in slide.
W, H = 13.333, 7.5
# Usable area close to the Reveal slide's (1600 x 900 px): ~0.6 in side margins,
# a compact title band, body down to just above the mode-line.
LEFT, RIGHT = 0.6, 0.6
CONTENT_W = W - LEFT - RIGHT
TITLE_Y, TITLE_H = 0.28, 0.80          # title box, text anchored to its bottom
BAR_Y = TITLE_Y + TITLE_H + 0.05       # short accent bar under the title
BODY_Y = BAR_Y + 0.22
MODELINE_Y = H - 0.36                  # hairline above the footer row
BODY_H = MODELINE_Y - 0.12 - BODY_Y


def default_reference(path: Path) -> None:
    with open(path, "wb") as f:
        subprocess.run(["quarto", "pandoc", "--print-default-data-file", "reference.pptx"],
                       stdout=f, check=True)


def sub(parent, tag, **attrib):
    el = etree.SubElement(parent, tag)
    for k, v in attrib.items():
        el.set(k, str(v))
    return el


def scheme(parent, val):
    fill = sub(parent, A + "solidFill")
    sub(fill, A + "schemeClr", val=val)
    return fill


# ---------------------------------------------------------------------------
# Theme: colours, fonts, name
# ---------------------------------------------------------------------------
def set_theme(prs, mode):
    master = prs.slide_masters[0]
    theme_part = next(r.target_part for r in master.part.rels.values()
                      if r.reltype.endswith("/theme"))
    theme = etree.fromstring(theme_part.blob)
    theme.set("name", "Waveparticle" + (" Dark" if mode == "dark" else ""))
    clr = theme.find(".//a:clrScheme", NS)
    clr.set("name", "Waveparticle " + mode.capitalize())
    for slot, hex_ in PALETTES[mode].items():
        el = clr.find("a:" + slot, NS)
        for child in list(el):
            el.remove(child)
        sub(el, A + "srgbClr", val=hex_)
    fonts = theme.find(".//a:fontScheme", NS)
    fonts.set("name", "Waveparticle")
    for which in ("majorFont", "minorFont"):
        fonts.find("a:%s/a:latin" % which, NS).set("typeface", FONT_SANS)
    theme_part._blob = etree.tostring(theme, xml_declaration=True,
                                      encoding="UTF-8", standalone=True)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def scale_all(prs, factor):
    """Scale every shape on the master and layouts (16:9 stays 16:9)."""
    parts = [prs.slide_masters[0]] + list(prs.slide_layouts)
    for part in parts:
        for xfrm in part._element.iter(A + "xfrm"):
            for el in xfrm:
                for k in ("x", "y", "cx", "cy"):
                    if el.get(k) is not None:
                        el.set(k, str(int(int(el.get(k)) * factor)))


def ph(layout, ph_type=None, idx=None):
    for shape in layout.placeholders:
        f = shape.placeholder_format
        if (ph_type is None or f.type is not None and str(f.type).split()[0].upper().startswith(ph_type)) \
                and (idx is None or f.idx == idx):
            return shape
    return None


def ph_by_idx(layout, idx):
    for shape in layout.placeholders:
        if shape.placeholder_format.idx == idx:
            return shape
    return None


def place(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = Inches(x), Inches(y), Inches(w), Inches(h)


def text_props(shape, size=None, bold=None, color=None, align=None, anchor=None, font=None):
    """Set default run/paragraph properties on a placeholder via its lstStyle."""
    txBody = shape._element.find(".//p:txBody", NS)
    body_pr = txBody.find("a:bodyPr", NS)
    if anchor:
        body_pr.set("anchor", anchor)
    body_pr.set("lIns", "0")
    body_pr.set("rIns", "0")
    lst = txBody.find("a:lstStyle", NS)
    if lst is None:
        lst = etree.Element(A + "lstStyle")
        body_pr.addnext(lst)
    for child in list(lst):
        lst.remove(child)
    lvl = sub(lst, A + "lvl1pPr")
    if align:
        lvl.set("algn", align)
    rpr = sub(lvl, A + "defRPr")
    if size:
        rpr.set("sz", str(int(size * 100)))
    if bold is not None:
        rpr.set("b", "1" if bold else "0")
    if color:
        scheme(rpr, color)
    if font:
        sub(rpr, A + "latin", typeface=font)


def next_id(layout):
    ids = [int(el.get("id")) for el in layout._element.iter(P + "cNvPr")]
    return max(ids + [1]) + 1


def xfrm_xml(x, y, w, h):
    return ('<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            % (Inches(x), Inches(y), Inches(w), Inches(h)))


def insert_behind(layout, el):
    """Decorative shapes go first in the shape tree, behind the placeholders."""
    layout.shapes._spTree.insert(2, el)


def add_rect(layout, name, x, y, w, h, color):
    # python-pptx can add shapes to slides only, so write the XML directly.
    xml = (f'<p:sp xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}">'
           f'<p:nvSpPr><p:cNvPr id="{next_id(layout)}" name="{name}"/><p:cNvSpPr/>'
           f'<p:nvPr userDrawn="1"/></p:nvSpPr>'
           f'<p:spPr>{xfrm_xml(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
           f'<a:solidFill><a:schemeClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
           f'</p:sp>')
    insert_behind(layout, etree.fromstring(xml))


def add_hairline(layout, color):
    xml = (f'<p:cxnSp xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}">'
           f'<p:nvCxnSpPr><p:cNvPr id="{next_id(layout)}" name="Mode-line rule"/><p:cNvCxnSpPr/>'
           f'<p:nvPr userDrawn="1"/></p:nvCxnSpPr>'
           f'<p:spPr>{xfrm_xml(0, MODELINE_Y, W, 0)}<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
           f'<a:ln w="9525"><a:solidFill><a:schemeClr val="{color}"/></a:solidFill></a:ln></p:spPr>'
           f'</p:cxnSp>')
    insert_behind(layout, etree.fromstring(xml))


def add_picture(layout, name, png: bytes, x, y, w, h):
    _, rId = layout.part.get_or_add_image_part(BytesIO(png))
    xml = (f'<p:pic xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}">'
           f'<p:nvPicPr><p:cNvPr id="{next_id(layout)}" name="{name}" descr="Logo"/>'
           f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>'
           f'<p:blipFill><a:blip r:embed="{rId}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
           f'<p:spPr>{xfrm_xml(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
           f'</p:pic>')
    layout.shapes._spTree.append(etree.fromstring(xml))


# ---------------------------------------------------------------------------
# Master: background, text styles, footer row
# ---------------------------------------------------------------------------
def anchor_top(shape):
    body_pr = shape._element.find(".//p:txBody/a:bodyPr", NS)
    if body_pr is not None:
        body_pr.set("anchor", "t")


def style_master(prs, mode, sz):
    master = prs.slide_masters[0]
    m = master._element

    if mode == "dark":
        clr_map = m.find("p:clrMap", NS)
        for k, v in FLIPPED_MAP.items():
            clr_map.set(k, v)

    # Solid background from the scheme (no gradients, no images).
    cSld = m.find("p:cSld", NS)
    old = cSld.find("p:bg", NS)
    if old is not None:
        cSld.remove(old)
    bg = etree.Element(P + "bg")
    bgPr = sub(bg, P + "bgPr")
    scheme(bgPr, "bg1")
    sub(bgPr, A + "effectLst")
    cSld.insert(0, bg)

    # Header/footer settings: Pandoc copies only the footer placeholders the
    # master enables. Keep the slide number; no date or footer text.
    for old_hf in m.findall("p:hf", NS):
        m.remove(old_hf)
    hf = etree.Element(P + "hf")
    for attr in ("hdr", "ftr", "dt"):
        hf.set(attr, "0")
    m.find("p:txStyles", NS).addprevious(hf)

    # No "shrink text on overflow": PowerPoint would shrink each overflowing
    # box by a different amount, so sizes would differ from slide to slide.
    for body_pr in m.iter(A + "bodyPr"):
        for el in list(body_pr):
            if el.tag in (A + "normAutofit", A + "spAutoFit", A + "noAutofit"):
                body_pr.remove(el)
        sub(body_pr, A + "noAutofit")

    tx = m.find("p:txStyles", NS)
    # Titles: semibold-looking bold, ink, left aligned.
    t1 = tx.find("p:titleStyle/a:lvl1pPr", NS)
    t1.set("algn", "l")
    r = t1.find("a:defRPr", NS)
    r.set("sz", str(sz["title"] * 100))
    r.set("b", "1")
    for el in list(r):
        if el.tag in (A + "solidFill",):
            r.remove(el)
    r.insert(0, copy.deepcopy(scheme(etree.Element("x"), "tx1")))

    # Body: 22 / 20 / 18 pt, bullets in the salient colour, a little air.
    b1, b2, b3 = sz["body"]
    sizes = {1: b1 * 100, 2: b2 * 100, 3: b3 * 100, 4: b3 * 100, 5: b3 * 100}
    body = tx.find("p:bodyStyle", NS)
    for lvl, lvl_size in sizes.items():
        pPr = body.find("a:lvl%dpPr" % lvl, NS)
        if pPr is None:
            continue
        rpr = pPr.find("a:defRPr", NS)
        rpr.set("sz", str(lvl_size))
        for el in list(rpr):
            if el.tag == A + "solidFill":
                rpr.remove(el)
        rpr.insert(0, copy.deepcopy(scheme(etree.Element("x"), "tx1")))
        for tag in ("a:buClr",):
            for el in pPr.findall(tag, NS):
                pPr.remove(el)
        buClr = etree.Element(A + "buClr")
        sub(buClr, A + "schemeClr", val="accent1")
        # buClr must come before buSzPct/buFont/buChar.
        first_bu = next((c for c in pPr if c.tag.startswith(A + "bu")), None)
        if first_bu is not None:
            first_bu.addprevious(buClr)
        else:
            pPr.insert(0, buClr)
        spc = pPr.find("a:spcBef", NS)
        if spc is not None:
            for c in list(spc):
                spc.remove(c)
            sub(spc, A + "spcPts", val=str(sz["para_gap"] * 100))

    # "Other" text (tables, free text boxes): 16 pt, like the Reveal tables (0.7em).
    other = tx.find("p:otherStyle", NS)
    for pPr in other:
        rpr = pPr.find("a:defRPr", NS)
        if rpr is not None:
            rpr.set("sz", str(sz["table"] * 100))

    # Footer row on the master: slide number in JetBrains Mono, faded.
    for shape in master.placeholders:
        t = str(shape.placeholder_format.type)
        if "SLIDE_NUMBER" in t:
            place(shape, W - RIGHT - 1.6, MODELINE_Y + 0.05, 1.6, 0.28)
            text_props(shape, size=10, color="tx2", align="r", anchor="ctr", font=FONT_MONO)
        elif "FOOTER" in t:
            place(shape, LEFT, MODELINE_Y + 0.05, 7.5, 0.28)
            text_props(shape, size=10, color="tx2", align="l", anchor="ctr", font=FONT_MONO)
        elif "DATE" in t:
            place(shape, 8.6, MODELINE_Y + 0.05, 2.6, 0.28)
            text_props(shape, size=10, color="tx2", align="r", anchor="ctr", font=FONT_MONO)
        elif "TITLE" in t:
            place(shape, LEFT, TITLE_Y, CONTENT_W, TITLE_H)
        elif "BODY" in t:
            place(shape, LEFT, BODY_Y, CONTENT_W, BODY_H)
            anchor_top(shape)  # overflow runs down, never up over the title


def footer_row(layout):
    """Re-place a layout's own date/footer/number placeholders on the footer row."""
    for shape in layout.placeholders:
        t = str(shape.placeholder_format.type)
        if "SLIDE_NUMBER" in t:
            place(shape, W - RIGHT - 1.6, MODELINE_Y + 0.05, 1.6, 0.28)
        elif "FOOTER" in t:
            place(shape, LEFT, MODELINE_Y + 0.05, 7.5, 0.28)
        elif "DATE" in t:
            place(shape, 8.6, MODELINE_Y + 0.05, 2.6, 0.28)


# ---------------------------------------------------------------------------
# Layouts
# ---------------------------------------------------------------------------
def layout(prs, name):
    for lay in prs.slide_layouts:
        if lay.name == name:
            return lay
    raise KeyError(name)


def content_title(lay):
    title = ph(lay, "TITLE")
    place(title, LEFT, TITLE_Y, CONTENT_W, TITLE_H)
    text_props(title, anchor="b", align="l")
    # Full-width hairline under the title (as in the Reveal theme).
    add_rect(lay, "Title rule", LEFT, BAR_Y, CONTENT_W, 0.0208, "bg2")


def wave_png(hex_color, width=1120, height=144):
    """Rasterise the title wave: the same curve as the Reveal SVG (viewBox
    140 x 18, 2.5 quadratic waves from x=3 to 137 around y=9).

    Drawn as a dense chain of discs at 2x resolution and scaled down, which
    gives a smooth round-capped stroke without segment-joint artefacts.
    """
    ss = 2
    W2, H2 = width * ss, height * ss
    sx, sy = W2 / 140, H2 / 18
    radius = 3.6 * sx / 2
    rgb = tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    img = Image.new("RGBA", (W2, H2), rgb + (0,))
    d = ImageDraw.Draw(img)
    half = (137 - 3) / 5                 # five half-waves
    for i in range(5):
        x0, x2 = 3 + i * half, 3 + (i + 1) * half
        x1, y1 = (x0 + x2) / 2, (-1.5 if i % 2 == 0 else 19.5)
        for k in range(401):             # quadratic Bezier, as in the SVG path
            t = k / 400
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t ** 2 * x2
            y = (1 - t) ** 2 * 9 + 2 * (1 - t) * t * y1 + t ** 2 * 9
            cx, cy = x * sx, y * sy
            d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=rgb + (255,))
    img = img.resize((width, height), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def style_layouts(prs, logo_png: bytes, sz, mode):
    # Title Slide: accent bar, title and subtitle on the left, logo on the right.
    lay = layout(prs, "Title Slide")
    title = ph(lay, "CENTER_TITLE") or ph(lay, "TITLE")
    place(title, LEFT, 2.15, 8.4, 1.55)
    text_props(title, size=sz["cover"], bold=True, align="l", anchor="b")
    subtitle = ph(lay, "SUBTITLE")
    place(subtitle, LEFT, 3.85, 8.4, 2.2)
    text_props(subtitle, size=sz["cover_sub"], color="tx2", align="l", anchor="t")
    # The wave motif from the Reveal title slide, drawn in the accent colour.
    add_picture(lay, "Title wave", wave_png(PALETTES[mode]["accent1"]), LEFT, 1.86, 1.17, 0.15)
    add_picture(lay, "Logo", logo_png, W - RIGHT - 2.7, 2.05, 2.7, 2.7)
    footer_row(lay)

    # Title and Content / Title Only / Blank
    for name in ("Title and Content", "Title Only"):
        lay = layout(prs, name)
        content_title(lay)
        body = ph_by_idx(lay, 1)
        if body is not None:
            place(body, LEFT, BODY_Y, CONTENT_W, BODY_H)
            anchor_top(body)
        add_hairline(lay, "bg2")
        footer_row(lay)
    lay = layout(prs, "Blank")
    add_hairline(lay, "bg2")
    footer_row(lay)

    # Section Header: big title mid-slide, accent bar, faded subtitle.
    lay = layout(prs, "Section Header")
    title = ph(lay, "TITLE")
    place(title, LEFT, 1.9, CONTENT_W, 2.0)
    text_props(title, size=sz["section"], bold=True, align="l", anchor="b")
    add_rect(lay, "Section rule", LEFT, 4.02, CONTENT_W, 0.0208, "bg2")
    body = ph_by_idx(lay, 1)
    place(body, LEFT, 4.35, CONTENT_W, 1.2)
    text_props(body, size=sz["section_sub"], color="tx2", align="l", anchor="t")
    add_hairline(lay, "bg2")
    footer_row(lay)

    # Two Content: two columns under a content title.
    lay = layout(prs, "Two Content")
    content_title(lay)
    gap = 0.4
    col = (CONTENT_W - gap) / 2
    place(ph_by_idx(lay, 1), LEFT, BODY_Y, col, BODY_H)
    place(ph_by_idx(lay, 2), LEFT + col + gap, BODY_Y, col, BODY_H)
    anchor_top(ph_by_idx(lay, 1))
    anchor_top(ph_by_idx(lay, 2))
    add_hairline(lay, "bg2")
    footer_row(lay)

    # Comparison: Pandoc uses this layout for columns holding text followed by
    # a figure or table. The text goes in the upper "heading" box and the
    # figure below, so the upper box is regular body text anchored to its top.
    lay = layout(prs, "Comparison")
    content_title(lay)
    text_h = BODY_H * 0.45
    for idx, x in ((1, LEFT), (3, LEFT + col + gap)):
        head = ph_by_idx(lay, idx)
        place(head, x, BODY_Y, col, text_h)
        text_props(head, size=sz["body"][0], bold=False, anchor="t")
    for idx, x in ((2, LEFT), (4, LEFT + col + gap)):
        place(ph_by_idx(lay, idx), x, BODY_Y + text_h + 0.1, col, BODY_H - text_h - 0.1)
        anchor_top(ph_by_idx(lay, idx))
    add_hairline(lay, "bg2")
    footer_row(lay)

    # Content with Caption: text on the left, picture/content on the right.
    lay = layout(prs, "Content with Caption")
    content_title(lay)
    text_w = 4.9
    place(ph_by_idx(lay, 2), LEFT, BODY_Y, text_w, BODY_H)
    text_props(ph_by_idx(lay, 2), size=sz["caption_text"], anchor="t")
    place(ph_by_idx(lay, 1), LEFT + text_w + 0.4, BODY_Y, CONTENT_W - text_w - 0.4, BODY_H)
    anchor_top(ph_by_idx(lay, 1))
    add_hairline(lay, "bg2")
    footer_row(lay)


# ---------------------------------------------------------------------------
# Table style: Pandoc always asks for "Medium Style 2 - Accent 1"
# ({5C22544A-...}); defining that id here restyles every exported table to
# match the Reveal theme: no fills, a strong rule under the header, hairlines.
# ---------------------------------------------------------------------------
TABLE_STYLE_ID = "{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"
TABLE_STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:tblStyleLst xmlns:a="{NS['a']}" def="{TABLE_STYLE_ID}">
  <a:tblStyle styleId="{TABLE_STYLE_ID}" styleName="Waveparticle">
    <a:wholeTbl>
      <a:tcTxStyle><a:fontRef idx="minor"><a:prstClr val="black"/></a:fontRef><a:schemeClr val="tx1"/></a:tcTxStyle>
      <a:tcStyle>
        <a:tcBdr>
          <a:left><a:ln><a:noFill/></a:ln></a:left>
          <a:right><a:ln><a:noFill/></a:ln></a:right>
          <a:top><a:ln><a:noFill/></a:ln></a:top>
          <a:bottom><a:ln w="9525"><a:solidFill><a:schemeClr val="bg2"/></a:solidFill></a:ln></a:bottom>
          <a:insideH><a:ln w="9525"><a:solidFill><a:schemeClr val="bg2"/></a:solidFill></a:ln></a:insideH>
          <a:insideV><a:ln><a:noFill/></a:ln></a:insideV>
        </a:tcBdr>
        <a:fill><a:noFill/></a:fill>
      </a:tcStyle>
    </a:wholeTbl>
    <a:firstRow>
      <a:tcTxStyle b="on"><a:fontRef idx="minor"><a:prstClr val="black"/></a:fontRef><a:schemeClr val="tx2"/></a:tcTxStyle>
      <a:tcStyle>
        <a:tcBdr>
          <a:bottom><a:ln w="19050"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill></a:ln></a:bottom>
        </a:tcBdr>
        <a:fill><a:noFill/></a:fill>
      </a:tcStyle>
    </a:firstRow>
  </a:tblStyle>
</a:tblStyleLst>
"""


def set_table_style(prs):
    part = next(r.target_part for r in prs.part.rels.values() if r.reltype.endswith("/tableStyles"))
    part._blob = TABLE_STYLES.encode("utf-8")


# ---------------------------------------------------------------------------
def logo_bytes(mode):
    img = Image.open(LOGO).convert("RGBA")
    if mode == "dark":
        # Same paper-coloured disc as the Reveal theme uses in dark mode.
        disc = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(disc)
        d.ellipse((2, 2, img.size[0] - 3, img.size[1] - 3), fill=(252, 252, 251, 255))
        img = Image.alpha_composite(disc, img)
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build(mode, size, out: Path):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "reference.pptx"
        default_reference(src)
        prs = Presentation(src)

    factor = Inches(W) / prs.slide_width
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    scale_all(prs, factor)

    set_theme(prs, mode)
    style_master(prs, mode, SIZES[size])
    style_layouts(prs, logo_bytes(mode), SIZES[size], mode)
    set_table_style(prs)

    # Pandoc only uses the layouts; drop the sample slides it ships with.
    sld_ids = prs.slides._sldIdLst
    for sld_id in list(sld_ids):
        prs.part.drop_rel(sld_id.rId)
        sld_ids.remove(sld_id)

    prs.core_properties.title = "Waveparticle reference (%s, %s)" % (mode, size)
    prs.core_properties.author = "waveparticle"
    prs.save(out)
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    build("light", "default", EXT / "waveparticle.pptx")
    build("dark", "default", EXT / "waveparticle-dark.pptx")
    build("light", "compact", EXT / "waveparticle-compact.pptx")
    build("dark", "compact", EXT / "waveparticle-compact-dark.pptx")
