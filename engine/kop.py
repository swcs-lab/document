"""Kop surat dan elemen halaman (header/footer) yang dipakai semua jenis dokumen."""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader

PAGE_W, PAGE_H = A4
MARGIN_L = 3 * cm
MARGIN_R = 2 * cm
MARGIN_B = 2 * cm
KOP_TOP = 1.3 * cm
KOP_RULE_Y = 3.65 * cm
MARGIN_T = KOP_RULE_Y + 0.7 * cm


def load_config(path):
    path = Path(path).resolve()
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for key in ("nama", "alamat"):
        if not cfg.get(key):
            raise ValueError(f"config: field '{key}' wajib diisi")
    # path logo relatif dihitung dari folder config, bukan dari cwd
    if cfg.get("logo") and not Path(cfg["logo"]).is_absolute():
        cfg["logo"] = str((path.parent / cfg["logo"]).resolve())
    return cfg


def draw_kop(c, cfg):
    y_top = PAGE_H - KOP_TOP

    logo = cfg.get("logo")
    if logo and Path(logo).is_file():
        img = ImageReader(logo)
        iw, ih = img.getSize()
        h = 2.1 * cm
        w = iw * h / ih
        max_w = 3.5 * cm
        if w > max_w:
            w, h = max_w, ih * max_w / iw
        c.drawImage(img, MARGIN_L, y_top - h, w, h, mask="auto")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(PAGE_W / 2, y_top - 0.85 * cm, cfg["nama"])
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(PAGE_W / 2, y_top - 1.35 * cm, cfg["alamat"])
    if cfg.get("kontak"):
        c.setFont("Helvetica", 9)
        c.drawCentredString(PAGE_W / 2, y_top - 1.75 * cm, cfg["kontak"])

    y_rule = PAGE_H - KOP_RULE_Y
    c.setLineWidth(2)
    c.line(MARGIN_L, y_rule, PAGE_W - MARGIN_R, y_rule)
    c.setLineWidth(0.6)
    c.line(MARGIN_L, y_rule - 1.8, PAGE_W - MARGIN_R, y_rule - 1.8)


def draw_footer(c):
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.grey)
    c.drawCentredString(PAGE_W / 2, 1.1 * cm, str(c.getPageNumber()))


def first_page(c, doc):
    """Halaman pertama dokumen: kop surat lengkap."""
    draw_kop(c, doc.ctx["cfg"])
    draw_footer(c)


def later_page(c, doc):
    """Halaman lanjutan: header ringkas (nama instansi + nomor dokumen)."""
    ctx = doc.ctx
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 8.5)
    c.drawString(MARGIN_L, PAGE_H - 1.5 * cm, ctx["cfg"]["nama"])
    if ctx.get("header_right"):
        c.drawRightString(PAGE_W - MARGIN_R, PAGE_H - 1.5 * cm, ctx["header_right"])
    c.setLineWidth(0.8)
    c.line(MARGIN_L, PAGE_H - 1.7 * cm, PAGE_W - MARGIN_R, PAGE_H - 1.7 * cm)
    draw_footer(c)
