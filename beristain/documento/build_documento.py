# -*- coding: utf-8 -*-
"""Genera el documento ejecutivo en PDF (vía HTML + Chromium) y en Word (.docx).
Uso: python3 build_documento.py   (requiere python-docx y Playwright de Node)"""
import html, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contenido import B, FECHA

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = 'Propuesta de nuevo sitio web institucional'
SUB = 'Auditoría, benchmarking, maquetas visuales, seguridad y posicionamiento'

def md(t):
    t = html.escape(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return t.replace('\n', '<br>')

# ------------------------------------------------------------------ HTML / PDF
def build_html():
    out = []
    for blk in B:
        k = blk[0]
        if k == 'h1': out.append(f'<h1>{md(blk[1])}</h1>')
        elif k == 'h2': out.append(f'<h2>{md(blk[1])}</h2>')
        elif k == 'h3': out.append(f'<h3>{md(blk[1])}</h3>')
        elif k == 'p': out.append(f'<p>{md(blk[1])}</p>')
        elif k == 'note': out.append(f'<p class="note">{md(blk[1])}</p>')
        elif k == 'bul': out.append('<ul>' + ''.join(f'<li>{md(x)}</li>' for x in blk[1]) + '</ul>')
        elif k == 'pb': out.append('<div class="pb"></div>')
        elif k == 'kpis': out.append('<div class="kpis">' + ''.join(f'<div><b>{md(v)}</b><span>{md(l)}</span></div>' for v, l in blk[1]) + '</div>')
        elif k == 'img':
            _, src, cap, w = blk
            out.append(f'<figure><img src="{src}" style="width:{min(w,16.5)/16.5*100:.0f}%"><figcaption>{md(cap)}</figcaption></figure>')
        elif k == 'table':
            _, hd, rows, ws = blk
            cols = ''.join(f'<col style="width:{w}%">' for w in ws)
            th = ''.join(f'<th>{md(h)}</th>' for h in hd)
            trs = ''.join('<tr>' + ''.join(f'<td>{md(c)}</td>' for c in r) + '</tr>' for r in rows)
            out.append(f'<table><colgroup>{cols}</colgroup><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>')
    body = '\n'.join(out)
    css = open(os.path.join(HERE, 'documento.css'), encoding='utf-8').read()
    cover = f'''<section class="cover">
<img class="clogo" src="../prototipo/assets/img/logo-ba-blanco.png">
<div class="ctxt"><div class="ey">Documento para los socios · Confidencial</div>
<h1 class="ct">{TITLE}</h1><p class="cs">{SUB}</p></div>
<div class="cfoot"><span>Beristain + Asociados</span><span>{FECHA}</span><span>Propuesta visual y prototipo conceptual</span></div>
</section>'''
    toc_items = [b[1] for b in B if b[0] == 'h1']
    toc = '<section class="toc"><h1>Contenido</h1><ol>' + ''.join(f'<li>{md(t)}</li>' for t in toc_items) + '</ol></section><div class="pb"></div>'
    return f'<!DOCTYPE html><html lang="es-MX"><head><meta charset="utf-8"><title>{TITLE} — Beristain + Asociados</title><style>{css}</style></head><body>{cover}{toc}<main>{body}</main></body></html>'

# ------------------------------------------------------------------ DOCX
def build_docx(path):
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    VINO = RGBColor(0x89, 0x1F, 0x03); TINTA = RGBColor(0x1B, 0x19, 0x17); GRIS = RGBColor(0x56, 0x51, 0x4C)
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = Cm(2); sec.bottom_margin = Cm(2)
    st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5); st.font.color.rgb = TINTA
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    for name, size, color in [('Heading 1', 22, VINO), ('Heading 2', 15, TINTA), ('Heading 3', 12, TINTA)]:
        h = d.styles[name]; h.font.name = 'Georgia'; h.font.size = Pt(size); h.font.color.rgb = color; h.font.bold = False
        h.element.rPr.rFonts.set(qn('w:asciiTheme'), 'Georgia') if False else None

    def shade(cell, hexcolor):
        tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement('w:shd')
        s.set(qn('w:val'), 'clear'); s.set(qn('w:color'), 'auto'); s.set(qn('w:fill'), hexcolor); tcPr.append(s)

    def runs(par, text, size=None, color=None, italic=False):
        parts = re.split(r'(\*\*.+?\*\*)', text)
        for prt in parts:
            if not prt: continue
            bold = prt.startswith('**')
            r = par.add_run(prt[2:-2] if bold else prt); r.bold = bold; r.italic = italic
            if size: r.font.size = Pt(size)
            if color: r.font.color.rgb = color

    # Portada
    p = d.add_paragraph(); p.add_run().add_picture(os.path.join(HERE, 'img', 'portada_logo.png'), width=Cm(8))
    for _ in range(6): d.add_paragraph()
    p = d.add_paragraph(); runs(p, 'DOCUMENTO PARA LOS SOCIOS · CONFIDENCIAL', 9, VINO)
    p = d.add_paragraph(); r = p.add_run(TITLE); r.font.name = 'Georgia'; r.font.size = Pt(32); r.font.color.rgb = TINTA
    p = d.add_paragraph(); runs(p, SUB, 13, GRIS)
    for _ in range(10): d.add_paragraph()
    p = d.add_paragraph(); runs(p, f'Beristain + Asociados · {FECHA} · Propuesta visual y prototipo conceptual', 9, GRIS)
    d.add_page_break()

    for blk in B:
        k = blk[0]
        if k in ('h1', 'h2', 'h3'):
            d.add_heading(blk[1], level={'h1': 1, 'h2': 2, 'h3': 3}[k])
        elif k == 'p':
            p = d.add_paragraph(); runs(p, blk[1]); p.paragraph_format.space_after = Pt(6)
        elif k == 'note':
            p = d.add_paragraph(); runs(p, blk[1], 9, GRIS, italic=True)
        elif k == 'bul':
            for x in blk[1]:
                p = d.add_paragraph(style='List Bullet'); runs(p, x)
        elif k == 'pb':
            d.add_page_break()
        elif k == 'kpis':
            t = d.add_table(rows=2, cols=len(blk[1])); t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for i, (v, l) in enumerate(blk[1]):
                c = t.cell(0, i); c.text = ''; r = c.paragraphs[0].add_run(v); r.font.size = Pt(20); r.font.name = 'Georgia'; r.font.color.rgb = VINO
                c2 = t.cell(1, i); c2.text = ''; runs(c2.paragraphs[0], l, 8.5, GRIS)
                shade(c, 'F6F3EE'); shade(c2, 'F6F3EE')
            d.add_paragraph()
        elif k == 'img':
            _, src, cap, w = blk
            p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(os.path.join(HERE, src), width=Cm(min(w, 16.5)))
            c = d.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(c, cap, 8.5, GRIS, italic=True)
        elif k == 'table':
            _, hd, rows, ws = blk
            t = d.add_table(rows=1, cols=len(hd)); t.style = 'Table Grid'
            total = 16.6
            for i, h in enumerate(hd):
                c = t.rows[0].cells[i]; c.text = ''; runs(c.paragraphs[0], h, 9, RGBColor(0xFF, 0xFF, 0xFF)); c.paragraphs[0].runs[0].bold = True
                shade(c, '1B1917')
            for row in rows:
                cells = t.add_row().cells
                for i, val in enumerate(row):
                    cells[i].text = ''
                    lines = val.split('\n')
                    runs(cells[i].paragraphs[0], lines[0], 8.5)
                    for ln in lines[1:]:
                        runs(cells[i].add_paragraph(), ln, 8.5)
            for row in t.rows:
                for i, w in enumerate(ws):
                    row.cells[i].width = Cm(total * w / 100)
            d.add_paragraph()
    d.save(path)

if __name__ == '__main__':
    os.chdir(HERE)
    # logo para portada Word (sobre fondo blanco)
    from PIL import Image
    im = Image.open('../prototipo/assets/img/logo-ba.png').convert('RGBA'); bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[3]); bg.save('img/portada_logo.png')
    with open('Propuesta_Beristain_Asociados.html', 'w', encoding='utf-8') as f:
        f.write(build_html())
    js = r"""
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]+'/Propuesta_Beristain_Asociados.html',{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
await p.pdf({path:process.argv[2]+'/Propuesta_Beristain_Asociados.pdf',format:'A4',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,
headerTemplate:'<div></div>',footerTemplate:'<div style="font-family:Arial;font-size:7.5px;color:#8A847D;width:100%;padding:0 20mm;display:flex;justify-content:space-between"><span>Beristain + Asociados · Propuesta de nuevo sitio web · Confidencial</span><span class="pageNumber"></span></div>'});
await b.close();})();"""
    open(os.path.join(HERE, 'render_pdf.cjs'), 'w').write(js)
    subprocess.run(['node', os.path.join(HERE, 'render_pdf.cjs'), HERE], check=True)
    build_docx('Propuesta_Beristain_Asociados.docx')
    print('ok')
